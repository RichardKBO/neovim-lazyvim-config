"""Versioned installs ONLY in a self-created disposable lab, never arbitrary HOME."""
import ctypes
import errno
import json
import os
from pathlib import Path
import stat
import tempfile
import uuid
from .archives import ArchiveLimits, unpack
from .artifacts import ArtifactError, require, verify_blob
from .filesystem import SafeRoot, fingerprint, relative_parts, sha
from .preflight import collect_preflight
from .state import StateStore, canonical
from .transaction import FileTransaction


def publish_no_replace(root,source,destination):
    # Linux renameat2 provides atomic directory publication without overwriting even an empty destination.
    libc=ctypes.CDLL(None,use_errno=True)
    function=getattr(libc,'renameat2',None)
    require(function is not None,'atomic_noreplace_unavailable')
    function.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
    function.restype=ctypes.c_int
    with root.parent(source) as (src,name),root.parent(destination,create=True) as (dst,leaf):
        code=function(src,os.fsencode(name),dst,os.fsencode(leaf),1)
        if code:
            code=ctypes.get_errno()
            raise ArtifactError('publication_destination_exists' if code in {errno.EEXIST,errno.ENOTEMPTY} else 'atomic_publication_failed')
        os.fsync(src);os.fsync(dst)


def inventory(root,path):
    files={};dirs=set()
    def walk(fd,prefix):
        require(prefix.count('/')<=34,'installation_depth_limit')
        with os.scandir(fd) as entries:
            for entry in entries:
                require(len(files)+len(dirs)<8192,'installation_inventory_limit')
                relative_parts(entry.name);info=entry.stat(follow_symlinks=False)
                require(info.st_uid==os.geteuid(),'installation_owner_changed')
                name=prefix+'/'+entry.name if prefix else entry.name
                if stat.S_ISDIR(info.st_mode):
                    dirs.add(name);child=os.open(entry.name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
                    try:walk(child,name)
                    finally:os.close(child)
                else:
                    require(stat.S_ISREG(info.st_mode),'installation_link_or_special')
                    record=SafeRoot.read_at(fd,entry.name);files[name]=record[1]
    with root.parent(path) as (fd,leaf):
        child=os.open(leaf,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=fd)
        try:walk(child,'')
        finally:os.close(child)
    return {'files':files,'directories':sorted(dirs)}


class InstallLab:
    """No target parameter: every write belongs to an owned temporary fixture."""
    def __init__(self,limits=ArchiveLimits(),fault=None):
        self.limits=limits;self.fault=fault or (lambda phase,identifier:None);self.live=False

    def __enter__(self):
        self.temp=tempfile.TemporaryDirectory(prefix='mig05a install lab ',dir='/tmp')
        self.container=Path(self.temp.name);self.home=self.container/'home with spaces';self.home.mkdir(mode=0o700)
        self.root=self.home/'.local/share/nvim-bootstrap/lab-tools';self.state=self.home/'.local/state/nvim-bootstrap/lab-installs'
        with SafeRoot(self.root,create=True,private=True):pass
        release=self.container/'os-release';release.write_text('ID=linuxmint\nVERSION_ID=22.3\nID_LIKE="ubuntu debian"\n')
        self.env={'HOME':str(self.home),'XDG_CONFIG_HOME':str(self.home/'.config'),'XDG_DATA_HOME':str(self.home/'.local/share'),
            'XDG_STATE_HOME':str(self.home/'.local/state'),'XDG_CACHE_HOME':str(self.home/'.cache'),'PATH':'/nonexistent'}
        self.diagnostic=collect_preflight({'id':'linuxmint','approved_releases':['22.3']},self.env,release,'x86_64','linux')
        self.live=True;return self

    def __exit__(self,*args):
        self.live=False;self.temp.cleanup()

    def guard(self,spec,authorized):
        require(self.live and authorized is True,'explicit_lab_authorization_required')
        require(self.diagnostic['compatibility']['status']=='supported_diagnostic','lab_preflight_not_approved')
        require(spec.synthetic and spec.source=='local-source://laboratory','real_artifact_installation_blocked')
        require(spec.owner=='bootstrap' and spec.method=='release','ownership_or_method_conflict')
        require(spec.platform=='linux' and spec.architecture=='x86_64','artifact_architecture_mismatch')
        require(self.root.is_relative_to(self.home) and self.home.is_relative_to(self.container),'lab_root_escape')
        relative_parts(spec.id);relative_parts(spec.version)

    @staticmethod
    def key(spec):return spec.id+'@'+spec.version+'@'+spec.platform+'-'+spec.architecture

    @staticmethod
    def destination(spec):return 'versions/'+spec.id+'/'+spec.version+'/'+spec.platform+'-'+spec.architecture

    @staticmethod
    def empty_state():return {'kind':'lab-artifact-registry-v1','revision':0,'owners':{},'runs':{},'activations':{}}

    def load(self,store):
        state=store.load()
        if state is None:return self.empty_state()
        require(state.get('kind')=='lab-artifact-registry-v1' and all(isinstance(state.get(k),dict) for k in ['owners','runs','activations']),'incompatible_installation_state')
        return state

    @staticmethod
    def exists(root,path):
        with root.parent(path,create=False) as (fd,leaf):
            try:os.stat(leaf,dir_fd=fd,follow_symlinks=False);return True
            except FileNotFoundError:return False

    def present(self,root,path):
        try:return self.exists(root,path)
        except FileNotFoundError:return False

    def validate_tree(self,root,path,run,partial=False):
        actual=inventory(root,path);expected=run['tree']
        if partial:
            require(set(actual['files'])<=set(expected['files']) and set(actual['directories'])<=set(expected['directories']),'staging_conflict')
            require(all(record==expected['files'][name] for name,record in actual['files'].items()),'staging_conflict')
        else:require(actual==expected,'installation_conflict')
        return actual

    def install(self,spec,data,authorized=False):
        self.guard(spec,authorized);verify_blob(spec,data)
        package=unpack(spec,data,self.limits) # verify and fully parse before any staging/state mutation
        spec_hash=sha(canonical(spec.summary()));destination=self.destination(spec);key=self.key(spec)
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,create=True,private=True) as storage:
            store=StateStore(storage)
            with store.lock():
                registry=self.load(store);owner={'owner':spec.owner,'method':spec.method}
                require(registry['owners'].get(spec.id,owner)==owner,'destination_ownership_conflict')
                run=registry['runs'].get(key)
                if run:
                    require(run['spec_sha256']==spec_hash and run['phase']!='recovered','installation_plan_conflict')
                if self.present(target,destination):
                    require(run is not None,'foreign_existing_destination')
                    self.validate_tree(target,destination,run)
                    if run['phase']!='published':
                        run['phase']='published';store.save(registry)
                        return {'status':'resumed','destination':destination,'effects':['journal_checkpoint']}
                    return {'status':'satisfied','destination':destination,'effects':[]}
                require(run is None or run['phase']!='published','published_installation_missing')
                cache='artifacts/'+spec.sha256+'.bin';cached=target.read(cache)
                if cached:verify_blob(spec,cached[0])
                else:target.write(cache,data,0o600,None,create_parents=True)
                if run is None:
                    receipt={'spec':spec.summary(),'files':{name:fingerprint(v['data'],v['mode']) for name,v in package['files'].items()},'directories':package['directories']}
                    receipt_bytes=canonical(receipt)+b'\n'
                    tree_files={'payload/'+name:record for name,record in receipt['files'].items()}
                    tree_files['receipt.json']=fingerprint(receipt_bytes,0o600)
                    run={'phase':'preparing','spec_sha256':spec_hash,'stage':'staging/'+uuid.uuid4().hex,'destination':destination,
                         'receipt':receipt,'tree':{'files':tree_files,'directories':sorted(['payload']+['payload/'+n for n in package['directories']])},'quarantines':[]}
                    registry['owners'][spec.id]=owner;registry['runs'][key]=run;store.save(registry)
                elif self.present(target,run['stage']):
                    self.validate_tree(target,run['stage'],run,partial=True)
                    quarantine='quarantine/'+uuid.uuid4().hex;publish_no_replace(target,run['stage'],quarantine)
                    run['quarantines'].append(quarantine);run['stage']='staging/'+uuid.uuid4().hex;store.save(registry)
                stage=run['stage']
                with target.parent(stage+'/payload/.placeholder',create=True):pass
                for directory in package['directories']:
                    with target.parent(stage+'/payload/'+directory+'/.placeholder',create=True):pass
                for name,record in package['files'].items():
                    target.write(stage+'/payload/'+name,record['data'],record['mode'],None,create_parents=True)
                    self.fault('preparing_file',name)
                target.write(stage+'/receipt.json',canonical(run['receipt'])+b'\n',0o600,None)
                self.validate_tree(target,stage,run);run['phase']='prepared';store.save(registry)
                self.fault('before_publish',spec.id)
                publish_no_replace(target,stage,destination)
                self.fault('after_publish',spec.id)
                self.validate_tree(target,destination,run);run['phase']='published';store.save(registry)
                return {'status':'installed','destination':destination,'scope':'synthetic disposable laboratory'}

    def verify(self,spec):
        self.guard(spec,True)
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,private=True) as storage:
            registry=self.load(StateStore(storage));run=registry['runs'].get(self.key(spec))
            require(run and run['phase']=='published' and run['spec_sha256']==sha(canonical(spec.summary())),'installation_not_complete')
            self.validate_tree(target,run['destination'],run)
            return {'status':'verified','scope':'synthetic disposable laboratory'}

    def selection_transaction(self,target,item):
        path='selections/'+item['tool']+'.json'
        with target.parent(path,create=True):pass
        return FileTransaction(self.root,self.state/'activations'/item['run'],[{'id':'selection','path':path,'data':canonical(item['selection'])+b'\n','mode':0o600,'expected':item['expected']}],{'selection':path})

    def activate(self,spec,authorized=False):
        self.guard(spec,authorized);self.verify(spec)
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,private=True) as storage:
            store=StateStore(storage)
            with store.lock():
                registry=self.load(store);history=registry['activations'].setdefault(spec.id,[])
                record=target.read('selections/'+spec.id+'.json');metadata=None if record is None else record[1]
                if history and history[-1]['phase']=='prepared':
                    item=history[-1];require(item['selection']['version']==spec.version,'pending_other_activation')
                else:
                    require((not history and record is None) or (history and metadata==fingerprint(canonical(history[-1]['selection'])+b'\n',0o600)),'selection_conflict')
                    if history and history[-1]['selection']['version']==spec.version:return {'status':'satisfied','effects':[]}
                    item={'tool':spec.id,'run':uuid.uuid4().hex,'phase':'prepared','previous_key':history[-1]['key'] if history else None,'key':self.key(spec),
                          'selection':{'tool':spec.id,'version':spec.version,'destination':self.destination(spec),'spec_sha256':sha(canonical(spec.summary()))},'expected':metadata}
                    history.append(item);store.save(registry)
                self.fault('before_activate',spec.id)
                receipt=self.selection_transaction(target,item).apply()
                item['phase']='completed';store.save(registry);return receipt

    def rollback(self,spec,authorized=False):
        self.guard(spec,authorized)
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,private=True) as storage:
            store=StateStore(storage)
            with store.lock():
                registry=self.load(store);history=registry['activations'].get(spec.id,[])
                require(history and history[-1]['key']==self.key(spec),'no_owned_activation')
                item=history[-1]
                if item['previous_key']:
                    previous=registry['runs'][item['previous_key']];require(previous['phase']=='published','previous_installation_incomplete');self.validate_tree(target,previous['destination'],previous)
                if item['phase']=='prepared' and not (self.state/'activations'/item['run']/'state.json').exists():
                    current=target.read('selections/'+spec.id+'.json')
                    require((None if current is None else current[1])==item['expected'],'selection_conflict')
                    history.pop();store.save(registry);return {'status':'recovered','effects':[]}
                result=self.selection_transaction(target,item).recover()
                if result['status']=='recovered':history.pop();store.save(registry)
                return result

    def recover_installation(self,spec,authorized=False):
        self.guard(spec,authorized)
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,private=True) as storage:
            store=StateStore(storage)
            with store.lock():
                registry=self.load(store);run=registry['runs'].get(self.key(spec));require(run is not None and run['spec_sha256']==sha(canonical(spec.summary())),'unknown_installation')
                require(not any(item['key']==self.key(spec) for item in registry['activations'].get(spec.id,[])),'installation_still_referenced')
                if run['phase']=='recovered':return {'status':'satisfied','effects':[]}
                path=run['destination'] if self.present(target,run['destination']) else run['stage']
                try:self.validate_tree(target,path,run,partial=run['phase']!='published')
                except (ArtifactError,OSError,ValueError):
                    run['conflict']='owned_tree_changed';store.save(registry);return {'status':'conflict','preserved':True}
                quarantine='quarantine/'+uuid.uuid4().hex;publish_no_replace(target,path,quarantine)
                run['phase']='recovered';run['quarantines'].append(quarantine);store.save(registry)
                return {'status':'recovered','quarantine':quarantine,'deleted_files':[]}
