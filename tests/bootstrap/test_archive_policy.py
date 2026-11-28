"""MIG-05D: explicit transforms, pinned public CA, and synthetic lab recovery only."""
from dataclasses import replace
import copy
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import signal
import subprocess
import sys
import tarfile
import unittest
from unittest import mock
import uuid

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bootstrap'))
from lib.archive_policy import ArchivePolicy,PublicFile,PublicMemberRoot,parse_policy
from lib.artifacts import resolve_artifact
from lib.filesystem import SafeRoot,relative_parts
from lib.install_fixtures import fixture
from lib.stream_archives import PreparedArchive
from lib.stream_sessions import PersistentLab
from lib.streams import StreamLimits


def file(name,data=b'synthetic fixture',mode=0o644):
    return {'name':name,'kind':'file','data':data,'mode':mode}


def ca_policy(data=b'synthetic public CA fixture',**kwargs):
    return ArchivePolicy(public_files=(PublicFile('lib/cacert.pem',len(data),hashlib.sha256(data).hexdigest()),),**kwargs)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.lab=PersistentLab.create();self.addCleanup(self.lab.cleanup)

    def put(self,members=None,format='tar.gz',policy=None,required=('bin/demo',),version='1.0.0'):
        entry,_,data=fixture(version=version,format=format,members=members)
        entry['artifact']['required_files']=list(required)
        if policy is not None:entry['archive_policy']=policy.summary()
        spec=resolve_artifact(entry,entry['version'],approved_sources={'local-source://laboratory'},synthetic=True)
        name='inputs/'+uuid.uuid4().hex
        with SafeRoot(self.lab.root) as root:root.write(name,data,0o600,None,create_parents=True)
        return entry,spec,name

    def plan(self,spec,name,links=None,limits=StreamLimits()):
        with SafeRoot(self.lab.root) as root,PreparedArchive(root,name,spec,limits,links) as p:
            return copy.deepcopy(p.manifest)

    def test_defaults_keep_global_paths_and_old_spec_summary(self):
        self.assertEqual(ArchivePolicy().xz_memory_bytes,64*1024**2)
        _,spec,name=self.put()
        self.assertNotIn('archive_policy',spec.summary())
        self.assertNotIn('archive_policy',self.plan(spec,name))
        with self.assertRaises(ValueError):relative_parts('lib/cacert.pem')

    def test_policy_roundtrip_and_immutable_pins(self):
        p=ca_policy(strip_prefix='bundle',equivalent_directories=True)
        self.assertEqual(parse_policy(json.loads(json.dumps(p.summary()))),p)
        with self.assertRaises(Exception):p.xz_memory_bytes=2**40

    def test_policy_schema_types_and_memory_ceiling(self):
        for field,value in [('xz_memory_bytes',True),('xz_memory_bytes',128*1024**2+1),('xz_memory_bytes',0),('strip_prefix','../bad'),('strip_prefix','a/b'),('strip_prefix','x'*256),('equivalent_directories',1),('public_files',{})]:
            changed=ArchivePolicy().summary();changed[field]=value
            with self.subTest(field=field,value=value),self.assertRaises(ValueError):parse_policy(changed)
        changed=ArchivePolicy().summary();changed['command']='forbidden'
        with self.assertRaises(ValueError):parse_policy(changed)

    def test_public_pin_rejects_other_names_modes_and_digests(self):
        for pin in [PublicFile('id_rsa',1,'0'*64),PublicFile('lib/private.pem',1,'0'*64),PublicFile('lib/cacert.pem',1,'0'*64,0o755),PublicFile('lib/cacert.pem',2**30,'0'*64),PublicFile('lib/cacert.pem',1,'invalid')]:
            with self.assertRaises(ValueError):ArchivePolicy(public_files=(pin,)).validate()

    def test_explicit_prefix_four_formats(self):
        for fmt in ('tar','tar.gz','tar.xz','zip'):
            _,spec,name=self.put([file('bundle/bin/demo')],fmt,ArchivePolicy(strip_prefix='bundle'))
            with self.subTest(format=fmt):self.assertEqual(set(self.plan(spec,name)['files']),{'bin/demo'})

    def test_prefix_mixed_roots_and_traversal_rejected(self):
        for bad in ('other/file','bundle-other/file','bundle/../escape','/bundle/file','bundle/a/../../escape'):
            _,spec,name=self.put([file('bundle/bin/demo'),file(bad)],policy=ArchivePolicy(strip_prefix='bundle'))
            with self.subTest(path=bad),self.assertRaises(ValueError):self.plan(spec,name)

    def test_prefix_root_must_be_directory(self):
        _,spec,name=self.put([file('bundle'),file('bundle/bin/demo')],policy=ArchivePolicy(strip_prefix='bundle'))
        with self.assertRaisesRegex(ValueError,'stream_prefix_root_type'):self.plan(spec,name)

    def test_equivalent_directory_headers_only_with_opt_in(self):
        items=[{'name':'bundle','kind':'dir','mode':0o755},{'name':'bundle','kind':'dir','mode':0o755},file('bundle/bin/demo')]
        _,spec,name=self.put(items,policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
        self.assertEqual(self.plan(spec,name)['directory_repeats'],1)
        with self.assertRaisesRegex(ValueError,'stream_duplicate_member'):self.plan(replace(spec,archive_policy=ArchivePolicy(strip_prefix='bundle')),name)

    def test_repeated_directory_permission_or_spelling_changes_rejected(self):
        for repeated in ({'name':'bundle','kind':'dir','mode':0o700},{'name':'./bundle','kind':'dir','mode':0o755}):
            items=[{'name':'bundle','kind':'dir','mode':0o755},repeated,file('bundle/bin/demo')]
            _,spec,name=self.put(items,policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
            with self.assertRaisesRegex(ValueError,'stream_duplicate_member'):self.plan(spec,name)

    def test_repeated_directory_owner_and_pax_changes_rejected(self):
        for attr,value in [('uid',42),('gid',42),('uname','changed'),('gname','changed'),('pax_headers',{'comment':'changed'})]:
            _,spec,name=self.put([file('bundle/bin/demo')],format='tar',policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
            out=io.BytesIO()
            with tarfile.open(fileobj=out,mode='w',format=tarfile.PAX_FORMAT) as t:
                for n in range(2):
                    m=tarfile.TarInfo('bundle');m.type=tarfile.DIRTYPE;m.mode=0o755
                    if n:setattr(m,attr,value)
                    t.addfile(m)
            data=out.getvalue();path=self.lab.root/name;path.write_bytes(data)
            spec=replace(spec,size=len(data),sha256=hashlib.sha256(data).hexdigest())
            with self.subTest(attribute=attr),self.assertRaisesRegex(ValueError,'stream_duplicate_member'):self.plan(spec,name)

    def test_regular_duplicates_identical_or_changed_always_rejected(self):
        for data in (b'one',b'two'):
            _,spec,name=self.put([file('bin/demo',b'one'),file('bin/demo',data)],policy=ArchivePolicy(equivalent_directories=True))
            with self.assertRaisesRegex(ValueError,'stream_duplicate_member'):self.plan(spec,name)

    def test_type_collisions_remain_rejected(self):
        for items in ([file('bin/demo'),{'name':'bin/demo','kind':'dir'}],[{'name':'bin/demo','kind':'dir'},file('bin/demo')],[file('bin'),file('bin/demo')]):
            _,spec,name=self.put(items,policy=ArchivePolicy(equivalent_directories=True))
            with self.assertRaises(ValueError):self.plan(spec,name)

    def test_duplicate_headers_count_toward_member_budget(self):
        _,spec,name=self.put([{'name':'bundle','kind':'dir'}]*4+[file('bundle/bin/demo')],policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
        with self.assertRaisesRegex(ValueError,'stream_member_count'):self.plan(spec,name,limits=StreamLimits(members=3))

    def test_zip_directory_duplicates_not_enabled_by_tar_policy(self):
        with __import__('warnings').catch_warnings():
            __import__('warnings').simplefilter('ignore',UserWarning)
            _,spec,name=self.put([{'name':'bundle/','kind':'dir'},{'name':'bundle/','kind':'dir'},file('bundle/bin/demo')],format='zip',policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
        with self.assertRaisesRegex(ValueError,'stream_duplicate_member'):self.plan(spec,name)

    def test_symlinks_confined_after_prefix_and_exact_policy(self):
        members=[file('bundle/legal/java.base/LICENSE')]
        links={}
        for n in range(221):
            name='legal/module'+str(n)+'/LICENSE';target='../java.base/LICENSE'
            members.append({'name':'bundle/'+name,'kind':'link','target':target});links[name]={'kind':'symlink','target':target}
        _,spec,name=self.put(members,policy=ArchivePolicy(strip_prefix='bundle'),required=('legal/java.base/LICENSE',))
        self.assertEqual(len(self.plan(spec,name,links)['links']),221)
        with self.assertRaisesRegex(ValueError,'unreviewed_archive_links'):self.plan(spec,name,{})

    def test_prefix_links_escape_cycle_dangling_and_parent_writes_rejected(self):
        for target in ('../../outside','missing','alias'):
            _,spec,name=self.put([file('bundle/bin/demo'),{'name':'bundle/alias','kind':'link','target':target}],policy=ArchivePolicy(strip_prefix='bundle'))
            with self.assertRaises(ValueError):self.plan(spec,name,{'alias':{'kind':'symlink','target':target}})
        _,spec,name=self.put([file('bundle/bin/demo'),{'name':'bundle/alias','kind':'link','target':'bin'},file('bundle/alias/new')],policy=ArchivePolicy(strip_prefix='bundle'))
        with self.assertRaises(ValueError):self.plan(spec,name,{'alias':{'kind':'symlink','target':'bin'}})

    def test_hardlink_root_relative_target_transformed_and_verified(self):
        _,spec,name=self.put([file('bundle/bin/demo'),{'name':'bundle/bin/copy','kind':'hardlink','target':'bundle/bin/demo'}],policy=ArchivePolicy(strip_prefix='bundle'))
        plan=self.plan(spec,name,{'bin/copy':{'kind':'hardlink','target':'bin/demo'}})
        self.assertEqual(plan['links']['bin/copy']['resolved'],'bin/demo')
        with self.assertRaises(ValueError):self.plan(spec,name,{'bin/copy':{'kind':'hardlink','target':'bundle/bin/demo'}})
        self.lab.install_file(spec,name,authorized=True,approved_links={'bin/copy':{'kind':'hardlink','target':'bin/demo'}})
        self.lab.verify(spec)
        payload=self.lab.root/self.lab.destination(spec)/'payload'
        self.assertEqual((payload/'bin/copy').read_bytes(),(payload/'bin/demo').read_bytes())
        self.assertNotEqual((payload/'bin/copy').stat().st_ino,(payload/'bin/demo').stat().st_ino)

    def test_transformed_symlinks_synthetic_install_and_verify(self):
        _,spec,name=self.put([file('bundle/bin/demo'),{'name':'bundle/bin/alias','kind':'link','target':'demo'}],policy=ArchivePolicy(strip_prefix='bundle'))
        links={'bin/alias':{'kind':'symlink','target':'demo'}}
        self.lab.install_file(spec,name,authorized=True,approved_links=links);self.lab.verify(spec)
        link=self.lab.root/self.lab.destination(spec)/'payload/bin/alias'
        self.assertTrue(link.is_symlink());self.assertEqual(os.readlink(link),'demo')

    def test_directory_with_payload_rejected(self):
        _,spec,name=self.put(format='tar',policy=ArchivePolicy(equivalent_directories=True))
        out=io.BytesIO()
        with tarfile.open(fileobj=out,mode='w') as t:
            m=tarfile.TarInfo('bin');m.type=tarfile.DIRTYPE;m.size=3;t.addfile(m,io.BytesIO(b'bad'))
        data=out.getvalue();(self.lab.root/name).write_bytes(data);spec=replace(spec,size=len(data),sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaisesRegex(ValueError,'stream_nonregular_data'):self.plan(spec,name)

    def test_pinned_public_regular_file_only(self):
        data=b'synthetic public CA fixture'
        _,spec,name=self.put([file('bin/demo'),file('lib/cacert.pem',data)],policy=ca_policy(data))
        self.assertEqual(self.plan(spec,name)['files']['lib/cacert.pem'],ca_policy(data).pins()['lib/cacert.pem'])
        with self.assertRaises(ValueError):self.plan(replace(spec,archive_policy=None),name)
        with self.assertRaises(ValueError):relative_parts('lib/cacert.pem')

    def test_public_pin_hash_size_mode_and_presence_enforced(self):
        for items in ([file('bin/demo'),file('lib/cacert.pem',b'wrong')],[file('bin/demo'),file('lib/cacert.pem',b'synthetic public CA fixturE')],[file('bin/demo'),file('lib/cacert.pem',b'synthetic public CA fixture',0o755)],[file('bin/demo')]):
            _,spec,name=self.put(items,policy=ca_policy())
            with self.assertRaises(ValueError):self.plan(spec,name)

    def test_public_member_cannot_be_link_or_parent(self):
        for item in ({'name':'lib/cacert.pem','kind':'link','target':'../bin/demo'},{'name':'lib/cacert.pem','kind':'dir'},file('lib/cacert.pem/child')):
            _,spec,name=self.put([file('bin/demo'),item],policy=ca_policy())
            with self.assertRaises(ValueError):self.plan(spec,name,{'lib/cacert.pem':{'kind':'symlink','target':'../bin/demo'}} if item['kind']=='link' else None)

    def test_public_fd_wrapper_rejects_escapes_and_symlinked_parents(self):
        with SafeRoot(self.lab.root) as root:
            for name in ('../lib/cacert.pem','payload/.ssh/lib/cacert.pem','payload/lib/private.pem'):
                with self.assertRaises(ValueError):PublicMemberRoot(root,{name:ca_policy().pins()['lib/cacert.pem']})
            (self.lab.root/'payload').symlink_to('/tmp',target_is_directory=True)
            wrapped=PublicMemberRoot(root,{'payload/lib/cacert.pem':ca_policy().pins()['lib/cacert.pem']})
            with self.assertRaises(OSError):
                with wrapped.parent('payload/lib/cacert.pem',create=True):self.fail('followed symlink')

    def test_xz_memory_override_is_local_and_bounded(self):
        _,spec,name=self.put(format='tar')
        data=lzma.compress((self.lab.root/name).read_bytes(),filters=[{'id':lzma.FILTER_LZMA2,'dict_size':64*1024**2}])
        (self.lab.root/name).write_bytes(data)
        spec=replace(spec,format='tar.xz',size=len(data),sha256=hashlib.sha256(data).hexdigest())
        with self.assertRaises(lzma.LZMAError):self.plan(spec,name)
        self.assertIn('bin/demo',self.plan(replace(spec,archive_policy=ArchivePolicy(xz_memory_bytes=72*1024**2)),name)['files'])
        self.assertEqual(ArchivePolicy().xz_memory_bytes,64*1024**2)

    def test_resource_budgets_and_integrity_still_apply_with_policy(self):
        _,spec,name=self.put([file('bundle/bin/demo')],policy=ArchivePolicy(strip_prefix='bundle',equivalent_directories=True))
        for limits in (StreamLimits(container_bytes=1),StreamLimits(file_bytes=1),StreamLimits(total_bytes=1)):
            with self.assertRaises(ValueError):self.plan(spec,name,limits=limits)
        for altered in (replace(spec,sha256='0'*64),replace(spec,size=spec.size+1)):
            with self.assertRaises(ValueError):self.plan(altered,name)

    def test_synthetic_install_verify_idempotence_and_policy_conflict(self):
        data=b'synthetic public CA fixture';policy=ca_policy(data,strip_prefix='bundle',equivalent_directories=True)
        _,spec,name=self.put([{'name':'bundle','kind':'dir'},{'name':'bundle','kind':'dir'},file('bundle/bin/demo'),file('bundle/lib/cacert.pem',data)],policy=policy)
        self.assertEqual(self.lab.install_file(spec,name,authorized=True)['status'],'installed')
        self.lab.verify(spec)
        self.assertEqual(self.lab.install_file(spec,name,authorized=True),{'status':'satisfied','effects':[]})
        with self.assertRaisesRegex(ValueError,'stream_installation_plan_conflict'):
            self.lab.install_file(replace(spec,archive_policy=replace(policy,xz_memory_bytes=65*1024**2)),name,authorized=True)
        target=self.lab.root/self.lab.destination(spec)/'payload/lib/cacert.pem';target.write_bytes(b'local edit')
        with self.assertRaises(ValueError):self.lab.verify(spec)
        self.assertEqual(target.read_bytes(),b'local edit')

    def test_synthetic_partial_public_file_resume_in_another_process(self):
        import random
        data=random.Random(5).randbytes(180000);policy=ca_policy(data,strip_prefix='bundle')
        entry,spec,name=self.put([file('bundle/bin/demo',b''),file('bundle/lib/cacert.pem',data)],policy=policy)
        def request(kill=None):
            value={'ticket':self.lab.ticket(),'entry':entry,'action':'install','authorized':True,'source':name}
            if kill:value['kill_phase']=kill
            return subprocess.run(['/usr/bin/python3','-I','-B',str(ROOT/'bootstrap/stream_lab.py')],input=json.dumps(value),text=True,capture_output=True,env={**os.environ,**self.lab.env},timeout=60)
        killed=request('preparing_chunk');self.assertEqual(killed.returncode,-signal.SIGKILL)
        stage=next((self.lab.root/'staging').iterdir())
        self.assertEqual((stage/'payload/lib/cacert.pem').stat().st_size,65536)
        resumed=request();self.assertEqual(resumed.returncode,0,resumed.stdout)
        self.assertEqual(self.lab.install_file(spec,name,authorized=True)['status'],'satisfied');self.lab.verify(spec)

    def test_synthetic_public_file_rollback_and_recovery(self):
        data=b'synthetic public CA fixture';other=b'second public CA fixture'
        _,first,source=self.put([file('bin/demo'),file('lib/cacert.pem',data)],policy=ca_policy(data))
        _,second,next_source=self.put([file('bin/demo'),file('lib/cacert.pem',other)],policy=ca_policy(other),version='2.0.0')
        self.lab.install_file(first,source,authorized=True);self.lab.activate(first,authorized=True)
        self.lab.install_file(second,next_source,authorized=True);self.lab.activate(second,authorized=True)
        self.assertEqual(self.lab.rollback(second,authorized=True)['status'],'recovered')
        self.lab.verify(first)
        self.assertEqual(self.lab.recover_installation(second,authorized=True)['status'],'recovered')
        self.assertEqual(self.lab.recover_installation(second,authorized=True),{'status':'satisfied','effects':[]})

    def test_no_overwrite_and_no_payload_execution(self):
        _,spec,name=self.put([file('bundle/bin/demo')],policy=ArchivePolicy(strip_prefix='bundle'))
        with mock.patch('subprocess.Popen',side_effect=AssertionError('payload execution')),mock.patch('os.system',side_effect=AssertionError('shell execution')):
            self.plan(spec,name);self.lab.install_file(spec,name,authorized=True)
        other=PersistentLab.create();self.addCleanup(other.cleanup)
        destination=other.root/other.destination(spec);destination.mkdir(parents=True);(destination/'keep').write_text('existing')
        with SafeRoot(other.root) as root:root.write(name,(self.lab.root/name).read_bytes(),0o600,None,create_parents=True)
        with self.assertRaisesRegex(ValueError,'foreign_existing_destination'):other.install_file(spec,name,authorized=True)
        self.assertEqual((destination/'keep').read_text(),'existing')


if __name__=='__main__':unittest.main()
