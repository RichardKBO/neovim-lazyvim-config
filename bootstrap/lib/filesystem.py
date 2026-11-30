"""Linux file primitives. All lookups are relative to pinned directory descriptors."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import stat
import uuid

LIMIT = 32 * 1024 * 1024
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


class SafetyError(ValueError):
    """Only stable codes are exposed; never include file content or OS exception text."""


def relative_parts(name):
    if not isinstance(name, str) or not name or name.startswith('/') or any(ord(c) < 32 for c in name):
        raise SafetyError('invalid_relative_path')
    parts = name.split('/')
    if any(p in {'', '.', '..'} for p in parts):
        raise SafetyError('path_escape')
    forbidden = {'.ssh', '.aws', '.gnupg', '.codex', '.git', '.netrc', '.npmrc', '.pypirc',
                 '.git-credentials', '.bashrc', '.profile', '.zshrc', 'auth.json', 'hosts.yml',
                 'credentials', 'credentials.json', 'id_rsa', 'id_ed25519'}
    if any(p.lower() in forbidden or p.lower().startswith('.env') or
           p.lower().endswith(('.pem', '.key', '.p12', '.pfx')) for p in parts):
        raise SafetyError('sensitive_path_denied')
    if 'mise' in parts and parts[-1] == 'config.toml':
        raise SafetyError('raw_manager_config_denied')
    return parts


def sha(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(data, mode):
    return {'sha256': sha(data), 'size': len(data), 'mode': mode}


def valid_mode(mode):
    if type(mode) is not int or mode < 0 or mode & ~0o777:
        raise SafetyError('unsafe_file_mode')
    return mode


class SafeRoot:
    def __init__(self, path, create=False, private=False):
        self.path = Path(path)
        if not self.path.is_absolute() or '..' in self.path.parts:
            raise SafetyError('absolute_root_required')
        relative_parts('/'.join(self.path.parts[1:]))
        fd = os.open('/', DIR_FLAGS)
        try:
            for component in self.path.parts[1:]:
                if create:
                    try:
                        os.mkdir(component, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                child = os.open(component, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = child
            info = os.fstat(fd)
            if info.st_uid != os.geteuid() or (private and info.st_mode & 0o077):
                raise SafetyError('unsafe_root_permissions')
            self.identity = {'device': info.st_dev, 'inode': info.st_ino}
            self.fd = fd
        except BaseException:
            os.close(fd)
            raise

    def __enter__(self):
        return self

    def __exit__(self, *args):
        os.close(self.fd)

    @contextmanager
    def parent(self, name, create=False):
        parts = relative_parts(name)
        fd = os.dup(self.fd)
        try:
            for component in parts[:-1]:
                if create:
                    try:
                        os.mkdir(component, 0o700, dir_fd=fd)
                    except FileExistsError:
                        pass
                child = os.open(component, DIR_FLAGS, dir_fd=fd)
                os.close(fd)
                fd = child
            yield fd, parts[-1]
        finally:
            os.close(fd)

    @staticmethod
    def read_at(parent, name):
        try:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC, dir_fd=parent)
        except FileNotFoundError:
            return None
        try:
            before = os.fstat(fd)
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or
                    before.st_uid != os.geteuid() or before.st_size > LIMIT or before.st_mode & 0o7000):
                raise SafetyError('unsafe_file_type_owner_or_size')
            chunks, size = [], 0
            while True:
                chunk = os.read(fd, 65536)
                if not chunk:
                    break
                chunks.append(chunk)
                size += len(chunk)
                if size > LIMIT:
                    raise SafetyError('file_too_large')
            after = os.fstat(fd)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    after.st_size, after.st_mtime_ns, after.st_ctime_ns):
                raise SafetyError('file_changed_during_read')
            data = b''.join(chunks)
            return data, fingerprint(data, stat.S_IMODE(after.st_mode))
        finally:
            os.close(fd)

    def read(self, name):
        try:
            with self.parent(name) as (fd, leaf):
                return self.read_at(fd, leaf)
        except FileNotFoundError:
            return None

    def write(self, name, data, mode, expected, create_parents=False):
        valid_mode(mode)
        if not isinstance(data, bytes) or len(data) > LIMIT:
            raise SafetyError('invalid_payload')
        with self.parent(name, create=create_parents) as (parent, leaf):
            temporary = '.mig-' + uuid.uuid4().hex
            fd = None
            try:
                fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=parent)
                view = memoryview(data)
                while view:
                    written = os.write(fd, view)
                    if written <= 0:
                        raise SafetyError('short_write')
                    view = view[written:]
                os.fchmod(fd, mode)
                os.fsync(fd)
                current = self.read_at(parent, leaf)
                if (None if current is None else current[1]) != expected:
                    raise SafetyError('destination_conflict')
                if expected is None:
                    # link provides no-clobber creation, even if another writer races us.
                    os.link(temporary, leaf, src_dir_fd=parent, dst_dir_fd=parent, follow_symlinks=False)
                else:
                    os.replace(temporary, leaf, src_dir_fd=parent, dst_dir_fd=parent)
                os.fsync(parent)
            finally:
                if fd is not None:
                    os.close(fd)
                try:
                    os.unlink(temporary, dir_fd=parent)
                except FileNotFoundError:
                    pass

    def remove(self, name, expected):
        with self.parent(name) as (parent, leaf):
            current = self.read_at(parent, leaf)
            if current is None or current[1] != expected:
                raise SafetyError('destination_conflict')
            os.unlink(leaf, dir_fd=parent)
            os.fsync(parent)
