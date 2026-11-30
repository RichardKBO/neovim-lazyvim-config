import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]


def snapshot(root):
    result = {}
    for p in sorted(root.rglob('*')):
        stat = p.lstat()
        content = os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else 'dir'
        result[str(p.relative_to(root))] = (content, stat.st_mode, stat.st_mtime_ns)
    return result


class ReadOnlyCLITests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mig04b CLI ')
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / 'home with spaces'
        self.home.mkdir(mode=0o700)
        self.env = {'HOME': str(self.home), 'XDG_CONFIG_HOME': str(self.home / 'config'),
            'XDG_DATA_HOME': str(self.home / 'data'), 'XDG_STATE_HOME': str(self.home / 'state'),
            'XDG_CACHE_HOME': str(self.home / 'cache'), 'PATH': '/nonexistent',
            'GIT_OPTIONAL_LOCKS': '0', 'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}

    def cli(self, *args, env=None):
        before = snapshot(self.home)
        result = subprocess.run(['/bin/bash', str(ROOT / 'bootstrap/bootstrap.sh'), *args],
            env=self.env if env is None else env, cwd=self.home, capture_output=True, text=True, timeout=15)
        self.assertEqual(before, snapshot(self.home), 'CLI wrote HOME/XDG')
        self.assertFalse(list((ROOT / 'bootstrap').rglob('__pycache__')))
        return result

    def test_help_exposes_only_readonly_operations(self):
        result = self.cli('--help')
        self.assertEqual(result.returncode, 0)
        self.assertIn('{validate,plan,preflight}', result.stdout)
        for operation in ['apply', 'resume', 'recover', 'verify']:
            self.assertNotIn(operation, result.stdout)

    def test_preflight_dryrun_twice_no_profile_activation(self):
        for _ in range(2):
            result = self.cli('preflight', '--profile', 'asus-mint-xfce', '--dry-run')
            self.assertEqual(result.returncode, 3, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data['effects'], [])
            self.assertFalse(data['profile_activated'])
            self.assertEqual(data['requested_profile'], 'asus-mint-xfce')
            self.assertEqual(data['notebook_identity']['status'], 'not_detected')
            self.assertFalse(data['compatibility']['installations_allowed'])

    def test_validate_and_plan_contracts_remain(self):
        self.assertEqual(self.cli('validate').returncode, 0)
        first = self.cli('plan', '--profile', 'asus-mint-xfce', '--dry-run')
        second = self.cli('plan', '--profile', 'asus-mint-xfce', '--dry-run')
        self.assertEqual(first.returncode, 3)
        self.assertEqual(first.stdout, second.stdout)
        self.assertEqual(len(json.loads(first.stdout)['file_plan']['operations']), 14)

    def test_general_execution_commands_stay_blocked(self):
        for operation in ['apply', 'resume', 'recover', 'verify']:
            result = self.cli(operation, '--profile', 'asus-mint-xfce')
            self.assertEqual(result.returncode, 4)
            self.assertEqual(result.stdout, '')

    def test_unknown_command_and_unknown_profile_fail_safely(self):
        self.assertEqual(self.cli('install-everything').returncode, 2)
        self.assertEqual(self.cli('preflight', '--profile', 'not-approved').returncode, 2)

    def test_preflight_missing_or_invalid_home_no_effects(self):
        for env in [{key: value for key, value in self.env.items() if key != 'HOME'},
                    {**self.env, 'HOME': 'relative-SYNTHETIC_SECRET', 'XDG_DATA_HOME': 'relative'}]:
            result = self.cli('preflight', '--dry-run', env=env)
            self.assertEqual(result.returncode, 3)
            self.assertNotIn('SYNTHETIC_SECRET', result.stdout + result.stderr)
            self.assertNotEqual(json.loads(result.stdout)['paths']['HOME']['status'], 'observed')

    def test_git_ignores_private_evidence_and_state(self):
        paths = ['.local/migration-evidence/run/integrity.json', '.local/migration-state/run/state.json',
                 '.migration-state/run/state.json', 'bootstrap/private/auth.json', 'bootstrap/diagnostic.log']
        env = {**self.env, 'PATH': '/usr/bin:/bin'}
        result = subprocess.run(['/usr/bin/git', 'check-ignore', '--stdin'], input='\n'.join(paths)+'\n',
                                cwd=ROOT, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(set(result.stdout.splitlines()), set(paths))
        tracked = subprocess.check_output(['/usr/bin/git', 'ls-files', '--', '.local', '.migration-state', 'bootstrap/private'],
                                          cwd=ROOT, env=env, text=True)
        self.assertEqual(tracked, '')


if __name__ == '__main__':
    unittest.main()
