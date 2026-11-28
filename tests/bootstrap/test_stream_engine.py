"""MIG-05B: Python fixtures only; no Neovim, JVM, Kitty, font tools or payload execution."""
import copy
from dataclasses import replace
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import tarfile
import tracemalloc
import unittest
import uuid
from unittest import mock
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bootstrap'))
from lib.artifacts import ArtifactError,resolve_artifact
from lib.filesystem import SafeRoot,LIMIT
from lib.install_fixtures import fixture
from lib.manifest import load_bundle,validate_dependency
from lib.state import StateStore,canonical
from lib.streams import StreamLimits,file_fingerprint,verified_reader
from lib.stream_archives import PreparedArchive
from lib.stream_sessions import PersistentLab
from test_assets_e2e import snapshot

DEFAULT=[{'name':'bin/demo','kind':'file','data':b'synthetic fixture only','mode':0o755}]
def member(name,kind='file',target=None,data=b'synthetic',mode=0o755):
    result={'name':name,'kind':kind,'data':data,'mode':mode}
    if target is not None:
        result['target']=target
        if kind=='link':result['data']=target.encode()
    return result

def put(lab,format='tar.gz',members=None,version='1.0.0'):
    entry,spec,data=fixture(version,format,members)
    relative='inputs/'+uuid.uuid4().hex
    with SafeRoot(lab.root) as root:root.write(relative,data,0o600,None,create_parents=True)
    return entry,spec,relative

def resolve(entry):return resolve_artifact(entry,entry['version'],approved_sources={'local-source://laboratory'},synthetic=True)

