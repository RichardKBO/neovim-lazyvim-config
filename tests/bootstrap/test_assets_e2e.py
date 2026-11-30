import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.assets import AssetError, resolve_assets, resolve_workspace, validate_catalog, validate_workspaces
from lib.fileplan import FilePlanError, prepare_planned_files
from lib.laboratory import FixtureLab, run_scenario
from lib.manifest import load_bundle
from lib.state import StateStore, canonical
from lib.filesystem import SafeRoot
NVIM = shutil.which('nvim')
SHORTCUTS = ['cpp-nvim', 'python-nvim', 'java-nvim', 'ruby-nvim', 'rust-nvim', 'go-nvim', 'kotlin-nvim',
             'cs-nvim', 'php-nvim', 'swift-nvim', 'ts-nvim', 'html-nvim', 'css-nvim', 'sql-nvim', 'nvim-sqlite', 'nvim-mysql']


def snapshot(root):
    records = {}
    for path in root.rglob('*'):
        info = path.lstat()
        value = os.readlink(path) if path.is_symlink() else hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else 'dir'
        records[str(path.relative_to(root))] = (value, info.st_mode, info.st_mtime_ns)
    return records


def supported(profile='asus-mint-xfce', repo=ROOT, **kwargs):
    return FixtureLab(repo, profile, approved_releases=['22.3'], **kwargs)


def source_copy(container):
    repo = container / 'reviewed source copy'
    for directory in ['bootstrap/manifests', 'bootstrap/profiles', 'bootstrap/assets', 'formatters', 'after']:
        shutil.copytree(ROOT / directory, repo / directory)
    shutil.copyfile(ROOT / 'lazy-lock.json', repo / 'lazy-lock.json')
    return repo


