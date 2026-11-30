"""Disk-backed bounded archive plans, verified links and chunked staging extraction."""
from contextlib import contextmanager
import gzip
import hashlib
import lzma
import os
import stat
import struct
import tarfile
import uuid
import zipfile
from .artifacts import ArtifactError,require
from .filesystem import relative_parts
from .archive_policy import ArchivePolicy,PublicMemberRoot
from .state import canonical
from .streams import StreamLimits,verified_reader,regular_reader,hash_stream,write_new,file_fingerprint


def path_name(value,directory=False):
    require(isinstance(value,str) and not any(ord(c)<32 for c in value) and '\\' not in value and ':' not in value and not value.startswith('/'),'unsafe_stream_member')
    while value.startswith('./'):value=value[2:]
    if directory and value in {'','.','./'}:return None
    value=value[:-1] if value.endswith('/') else value
    parts=relative_parts(value);require(len(parts)<=32 and len(value.encode())<=1024,'stream_member_path_limit')
    return value


def validate_links(files,directories,links,approved):
    require(isinstance(approved,dict) and set(links)==set(approved),'unreviewed_archive_links')
    for name,link in links.items():
        require(approved[name]=={'kind':link['kind'],'target':link['target']},'archive_link_policy_mismatch')
        target=link['target'];require(isinstance(target,str) and target and len(target)<=1024 and not target.startswith('/') and '\\' not in target and ':' not in target and not any(ord(c)<32 for c in target),'unsafe_link_target')
    # No archive entry may be written beneath any link, including directory aliases.
    for name in set(files)|set(directories)|set(links):
        require(not any('/'.join(name.split('/')[:n]) in links for n in range(1,len(name.split('/')))),'archive_link_parent')
    def resolve(name):
        queue=name.split('/');prefix=[];expansions=0;steps=0
        while queue:
            steps+=1;require(steps<=4096,'archive_link_complexity')
            part=queue.pop(0)
            if part in {'','.'}:continue
            if part=='..':require(bool(prefix),'archive_link_escape');prefix.pop();continue
            candidate='/'.join(prefix+[part])
            if candidate in links:
                expansions+=1;require(expansions<=64,'archive_link_cycle')
                link=links[candidate]
                if link['kind']=='hardlink':prefix=[]
                queue=link['target'].split('/')+queue
            else:
                require(candidate in files or candidate in directories,'archive_link_dangling')
                require(not queue or candidate in directories,'archive_link_non_directory')
                prefix.append(part)
        return '/'.join(prefix)
    nodes={''}|set(directories);edges={name:set() for name in nodes}
    for directory in directories:edges[directory.rpartition('/')[0]].add(directory)
    for name,link in links.items():
        terminal=resolve(name);require(terminal in files or terminal in nodes,'archive_link_dangling')
        if link['kind']=='hardlink':require(terminal in files,'hardlink_directory_denied')
        link['resolved']=terminal
        if terminal in nodes:edges[name.rpartition('/')[0]].add(terminal)
    color={}
    for node in nodes:
        if color.get(node)==2:continue
        stack=[(node,False)]
        while stack:
            current,done=stack.pop()
            if done:color[current]=2;continue
            require(color.get(current)!=1,'directory_link_cycle')
            if color.get(current)==2:continue
            color[current]=1;stack.append((current,True))
            for child in edges[current]:
                require(color.get(child)!=1,'directory_link_cycle')
                if color.get(child)!=2:stack.append((child,False))
    return links


class MetadataReader:
    def __init__(self,stream,limits):self.stream=stream;self.limits=limits;self.metadata=True;self.count=0
    def read(self,size=-1):
        require(0<=size<=self.limits.metadata_bytes,'tar_metadata_request_limit')
        if self.metadata:
            self.count+=size;require(self.count<=self.limits.metadata_total,'tar_metadata_total_limit')
        return self.stream.read(size)
    def seek(self,*args):return self.stream.seek(*args)
    def tell(self):return self.stream.tell()


