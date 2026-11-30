"""Capability-bound persistent synthetic labs; safe reopening by independent Python processes."""
from dataclasses import asdict
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import shutil
import stat
import tempfile
import uuid
from .artifacts import require
from .filesystem import SafeRoot,fingerprint,sha,relative_parts
from .installations import InstallLab,publish_no_replace
from .preflight import collect_preflight
from .state import StateStore,canonical
from .streams import StreamLimits,verified_reader,write_new,stream_inventory,file_fingerprint
from .stream_archives import PreparedArchive

class PersistentLab(InstallLab):
    @classmethod
    def create(cls,limits=StreamLimits()):
        limits.validate();path=Path(tempfile.mkdtemp(prefix='mig05b-lab-',dir='/tmp'));token=secrets.token_hex(32)
        with SafeRoot(path,private=True) as root:
            marker={'kind':'persistent-synthetic-lab-v1','session_id':uuid.uuid4().hex,'identity':root.identity,
                'ticket_sha256':sha(token.encode()),'limits':asdict(limits)}
            marker['signature']=hmac.new(token.encode(),canonical(marker),hashlib.sha256).hexdigest()
            root.write('session.json',canonical(marker)+b'\n',0o600,None)
        return cls.reopen({'path':str(path),'token':token})

    @classmethod
    def reopen(cls,ticket):
        require(isinstance(ticket,dict) and set(ticket)=={'path','token'} and isinstance(ticket['token'],str) and len(ticket['token'])==64,'invalid_lab_ticket')
        path=Path(ticket['path'])
        require(path.is_absolute() and path.parent==Path('/tmp') and path.name.startswith('mig05b-lab-') and '..' not in path.parts,'lab_namespace_denied')
        with SafeRoot(path,private=True) as root:
            record=root.read('session.json');require(record and record[1]['mode']==0o600,'lab_marker_missing_or_unsafe')
            marker=json.loads(record[0]);require(marker.get('kind')=='persistent-synthetic-lab-v1' and marker.get('identity')==root.identity,'lab_identity_mismatch')
            cls.verify_marker(marker,ticket['token'])
        obj=cls.__new__(cls);obj.container=path;obj.token=ticket['token'];obj.session_id=marker['session_id'];obj.session_identity=marker['identity']
        obj.limits=StreamLimits(**marker['limits']);obj.limits.validate();obj.fault=lambda phase,name:None
        obj.home=path/'home with spaces';obj.home.mkdir(mode=0o700,exist_ok=True)
        obj.root=obj.home/'.local/share/nvim-bootstrap/lab-tools';obj.state=obj.home/'.local/state/nvim-bootstrap/lab-installs'
        with SafeRoot(obj.root,create=True,private=True):pass
        obj.env={'HOME':str(obj.home),'XDG_CONFIG_HOME':str(obj.home/'.config'),'XDG_DATA_HOME':str(obj.home/'.local/share'),
            'XDG_STATE_HOME':str(obj.home/'.local/state'),'XDG_CACHE_HOME':str(obj.home/'.cache'),'PATH':'/nonexistent'}
        release=path/'os-release'
        with SafeRoot(path,private=True) as root:
            if root.read('os-release') is None:root.write('os-release',b'ID=linuxmint\nVERSION_ID=22.3\n',0o600,None)
        obj.diagnostic=collect_preflight({'id':'linuxmint','approved_releases':['22.3']},obj.env,release,'x86_64','linux')
        obj.live=True;return obj

    @staticmethod
    def verify_marker(marker,token):
        require(set(marker)=={'kind','session_id','identity','ticket_sha256','limits','signature'},'invalid_lab_marker_schema')
        require(hmac.compare_digest(marker['ticket_sha256'],sha(token.encode())),'lab_ticket_mismatch')
        payload=dict(marker);signature=payload.pop('signature')
        require(hmac.compare_digest(signature,hmac.new(token.encode(),canonical(payload),hashlib.sha256).hexdigest()),'lab_marker_integrity')

    def ticket(self):return {'path':str(self.container),'token':self.token}
    def __enter__(self):return self
    def __exit__(self,*args):self.live=False
    def session_guard(self):
        expected_home=self.container/'home with spaces'
        require(self.home==expected_home and self.root==expected_home/'.local/share/nvim-bootstrap/lab-tools' and self.state==expected_home/'.local/state/nvim-bootstrap/lab-installs','lab_managed_path_changed')
        require(self.container.parent==Path('/tmp') and self.container.name.startswith('mig05b-lab-'),'lab_namespace_denied')
        with SafeRoot(self.container,private=True) as root:
            record=root.read('session.json');require(record and record[1]['mode']==0o600,'unsafe_lab_marker')
            marker=json.loads(record[0]);require(marker.get('kind')=='persistent-synthetic-lab-v1','foreign_lab_marker')
            require(marker['identity']==root.identity==self.session_identity and marker['session_id']==self.session_id and marker['limits']==asdict(self.limits),'lab_identity_or_limits_changed')
            self.verify_marker(marker,self.token)
    def guard(self,spec,authorized):self.session_guard();super().guard(spec,authorized)
    def cleanup(self):
        self.session_guard();require(shutil.rmtree.avoids_symlink_attacks,'safe_lab_cleanup_unavailable')
        shutil.rmtree(self.container);self.live=False
    def load(self,store):
        registry=store.load()
        if registry is None:return {**self.empty_state(),'session_id':self.session_id}
        require(registry.get('kind')=='lab-artifact-registry-v1' and registry.get('session_id')==self.session_id,'foreign_stream_registry')
        require(all(isinstance(registry.get(key),dict) for key in ['owners','runs','activations']),'invalid_stream_registry')
        require(all(run.get('engine')=='stream-v1' for run in registry['runs'].values()),'incompatible_install_engine')
        return registry
    def install(self,*args,**kwargs):raise ValueError('persistent_lab_requires_install_file')

    def validate_tree(self,root,path,run,partial=False):
        if path==run['destination']:
            with root.parent(path) as (fd,leaf):
                info=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
            require(stat.S_ISDIR(info.st_mode) and {'device':info.st_dev,'inode':info.st_ino}==run.get('publication_identity'),'foreign_publication_identity')
        actual=stream_inventory(root,path,self.limits,run.get('public_files'));expected=run['tree']
        if partial:
            require(set(actual['files'])<=set(expected['files']) and set(actual['directories'])<=set(expected['directories']) and set(actual['links'])<=set(expected['links']),'stream_staging_conflict')
            require(all(value==expected['files'][name] for name,value in actual['files'].items()) and all(value==expected['links'][name] for name,value in actual['links'].items()),'stream_staging_conflict')
        else:require(actual==expected,'stream_installation_conflict')
        return actual

    def check_partial(self,root,path,run,prepared):
        actual=stream_inventory(root,path,self.limits,run.get('public_files'));expected=run['tree']
        require(set(actual['files'])<=set(expected['files']) and set(actual['directories'])<=set(expected['directories']) and set(actual['links'])<=set(expected['links']),'stream_staging_conflict')
        for name,value in actual['files'].items():
            if value==expected['files'][name]:continue
            pending=run.get('pending')
            require(name==pending and name.startswith('payload/') and prepared.prefix_matches(name[8:],value),'stream_pending_prefix_conflict')
        require(all(value==expected['links'][name] for name,value in actual['links'].items()),'stream_staging_link_conflict')

    def finish_move(self,target,run,prepared):
        move=run.get('move')
        if not move:return
        src=self.present(target,move['source']);dst=self.present(target,move['quarantine'])
        require(src!=dst,'ambiguous_staging_move')
        if src:
            self.check_partial(target,move['source'],run,prepared)
            publish_no_replace(target,move['source'],move['quarantine'])
        else:self.check_partial(target,move['quarantine'],run,prepared)
        run['quarantines'].append(move['quarantine']);run['stage']=move['next'];run['pending']=None;run.pop('move')

    def install_file(self,spec,source=None,authorized=False,approved_links=None):
        self.guard(spec,authorized);approved_links={} if approved_links is None else approved_links
        policy_sha=sha(canonical(approved_links));key=self.key(spec);destination=self.destination(spec);spec_sha=sha(canonical(spec.summary()))
        if source is not None:
            require(isinstance(source,str) and source.startswith('inputs/'),'lab_input_source_required');relative_parts(source)
            with SafeRoot(self.root,private=True) as target:
                with verified_reader(target,source,spec,self.limits):pass
        with SafeRoot(self.root,private=True) as target,SafeRoot(self.state,create=True,private=True) as storage:
            store=StateStore(storage)
            with store.lock():
                registry=self.load(store);owner={'owner':spec.owner,'method':spec.method}
                require(registry['owners'].get(spec.id,owner)==owner,'destination_ownership_conflict')
                run=registry['runs'].get(key)
                if run:require(run['spec_sha256']==spec_sha and run['policy_sha256']==policy_sha and run['phase']!='recovered','stream_installation_plan_conflict')
                if self.present(target,destination):
                    require(run is not None,'foreign_existing_destination');self.validate_tree(target,destination,run)
                    if run['phase']!='published':run['phase']='published';store.save(registry);return {'status':'resumed','effects':['journal_checkpoint']}
                    return {'status':'satisfied','effects':[]}
                require(run is None or run['phase']!='published','published_installation_missing')
                cache='artifacts/'+spec.sha256+'.bin'
                if not self.present(target,cache):
                    require(source is not None,'verified_cache_missing')
                    with verified_reader(target,source,spec,self.limits) as incoming:
                        write_new(target,cache,incoming,{'sha256':spec.sha256,'size':spec.size,'mode':0o600},self.limits)
                else:
                    with verified_reader(target,cache,spec,self.limits):pass
                self.fault('after_cache',spec.id)
                with PreparedArchive(target,cache,spec,self.limits,approved_links) as prepared:
                    bundle={'spec':spec.summary(),'engine':'stream-v1','archive':prepared.manifest}
                    regular=prepared.stage_members();receipt=canonical(bundle)+b'\n'
                    files={'payload/'+name:record for name,record in regular.items()};files['receipt.json']=fingerprint(receipt,0o600)
                    links={'payload/'+name:{'kind':'symlink','target':link['target']} for name,link in prepared.links.items() if link['kind']=='symlink'}
                    tree={'files':files,'directories':sorted(['payload']+['payload/'+name for name in prepared.directories]),'links':links}
                    if run is None:
                        run={'engine':'stream-v1','phase':'preparing','spec_sha256':spec_sha,'policy_sha256':policy_sha,'stage':'staging/'+uuid.uuid4().hex,
                            'destination':destination,'tree':tree,'receipt_sha256':sha(receipt),'quarantines':[],'pending':None}
                        if prepared.public_files:run['public_files']={'payload/'+n:v for n,v in prepared.public_files.items()}
                        registry['owners'][spec.id]=owner;registry['runs'][key]=run;store.save(registry)
                    else:
                        require(run['tree']==tree and run['receipt_sha256']==sha(receipt),'stream_manifest_changed')
                        if run.get('move'):self.finish_move(target,run,prepared);store.save(registry)
                        if self.present(target,run['stage']):
                            self.check_partial(target,run['stage'],run,prepared)
                            run['move']={'source':run['stage'],'quarantine':'quarantine/'+uuid.uuid4().hex,'next':'staging/'+uuid.uuid4().hex};store.save(registry)
                            self.finish_move(target,run,prepared);store.save(registry)
                    stage=run['stage']
                    with target.parent(stage+'/payload/.placeholder',create=True):pass
                    for directory in prepared.directories:
                        with target.parent(stage+'/payload/'+directory+'/.placeholder',create=True):pass
                    for name in sorted(regular):
                        run['pending']='payload/'+name;store.save(registry)
                        prepared.write_member(name,stage,self.fault)
                        run['pending']=None;store.save(registry)
                    for name,link in sorted(links.items()):
                        with target.parent(stage+'/'+name,create=True) as (fd,leaf):os.symlink(link['target'],leaf,dir_fd=fd);os.fsync(fd)
                    target.write(stage+'/receipt.json',receipt,0o600,None)
                    self.validate_tree(target,stage,run)
                    with target.parent(stage) as (fd,leaf):info=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
                    run['publication_identity']={'device':info.st_dev,'inode':info.st_ino};run['phase']='publishing';store.save(registry)
                    self.fault('before_publish',spec.id);publish_no_replace(target,stage,destination);self.fault('after_publish',spec.id)
                    self.validate_tree(target,destination,run);run['phase']='published';store.save(registry)
                    return {'status':'installed','scope':'persistent synthetic lab','version':spec.version}
