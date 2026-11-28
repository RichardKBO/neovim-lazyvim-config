import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.fileplan import FilePlanError, declarative_file_plan, parse_operations, prepare_files, prepare_planned_files
from lib.filesystem import fingerprint
from lib.manifest import ManifestError, load_bundle, validate_config
from lib.planner import build_plan
from lib.transaction import TransactionError


class Interrupted(BaseException):
    pass


class FilePlanTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mig04b file plan ')
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / 'home with spaces'
        self.app = self.home / '.config/app'
        self.app.mkdir(parents=True, mode=0o700)
        self.state = self.home / '.state/run'
        self.environment = mock.patch.dict(os.environ, {'HOME': str(self.home),
            'XDG_CONFIG_HOME': str(self.home / '.config'), 'XDG_DATA_HOME': str(self.home / '.data'),
            'XDG_STATE_HOME': str(self.home / '.state'), 'XDG_CACHE_HOME': str(self.home / '.cache')})
        self.environment.start()
        self.addCleanup(self.environment.stop)
        self.assets = {'first': b'first template', 'second': b'second template'}
        self.config = {'schema_version': 1, 'files': [], 'operations': []}
        for name in ['first', 'second']:
            destination = '${HOME}/.config/app/' + name
            self.config['files'].append({'id': name, 'source': destination, 'destination': destination, 'policy': 'preserve'})
            self.config['operations'].append({'id': name, 'kind': 'file.ensure', 'config_id': name,
                'asset_id': name, 'sha256': fingerprint(self.assets[name], 0o600)['sha256'], 'mode': 0o600,
                'depends_on': [] if name == 'first' else ['first']})

    def prepare(self, config=None, roots=None, assets=None):
        return prepare_files(self.config if config is None else config,
                             {'HOME': self.home} if roots is None else roots,
                             self.assets if assets is None else assets, self.state)

    def test_typed_translation_topological_order_and_readonly_preparation(self):
        self.config['operations'].reverse()
        validate_config(self.config)
        result = self.prepare()
        self.assertEqual([x['id'] for x in result.decisions], ['first', 'second'])
        self.assertTrue(result.summary()['has_changes'])
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.app.iterdir()), [])

    def test_bridge_to_transaction_and_second_plan_is_noop(self):
        prepared = self.prepare()
        self.assertEqual(prepared.transaction().apply()['status'], 'completed')
        self.assertEqual((self.app / 'first').read_bytes(), self.assets['first'])
        checkpoint = (self.state / 'state.json').read_bytes()
        again = self.prepare()
        self.assertEqual([x['status'] for x in again.decisions], ['satisfied', 'satisfied'])
        self.assertIsNone(again.transaction())
        self.assertEqual((self.state / 'state.json').read_bytes(), checkpoint)

    def test_preexisting_configuration_preserved_and_dependent_blocked(self):
        (self.app / 'first').write_bytes(b'user configuration')
        result = self.prepare()
        self.assertEqual([x['status'] for x in result.decisions], ['preserved', 'blocked'])
        with self.assertRaises(FilePlanError):
            result.transaction()
        self.assertEqual((self.app / 'first').read_bytes(), b'user configuration')
        self.assertFalse(self.state.exists())

    def test_single_preserved_file_is_safe_noop(self):
        self.config['operations'].pop()
        (self.app / 'first').write_bytes(b'user file')
        result = self.prepare()
        self.assertFalse(result.summary()['blocked'])
        self.assertIsNone(result.transaction())

    def test_unknown_kinds_and_command_fields_fail_closed(self):
        for key, value in [('kind', 'package.install'), ('kind', 'shell.run'), ('command', 'touch marker')]:
            config = copy.deepcopy(self.config)
            config['operations'][0][key] = value
            with self.subTest(kind=key), self.assertRaises(FilePlanError):
                self.prepare(config)
        self.assertEqual(list(self.app.iterdir()), [])

    def test_missing_dependency_and_cycles(self):
        for missing in [True, False]:
            config = copy.deepcopy(self.config)
            config['operations'][0]['depends_on'] = ['missing' if missing else 'second']
            with self.assertRaises(FilePlanError):
                parse_operations(config)

    def test_duplicate_ids_and_destinations(self):
        config = copy.deepcopy(self.config)
        config['operations'][1]['id'] = 'first'
        with self.assertRaises(FilePlanError):
            parse_operations(config)
        config = copy.deepcopy(self.config)
        config['files'][1]['destination'] = config['files'][0]['destination']
        with self.assertRaises(FilePlanError):
            parse_operations(config)

    def test_aliases_after_root_expansion_rejected(self):
        self.config['files'][1]['destination'] = '${XDG_CONFIG_HOME}/app/first'
        with self.assertRaisesRegex(FilePlanError, 'aliased'):
            self.prepare()

    def test_missing_allowlist_entry_rejected(self):
        self.config['operations'][0]['config_id'] = 'not-approved'
        with self.assertRaises(FilePlanError):
            self.prepare()

    def test_asset_integrity_and_missing_assets(self):
        for assets in [{}, {**self.assets, 'first': b'wrong bytes'}]:
            with self.assertRaises(FilePlanError):
                self.prepare(assets=assets)
        self.assertFalse(self.state.exists())

    def test_expected_replacement_and_recovery(self):
        path = self.app / 'first'
        path.write_bytes(b'old reviewed file')
        path.chmod(0o640)
        self.config['files'][0]['policy'] = 'template-after-review'
        self.config['operations'][0].update(kind='file.replace', reviewed=True,
            expected=fingerprint(b'old reviewed file', 0o640))
        tx = self.prepare().transaction()
        tx.apply()
        tx.recover()
        self.assertEqual(path.read_bytes(), b'old reviewed file')
        self.assertFalse((self.app / 'second').exists())

    def test_replacement_requires_review_and_matching_precondition(self):
        self.config['operations'][0]['kind'] = 'file.replace'
        with self.assertRaises(FilePlanError):
            self.prepare()
        self.config['files'][0]['policy'] = 'template-after-review'
        self.config['operations'][0].update(reviewed=True, expected=fingerprint(b'old', 0o600))
        self.assertTrue(self.prepare().summary()['blocked'])

    def test_raw_shell_policy_blocked_before_read(self):
        self.config['files'][0]['policy'] = 'reviewed-blocks-only'
        with mock.patch('lib.fileplan.SafeRoot', side_effect=AssertionError('must not inspect raw configs')):
            with self.assertRaises(FilePlanError):
                self.prepare()

    def test_escapes_sensitive_paths_and_executable_modes_rejected(self):
        for destination in ['${HOME}/../escape', '${HOME}/.ssh/config', '${HOME}/.env',
                            '${HOME}/.config/../secret', '/absolute/file']:
            config = copy.deepcopy(self.config)
            config['files'][0]['destination'] = destination
            with self.assertRaises(FilePlanError):
                self.prepare(config)
        self.config['operations'][0]['mode'] = 0o755
        with self.assertRaises(FilePlanError):
            self.prepare()

    def test_symlinks_and_missing_destination_parent_rejected(self):
        outside = Path(self.temp.name) / 'outside'
        outside.write_bytes(b'sentinel')
        (self.app / 'first').symlink_to(outside)
        with self.assertRaises(FilePlanError):
            self.prepare()
        self.assertEqual(outside.read_bytes(), b'sentinel')
        (self.app / 'first').unlink()
        self.config['files'][0]['destination'] = '${HOME}/missing/first'
        with self.assertRaises(FilePlanError):
            self.prepare()
        self.assertFalse((self.home / 'missing').exists())

    def test_symlinked_home_root_rejected(self):
        link = Path(self.temp.name) / 'home-link'
        link.symlink_to(self.home, target_is_directory=True)
        with self.assertRaises(FilePlanError):
            self.prepare(roots={'HOME': link})

    def test_invalid_or_external_xdg_roots_fail_closed(self):
        for roots in [{}, {'HOME': 'relative'}, {'HOME': self.home, 'XDG_DATA_HOME': '../data'}]:
            with self.assertRaises(FilePlanError):
                self.prepare(roots=roots)
        self.config['files'][0]['destination'] = '${XDG_CONFIG_HOME}/app/first'
        with self.assertRaises(FilePlanError):
            self.prepare(roots={'HOME': self.home, 'XDG_CONFIG_HOME': Path(self.temp.name) / 'outside'})

    def test_destination_created_after_planning_is_not_overwritten(self):
        prepared = self.prepare()
        (self.app / 'first').write_bytes(b'new user file')
        with self.assertRaises(TransactionError):
            prepared.transaction().apply()
        self.assertEqual((self.app / 'first').read_bytes(), b'new user file')
        self.assertFalse((self.app / 'second').exists())

    def test_satisfied_dependency_is_revalidated_before_any_write(self):
        (self.app / 'first').write_bytes(self.assets['first'])
        (self.app / 'first').chmod(0o600)
        prepared = self.prepare()
        (self.app / 'first').write_bytes(b'user edit')
        with self.assertRaises(TransactionError):
            prepared.transaction().apply()
        self.assertFalse((self.app / 'second').exists())

    def test_partial_failure_resume_uses_original_bound_plan(self):
        prepared = self.prepare()
        def stop(phase, identifier):
            if phase == 'before_replace' and identifier == 'second':
                raise Interrupted()
        with self.assertRaises(Interrupted):
            prepared.transaction(stop).apply()
        info = (self.app / 'first').stat()
        self.assertEqual(prepared.transaction().resume()['status'], 'completed')
        self.assertEqual(info.st_ino, (self.app / 'first').stat().st_ino)
        self.assertEqual(prepared.transaction().recover()['status'], 'recovered')

    def test_dry_run_transaction_does_not_create_state(self):
        result = self.prepare().transaction().apply(dry_run=True)
        self.assertEqual(result['effects'], [])
        self.assertFalse(self.state.exists())
        self.assertEqual(list(self.app.iterdir()), [])

    def test_plan_integration_exposes_only_declarative_metadata(self):
        bundle = load_bundle(ROOT)
        bundle['config'] = self.config
        with mock.patch('subprocess.Popen', side_effect=AssertionError('no commands')):
            plan = build_plan(bundle, 'asus-mint-xfce', [])
        self.assertEqual(len(plan['file_plan']['operations']), 2)
        self.assertFalse(plan['file_plan']['materialized'])
        self.assertNotIn('first template', json.dumps(plan))
        self.assertEqual(plan['effects'], [])
        self.assertFalse(plan['executable'])

    def test_invalid_operations_also_rejected_by_manifest_contract(self):
        self.config['operations'][0]['kind'] = 'sudo'
        with self.assertRaises(ManifestError):
            validate_config(self.config)


    def test_planner_output_is_consumed_by_bound_adapter(self):
        bundle = load_bundle(ROOT)
        bundle['config'] = self.config
        plan = build_plan(bundle, 'asus-mint-xfce', [])
        prepared = prepare_planned_files(plan, self.config, {'HOME': self.home}, self.assets, self.state)
        self.assertTrue(prepared.summary()['has_changes'])
        self.assertEqual(prepared.transaction().apply()['status'], 'completed')

    def test_plan_binding_rejects_configuration_changes(self):
        bundle = load_bundle(ROOT)
        bundle['config'] = self.config
        plan = build_plan(bundle, 'asus-mint-xfce', [])
        self.config['files'][0]['destination'] = '${HOME}/.config/app/other'
        with self.assertRaisesRegex(FilePlanError, 'binding'):
            prepare_planned_files(plan, self.config, {'HOME': self.home}, self.assets, self.state)
        self.assertEqual(list(self.app.iterdir()), [])

    def test_unselected_preferences_do_not_prepare_file_operations(self):
        bundle = load_bundle(ROOT)
        bundle['config'] = self.config
        plan = build_plan(bundle, 'asus-mint-xfce', [], ['base'])
        self.assertEqual(plan['file_plan']['operations'], [])
        prepared = prepare_planned_files(plan, self.config, {'HOME': self.home}, {}, self.state)
        self.assertIsNone(prepared.transaction())
        self.assertFalse(self.state.exists())

    def test_tampered_public_operation_plan_rejected(self):
        bundle = load_bundle(ROOT)
        bundle['config'] = self.config
        plan = build_plan(bundle, 'asus-mint-xfce', [])
        plan['file_plan']['operations'][0]['kind'] = 'shell.run'
        with self.assertRaises(FilePlanError):
            prepare_planned_files(plan, self.config, {'HOME': self.home}, self.assets, self.state)



if __name__ == '__main__':
    unittest.main()
