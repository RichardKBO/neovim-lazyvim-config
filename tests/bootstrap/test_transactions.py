import copy
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.backup import BackupStore
from lib.filesystem import SafeRoot, SafetyError, fingerprint
from lib.manifest import ROSLYN, load_bundle
from lib.planner import build_plan
from lib.state import StateError, StateStore
from lib.transaction import FileTransaction, TransactionError


class PowerLoss(BaseException):
    pass


def fingerprint_tree(root):
    result = {}
    for p in sorted(root.rglob('*')):
        info = p.lstat()
        data = os.readlink(p) if p.is_symlink() else hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else 'dir'
        result[str(p.relative_to(root))] = (data, info.st_mode, info.st_mtime_ns)
    return result


class TransactionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mig04a isolated ')
        self.addCleanup(self.temp.cleanup)
        self.lab = Path(self.temp.name)
        self.home = self.lab / 'home with spaces'
        self.home.mkdir(mode=0o700)
        self.app = self.home / '.config/app'
        self.app.mkdir(parents=True, mode=0o700)
        self.state = self.home / '.state/run-a'
        self.env = mock.patch.dict(os.environ, {'HOME': str(self.home),
            'XDG_CONFIG_HOME': str(self.home / '.config'), 'XDG_DATA_HOME': str(self.home / '.data'),
            'XDG_STATE_HOME': str(self.home / '.state'), 'XDG_CACHE_HOME': str(self.home / '.cache')})
        self.env.start()
        self.addCleanup(self.env.stop)
        self.actions = [{'id': 'app', 'path': '.config/app/config', 'data': b'new configuration', 'mode': 0o600}]
        self.allowlist = {'app': '.config/app/config'}
        self.file = self.app / 'config'

    def tx(self, fault=None, actions=None, allowlist=None):
        return FileTransaction(self.home, self.state, actions or self.actions,
                               self.allowlist if allowlist is None else allowlist, fault=fault)

    def journal(self):
        with SafeRoot(self.state, private=True) as root:
            return StateStore(root).load()

    def test_existing_file_backup_and_recovery_preserve_mode(self):
        self.file.write_bytes(b'original')
        self.file.chmod(0o640)
        self.assertEqual(self.tx().apply()['status'], 'completed')
        self.assertEqual(self.file.read_bytes(), b'new configuration')
        data = self.journal()['actions'][0]
        self.assertEqual((self.state / 'objects' / (data['before_ref'] + '.bin')).read_bytes(), b'original')
        self.assertEqual(self.tx().recover()['status'], 'recovered')
        self.assertEqual(self.file.read_bytes(), b'original')
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o640)

    def test_new_file_removed_only_if_still_owned(self):
        self.tx().apply()
        self.assertEqual(self.tx().recover()['status'], 'recovered')
        self.assertFalse(self.file.exists())
        self.assertTrue(self.app.is_dir())

    def test_user_edits_are_preserved_and_conflict_recorded(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        self.file.write_bytes(b'user later edit')
        result = self.tx().recover()
        self.assertEqual(result['status'], 'conflict')
        self.assertEqual(result['conflicts'], ['app'])
        self.assertEqual(self.file.read_bytes(), b'user later edit')
        self.assertIn({'action': 'app', 'event': 'recovery_conflict'}, self.journal()['events'])

    def test_new_file_user_replacement_not_deleted(self):
        self.tx().apply()
        self.file.write_bytes(b'user replacement')
        self.assertEqual(self.tx().recover()['conflicts'], ['app'])
        self.assertEqual(self.file.read_bytes(), b'user replacement')

    def test_unowned_already_correct_file_never_restored(self):
        self.file.write_bytes(self.actions[0]['data'])
        self.file.chmod(0o600)
        self.assertFalse(self.tx().apply()['actions'][0]['owned_change'])
        self.file.write_bytes(b'user edit')
        self.tx().recover()
        self.assertEqual(self.file.read_bytes(), b'user edit')

    def test_second_apply_resume_and_recovery_are_idempotent(self):
        first = self.tx().apply()
        before = fingerprint_tree(self.home)
        self.assertEqual(first['revision'], self.tx().apply()['revision'])
        self.assertEqual(first['revision'], self.tx().resume()['revision'])
        self.assertEqual(before, fingerprint_tree(self.home))
        self.tx().recover()
        before = fingerprint_tree(self.home)
        self.tx().recover()
        self.assertEqual(before, fingerprint_tree(self.home))

    def test_dry_run_has_no_effects_and_no_state_root(self):
        before = fingerprint_tree(self.home)
        for name in ['apply', 'resume', 'recover']:
            result = getattr(self.tx(), name)(dry_run=True)
            self.assertEqual(result['effects'], [])
        self.assertEqual(before, fingerprint_tree(self.home))
        self.assertFalse(self.state.exists())

    def test_interruption_before_replace_resume_revalidates(self):
        def fail(phase, identifier):
            if phase == 'before_replace':
                raise OSError('synthetic interruption')
        with self.assertRaises(TransactionError):
            self.tx(fail).apply()
        self.assertEqual(self.journal()['status'], 'interrupted')
        self.assertFalse(self.file.exists())
        self.assertEqual(self.tx().resume()['status'], 'completed')

    def test_power_loss_after_replace_adopted_without_rewrite(self):
        def fail(phase, identifier):
            if phase == 'after_replace':
                raise PowerLoss()
        with self.assertRaises(PowerLoss):
            self.tx(fail).apply()
        self.assertEqual(self.journal()['status'], 'running')
        self.assertEqual(self.tx().inspect()['actual']['app'], 'desired')
        info = self.file.stat()
        self.tx().resume()
        self.assertEqual((info.st_ino, info.st_mtime_ns), (self.file.stat().st_ino, self.file.stat().st_mtime_ns))

    def test_partial_run_resume_skips_completed_actions(self):
        actions = self.actions + [{'id': 'second', 'path': '.config/app/second', 'data': b'second'}]
        allowlist = {**self.allowlist, 'second': '.config/app/second'}
        def fail(phase, identifier):
            if phase == 'before_replace' and identifier == 'second':
                raise PowerLoss()
        with self.assertRaises(PowerLoss):
            self.tx(fail, actions, allowlist).apply()
        info = self.file.stat()
        self.tx(actions=actions, allowlist=allowlist).resume()
        self.assertEqual(info.st_ino, self.file.stat().st_ino)
        self.assertEqual((self.app / 'second').read_bytes(), b'second')

    def test_power_loss_during_recovery_can_continue(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        def fail(phase, identifier):
            if phase == 'after_restore':
                raise PowerLoss()
        with self.assertRaises(PowerLoss):
            self.tx(fail).recover()
        self.assertEqual(self.journal()['status'], 'recovering')
        with self.assertRaises(TransactionError):
            self.tx().resume()
        self.assertEqual(self.tx().recover()['status'], 'recovered')
        self.assertEqual(self.file.read_bytes(), b'original')

    def test_conflict_after_interruption_blocks_resume(self):
        def fail(phase, identifier):
            if phase == 'after_replace':
                raise PowerLoss()
        with self.assertRaises(PowerLoss):
            self.tx(fail).apply()
        self.file.write_bytes(b'new user content')
        with self.assertRaises(TransactionError):
            self.tx().resume()
        self.assertEqual(self.file.read_bytes(), b'new user content')

    def test_completed_action_changed_back_is_not_reapplied(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        self.file.write_bytes(b'original')
        with self.assertRaises(TransactionError):
            self.tx().resume()
        self.assertEqual(self.file.read_bytes(), b'original')

    def test_different_plan_blocks_existing_state(self):
        self.tx().apply()
        changed = [{**self.actions[0], 'data': b'different intent'}]
        before = fingerprint_tree(self.home)
        with self.assertRaises(TransactionError):
            self.tx(actions=changed).resume()
        self.assertEqual(before, fingerprint_tree(self.home))

    def test_changed_target_anchor_blocks_transplanted_state(self):
        self.tx().apply()
        other = self.lab / 'different home'
        other.mkdir(mode=0o700)
        with self.assertRaises(TransactionError):
            FileTransaction(other, self.state, self.actions, self.allowlist).resume()

    def test_corrupt_backup_blocks_recovery_before_writes(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        record = self.journal()['actions'][0]
        blob = self.state / 'objects' / (record['before_ref'] + '.bin')
        blob.write_bytes(b'corrupted')
        before = self.file.read_bytes()
        with self.assertRaises(SafetyError):
            self.tx().recover()
        self.assertEqual(self.file.read_bytes(), before)

    def test_corrupt_state_blocks_resume(self):
        self.tx().apply()
        p = self.state / 'state.json'
        data = json.loads(p.read_text())
        data['payload']['status'] = 'recovered'
        p.write_text(json.dumps(data))
        with self.assertRaises(StateError):
            self.tx().resume()

    def test_duplicate_state_keys_rejected(self):
        self.tx().apply()
        (self.state / 'state.json').write_text('{"payload":{},"payload":{}}')
        with self.assertRaises(StateError):
            self.tx().resume()

    def test_leaf_symlink_never_read_or_overwritten(self):
        outside = self.lab / 'outside'
        outside.write_bytes(b'SYNTHETIC_PRIVATE_CONTENT')
        self.file.symlink_to(outside)
        with self.assertRaises((OSError, SafetyError)):
            self.tx().apply()
        self.assertTrue(self.file.is_symlink())
        self.assertEqual(outside.read_bytes(), b'SYNTHETIC_PRIVATE_CONTENT')
        self.assertFalse((self.state / 'state.json').exists())

    def test_parent_symlink_rejected(self):
        self.app.rmdir()
        outside = self.lab / 'outside dir'
        outside.mkdir()
        self.app.symlink_to(outside, target_is_directory=True)
        with self.assertRaises((OSError, SafetyError)):
            self.tx().apply()
        self.assertEqual(list(outside.iterdir()), [])

    def test_symlink_state_root_rejected(self):
        outside = self.lab / 'outside state'
        outside.mkdir(mode=0o700)
        self.state.parent.mkdir()
        self.state.symlink_to(outside, target_is_directory=True)
        with self.assertRaises((OSError, SafetyError)):
            self.tx().apply()
        self.assertEqual(list(outside.iterdir()), [])

    def test_hardlinks_and_fifo_rejected(self):
        outside = self.lab / 'outside file'
        outside.write_bytes(b'do not read')
        os.link(outside, self.file)
        with self.assertRaises(SafetyError):
            self.tx().apply()
        self.file.unlink()
        os.mkfifo(self.file)
        with self.assertRaises(SafetyError):
            self.tx().apply()

    def test_sensitive_paths_rejected_without_read(self):
        for path in ['.ssh/config', '.aws/credentials', '.codex/auth.json', '.env', '.config/mise/config.toml',
                     '.bashrc', '../outside', '/absolute', '.config/app/../../escape']:
            with self.subTest(category='restricted'), self.assertRaises(SafetyError):
                self.tx(actions=[{'id': 'app', 'path': path, 'data': b'data'}], allowlist={'app': path})
        hidden = self.home / '.ssh'
        hidden.mkdir(mode=0o700)
        with self.assertRaises(SafetyError):
            with SafeRoot(hidden):
                pass

    def test_unknown_allowlist_and_overlap_rejected(self):
        with self.assertRaises(TransactionError):
            self.tx(allowlist={})
        with self.assertRaises(TransactionError):
            FileTransaction(self.home, self.home, self.actions, self.allowlist)
        actions = [{'id': 'app', 'path': '.state/run-a', 'data': b'x'}]
        with self.assertRaises(TransactionError):
            self.tx(actions=actions, allowlist={'app': '.state/run-a'})

    def test_resume_missing_state_does_not_create_directories(self):
        with self.assertRaises(FileNotFoundError):
            self.tx().resume()
        self.assertFalse(self.state.exists())

    def test_inspection_is_read_only(self):
        self.tx().apply()
        before = fingerprint_tree(self.home)
        result = self.tx().inspect()
        self.assertEqual(result['status'], 'completed')
        self.assertEqual(before, fingerprint_tree(self.home))

    def test_recovery_preserves_symlink_replacement(self):
        self.tx().apply()
        outside = self.lab / 'outside'
        outside.write_bytes(b'safe')
        self.file.unlink()
        self.file.symlink_to(outside)
        result = self.tx().recover()
        self.assertEqual(result['conflicts'], ['app'])
        self.assertTrue(self.file.is_symlink())
        self.assertEqual(outside.read_bytes(), b'safe')

    def test_state_lock_blocks_concurrent_writer(self):
        self.state.mkdir(parents=True, mode=0o700)
        with SafeRoot(self.state, private=True) as root:
            with StateStore(root).lock():
                with self.assertRaises(StateError):
                    self.tx().apply()
        self.assertFalse(self.file.exists())

    def test_state_save_without_lock_is_blocked(self):
        self.state.mkdir(parents=True, mode=0o700)
        with SafeRoot(self.state, private=True) as root:
            with self.assertRaises(StateError):
                StateStore(root).save({'revision': 0})

    def test_state_atomic_failure_preserves_previous_checkpoint(self):
        self.tx().apply()
        before = (self.state / 'state.json').read_bytes()
        with SafeRoot(self.state, private=True) as root:
            store = StateStore(root)
            with store.lock():
                payload = store.load()
                with mock.patch('lib.filesystem.os.replace', side_effect=OSError('synthetic write failure')):
                    with self.assertRaises(OSError):
                        store.save(payload)
        self.assertEqual((self.state / 'state.json').read_bytes(), before)
        self.assertEqual(self.tx().inspect()['status'], 'completed')

    def test_unsafe_state_permissions_block(self):
        self.state.mkdir(parents=True, mode=0o755)
        self.state.chmod(0o755)
        with self.assertRaises(SafetyError):
            self.tx().apply()
        self.assertFalse(self.file.exists())

    def test_precondition_checked_again_immediately_before_replace(self):
        self.file.write_bytes(b'original')
        def race(phase, identifier):
            if phase == 'before_replace':
                self.file.write_bytes(b'user edited while preparing')
        with self.assertRaises(SafetyError):
            self.tx(race).apply()
        self.assertEqual(self.file.read_bytes(), b'user edited while preparing')

    def test_recovery_partial_conflict_does_not_destroy_other_data(self):
        second = self.app / 'second'
        self.file.write_bytes(b'first original')
        second.write_bytes(b'second original')
        actions = self.actions + [{'id': 'second', 'path': '.config/app/second', 'data': b'second new'}]
        allow = {**self.allowlist, 'second': '.config/app/second'}
        self.tx(actions=actions, allowlist=allow).apply()
        self.file.write_bytes(b'user first')
        result = self.tx(actions=actions, allowlist=allow).recover()
        self.assertEqual(result['conflicts'], ['app'])
        self.assertEqual(second.read_bytes(), b'second original')
        self.assertEqual(self.file.read_bytes(), b'user first')

    def test_objects_deduplicated_and_verified(self):
        self.state.mkdir(parents=True, mode=0o700)
        with SafeRoot(self.home) as target, SafeRoot(self.state, private=True) as storage:
            backups = BackupStore(target, storage, self.allowlist)
            first = backups.put(b'one blob')
            before = fingerprint_tree(self.state)
            self.assertEqual(backups.put(b'one blob'), first)
            self.assertEqual(backups.get(first), b'one blob')
            self.assertEqual(before, fingerprint_tree(self.state))
            with self.assertRaises(SafetyError):
                backups.capture('not-approved')

    def test_mig03_contracts_still_read_only_and_pinned(self):
        bundle = load_bundle(ROOT)
        self.assertEqual(bundle['lock']['roslyn.nvim']['commit'], ROSLYN)
        before = fingerprint_tree(self.home)
        plan = build_plan(bundle, 'asus-mint-xfce', ['csharp'])
        self.assertEqual(plan['effects'], [])
        self.assertFalse(plan['executable'])
        self.assertEqual(before, fingerprint_tree(self.home))
        for operation, code in [('validate', 0), ('plan', 3), ('apply', 4), ('resume', 4), ('recover', 4)]:
            result = subprocess.run(['/usr/bin/python3', '-I', '-B', str(ROOT / 'bootstrap/runner.py'), operation,
                                    '--profile', 'asus-mint-xfce', '--dry-run'],
                                    capture_output=True, env={**os.environ, 'PATH': '/nonexistent'}, timeout=10)
            self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(before, fingerprint_tree(self.home))


    def test_unknown_state_schema_blocks_even_valid_payload_hash(self):
        self.tx().apply()
        path = self.state / 'state.json'
        value = json.loads(path.read_text())
        value['schema_version'] = True
        path.write_text(json.dumps(value))
        with self.assertRaises(StateError):
            self.tx().resume()

    def test_backup_blob_symlink_is_not_followed(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        action = self.journal()['actions'][0]
        blob = self.state / 'objects' / (action['before_ref'] + '.bin')
        blob.unlink()
        outside = self.lab / 'outside blob'
        outside.write_bytes(b'private sentinel')
        blob.symlink_to(outside)
        with self.assertRaises((OSError, SafetyError)):
            self.tx().recover()
        self.assertEqual(self.file.read_bytes(), b'new configuration')
        self.assertEqual(outside.read_bytes(), b'private sentinel')

    def test_multi_file_backup_preflight_blocks_all_restoration(self):
        self.file.write_bytes(b'first original')
        second = self.app / 'second'
        second.write_bytes(b'second original')
        actions = self.actions + [{'id': 'second', 'path': '.config/app/second', 'data': b'second new'}]
        allow = {**self.allowlist, 'second': '.config/app/second'}
        self.tx(actions=actions, allowlist=allow).apply()
        action = self.journal()['actions'][0]
        (self.state / 'objects' / (action['before_ref'] + '.bin')).write_bytes(b'corrupted')
        with self.assertRaises(SafetyError):
            self.tx(actions=actions, allowlist=allow).recover()
        self.assertEqual(second.read_bytes(), b'second new')
        self.assertEqual(self.file.read_bytes(), b'new configuration')

    def test_failed_recovery_can_be_retried_without_data_loss(self):
        self.file.write_bytes(b'original')
        self.tx().apply()
        def fail(phase, identifier):
            if phase == 'before_restore':
                raise OSError('synthetic interruption')
        result = self.tx(fail).recover()
        self.assertEqual(result['status'], 'conflict')
        self.assertEqual(self.file.read_bytes(), b'new configuration')
        self.assertEqual(self.tx().recover()['status'], 'recovered')
        self.assertEqual(self.file.read_bytes(), b'original')

    def test_user_mode_change_is_preserved(self):
        self.tx().apply()
        self.file.chmod(0o640)
        self.assertEqual(self.tx().recover()['conflicts'], ['app'])
        self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), 0o640)

    def test_all_destinations_preflighted_before_first_write(self):
        self.file.write_bytes(b'original')
        outside = self.lab / 'outside second'
        outside.write_bytes(b'do not copy')
        (self.app / 'second').symlink_to(outside)
        actions = self.actions + [{'id': 'second', 'path': '.config/app/second', 'data': b'second new'}]
        allow = {**self.allowlist, 'second': '.config/app/second'}
        with self.assertRaises((OSError, SafetyError)):
            self.tx(actions=actions, allowlist=allow).apply()
        self.assertEqual(self.file.read_bytes(), b'original')
        self.assertFalse((self.state / 'state.json').exists())



if __name__ == '__main__':
    unittest.main()
