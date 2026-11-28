"""Checksummed, atomic state journal and nonblocking cooperative run lock."""
from contextlib import contextmanager
import fcntl
import json
import os
import stat
from .filesystem import SafetyError, sha


class StateError(SafetyError):
    pass


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise StateError('duplicate_state_key')
        result[key] = value
    return result


class StateStore:
    def __init__(self, root):
        self.root = root
        self.current = None
        self.locked = False

    @contextmanager
    def lock(self):
        fd = os.open('run.lock', os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600, dir_fd=self.root.fd)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_uid != os.geteuid() or info.st_mode & 0o077:
                raise StateError('unsafe_lock')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise StateError('run_locked') from None
            self.locked = True
            yield self
        finally:
            self.locked = False
            os.close(fd)

    def load(self):
        record = self.root.read('state.json')
        self.current = None if record is None else record[1]
        if record is None:
            return None
        try:
            envelope = json.loads(record[0], object_pairs_hook=unique_keys)
            payload = envelope['payload']
            if (set(envelope) != {'schema_version', 'sha256', 'payload'} or
                    type(envelope['schema_version']) is not int or envelope['schema_version'] != 1 or
                    envelope['sha256'] != sha(canonical(payload)) or type(payload['revision']) is not int or
                    payload['revision'] < 0):
                raise StateError('state_integrity')
            return payload
        except (ValueError, KeyError, TypeError):
            raise StateError('state_integrity') from None

    def save(self, payload):
        if not self.locked:
            raise StateError('state_lock_required')
        revision = payload['revision'] + 1
        next_payload = {**payload, 'revision': revision}
        envelope = {'schema_version': 1, 'payload': next_payload, 'sha256': sha(canonical(next_payload))}
        data = canonical(envelope) + b'\n'
        self.root.write('state.json', data, 0o600, self.current)
        from .filesystem import fingerprint
        self.current = fingerprint(data, 0o600)
        payload['revision'] = revision
