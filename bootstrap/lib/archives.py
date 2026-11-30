"""Bounded tar/zip parsing. Returns bytes; never calls extractall or archive programs."""
from dataclasses import dataclass
import gzip
import io
import lzma
import stat
import struct
import tarfile
import zipfile
from .artifacts import ArtifactError, require, verify_blob
from .filesystem import relative_parts

@dataclass(frozen=True)
class ArchiveLimits:
    archive_bytes: int=2*1024*1024
    container_bytes: int=8*1024*1024
    total_bytes: int=4*1024*1024
    file_bytes: int=1024*1024
    members: int=128
    ratio: int=200

    def validate(self):
        values=vars(self)
        require(all(type(v) is int and v>0 for v in values.values()),'invalid_archive_limits')
        require(self.archive_bytes<=32*1024*1024 and self.container_bytes<=64*1024*1024 and self.total_bytes<=32*1024*1024 and self.file_bytes<=self.total_bytes and self.members<=4096 and self.ratio<=1000,'archive_limits_not_approved')

def name_path(raw):
    require(isinstance(raw,str) and '\x00' not in raw and '\\' not in raw and ':' not in raw,'unsafe_archive_name')
    name=raw[:-1] if raw.endswith('/') else raw
    parts=relative_parts(name)
    require(len(parts)<=32 and len(name.encode())<=512,'archive_path_limit')
    return name

def unpack(spec,data,limits=ArchiveLimits()):
    verify_blob(spec,data);limits.validate()
    require(len(data)<=limits.archive_bytes,'archive_size_limit')
    files={};directories=set();seen=set();total=0;count=0
    def add(name,is_dir,size,mode,reader=None):
        nonlocal total,count
        name=name_path(name);count+=1
        require(count<=limits.members and name not in seen,'archive_members_or_duplicate')
        seen.add(name)
        require(not mode & 0o7000,'archive_privileged_mode')
        parents=['/'.join(name.split('/')[:n]) for n in range(1,len(name.split('/')))]
        require(not any(p in files for p in parents) and not (not is_dir and (name in directories or any(x.startswith(name+'/') for x in seen if x!=name))),'archive_path_collision')
        directories.update(parents)
        if is_dir:directories.add(name);return
        require(0<=size<=limits.file_bytes,'archive_file_limit')
        total+=size
        require(total<=limits.total_bytes and total<=max(1,len(data))*limits.ratio,'archive_expansion_limit')
        content=reader(size+1)
        require(len(content)==size,'archive_truncated_member')
        files[name]={'data':content,'mode':0o755 if mode & 0o111 else 0o644}
    try:
        if spec.format=='zip':
            offset=data.rfind(b'PK\x05\x06',max(0,len(data)-65557))
            require(offset>=0 and len(data)>=offset+22,'zip_footer_missing')
            footer=struct.unpack('<4s4H2LH',data[offset:offset+22])
            require(footer[1]==footer[2]==0 and footer[3]==footer[4] and footer[4]<=limits.members and footer[4]!=65535 and offset+22+footer[7]==len(data),'zip_multidisk_zip64_or_members')
            with zipfile.ZipFile(io.BytesIO(data)) as package:
                require(len(package.infolist())==footer[4],'zip_member_count')
                for member in package.infolist():
                    kind=stat.S_IFMT(member.external_attr>>16);directory=member.is_dir()
                    require(kind in ({0,stat.S_IFDIR} if directory else {0,stat.S_IFREG}),'archive_link_or_special')
                    require(not member.flag_bits & 1 and member.compress_type in {zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED},'zip_encryption_or_compression')
                    require(member.file_size<=max(1,member.compress_size)*limits.ratio,'archive_expansion_limit')
                    with package.open(member) as stream:add(member.filename,directory,member.file_size,(member.external_attr>>16)&0o7777,stream.read)
        else:
            if spec.format=='tar.gz':
                with gzip.GzipFile(fileobj=io.BytesIO(data)) as stream:container=stream.read(limits.container_bytes+1)
            elif spec.format=='tar.xz':
                decoder=lzma.LZMADecompressor(memlimit=64*1024*1024);container=decoder.decompress(data,max_length=limits.container_bytes+1)
                require(decoder.eof and not decoder.unused_data,'xz_truncated_or_multistream')
            elif spec.format=='tar':container=data
            else:raise ArtifactError('unknown_archive_format')
            require(len(container)<=limits.container_bytes and len(container)<=max(1,len(data))*limits.ratio,'archive_container_limit')
            with tarfile.open(fileobj=io.BytesIO(container),mode='r:') as package:
                for member in package:
                    require((member.isdir() or member.isreg()) and not getattr(member,'sparse',None),'archive_link_or_special')
                    if member.isdir():add(member.name,True,0,member.mode)
                    else:
                        with package.extractfile(member) as stream:add(member.name,False,member.size,member.mode,stream.read)
        require(bool(files) and set(spec.required_files)<=files.keys(),'archive_required_content_missing')
        return {'files':files,'directories':sorted(directories)}
    except ArtifactError:raise
    except (ValueError,OSError,EOFError,tarfile.TarError,zipfile.BadZipFile,lzma.LZMAError,struct.error):
        raise ArtifactError('invalid_or_truncated_archive') from None
