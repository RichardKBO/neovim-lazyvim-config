import copy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.manifest import (ManifestError, ROSLYN, dependency_order, load_bundle, read_json,
                          validate_config, validate_dependency, validate_origin, validate_profile,
                          validate_version)


class ManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = load_bundle(ROOT)

    def fixture(self):
        temp = tempfile.TemporaryDirectory(prefix='mig-manifest-')
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        shutil.copytree(ROOT / 'bootstrap/manifests', root / 'bootstrap/manifests')
        shutil.copytree(ROOT / 'bootstrap/profiles', root / 'bootstrap/profiles')
        shutil.copyfile(ROOT / 'lazy-lock.json', root / 'lazy-lock.json')
        return root

    def test_valid_inventory_contract(self):
        self.assertEqual(len(self.bundle['dependencies']), 88)
        self.assertEqual(len(self.bundle['plugins']), 62)
        self.assertEqual(self.bundle['lock']['roslyn.nvim']['commit'], ROSLYN)
        self.assertFalse(self.bundle['platform']['approved_releases'])
        self.assertIsNone(self.bundle['platform']['installed_release'])

    def test_duplicate_json_keys_rejected(self):
        root = self.fixture()
        p = root / 'duplicate.json'
        p.write_text('{"schema_version":1,"schema_version":2}')
        with self.assertRaises(ManifestError):
            read_json(p)

    def test_floating_versions_rejected(self):
        for value in ['latest', 'stable', 'lts', 'nightly', '^4.0', '~1.0', '>=3', '1.*']:
            with self.subTest(version=value), self.assertRaises(ManifestError):
                validate_version(value)

    def test_credential_origins_rejected(self):
        for origin in ['https://user:password@example.com/tool', 'https://example.com/tool?token=secret',
                       'https://example.com/tool#secret', 'http://example.com/tool']:
            with self.subTest(origin_type=origin.split(':')[0]), self.assertRaises(ManifestError):
                validate_origin(origin)

    def test_duplicate_dependency_id_rejected(self):
        entries = copy.deepcopy(self.bundle['dependencies'])
        entries.append(entries[0])
        with self.assertRaises(ManifestError):
            dependency_order(entries)

    def test_missing_dependency_rejected(self):
        entries = copy.deepcopy(self.bundle['dependencies'])
        entries[0]['depends_on'] = ['missing-component']
        with self.assertRaises(ManifestError):
            dependency_order(entries)

    def test_dependency_cycle_rejected(self):
        entries = copy.deepcopy(self.bundle['dependencies'])
        entries[0]['depends_on'] = [entries[1]['id']]
        entries[1]['depends_on'] = [entries[0]['id']]
        with self.assertRaises(ManifestError):
            dependency_order(entries)

    def test_incomplete_entry_rejected(self):
        entry = copy.deepcopy(self.bundle['dependencies'][0])
        del entry['recovery']
        with self.assertRaises(ManifestError):
            validate_dependency(entry)

    def test_resolved_flag_cannot_hide_missing_integrity(self):
        entry = copy.deepcopy(self.bundle['dependencies'][0])
        entry['resolved'] = True
        with self.assertRaises(ManifestError):
            validate_dependency(entry)

    def test_unresolved_version_is_explicit_not_latest(self):
        entry = self.bundle['dependencies'][0]
        self.assertIsNone(entry['version'])
        self.assertFalse(entry['resolved'])
        self.assertTrue(entry['unresolved'])

    def test_unknown_owner_rejected(self):
        entry = copy.deepcopy(self.bundle['dependencies'][0])
        entry['owner'] = 'uncontrolled-installer'
        with self.assertRaises(ManifestError):
            validate_dependency(entry)

    def test_malformed_structure_produces_controlled_error(self):
        root = self.fixture()
        (root / 'bootstrap/manifests/dependencies.json').write_text('[]')
        with self.assertRaises(ManifestError):
            load_bundle(root)

    def test_changed_roslyn_pin_rejected(self):
        root = self.fixture()
        path = root / 'lazy-lock.json'
        lock = json.loads(path.read_text())
        lock['roslyn.nvim']['commit'] = '0' * 40
        path.write_text(json.dumps(lock))
        with self.assertRaisesRegex(ManifestError, 'Roslyn'):
            load_bundle(root)

    def test_changed_roslyn_fork_rejected(self):
        root = self.fixture()
        path = root / 'bootstrap/manifests/plugin-sources.json'
        data = json.loads(path.read_text())
        next(p for p in data['plugins'] if p['name'] == 'roslyn.nvim')['origin'] = 'https://github.com/seblyng/roslyn.nvim.git'
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ManifestError, 'Roslyn'):
            load_bundle(root)

    def test_lazy_bootstrap_pin_matches_lock(self):
        root = self.fixture()
        path = root / 'lazy-lock.json'
        lock = json.loads(path.read_text())
        lock['lazy.nvim']['commit'] = '0' * 40
        path.write_text(json.dumps(lock))
        with self.assertRaisesRegex(ManifestError, 'Lazy'):
            load_bundle(root)

    def test_plugin_coverage_rejected_if_incomplete(self):
        root = self.fixture()
        path = root / 'bootstrap/manifests/plugin-sources.json'
        data = json.loads(path.read_text())
        data['plugins'].pop()
        path.write_text(json.dumps(data))
        with self.assertRaises(ManifestError):
            load_bundle(root)

    def test_profiles_preserve_explicit_t02_policy(self):
        self.assertTrue(self.bundle['profiles']['desktop-legacy']['visual']['t02_enabled'])
        self.assertFalse(self.bundle['profiles']['asus-mint-xfce']['visual']['t02_enabled'])
        for name in ['desktop-legacy', 'asus-mint-xfce']:
            profile = copy.deepcopy(self.bundle['profiles'][name])
            profile['visual']['t02_enabled'] = not profile['visual']['t02_enabled']
            with self.assertRaises(ManifestError):
                validate_profile(profile)

    def test_blur_and_color_overrides_require_separate_approval(self):
        profile = copy.deepcopy(self.bundle['profiles']['asus-mint-xfce'])
        profile['visual']['background_blur'] = 16
        with self.assertRaises(ManifestError):
            validate_profile(profile)

    def test_configuration_escape_and_secret_paths_rejected(self):
        for source in ['${HOME}/../escape', '${HOME}/.ssh/id_ed25519', '${HOME}/.env',
                       '${HOME}/.codex/auth.json', '${HOME}/.config/gh/hosts.yml', '/home/user/file']:
            config = copy.deepcopy(self.bundle['config'])
            config['files'][0]['source'] = source
            with self.subTest(path_category='restricted'), self.assertRaises(ManifestError):
                validate_config(config)

    def test_configuration_cannot_overwrite_silently(self):
        config = copy.deepcopy(self.bundle['config'])
        config['files'][0]['policy'] = 'overwrite'
        with self.assertRaises(ManifestError):
            validate_config(config)

    def test_mason_receipts_do_not_claim_sealed_installation(self):
        mason = [entry for entry in self.bundle['dependencies'] if entry['owner'] == 'mason']
        self.assertEqual(len(mason), 26)
        self.assertTrue(all(not entry['resolved'] and entry.get('package_id') for entry in mason))

    def test_manifests_have_no_source_machine_absolute_paths(self):
        text = json.dumps({key: self.bundle[key] for key in ['dependencies', 'profiles', 'config']})
        for prefix in ['/home/richard', '/mnt/Dados', '/opt/nvim', '/usr/local/go']:
            self.assertNotIn(prefix, text)


if __name__ == '__main__':
    unittest.main()
