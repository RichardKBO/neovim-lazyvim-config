import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.manifest import load_bundle
from lib.planner import PlanError, build_plan, expand_managed_path


def tree_fingerprint(root):
    result = {}
    for path in sorted(root.rglob('*')):
        if '.git' in path.relative_to(root).parts:
            continue
        stat = path.lstat()
        value = ('link', os.readlink(path)) if path.is_symlink() else (
            ('file', hashlib.sha256(path.read_bytes()).hexdigest()) if path.is_file() else ('directory',))
        result[str(path.relative_to(root))] = (value, stat.st_mode, stat.st_mtime_ns)
    return result


class PlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT)

    def cli(self, *args, root=ROOT):
        temp = tempfile.TemporaryDirectory(prefix='mig isolated home ')
        self.addCleanup(temp.cleanup)
        home = Path(temp.name)
        env = {'HOME': str(home), 'XDG_CONFIG_HOME': str(home / 'config'),
               'XDG_DATA_HOME': str(home / 'data'), 'XDG_STATE_HOME': str(home / 'state'),
               'XDG_CACHE_HOME': str(home / 'cache'), 'PATH': '/nonexistent',
               'PYTHONDONTWRITEBYTECODE': '1', 'LC_ALL': 'C.UTF-8'}
        before_home, before_repo = tree_fingerprint(home), tree_fingerprint(root)
        result = subprocess.run(['/bin/bash', str(root / 'bootstrap/bootstrap.sh'), *args],
                                env=env, cwd=home, capture_output=True, text=True, timeout=15)
        self.assertEqual(before_home, tree_fingerprint(home), 'CLI wrote to HOME/XDG')
        self.assertEqual(before_repo, tree_fingerprint(root), 'CLI changed repository data')
        return result

    def test_plan_is_deterministic(self):
        a = build_plan(self.bundle, 'asus-mint-xfce', ['rust', 'cpp', 'rust'])
        b = build_plan(self.bundle, 'asus-mint-xfce', ['cpp', 'rust'])
        self.assertEqual(a, b)
        self.assertEqual(a['effects'], [])
        self.assertFalse(a['executable'])
        self.assertFalse(a['machine_probed'])

    def test_shared_adapter_installed_once_in_graph(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', ['rust', 'cpp'])
        self.assertEqual(plan['dependency_order'].count('codelldb'), 1)

    def test_dependency_order_and_host_requirements(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', ['python'])
        order = plan['dependency_order']
        self.assertLess(order.index('node'), order.index('npm'))
        self.assertLess(order.index('npm'), order.index('mason-pyright'))
        self.assertLess(order.index('python-system'), order.index('mason-debugpy'))
        self.assertNotIn('python-mise-optional', order)

    def test_language_selection_excludes_other_toolchains(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', ['go'])
        self.assertIn('mason-gopls', plan['dependency_order'])
        for identifier in ['dotnet', 'rust-toolchain', 'swift', 'ruby', 'jdk']:
            self.assertNotIn(identifier, plan['dependency_order'])

    def test_empty_language_selection(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', [])
        self.assertEqual(plan['languages'], [])
        self.assertNotIn('dotnet', plan['dependency_order'])

    def test_unknown_selections_rejected(self):
        for profile, languages, modules in [('unknown', [], None), ('asus-mint-xfce', ['unknown'], None),
                                            ('asus-mint-xfce', [], ['unknown'])]:
            with self.assertRaises(PlanError):
                build_plan(self.bundle, profile, languages, modules)

    def test_explicit_module_closure(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', [], ['base'])
        self.assertEqual(plan['modules'], ['preflight', 'backup', 'base'])
        self.assertNotIn('neovim', plan['dependency_order'])

    def test_literal_paths_with_spaces(self):
        path = expand_managed_path('${HOME}/.local/bin', '/tmp/user with spaces')
        self.assertEqual(path, Path('/tmp/user with spaces/.local/bin'))
        self.assertEqual(expand_managed_path('${XDG_DATA_HOME}/tools', '/tmp/user', '/tmp/config', '/tmp/data'),
                         Path('/tmp/data/tools'))
        for template in ['${HOME}/../escape', '${HOME}/${UNKNOWN}/file', '/absolute', '${HOME}//etc']:
            with self.assertRaises(PlanError):
                expand_managed_path(template, '/tmp/user')

    def test_disabled_prerequisite_blocks_plan(self):
        bundle = copy.deepcopy(self.bundle)
        next(entry for entry in bundle['dependencies'] if entry['id'] == 'dotnet')['enabled'] = False
        plan = build_plan(bundle, 'asus-mint-xfce', ['csharp'])
        self.assertTrue(any(item['id'] == 'dotnet' and 'disabled' in item['reason'] for item in plan['blockers']))

    def test_missing_integrity_and_platform_are_blockers(self):
        plan = build_plan(self.bundle, 'asus-mint-xfce', ['csharp'])
        self.assertTrue(any(item['id'] == 'linuxmint' for item in plan['blockers']))
        self.assertTrue(any(item['id'] == 'netcoredbg' for item in plan['blockers']))
        self.assertTrue(all(item['reason'] for item in plan['blockers']))

    def test_planning_calls_no_process_network_or_write_api(self):
        with mock.patch('subprocess.Popen', side_effect=AssertionError('process')), \
             mock.patch('socket.socket', side_effect=AssertionError('network')), \
             mock.patch.object(Path, 'mkdir', side_effect=AssertionError('mkdir')), \
             mock.patch.object(Path, 'write_text', side_effect=AssertionError('write')), \
             mock.patch.object(Path, 'write_bytes', side_effect=AssertionError('write')):
            plan = build_plan(load_bundle(ROOT), 'asus-mint-xfce', ['csharp', 'cpp'])
        self.assertEqual(plan['effects'], [])

    def test_cli_validate(self):
        result = self.cli('validate')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(json.loads(result.stdout)['valid'])

    def test_cli_dry_run_second_execution_without_effects(self):
        args = ('plan', '--profile', 'asus-mint-xfce', '--languages', 'csharp,cpp', '--dry-run')
        first, second = self.cli(*args), self.cli(*args)
        self.assertEqual(first.returncode, 3, first.stderr)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(json.loads(first.stdout)['effects'], [])

    def test_cli_requires_explicit_profile(self):
        result = self.cli('plan', '--dry-run')
        self.assertEqual(result.returncode, 2)
        self.assertIn('explicit', result.stderr)

    def test_mutating_operations_are_unimplemented(self):
        for operation in ['apply', 'verify', 'resume', 'recover']:
            with self.subTest(operation=operation):
                result = self.cli(operation, '--profile', 'asus-mint-xfce', '--dry-run')
                self.assertEqual(result.returncode, 4)
                self.assertIn('nao implementada', result.stderr)
                self.assertEqual(result.stdout, '')

    def test_credential_errors_are_redacted(self):
        temp = tempfile.TemporaryDirectory(prefix='mig invalid manifest ')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree(ROOT / 'bootstrap', root / 'bootstrap')
        shutil.copyfile(ROOT / 'lazy-lock.json', root / 'lazy-lock.json')
        path = root / 'bootstrap/manifests/dependencies.json'
        data = json.loads(path.read_text())
        data['dependencies'][0]['origin'] = 'https://user:SYNTHETIC_SECRET@example.com/tool'
        path.write_text(json.dumps(data))
        result = self.cli('validate', root=root)
        self.assertEqual(result.returncode, 2)
        self.assertNotIn('SYNTHETIC_SECRET', result.stderr + result.stdout)
        self.assertNotIn('Traceback', result.stderr)

    def test_local_clone_with_uncommitted_payload_overlay(self):
        # No commits and no network. The overlay models the proposed, still-uncommitted PR tree.
        temp = tempfile.TemporaryDirectory(prefix='mig clone fixture ')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        clone = root / 'clone with spaces'
        env = {'HOME': str(root), 'PATH': '/usr/bin:/bin', 'GIT_CONFIG_NOSYSTEM': '1',
               'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_OPTIONAL_LOCKS': '0', 'LC_ALL': 'C.UTF-8'}
        result = subprocess.run(['/usr/bin/git', '-c', 'core.hooksPath=/dev/null', 'clone',
            '--no-hardlinks', '--branch', 'feat/migration-bootstrap', str(ROOT), str(clone)],
            capture_output=True, text=True, env=env, timeout=20)
        self.assertEqual(result.returncode, 0, 'Local clone failed')
        shutil.copytree(ROOT / 'bootstrap', clone / 'bootstrap')
        result = self.cli('plan', '--profile', 'asus-mint-xfce', '--languages', 'csharp', '--dry-run', root=clone)
        self.assertEqual(result.returncode, 3, result.stderr)
        self.assertFalse(json.loads(result.stdout)['executable'])


if __name__ == '__main__':
    unittest.main()