class StreamTests(unittest.TestCase):
    def setUp(self):self.lab=PersistentLab.create();self.addCleanup(self.lab.cleanup)
    def install(self,spec,source,links=None):return self.lab.install_file(spec,source,authorized=True,approved_links=links)

    def test_four_formats_and_reopened_idempotence(self):
        for n,format in enumerate(['tar','tar.gz','tar.xz','zip']):
            with self.subTest(format=format):
                _,spec,source=put(self.lab,format,version='1.0.'+str(n));self.assertEqual(self.install(spec,source)['status'],'installed');self.lab.verify(spec)
                reopened=PersistentLab.reopen(self.lab.ticket());before=snapshot(self.lab.home)
                self.assertEqual(reopened.install_file(spec,source,authorized=True)['status'],'satisfied');self.assertEqual(before,snapshot(self.lab.home))

    def test_no_path_read_bytes_or_subprocess_in_streaming_install(self):
        _,spec,source=put(self.lab)
        with mock.patch.object(Path,'read_bytes',side_effect=AssertionError('unbounded_file_read')),mock.patch('subprocess.run',side_effect=AssertionError('unexpected_process')):
            self.assertEqual(self.install(spec,source)['status'],'installed')

    def test_sha_size_and_truncated_sources(self):
        _,spec,source=put(self.lab)
        before=snapshot(self.lab.home)
        for changed in [replace(spec,sha256='0'*64),replace(spec,size=spec.size+1)]:
            with self.assertRaises(ValueError):self.install(changed,source)
        self.assertEqual(before,snapshot(self.lab.home))
        path=self.lab.root/source;data=path.read_bytes()[:-10];path.write_bytes(data)
        changed=replace(spec,size=len(data),sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaises((ValueError,EOFError,OSError)):self.install(changed,source)
        self.assertFalse((self.lab.root/self.lab.destination(spec)).exists())

    def test_reject_escapes_special_files_and_unreviewed_links(self):
        for item in [member('../escape'),member('/absolute'),member('bad',kind='fifo'),member('bad',kind='link',target='bin/demo')]:
            _,spec,source=put(self.lab,members=DEFAULT+[item])
            with self.assertRaises((ValueError,tarfile.TarError)):self.install(spec,source)
            self.assertFalse((self.lab.root/self.lab.destination(spec)).exists())

    def test_relative_file_symlink_tar_and_zip(self):
        for n,format in enumerate(['tar.gz','zip']):
            _,spec,source=put(self.lab,format,members=DEFAULT+[member('bin/alias','link','demo')],version='1.1.'+str(n))
            links={'bin/alias':{'kind':'symlink','target':'demo'}}
            self.install(spec,source,links);payload=self.lab.root/self.lab.destination(spec)/'payload'
            self.assertTrue((payload/'bin/alias').is_symlink());self.assertEqual((payload/'bin/alias').read_bytes(),b'synthetic fixture only');self.lab.verify(spec)

    def test_directory_alias_with_posix_dotdot_resolution(self):
        members=DEFAULT+[member('deep/sub/file'),member('alias','link','deep/sub'),member('ref','link','alias/../../bin/demo')]
        _,spec,source=put(self.lab,members=members)
        links={'alias':{'kind':'symlink','target':'deep/sub'},'ref':{'kind':'symlink','target':'alias/../../bin/demo'}}
        self.install(spec,source,links);payload=self.lab.root/self.lab.destination(spec)/'payload';self.assertEqual((payload/'ref').read_bytes(),b'synthetic fixture only')

    def test_approved_links_still_reject_escapes_cycles_and_dangling(self):
        cases=[([member('x','link','../../outside')],{'x':{'kind':'symlink','target':'../../outside'}}),
            ([member('x','link','missing')],{'x':{'kind':'symlink','target':'missing'}}),
            ([member('x','link','y'),member('y','link','x')],{'x':{'kind':'symlink','target':'y'},'y':{'kind':'symlink','target':'x'}}),
            ([member('bin/back','link','..')],{'bin/back':{'kind':'symlink','target':'..'}})]
        for members,links in cases:
            _,spec,source=put(self.lab,members=DEFAULT+members)
            with self.assertRaises(ValueError):self.install(spec,source,links)
            self.assertFalse((self.lab.root/self.lab.destination(spec)).exists())

    def test_link_parent_write_and_policy_target_changes_blocked(self):
        _,spec,source=put(self.lab,members=DEFAULT+[member('alias','link','bin'),member('alias/new')])
        with self.assertRaises(ValueError):self.install(spec,source,{'alias':{'kind':'symlink','target':'bin'}})
        _,spec,source=put(self.lab,members=DEFAULT+[member('bin/alias','link','demo')])
        with self.assertRaises(ValueError):self.install(spec,source,{'bin/alias':{'kind':'symlink','target':'other'}})

    def test_hardlinks_are_verified_copies_not_shared_inodes(self):
        _,spec,source=put(self.lab,members=DEFAULT+[member('bin/copy','hardlink','bin/demo')])
        self.install(spec,source,{'bin/copy':{'kind':'hardlink','target':'bin/demo'}})
        payload=self.lab.root/self.lab.destination(spec)/'payload';original=payload/'bin/demo';copy=payload/'bin/copy'
        self.assertEqual(original.read_bytes(),copy.read_bytes());self.assertNotEqual(original.stat().st_ino,copy.stat().st_ino);self.assertEqual(copy.stat().st_nlink,1)
        self.lab.verify(spec)

    def test_limits_and_hardlink_amplification(self):
        _,spec,source=put(self.lab,members=[member('bin/demo',data=b'x'*1000),member('bin/copy','hardlink','bin/demo'),member('bin/copy2','hardlink','bin/demo')])
        links={name:{'kind':'hardlink','target':'bin/demo'} for name in ['bin/copy','bin/copy2']}
        limits=StreamLimits(total_bytes=1500,file_bytes=1500)
        with SafeRoot(self.lab.root) as root:
            with self.assertRaises(ValueError):
                with PreparedArchive(root,source,spec,limits,links):pass
        for limits in [StreamLimits(archive_bytes=1),StreamLimits(file_bytes=1),StreamLimits(members=1),StreamLimits(container_bytes=1),StreamLimits(metadata_bytes=64)]:
            with SafeRoot(self.lab.root) as root:
                with self.assertRaises(ValueError):
                    with PreparedArchive(root,source,spec,limits,links):pass

    def test_implicit_directory_budget_checked_before_extraction(self):
        members=DEFAULT+[member('dir'+str(n)+'/sub/file') for n in range(20)]
        _,spec,source=put(self.lab,'tar',members=members)
        with SafeRoot(self.lab.root) as root:
            with self.assertRaisesRegex(ValueError,'stream_node_limit'):
                with PreparedArchive(root,source,spec,StreamLimits(members=32)):pass
        self.assertFalse((self.lab.root/'staging').exists())

    def test_symlinked_input_and_cache_corruption_are_not_followed(self):
        _,spec,source=put(self.lab);outside=self.lab.home/'outside';outside.write_bytes(b'outside fixture')
        original=self.lab.root/source;original.unlink();original.symlink_to(outside)
        with self.assertRaises((OSError,ValueError)):self.install(spec,source)
        self.assertEqual(outside.read_bytes(),b'outside fixture')
        _,first,source=put(self.lab);self.install(first,source)
        entry,second,other=put(self.lab,version='1.1.0');cache=self.lab.root/'artifacts'/(first.sha256+'.bin');cache.write_bytes(b'corrupted cache')
        with self.assertRaises(ValueError):self.install(second,other)
        self.lab.verify(first)

    def test_changed_payload_or_link_preserved_by_recovery(self):
        _,spec,source=put(self.lab,members=DEFAULT+[member('bin/alias','link','demo')]);links={'bin/alias':{'kind':'symlink','target':'demo'}}
        self.install(spec,source,links);payload=self.lab.root/self.lab.destination(spec)/'payload';alias=payload/'bin/alias';alias.unlink();alias.symlink_to('../../outside')
        result=self.lab.recover_installation(spec,authorized=True);self.assertEqual(result['status'],'conflict');self.assertEqual(os.readlink(alias),'../../outside')

    def test_foreign_identical_directory_cannot_be_adopted(self):
        _,spec,source=put(self.lab)
        class Stop(BaseException):pass
        def fault(phase,name):
            if phase=='before_publish':raise Stop()
        self.lab.fault=fault
        with self.assertRaises(Stop):self.install(spec,source)
        stage=next((self.lab.root/'staging').iterdir());destination=self.lab.root/self.lab.destination(spec);destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copytree(stage,destination,symlinks=True);self.lab.fault=lambda phase,name:None
        with self.assertRaisesRegex(ValueError,'foreign_publication_identity'):self.install(spec,source)
        self.assertTrue(stage.exists());self.assertTrue(destination.exists())

    def test_large_artifact_has_bounded_python_memory(self):
        free=shutil.disk_usage(self.lab.container).free
        if free<180*1024**2:self.skipTest('Insufficient disposable disk for >32 MiB fixture')
        limits=StreamLimits(archive_bytes=64*1024**2,container_bytes=64*1024**2,total_bytes=64*1024**2,file_bytes=64*1024**2)
        lab=PersistentLab.create(limits);self.addCleanup(lab.cleanup)
        path=lab.root/'inputs/large.tar';path.parent.mkdir()
        class Repeated:
            def read(self,size):return b'Q'*size
        length=LIMIT+1024**2
        with tarfile.open(path,'w') as archive:
            info=tarfile.TarInfo('bin/demo');info.size=length;info.mode=0o755;archive.addfile(info,Repeated())
        entry,_,_=fixture(format='tar')
        with SafeRoot(lab.root) as root:record=file_fingerprint(root,'inputs/large.tar',64*1024**2)
        entry['artifact']['size']=record['size'];entry['integrity']['value']=record['sha256'];spec=resolve(entry)
        tracemalloc.start()
        try:
            result=lab.install_file(spec,'inputs/large.tar',authorized=True);_,peak=tracemalloc.get_traced_memory()
        finally:tracemalloc.stop()
        self.assertEqual(result['status'],'installed');self.assertLess(peak,12*1024**2)
        print(json.dumps({'scenario':'large-stream','artifact_bytes':spec.size,'payload_bytes':length,'python_peak_bytes':peak}))
        self.assertEqual((lab.root/lab.destination(spec)/'payload/bin/demo').stat().st_size,length)

class ProcessTests(unittest.TestCase):
    def setUp(self):self.lab=PersistentLab.create();self.addCleanup(self.lab.cleanup)
    def invoke(self,entry,action='install',source=None,kill=None,links=None,expected=0):
        job={'ticket':self.lab.ticket(),'entry':entry,'action':action,'authorized':True,'source':source,'kill_phase':kill,'links':links}
        env={**self.lab.env,'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','LC_ALL':'C.UTF-8'}
        result=subprocess.run(['/usr/bin/python3','-I','-B',str(ROOT/'bootstrap/stream_lab.py')],input=json.dumps(job),text=True,capture_output=True,env=env,cwd=self.lab.home,timeout=40)
        self.assertEqual(result.returncode,expected,result.stdout+result.stderr)
        return json.loads(result.stdout) if result.stdout else None

    def test_independent_process_install_activate_rollback_recover(self):
        a,first,source=put(self.lab);b,second,other=put(self.lab,version='1.1.0')
        self.invoke(a,source=source);self.invoke(a,'activate');self.invoke(b,source=other);self.invoke(b,'activate');self.invoke(b,'verify')
        self.assertEqual(self.invoke(b,'rollback')['receipt']['status'],'recovered');self.assertEqual(self.invoke(b,'recover')['receipt']['status'],'recovered');self.invoke(a,'verify')

    def test_real_sigkill_during_member_copy_and_resume(self):
        entry,spec,source=put(self.lab,'tar',members=[member('bin/demo',data=b'P'*200000)])
        self.invoke(entry,source=source,kill='preparing_chunk',expected=-signal.SIGKILL)
        stage=next((self.lab.root/'staging').iterdir());partial=stage/'payload/bin/demo';self.assertEqual(partial.stat().st_size,65536)
        self.invoke(entry);self.invoke(entry,'verify')
        self.assertTrue(list((self.lab.root/'quarantine').iterdir()))
        self.assertEqual((self.lab.root/self.lab.destination(spec)/'payload/bin/demo').stat().st_size,200000)

    def test_kill_after_cache_then_resume_without_input(self):
        entry,spec,source=put(self.lab)
        self.invoke(entry,source=source,kill='after_cache',expected=-signal.SIGKILL)
        cache=self.lab.root/'artifacts'/(spec.sha256+'.bin');self.assertEqual(cache.stat().st_nlink,1)
        self.invoke(entry);self.invoke(entry,'verify')

    def test_kill_after_publish_adopts_owned_inode_without_rewrite(self):
        entry,spec,source=put(self.lab)
        self.invoke(entry,source=source,kill='after_publish',expected=-signal.SIGKILL)
        file=self.lab.root/self.lab.destination(spec)/'payload/bin/demo';before=file.stat()
        self.assertEqual(self.invoke(entry)['receipt']['status'],'resumed')
        self.assertEqual((before.st_ino,before.st_mtime_ns),(file.stat().st_ino,file.stat().st_mtime_ns))

    def test_kill_before_activation_keeps_old_selection_and_resumes(self):
        a,first,source=put(self.lab);b,second,other=put(self.lab,version='1.1.0')
        self.invoke(a,source=source);self.invoke(a,'activate');self.invoke(b,source=other)
        pointer=self.lab.root/'selections/demo-tool.json';before=pointer.read_bytes()
        self.invoke(b,'activate',kill='before_activate',expected=-signal.SIGKILL);self.assertEqual(before,pointer.read_bytes())
        self.invoke(b,'activate');self.invoke(b,'rollback');self.assertEqual(before,pointer.read_bytes())

    def test_edited_partial_prefix_blocks_resume_and_preserves_data(self):
        entry,spec,source=put(self.lab,'tar',members=[member('bin/demo',data=b'P'*200000)])
        self.invoke(entry,source=source,kill='preparing_chunk',expected=-signal.SIGKILL)
        stage=next((self.lab.root/'staging').iterdir());file=stage/'payload/bin/demo';file.write_bytes(b'later user edit')
        self.invoke(entry,expected=2);self.assertEqual(file.read_bytes(),b'later user edit');self.assertFalse((self.lab.root/self.lab.destination(spec)).exists())

    def test_concurrent_writer_is_blocked(self):
        entry,spec,source=put(self.lab)
        with SafeRoot(self.lab.state,create=True,private=True) as storage:
            store=StateStore(storage)
            with store.lock():self.invoke(entry,source=source,expected=2)
        self.assertFalse((self.lab.root/self.lab.destination(spec)).exists())

    def test_invalid_ticket_roots_and_managed_paths(self):
        for ticket in [{'path':str(self.lab.container),'token':'0'*64},{'path':str(self.lab.home),'token':self.lab.token}]:
            with self.assertRaises(ValueError):PersistentLab.reopen(ticket)
        original=self.lab.state;self.lab.state=self.lab.home/'unapproved-state'
        entry,spec,source=put(self.lab)
        try:
            with self.assertRaisesRegex(ValueError,'lab_managed_path_changed'):self.lab.install_file(spec,source,authorized=True)
        finally:self.lab.state=original

    def test_marker_configuration_tampering_is_detected(self):
        path=self.lab.container/'session.json';before=path.read_bytes();value=json.loads(before)
        value['limits']['file_bytes']+=1;path.write_bytes(canonical(value))
        try:
            with self.assertRaisesRegex(ValueError,'lab_marker_integrity'):PersistentLab.reopen(self.lab.ticket())
        finally:path.write_bytes(before)

    def test_registry_transplant_between_sessions_rejected(self):
        entry,spec,source=put(self.lab);self.lab.install_file(spec,source,authorized=True)
        other=PersistentLab.create();self.addCleanup(other.cleanup);other.state.mkdir(parents=True,mode=0o700)
        path=other.state/'state.json';path.write_bytes((self.lab.state/'state.json').read_bytes());path.chmod(0o600)
        with self.assertRaisesRegex(ValueError,'foreign_stream_registry'):other.verify(spec)

class ContractTests(unittest.TestCase):
    def test_all_four_metadata_pinned_but_not_installable(self):
        bundle=load_bundle(ROOT);entries={e['id']:e for e in bundle['dependencies']}
        for id in ['kitty','neovim','plemoljp-console-nf','kotlin-lsp']:
            entry=entries[id];self.assertFalse(entry['resolved']);self.assertEqual(entry['integrity']['kind'],'sha256')
            self.assertEqual(entry['package_contract']['review_state'],'pending-bundle-verification')
        kotlin=entries['kotlin-lsp'];self.assertEqual(kotlin['version'],'271.2085.0');self.assertFalse(kotlin['depends_on'])
        self.assertEqual(kotlin['runtime_requirements']['bundled_runtime']['observed_java_version'],'25.0.4.1')
        self.assertEqual(kotlin['artifact']['size'],373436172)

    def test_kotlin_cdn_bound_to_project_and_exact_version(self):
        entry=copy.deepcopy(next(e for e in load_bundle(ROOT)['dependencies'] if e['id']=='kotlin-lsp'))
        for url in [entry['artifact']['url'].replace('271.2085.0/','999.0/'),entry['artifact']['url'].replace('download.jetbrains.com','unapproved.invalid'),entry['artifact']['url']+'?secret=synthetic']:
            changed=copy.deepcopy(entry);changed['artifact']['url']=url
            with self.assertRaises(ValueError):validate_dependency(changed)

    def test_contract_cannot_claim_ready_without_bundle_proof(self):
        entry=copy.deepcopy(next(e for e in load_bundle(ROOT)['dependencies'] if e['id']=='kitty'))
        premature=copy.deepcopy(entry);premature['resolved']=True;premature['unresolved']=[];premature['artifact']['license_status']='reviewed'
        with self.assertRaisesRegex(ValueError,'resolved_package_contract_pending'):validate_dependency(premature)
        entry['package_contract']['review_state']='ready'
        with self.assertRaises(ValueError):validate_dependency(entry)
        entry=copy.deepcopy(next(e for e in load_bundle(ROOT)['dependencies'] if e['id']=='kitty'));entry['package_contract']['command']='never-execute'
        with self.assertRaises(ValueError):validate_dependency(entry)

if __name__=='__main__':unittest.main()