class PreparedArchive:
    def __init__(self,root,cache,spec,limits=StreamLimits(),approved_links=None):
        self.root,self.cache,self.spec,self.limits=root,cache,spec,limits
        self.approved={} if approved_links is None else approved_links
        self.policy=spec.archive_policy or ArchivePolicy();self.policy.validate();self.public_files=self.policy.pins()
        self.headers={};self.entry_count=0;self.directory_repeats=0
        self.files={};self.links={};self.directories=set();self.references={};self.explicit=set();self.total=0
    def add(self,name,kind,size,mode,reference,target=None):
        self.entry_count+=1;require(self.entry_count<=self.limits.members,'stream_member_count')
        original=name
        try:name=path_name(name,kind=='directory')
        except ValueError:
            prefix=(self.policy.strip_prefix+'/') if self.policy.strip_prefix else ''
            require(kind=='file' and original in {prefix+p for p in self.public_files},'stream_unapproved_sensitive_member')
            relative_parts(original.rpartition('/')[0]);name=original
        if name is None:return
        require(not mode&0o7000,'stream_privileged_mode')
        require(kind not in {'directory','symlink','hardlink'} or size==0,'stream_nonregular_data')
        signature=None
        if kind=='directory' and isinstance(reference,tarfile.TarInfo):
            signature=canonical({'raw_name':original,'mode':mode&0o7777,'size':size,'uid':reference.uid,'gid':reference.gid,
                'uname':reference.uname,'gname':reference.gname,'pax':reference.pax_headers})
        if name in self.headers:
            require(self.policy.equivalent_directories and kind=='directory' and signature is not None and self.headers[name]==signature,'stream_duplicate_member')
            self.directory_repeats+=1;return
        self.headers[name]=signature
        prefix=self.policy.strip_prefix
        if prefix:
            if name==prefix:
                require(kind=='directory','stream_prefix_root_type');return
            require(name.startswith(prefix+'/'),'stream_prefix_mismatch');name=name[len(prefix)+1:]
            if kind=='hardlink':
                require(isinstance(target,str) and target.startswith(prefix+'/'),'stream_hardlink_prefix_mismatch')
                target=path_name(target[len(prefix)+1:])
        require(name not in self.explicit,'stream_transformed_collision');self.explicit.add(name)
        parents={'/'.join(name.split('/')[:n]) for n in range(1,len(name.split('/')))}
        require(not (parents & (self.files.keys()|self.links.keys())),'stream_path_collision')
        require(kind=='directory' or name not in self.directories,'stream_path_collision')
        self.directories.update(parents)
        require(len(self.directories)+len(self.files)+len(self.links)+(0 if kind=='directory' and name in self.directories else 1)<=self.limits.members,'stream_node_limit')
        if kind=='directory':self.directories.add(name);return
        if kind in {'symlink','hardlink'}:
            self.links[name]={'kind':kind,'target':target,'mode':0o755 if mode&0o111 else 0o644};return
        require(kind=='file' and 0<=size<=self.limits.file_bytes,'stream_member_type_or_size')
        if name in self.public_files:
            require(size==self.public_files[name]['size'] and mode&0o7777==self.public_files[name]['mode'],'public_member_metadata_mismatch')
        self.total+=size;require(self.total<=self.limits.total_bytes and self.total<=max(1,self.spec.size)*self.limits.ratio,'stream_expansion_limit')
        self.files[name]={'size':size,'mode':0o755 if mode&0o111 else 0o644};self.references[name]=reference
    def __enter__(self):
        self.context=verified_reader(self.root,self.cache,self.spec,self.limits);self.source=self.context.__enter__();self.spool=None;self.package=None
        try:
            if self.spec.format=='zip':
                self.source.seek(max(0,self.spec.size-65557));tail=self.source.read(65557);offset=tail.rfind(b'PK\x05\x06')
                require(offset>=0 and offset+22<=len(tail),'stream_zip_footer')
                footer=struct.unpack('<4s4H2LH',tail[offset:offset+22])
                require(footer[1]==footer[2]==0 and footer[3]==footer[4] and footer[4]<65535 and footer[4]<=self.limits.members and footer[5]<=8*1024**2 and offset+22+footer[7]==len(tail),'stream_zip_metadata_limit')
                self.source.seek(0);self.package=zipfile.ZipFile(self.source)
                require(len(self.package.infolist())==footer[4],'stream_zip_count')
                for member in self.package.infolist():
                    require(not member.flag_bits&1 and member.compress_type in {zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED},'stream_zip_compression')
                    mode=member.external_attr>>16;kind=stat.S_IFMT(mode)
                    require(member.file_size<=max(1,member.compress_size)*self.limits.ratio,'stream_zip_ratio')
                    if kind==stat.S_IFLNK:
                        require(member.file_size<=1024,'stream_link_size')
                        with self.package.open(member) as stream:target=stream.read(1025).decode('utf-8')
                        self.add(member.filename,'symlink',0,mode&0o7777,member,target)
                    else:
                        require(kind in {0,stat.S_IFDIR,stat.S_IFREG},'stream_zip_special')
                        directory=member.is_dir();require(not directory or member.file_size==0,'stream_zip_directory_data')
                        self.add(member.filename,'directory' if directory else 'file',member.file_size,mode&0o7777,member)
            else:
                raw=self.source
                if self.spec.format in {'tar.gz','tar.xz'}:
                    self.spool='inspections/'+uuid.uuid4().hex+'/container.tar'
                    with self.root.parent(self.spool,create=True) as (fd,leaf):
                        output=os.open(leaf,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600,dir_fd=fd)
                    size=0
                    try:
                        if self.spec.format=='tar.gz':
                            with gzip.GzipFile(fileobj=self.source) as decoded:
                                while True:
                                    chunk=decoded.read(self.limits.chunk_bytes)
                                    if not chunk:break
                                    size=self.emit(output,chunk,size)
                        else:
                            decoder=lzma.LZMADecompressor(memlimit=self.policy.xz_memory_bytes)
                            while True:
                                compressed=self.source.read(self.limits.chunk_bytes) if decoder.needs_input else b''
                                require(compressed or not decoder.needs_input,'stream_xz_truncated')
                                chunk=decoder.decompress(compressed,max_length=self.limits.chunk_bytes)
                                size=self.emit(output,chunk,size)
                                if decoder.eof:
                                    require(not decoder.unused_data and not self.source.read(1),'stream_xz_multistream');break
                        os.fsync(output)
                    finally:os.close(output)
                    self.spool_context=regular_reader(self.root,self.spool,self.limits.container_bytes);raw=self.spool_context.__enter__()[0]
                else:require(self.spec.format=='tar' and self.spec.size<=self.limits.container_bytes,'stream_tar_format_or_size')
                self.raw=raw;self.reader=MetadataReader(raw,self.limits);self.package=tarfile.open(fileobj=self.reader,mode='r:')
                for member in self.package:
                    require(not getattr(member,'sparse',None),'stream_sparse_denied')
                    kind='directory' if member.isdir() else 'file' if member.isreg() else 'symlink' if member.issym() else 'hardlink' if member.islnk() else None
                    require(kind is not None,'stream_tar_special')
                    self.add(member.name,kind,member.size,member.mode,member,member.linkname)
                self.reader.metadata=False
                raw.seek(self.package.offset)
                while True:
                    tail=raw.read(self.limits.chunk_bytes)
                    if not tail:break
                    require(not any(tail),'stream_tar_trailing_data')
            validate_links(self.files,self.directories,self.links,self.approved)
            for name,record in self.files.items():
                with self.open_member(name) as source:
                    actual=hash_stream(source,self.limits.file_bytes,self.limits.chunk_bytes)
                require(actual['size']==record['size'],'stream_truncated_member');record.update(actual)
                if name in self.public_files:require(record==self.public_files[name],'public_member_integrity_mismatch')
            require(set(self.public_files)<=set(self.files),'public_member_missing')
            for name,link in self.links.items():
                if link['kind']=='hardlink':
                    target=self.files[link['resolved']];require(link['mode']==target['mode'],'hardlink_mode_mismatch')
                    self.total+=target['size'];require(self.total<=self.limits.total_bytes and self.total<=max(1,self.spec.size)*self.limits.ratio,'hardlink_copy_limit')
            eligible=set(self.files)|{name for name,link in self.links.items() if link['resolved'] in self.files}
            require(set(self.spec.required_files)<=eligible,'stream_required_files_missing')
            self.manifest={'files':dict(self.files),'directories':sorted(self.directories),'links':self.links,'policy_sha256':hashlib.sha256(canonical(self.approved)).hexdigest()}
            if self.spec.archive_policy is not None:
                self.manifest['archive_policy']=self.policy.summary()
                self.manifest['directory_repeats']=self.directory_repeats
            return self
        except BaseException:
            self.__exit__(None,None,None);raise
    def emit(self,output,chunk,size):
        size+=len(chunk);require(size<=self.limits.container_bytes and size<=max(1,self.spec.size)*self.limits.ratio,'stream_container_limit')
        view=memoryview(chunk)
        while view:
            n=os.write(output,view);require(n>0,'stream_short_write');view=view[n:]
        return size
    @contextmanager
    def open_member(self,name):
        terminal=self.links[name]['resolved'] if name in self.links else name
        if self.spec.format=='zip':source=self.package.open(self.references[terminal])
        else:source=self.package.extractfile(self.references[terminal])
        with source:yield source
    def stage_members(self):
        records=dict(self.files)
        for name,link in self.links.items():
            if link['kind']=='hardlink':records[name]=self.files[link['resolved']]
        return records
    def write_member(self,name,stage,fault=None):
        expected=self.stage_members()[name]
        destination=stage+'/payload/'+name
        root=PublicMemberRoot(self.root,{destination:self.public_files[name]}) if name in self.public_files else self.root
        with self.open_member(name) as stream:write_new(root,destination,stream,expected,self.limits,fault,staging=True)
    def prefix_matches(self,name,actual):
        expected=self.stage_members().get(name)
        if not expected or actual['mode']!=expected['mode'] or not 0<=actual['size']<expected['size']:return False
        digest=hashlib.sha256();remaining=actual['size']
        with self.open_member(name) as stream:
            while remaining:
                data=stream.read(min(remaining,self.limits.chunk_bytes))
                if not data:return False
                remaining-=len(data);digest.update(data)
        return digest.hexdigest()==actual['sha256']
    def __exit__(self,*args):
        try:
            if self.package:self.package.close()
            if hasattr(self,'spool_context'):self.spool_context.__exit__(*args)
        finally:self.context.__exit__(*args)