class AssetE2ETests(unittest.TestCase):
    def test_catalog_integrity_text_only_and_external_font_blocked(self):
        bundle = load_bundle(ROOT); catalog = bundle['asset_catalog']
        self.assertEqual(len(catalog['assets']), 15)
        values = resolve_assets(ROOT, catalog, [a['id'] for a in catalog['assets']])
        self.assertEqual(len(values), 15)
        self.assertTrue(all(a['kind'] == 'text' for a in catalog['assets']))
        self.assertFalse(catalog['external_artifacts'][0]['included'])
        self.assertIsNone(catalog['external_artifacts'][0]['sha256'])
        with self.assertRaises(AssetError):
            resolve_assets(ROOT, catalog, ['plemoljp-console-nf'])

    def test_clean_asus_end_to_end_no_initial_projects(self):
        with supported() as lab:
            prepared = lab.prepare()
            self.assertFalse(lab.plan['visual']['t02_enabled'])
            self.assertIsNone(lab.plan['visual']['theme_on_absent'])
            self.assertEqual(lab.plan['file_plan']['config_sha256'], hashlib.sha256(canonical(lab.config)).hexdigest())
            self.assertEqual(prepared.plan_sha256, hashlib.sha256(canonical(lab.plan['file_plan'])).hexdigest())
            self.assertEqual(prepared.transaction().apply()['status'], 'completed')
            self.assertEqual(lab.verify_files()['verified_files'], 14)
            profile = json.loads((lab.home / '.config/nvim-bootstrap/machine-profile.json').read_text())
            self.assertFalse(profile['visual']['t02_enabled'])
            self.assertFalse(profile['workspaces']['create_initial_projects'])
            for directory in ['Projetos', 'RiderProjects', 'CLionProjects', 'Laboratorios']:
                self.assertFalse((lab.home / directory).exists())
            self.assertFalse((lab.home / '.config/nvim/tema-atual.json').exists())

    def test_existing_theme_and_kitty_are_preserved(self):
        with supported() as lab:
            selection = b'{"nome":"Arbitrary user theme"}\n'
            lab.put_existing('.config/nvim/tema-atual.json', selection)
            lab.put_existing('.config/kitty/kitty.conf', b'# user config\n')
            startup = lab.home / '.bashrc'; startup.write_bytes(b'# SYNTHETIC_PRIVATE_SETTING\n')
            prepared = lab.prepare(); tx = prepared.transaction(); tx.apply()
            self.assertEqual((lab.home / '.config/nvim/tema-atual.json').read_bytes(), selection)
            self.assertEqual((lab.home / '.config/kitty/kitty.conf').read_bytes(), b'# user config\n')
            self.assertFalse(any(a['path'].endswith('.bashrc') for a in prepared.actions))
            self.assertEqual(startup.read_bytes(), b'# SYNTHETIC_PRIVATE_SETTING\n')
            tx.recover()
            self.assertEqual((lab.home / '.config/nvim/tema-atual.json').read_bytes(), selection)

    def test_backup_preexisting_hook_and_recover(self):
        with supported() as lab:
            original = (lab.home / '.config/nvim/after/plugin/transparencia.lua').read_bytes()
            tx = lab.prepare().transaction(); tx.apply()
            with SafeRoot(lab.state, private=True) as storage:
                record = StateStore(storage).load()
            action = next(a for a in record['actions'] if a['id'] == 'transparency-gate')
            self.assertEqual((lab.state / 'objects' / (action['before_ref'] + '.bin')).read_bytes(), original)
            self.assertEqual(tx.recover()['status'], 'recovered')
            self.assertEqual((lab.home / '.config/nvim/after/plugin/transparencia.lua').read_bytes(), original)
            self.assertFalse((lab.home / '.config/kitty/kitty.conf').exists())

    def test_second_run_changes_no_files_or_checkpoint(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); before = snapshot(lab.home)
            self.assertIsNone(lab.prepare().transaction())
            self.assertEqual(before, snapshot(lab.home))

    def test_interruption_resume_and_recovery(self):
        result = run_scenario(ROOT, 'interruption')
        self.assertTrue(result['idempotent']); self.assertEqual(result['recovery'], 'recovered')

    def test_power_loss_after_write_adopted_without_rewrite(self):
        with supported() as lab:
            prepared = lab.prepare()
            class Interrupted(BaseException):
                pass
            def stop(phase, identifier):
                if phase == 'after_replace' and identifier == 'kitty-font':raise Interrupted()
            with self.assertRaises(Interrupted):prepared.transaction(stop).apply()
            path = lab.home / '.config/kitty/profiles/fonts/plemoljp.conf'; previous = path.stat()
            self.assertEqual(prepared.transaction().resume()['status'], 'completed')
            self.assertEqual((previous.st_ino, previous.st_mtime_ns), (path.stat().st_ino, path.stat().st_mtime_ns))
            lab.verify_files()

    def test_recovery_preserves_later_user_edit(self):
        self.assertEqual(run_scenario(ROOT, 'conflict')['recovery'], 'conflict')

    def test_nonbaseline_hook_blocks_whole_plan(self):
        with supported() as lab:
            lab.put_existing('.config/nvim/after/plugin/transparencia.lua', b'-- custom policy\n')
            prepared = lab.prepare(); self.assertTrue(prepared.summary()['blocked'])
            with self.assertRaises(FilePlanError):prepared.transaction()
            self.assertFalse(lab.state.exists())

    def test_config_hash_binding_rejects_changes(self):
        with supported() as lab:
            lab.prepare(); changed = copy.deepcopy(lab.bundle['config'])
            changed['files'][1]['destination'] = '${HOME}/unapproved'
            with self.assertRaises(FilePlanError):
                prepare_planned_files(lab.plan, changed, lab.roots, lab.assets, lab.state)
            self.assertFalse(lab.state.exists())

    def test_unknown_operations_blocked(self):
        with supported() as lab:
            lab.bundle['config']['operations'][0]['kind'] = 'shell.run'
            with self.assertRaises((FilePlanError, AssetError)):lab.prepare()
            self.assertFalse(lab.state.exists())

    def test_symlink_destination_and_parent_blocked(self):
        with supported() as lab:
            sentinel = lab.container / 'outside'; sentinel.write_bytes(b'untouched')
            (lab.home / '.config/kitty/kitty.conf').symlink_to(sentinel)
            with self.assertRaises(FilePlanError):lab.prepare()
            self.assertEqual(sentinel.read_bytes(), b'untouched')
        with supported() as lab:
            path = lab.home / '.config/kitty/profiles/fonts'; path.rmdir()
            outside = lab.container / 'outside-dir'; outside.mkdir(); path.symlink_to(outside, target_is_directory=True)
            with self.assertRaises(FilePlanError):lab.prepare()
            self.assertEqual(list(outside.iterdir()), [])

    def test_corrupt_or_incomplete_assets_blocked(self):
        catalog = copy.deepcopy(load_bundle(ROOT)['asset_catalog']); catalog['assets'][0]['sha256'] = None
        with self.assertRaises(AssetError):validate_catalog(catalog)
        with supported() as fixture:
            repo = source_copy(fixture.container)
            (repo / 'bootstrap/assets/kitty/kitty.conf').write_bytes(b'corrupted')
            with supported(repo=repo) as lab:
                with self.assertRaises(AssetError):lab.prepare()
                self.assertFalse(lab.state.exists())

    def test_asset_source_symlink_and_escape_blocked(self):
        with supported() as fixture:
            repo = source_copy(fixture.container); path = repo / 'bootstrap/assets/kitty/kitty.conf'; path.unlink()
            sentinel = fixture.container / 'sentinel'; sentinel.write_bytes(b'synthetic')
            path.symlink_to(sentinel)
            with supported(repo=repo) as lab:
                with self.assertRaises(AssetError):lab.prepare()
        catalog = copy.deepcopy(load_bundle(ROOT)['asset_catalog']); catalog['assets'][0]['path'] = '../escape'
        with self.assertRaises(AssetError):resolve_assets(ROOT, catalog, ['kitty-config'])

    def test_unapproved_platforms_blocked(self):
        for case in [FixtureLab(ROOT), supported(fixture_id='ubuntu'), supported(fixture_version='99')]:
            with case as lab:
                with self.assertRaisesRegex(AssetError, 'platform_not_approved'):lab.prepare()
                self.assertFalse(lab.state.exists())
                self.assertFalse((lab.home / '.config/kitty/kitty.conf').exists())

    def test_portable_assets_xml_allman_and_theme_policy(self):
        bundle = load_bundle(ROOT); values = resolve_assets(ROOT, bundle['asset_catalog'], [a['id'] for a in bundle['asset_catalog']['assets']])
        for value in values.values():
            for prefix in [b'/home/richard', b'/mnt/Dados', b'/opt/nvim', b'/usr/local/go']:self.assertNotIn(prefix, value)
        ET.fromstring(values['fontconfig-alias']); ET.fromstring(values['java-format'])
        self.assertIn(b'BreakBeforeBraces: Allman', values['clang-format'])
        self.assertIn(b'background_opacity 0.70', values['kitty-config'])
        self.assertIn(b'background_blur 0', values['kitty-config'])
        self.assertIsNone(json.loads(values['theme-policy'])['initial_choice'])

    def test_both_profile_variants(self):
        for name, expected in [('asus-mint-xfce', False), ('desktop-legacy', True)]:
            with supported(name) as lab:
                lab.prepare().transaction().apply()
                profile = json.loads((lab.home / '.config/nvim-bootstrap/machine-profile.json').read_text())
                self.assertEqual(profile['id'], name); self.assertIs(profile['visual']['t02_enabled'], expected)
                self.assertIsNone(profile['visual']['theme_on_absent'])

    def test_real_project_sentinels_and_source_unchanged(self):
        protected = [ROOT / p for p in ['after/plugin/transparencia.lua', 'lua/config/theme_selector.lua', 'lua/plugins/lualine-visual.lua', 'lazy-lock.json']]
        before = {str(p):p.read_bytes() for p in protected}
        with supported() as lab:
            lab.put_existing('Projetos/Java/Study/notes.txt', b'restored exercises')
            lab.put_existing('RiderProjects/Study/Program.cs', b'// restored source')
            lab.prepare().transaction().apply()
            self.assertEqual((lab.home / 'Projetos/Java/Study/notes.txt').read_bytes(), b'restored exercises')
            self.assertEqual((lab.home / 'RiderProjects/Study/Program.cs').read_bytes(), b'// restored source')
        self.assertEqual(before, {str(p):p.read_bytes() for p in protected})

    def test_path_snippet_idempotent_in_lab_shell(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); snippet = lab.home / '.config/nvim-bootstrap/shell/path.sh'
            result = subprocess.run(['/bin/bash', '--noprofile', '--norc', '-c', '. "$1"; first=$PATH; . "$1"; test "$first" = "$PATH"', 'lab', str(snippet)], env=lab.env, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_all_real_shortcuts_and_configurable_roots(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); catalog = json.loads(lab.assets['workspaces']); validate_workspaces(catalog)
            self.assertEqual(set(catalog['shortcuts']), set(SHORTCUTS))
            self.assertIn('clion', catalog['roots']); self.assertIn('laboratories', catalog['roots'])
            binary = lab.home / '.local/bin/nvim'; binary.parent.mkdir(parents=True, exist_ok=True)
            binary.write_text('#!/bin/bash\nprintf "%s\\n" "$PWD" >> "$WORKSPACE_TEST_LOG"\n'); binary.chmod(0o755)
            log = lab.container / 'workspace.log'
            overrides = {'NVIM_PROJECTS_ROOT':str(lab.home / 'restored project roots'), 'NVIM_RIDER_ROOT':str(lab.home / 'restored rider roots'), 'NVIM_SQL_ROOT':str(lab.home / 'restored SQL roots')}
            env = {**lab.env, **overrides, 'PATH':str(binary.parent)+':/usr/bin:/bin', 'WORKSPACE_TEST_LOG':str(log)}
            source = lab.home / '.config/nvim-bootstrap/shell/workspaces.bash'; expected = []
            for command in SHORTCUTS:
                destination = resolve_workspace(catalog, command, lab.home, overrides); destination.mkdir(parents=True, exist_ok=True)
                marker = destination / 'real-project-marker'; marker.write_bytes(b'keep exercises')
                result = subprocess.run(['/bin/bash', '--noprofile', '--norc', '-c', '. "$1"; "$2"', 'lab', str(source), command], env=env, capture_output=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr); self.assertEqual(marker.read_bytes(), b'keep exercises')
                expected.append(str(destination))
            self.assertEqual(log.read_text().splitlines(), expected)

    def test_missing_workspace_does_not_create_projects(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); source = lab.home / '.config/nvim-bootstrap/shell/workspaces.bash'
            result = subprocess.run(['/bin/bash', '--noprofile', '--norc', '-c', '. "$1"; java-nvim', 'lab', str(source)], env=lab.env, capture_output=True, timeout=10)
            self.assertNotEqual(result.returncode, 0); self.assertFalse((lab.home / 'Projetos').exists())

    def test_workspace_unknown_and_unsafe_paths_blocked(self):
        b = load_bundle(ROOT); catalog = json.loads(resolve_assets(ROOT, b['asset_catalog'], ['workspaces'])['workspaces'])
        for value in ['relative', '/tmp/../escape', '/tmp/line\nbreak']:
            with self.assertRaises(AssetError):resolve_workspace(catalog, 'java-nvim', '/tmp/example-home', {'NVIM_PROJECTS_ROOT':value})
        with self.assertRaises(AssetError):resolve_workspace(catalog, 'unknown-command', '/tmp/example-home')

    def nvim_gate(self, lab, enabled):
        if NVIM is None:self.skipTest('Neovim unavailable; no installation attempted')
        script = lab.container / 'gate-test.lua'
        script.write_text('\n'.join(['local root = vim.env.XDG_CONFIG_HOME .. "/nvim"', 'vim.opt.rtp:prepend(root)',
            'vim.api.nvim_set_hl(0, "Normal", { bg = 0x123456, fg = 0xabcdef })', 'dofile(root .. "/after/plugin/transparencia.lua")',
            'vim.wait(150)', 'local bg = vim.api.nvim_get_hl(0, {name="Normal", link=false}).bg',
            'assert(' + ('bg == nil' if enabled else 'bg == 0x123456') + ', "Unexpected T02 behavior")', 'print("PROFILE_GATE_OK")', 'vim.cmd("qa!")'])+'\n')
        return subprocess.run([NVIM, '--headless', '-u', 'NONE', '-i', 'NONE', '-l', str(script)], env=lab.env, capture_output=True, text=True, timeout=15)

    def test_asus_t02_disabled_with_real_isolated_neovim(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); result = self.nvim_gate(lab, False)
            self.assertEqual(result.returncode, 0, result.stderr); self.assertIn('PROFILE_GATE_OK', result.stdout+result.stderr)

    def test_legacy_and_missing_profile_keep_t02(self):
        with supported('desktop-legacy') as lab:
            lab.prepare().transaction().apply(); result = self.nvim_gate(lab, True)
            self.assertEqual(result.returncode, 0, result.stderr)
            (lab.home / '.config/nvim-bootstrap/machine-profile.json').unlink()
            result = self.nvim_gate(lab, True); self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_profile_does_not_silently_activate_t02(self):
        with supported() as lab:
            lab.prepare().transaction().apply(); lab.put_existing('.config/nvim-bootstrap/machine-profile.json', b'invalid JSON')
            result = self.nvim_gate(lab, False); self.assertNotEqual(result.returncode, 0)
            self.assertIn('Invalid machine profile', result.stdout+result.stderr)

    def test_harness_scenarios_are_lab_only(self):
        for case in ['clean', 'existing', 'interruption', 'conflict', 'legacy', 'platform-rejection']:
            result = run_scenario(ROOT, case); self.assertEqual(result['result'], 'APROVADO'); self.assertIn('scope', result)


if __name__ == '__main__':
    unittest.main()
