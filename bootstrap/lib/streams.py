"""FD-confined bounded I/O for large regular files; no downloads or executable payloads."""
from contextlib import contextmanager
from dataclasses import dataclass
import hashlib
import os
import stat
import uuid
from .artifacts import require
from .filesystem import relative_parts

@dataclass(frozen=True)
class StreamLimits:
    archive_bytes: int=1024**3
    container_bytes: int=4*1024**3
    total_bytes: int=2*1024**3
    file_bytes: int=512*1024**2
    members: int=10000
    ratio: int=200
    chunk_bytes: int=65536
    metadata_bytes: int=262144
    metadata_total: int=16*1024**2

    def validate(self):
        require(all(type(v) is int and v>0 for v in vars(self).values()),'invalid_stream_limits')
        require(self.archive_bytes<=4*1024**3 and self.container_bytes<=8*1024**3 and self.total_bytes<=8*1024**3 and self.file_bytes<=min(self.total_bytes,2*1024**3),'stream_byte_limits_not_approved')
        require(self.members<=20000 and self.ratio<=1000 and self.chunk_bytes<=1024**2 and self.metadata_bytes<=1024**2 and self.metadata_total<=32*1024**2,'stream_resource_limits_not_approved')

def identity(info):return (info.st_dev,info.st_ino,info.st_size,info.st_mtime_ns,info.st_ctime_ns)

@contextmanager
def regular_reader(root,name,maximum):
    with root.parent(name) as (parent,leaf):
        fd=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
    try:
        before=os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_uid==os.geteuid() and not before.st_mode&0o7000,'unsafe_stream_source')
        require(before.st_size<=maximum,'stream_size_limit')
        with os.fdopen(os.dup(fd),'rb') as stream:yield stream,before
        require(identity(before)==identity(os.fstat(fd)),'stream_source_changed')
    finally:os.close(fd)

def hash_stream(stream,maximum,chunk_bytes=65536):
    digest=hashlib.sha256();size=0
    while True:
        chunk=stream.read(chunk_bytes)
        if not chunk:break
        size+=len(chunk);require(size<=maximum,'stream_size_limit');digest.update(chunk)
    return {'sha256':digest.hexdigest(),'size':size}

def file_fingerprint(root,name,maximum,chunk_bytes=65536):
    with regular_reader(root,name,maximum) as (stream,info):
        value=hash_stream(stream,maximum,chunk_bytes);value['mode']=stat.S_IMODE(info.st_mode);return value

@contextmanager
def verified_reader(root,name,spec,limits):
    limits.validate();require(spec.size<=limits.archive_bytes,'archive_size_limit')
    with regular_reader(root,name,limits.archive_bytes) as (stream,info):
        actual=hash_stream(stream,limits.archive_bytes,limits.chunk_bytes)
        require(actual=={'sha256':spec.sha256,'size':spec.size},'stream_artifact_integrity')
        stream.seek(0);yield stream


def write_new(root,name,stream,expected,limits,fault=None,staging=False):
    """Staging leaves may be partial after SIGKILL; callers journal the pending path first.

    Cache writes use a temporary leaf and atomic renameat2 no-clobber publication.
    A cache crash can leave a uniquely named incomplete temp; never use it as a cache hit.
    """
    require(0<=expected['size']<=max(limits.file_bytes,limits.archive_bytes,limits.container_bytes),'stream_write_limit')
    require(expected['mode'] in {0o600,0o644,0o755},'stream_write_mode')
    with root.parent(name,create=True) as (parent,leaf):
        temporary=leaf if staging else '.stream-'+uuid.uuid4().hex
        fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,expected['mode'],dir_fd=parent)
        complete=False;digest=hashlib.sha256();size=0
        try:
            os.fchmod(fd,expected['mode'])
            while True:
                chunk=stream.read(limits.chunk_bytes)
                if not chunk:break
                size+=len(chunk);require(size<=expected['size'],'stream_write_size')
                digest.update(chunk);view=memoryview(chunk)
                while view:
                    count=os.write(fd,view);require(count>0,'stream_short_write');view=view[count:]
                if fault:fault('preparing_chunk',name)
            require(size==expected['size'] and digest.hexdigest()==expected['sha256'],'stream_write_integrity')
            os.fsync(fd)
            if not staging:
                from .installations import publish_no_replace
                prefix=name.rpartition('/')[0]
                publish_no_replace(root,(prefix+'/' if prefix else '')+temporary,name)
            os.fsync(parent);complete=True
        finally:
            os.close(fd)
            if not staging:
                try:os.unlink(temporary,dir_fd=parent)
                except FileNotFoundError:pass
            # Incomplete staging files are retained for verified prefix recovery.


def stream_inventory(root,path,limits,public_files=None):
    from .archive_policy import PublicMemberRoot
    public_files={} if public_files is None else public_files
    reader=PublicMemberRoot(root,{path+'/'+n:v for n,v in public_files.items()}) if public_files else root
    files={};directories=set();links={}
    def walk(fd,prefix):
        require(prefix.count('/')<=34,'stream_inventory_depth')
        with os.scandir(fd) as entries:
            for entry in entries:
                require(len(files)+len(directories)+len(links)<=limits.members+3,'stream_inventory_members')
                name=prefix+'/'+entry.name if prefix else entry.name
                info=entry.stat(follow_symlinks=False);require(info.st_uid==os.geteuid(),'stream_inventory_owner')
                if name not in public_files:relative_parts(entry.name)
                else:require(stat.S_ISREG(info.st_mode),'public_member_not_regular')
                if stat.S_ISDIR(info.st_mode):
                    directories.add(name);child=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                    try:walk(child,name)
                    finally:os.close(child)
                elif stat.S_ISLNK(info.st_mode):links[name]={'kind':'symlink','target':os.readlink(entry.name,dir_fd=fd)}
                else:
                    require(stat.S_ISREG(info.st_mode),'stream_inventory_special')
                    files[name]=file_fingerprint(reader,path+'/'+name,limits.file_bytes,limits.chunk_bytes)
    with root.parent(path) as (fd,leaf):
        child=os.open(leaf,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
        try:walk(child,'')
        finally:os.close(child)
    return {'files':files,'directories':sorted(directories),'links':links}
