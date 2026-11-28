"""Explicit allowlist and immutable content-addressed backup blobs; no discovery."""
import re
from .filesystem import SafetyError, fingerprint, relative_parts, sha


class BackupStore:
    def __init__(self, target, storage, allowlist):
        self.target = target
        self.storage = storage
        self.allowlist = dict(allowlist)
        if not self.allowlist or len(set(self.allowlist.values())) != len(self.allowlist):
            raise SafetyError('invalid_allowlist')
        for identifier, path in self.allowlist.items():
            if not isinstance(identifier, str) or not re.fullmatch('[a-z][a-z0-9_-]*', identifier):
                raise SafetyError('invalid_action_id')
            relative_parts(path)

    def put(self, data):
        digest = sha(data)
        name = 'objects/' + digest + '.bin'
        current = self.storage.read(name)
        if current is not None:
            if current[1] != fingerprint(data, 0o600):
                raise SafetyError('backup_integrity')
        else:
            self.storage.write(name, data, 0o600, None, create_parents=True)
        return digest

    def get(self, digest):
        if not isinstance(digest, str) or not re.fullmatch('[a-f0-9]{64}', digest):
            raise SafetyError('invalid_backup_reference')
        record = self.storage.read('objects/' + digest + '.bin')
        if record is None or record[1] != fingerprint(record[0], 0o600) or sha(record[0]) != digest:
            raise SafetyError('backup_integrity')
        return record[0]

    def capture(self, identifier):
        if identifier not in self.allowlist:
            raise SafetyError('not_allowlisted')
        record = self.target.read(self.allowlist[identifier])
        if record is None:
            return {'metadata': None, 'reference': None}
        return {'metadata': record[1], 'reference': self.put(record[0])}
