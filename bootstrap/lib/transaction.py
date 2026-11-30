"""MIG-04A: journaled regular-file transactions, not a software installer or CLI apply."""
import re
from pathlib import Path
import uuid
from .backup import BackupStore
from .filesystem import SafeRoot, SafetyError, fingerprint, relative_parts, sha, valid_mode
from .state import StateError, StateStore, canonical


class TransactionError(SafetyError):
    pass


class FileTransaction:
    def __init__(self, target_root, state_root, actions, allowlist, fault=None):
        self.target_path, self.state_path = Path(target_root), Path(state_root)
        if not self.target_path.is_absolute() or not self.state_path.is_absolute():
            raise TransactionError('absolute_root_required')
        if '..' in self.target_path.parts or '..' in self.state_path.parts or self.target_path.is_relative_to(self.state_path):
            raise TransactionError('unsafe_root_overlap')
        self.allowlist = dict(allowlist)
        self.actions = []
        identifiers, paths = set(), set()
        for action in actions:
            identifier, path, data = action['id'], action['path'], action['data']
            mode = valid_mode(action.get('mode', 0o600))
            relative_parts(path)
            if (not re.fullmatch('[a-z][a-z0-9_-]*', identifier) or identifier in identifiers or path in paths or
                    self.allowlist.get(identifier) != path or not isinstance(data, bytes)):
                raise TransactionError('invalid_transaction_action')
            if self.state_path.is_relative_to(self.target_path / path):
                raise TransactionError('state_destination_overlap')
            identifiers.add(identifier)
            paths.add(path)
            prepared = {'id': identifier, 'path': path, 'data': data, 'mode': mode}
            if 'expected' in action:
                expected = action['expected']
                if expected is not None:
                    if (not isinstance(expected, dict) or set(expected) != {'sha256', 'size', 'mode'} or
                            not isinstance(expected['sha256'], str) or not re.fullmatch('[a-f0-9]{64}', expected['sha256']) or
                            type(expected['size']) is not int or not 0 <= expected['size'] <= 32 * 1024 * 1024):
                        raise TransactionError('invalid_precondition')
                    valid_mode(expected['mode'])
                prepared['expected'] = expected
            self.actions.append(prepared)
        if not self.actions:
            raise TransactionError('empty_transaction')
        self.intent = [{'id': a['id'], 'path': a['path'], 'after': fingerprint(a['data'], a['mode']),
                        **({'expected': a['expected']} if 'expected' in a else {})} for a in self.actions]
        self.plan_sha256 = sha(canonical(self.intent))
        self.fault = fault or (lambda phase, identifier: None)

    def preview(self):
        return {'scope': 'regular-files-only', 'operation': 'plan', 'plan_sha256': self.plan_sha256,
                'actions': self.intent, 'effects': []}

    def _validate(self, state, target, backups):
        phases = {'prepared', 'completed', 'interrupted', 'conflict', 'recovering', 'recovered'}
        try:
            if (state['kind'] != 'file-transaction-v1' or state['plan_sha256'] != self.plan_sha256 or
                    state['root_identity'] != target.identity or not re.fullmatch('[a-f0-9]{32}', state['run_id']) or
                    state['status'] not in {'running', 'completed', 'interrupted', 'conflict', 'recovering', 'recovered'} or
                    len(state['actions']) != len(self.intent)):
                raise TransactionError('incompatible_state')
            for record, intent in zip(state['actions'], self.intent):
                if (any(record[k] != intent[k] for k in ['id', 'path', 'after']) or record['phase'] not in phases or
                        type(record['needed']) is not bool or
                        ('expected' in intent and ('expected' not in record or record['expected'] != intent['expected']))):
                    raise TransactionError('incompatible_action_state')
                before = record['before']
                if before is None:
                    if record['before_ref'] is not None:
                        raise TransactionError('invalid_before_reference')
                else:
                    data = backups.get(record['before_ref'])
                    if fingerprint(data, valid_mode(before['mode'])) != before or record['before_ref'] != before['sha256']:
                        raise TransactionError('backup_integrity')
                if record['needed'] != (before != record['after']):
                    raise TransactionError('incompatible_ownership')
                data = backups.get(record['after_ref'])
                if fingerprint(data, record['after']['mode']) != record['after']:
                    raise TransactionError('backup_integrity')
        except (KeyError, TypeError, AttributeError):
            raise TransactionError('malformed_transaction_state') from None

    def _prepare(self, target, backups):
        # Validate all destination parents and files before any target mutation.
        for action in self.actions:
            with target.parent(action['path']):
                pass
            current = target.read(action['path'])
            if 'expected' in action and (None if current is None else current[1]) != action['expected']:
                raise TransactionError('planned_destination_changed')
        records = []
        for action, intent in zip(self.actions, self.intent):
            if 'expected' in action:
                current = target.read(action['path'])
                metadata = None if current is None else current[1]
                if metadata != action['expected']:
                    raise TransactionError('planned_destination_changed')
                previous = {'metadata': metadata, 'reference': None if current is None else backups.put(current[0])}
            else:
                previous = backups.capture(action['id'])
            records.append({**intent, 'before': previous['metadata'], 'before_ref': previous['reference'],
                            'after_ref': backups.put(action['data']), 'phase': 'prepared',
                            'needed': previous['metadata'] != intent['after']})
        return {'kind': 'file-transaction-v1', 'run_id': uuid.uuid4().hex, 'revision': 0,
                'plan_sha256': self.plan_sha256, 'root_identity': target.identity,
                'status': 'running', 'actions': records, 'events': []}

    @staticmethod
    def _checkpoint(store, state, action, phase, event):
        action['phase'] = phase
        state['events'].append({'action': action['id'], 'event': event})
        store.save(state)

    @staticmethod
    def _metadata(target, path):
        record = target.read(path)
        return None if record is None else record[1]

    @staticmethod
    def _receipt(state, operation, conflicts=()):
        return {'scope': 'regular-files-only', 'operation': operation, 'run_id': state['run_id'],
                'status': state['status'], 'revision': state['revision'], 'conflicts': list(conflicts),
                'actions': [{'id': a['id'], 'phase': a['phase'], 'owned_change': a['needed']} for a in state['actions']]}

    def apply(self, dry_run=False):
        return self._forward(False, dry_run)

    def resume(self, dry_run=False):
        return self._forward(True, dry_run)

    def _forward(self, require_existing, dry_run):
        if dry_run:
            return self.preview()
        # Resume never creates a missing store.
        with SafeRoot(self.target_path) as target, SafeRoot(self.state_path, create=not require_existing, private=True) as storage:
            store = StateStore(storage)
            with store.lock():
                backups = BackupStore(target, storage, self.allowlist)
                state = store.load()
                if state is None:
                    if require_existing:
                        raise TransactionError('missing_state')
                    state = self._prepare(target, backups)
                    store.save(state)
                self._validate(state, target, backups)
                if state['status'] in {'recovering', 'recovered'} or any(a['phase'] in {'recovering', 'recovered'} for a in state['actions']):
                    raise TransactionError('recovery_already_started')
                for action in state['actions']:
                    try:
                        current = self._metadata(target, action['path'])
                        if current == action['after']:
                            if action['phase'] != 'completed':
                                self._checkpoint(store, state, action, 'completed', 'verified_completed')
                            continue
                        if action['phase'] == 'completed' or current != action['before']:
                            state['status'] = 'conflict'
                            self._checkpoint(store, state, action, 'conflict', 'destination_conflict')
                            raise TransactionError('destination_conflict')
                        state['status'] = 'running'
                        self._checkpoint(store, state, action, 'prepared', 'write_planned')
                        self.fault('before_replace', action['id'])
                        target.write(action['path'], backups.get(action['after_ref']), action['after']['mode'], action['before'])
                        self.fault('after_replace', action['id'])
                        if self._metadata(target, action['path']) != action['after']:
                            raise TransactionError('post_write_conflict')
                        self._checkpoint(store, state, action, 'completed', 'write_verified')
                    except Exception as exc:
                        if state['status'] != 'conflict':
                            state['status'] = 'interrupted'
                            self._checkpoint(store, state, action, 'interrupted', 'operation_interrupted')
                        if isinstance(exc, SafetyError):
                            raise
                        raise TransactionError('operation_interrupted') from None
                if state['status'] != 'completed':
                    state['status'] = 'completed'
                    store.save(state)
                return self._receipt(state, 'resume' if require_existing else 'apply')

    def recover(self, dry_run=False):
        if dry_run:
            return self.preview()
        with SafeRoot(self.target_path) as target, SafeRoot(self.state_path, private=True) as storage:
            store = StateStore(storage)
            with store.lock():
                backups = BackupStore(target, storage, self.allowlist)
                state = store.load()
                if state is None:
                    raise TransactionError('missing_state')
                # Verify every backup and binding before restoring any file.
                self._validate(state, target, backups)
                if state['status'] == 'recovered':
                    return self._receipt(state, 'recover')
                conflicts = []
                for action in reversed(state['actions']):
                    if action['phase'] == 'recovered':
                        continue
                    try:
                        if not action['needed'] or self._metadata(target, action['path']) == action['before']:
                            self._checkpoint(store, state, action, 'recovered', 'original_verified_or_unowned')
                            continue
                        if self._metadata(target, action['path']) != action['after']:
                            conflicts.append(action['id'])
                            self._checkpoint(store, state, action, 'conflict', 'recovery_conflict')
                            continue
                        state['status'] = 'recovering'
                        self._checkpoint(store, state, action, 'recovering', 'restore_planned')
                        self.fault('before_restore', action['id'])
                        if action['before'] is None:
                            target.remove(action['path'], action['after'])
                        else:
                            target.write(action['path'], backups.get(action['before_ref']), action['before']['mode'], action['after'])
                        self.fault('after_restore', action['id'])
                        if self._metadata(target, action['path']) != action['before']:
                            raise TransactionError('post_restore_conflict')
                        self._checkpoint(store, state, action, 'recovered', 'restore_verified')
                    except (OSError, SafetyError):
                        conflicts.append(action['id'])
                        self._checkpoint(store, state, action, 'conflict', 'recovery_blocked')
                state['status'] = 'conflict' if conflicts else 'recovered'
                store.save(state)
                return self._receipt(state, 'recover', conflicts)

    def inspect(self):
        """Read-only inspection. Does not acquire/create a lock or repair state."""
        with SafeRoot(self.target_path) as target, SafeRoot(self.state_path, private=True) as storage:
            store = StateStore(storage)
            state = store.load()
            if state is None:
                raise TransactionError('missing_state')
            self._validate(state, target, BackupStore(target, storage, self.allowlist))
            receipt = self._receipt(state, 'inspect')
            receipt['actual'] = {a['id']: ('desired' if self._metadata(target, a['path']) == a['after'] else
                'original' if self._metadata(target, a['path']) == a['before'] else 'conflict') for a in state['actions']}
            receipt['requires_revalidation'] = state['status'] in {'running', 'interrupted', 'recovering', 'conflict'}
            return receipt
