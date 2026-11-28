"""Explicit archive transforms and one pinned public CA member; no global path exception."""
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import os
import re
from .artifacts import require
from .filesystem import DIR_FLAGS, relative_parts


@dataclass(frozen=True)
class PublicFile:
    name: str
    size: int
    sha256: str
    mode: int = 0o644

    def validate(self):
        require(self.name == 'lib/cacert.pem', 'public_member_not_approved')
        require(type(self.size) is int and 0 < self.size <= 1024**2, 'public_member_size')
        require(isinstance(self.sha256, str) and re.fullmatch('[a-f0-9]{64}', self.sha256), 'public_member_sha256')
        require(type(self.mode) is int and self.mode == 0o644, 'public_member_mode')

    def fingerprint(self):
        return {'size': self.size, 'sha256': self.sha256, 'mode': self.mode}


@dataclass(frozen=True)
class ArchivePolicy:
    xz_memory_bytes: int = 64*1024**2
    strip_prefix: str | None = None
    equivalent_directories: bool = False
    public_files: tuple = ()

    def validate(self):
        require(type(self.xz_memory_bytes) is int and 1024**2 <= self.xz_memory_bytes <= 128*1024**2, 'xz_memory_policy_limit')
        require(type(self.equivalent_directories) is bool, 'directory_policy_type')
        if self.strip_prefix is not None:
            require(isinstance(self.strip_prefix, str) and len(self.strip_prefix.encode())<=255 and len(relative_parts(self.strip_prefix)) == 1, 'archive_prefix_policy')
        require(isinstance(self.public_files, tuple) and len(self.public_files) <= 1, 'public_member_policy')
        for item in self.public_files:
            require(isinstance(item, PublicFile), 'public_member_policy')
            item.validate()

    def summary(self):
        self.validate()
        return asdict(self)

    def pins(self):
        self.validate()
        return {item.name: item.fingerprint() for item in self.public_files}


def parse_policy(value):
    require(isinstance(value, dict) and set(value) == {'xz_memory_bytes', 'strip_prefix', 'equivalent_directories', 'public_files'}, 'archive_policy_fields')
    require(isinstance(value['public_files'], (list, tuple)), 'public_member_policy')
    public = []
    for item in value['public_files']:
        require(isinstance(item, dict) and set(item) == {'name', 'size', 'sha256', 'mode'}, 'public_member_fields')
        public.append(PublicFile(**item))
    policy = ArchivePolicy(value['xz_memory_bytes'], value['strip_prefix'], value['equivalent_directories'], tuple(public))
    policy.validate()
    return policy


class PublicMemberRoot:
    """FD-confined access to exact pinned regular leaves, only in a package operation.

    SafeRoot and relative_parts retain their original protection. Callers supply
    full operation-relative paths and verify the pinned content before publication.
    Directory parents use the unmodified tokenizer and O_NOFOLLOW at every level.
    """
    def __init__(self, root, records):
        self.root = root
        self.records = dict(records)
        for name, record in self.records.items():
            require(isinstance(name, str) and name.endswith('/lib/cacert.pem') and set(record) == {'size', 'sha256', 'mode'}, 'public_operation_path')
            relative_parts(name.rpartition('/')[0])
            PublicFile('lib/cacert.pem', **record).validate()

    @contextmanager
    def parent(self, name, create=False):
        if name not in self.records:
            with self.root.parent(name, create=create) as result:
                yield result
            return
        parts = relative_parts(name.rpartition('/')[0])
        fd = os.dup(self.root.fd)
        try:
            for component in parts:
                if create:
                    try:
                        os.mkdir(component, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                child = os.open(component, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd, 'cacert.pem'
        finally:
            os.close(fd)
