"""MIG-05A synthetic archives and disposable installations; no real tool execution."""
import copy
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import unittest
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bootstrap'))
from lib.archives import ArchiveLimits,unpack
from lib.artifacts import ArtifactError,resolve_artifact,verify_blob,artifact_plan
from lib.filesystem import SafeRoot,sha
from lib.installations import InstallLab
from lib.install_fixtures import fixture
from lib.manifest import load_bundle
from lib.state import StateStore
from test_assets_e2e import snapshot

class Interrupted(BaseException):pass

def resolve(entry,version=None,**kwargs):
    return resolve_artifact(entry,entry['version'] if version is None else version,approved_sources={'local-source://laboratory'},synthetic=True,**kwargs)

def member(name,kind='file',data=b'fixture',mode=0o644):return {'name':name,'kind':kind,'data':data,'mode':mode}

class ArtifactTests(unittest.TestCase):
    def test_integrity_and_four_formats(self):
        for format in ['tar','tar.gz','tar.xz','zip']:
            with self.subTest(format=format):
                entry,spec,data=fixture(format=format);verify_blob(spec,data)
                self.assertEqual(unpack(spec,data)['files']['bin/demo']['mode'],0o755)

    def test_sha_size_and_truncation(self):
        _,spec,data=fixture()
        for changed,payload in [(replace(spec,sha256='0'*64),data),(spec,data[:-1]),(replace(spec,size=spec.size+1),data)]:
            with self.assertRaises(ArtifactError):unpack(changed,payload)
        _,spec,data=fixture(format='zip');data=data[:-12]
        with self.assertRaises(ArtifactError):unpack(replace(spec,size=len(data),sha256=sha(data)),data)

    def test_unknown_version_digest_architecture_and_source(self):
        entry,spec,data=fixture()
        for version in ['9.9.9','latest','1.*']:
            with self.assertRaises(ValueError):resolve(entry,version)
        with self.assertRaises(ValueError):resolve(entry,architecture='aarch64')
        changed=copy.deepcopy(entry);changed['integrity']={'kind':'unresolved','value':None};changed['resolved']=False;changed['unresolved']=['missing digest']
        with self.assertRaises(ValueError):resolve(changed)
        changed=copy.deepcopy(entry);changed['origin']='https://unapproved.invalid/tool';changed['artifact']['url']='https://unapproved.invalid/tool/releases/download/1.0.0/file.zip'
        with self.assertRaises(ValueError):resolve(changed)

    def test_absolute_traversal_windows_and_deep_paths(self):
        for name in ['/absolute','../escape','a/../../escape','C:\\escape','a\\..\\escape','a/'*34+'file']:
            for format in ['tar','zip']:
                with self.subTest(name=name,format=format):
                    _,spec,data=fixture(format=format,members=[member('bin/demo'),member(name)])
                    with self.assertRaises(ValueError):unpack(spec,data)

    def test_symlinks_hardlinks_and_special_files(self):
        for kind,formats in [('link',['tar','zip']),('hardlink',['tar']),('fifo',['tar','zip'])]:
            for format in formats:
                _,spec,data=fixture(format=format,members=[member('bin/demo'),member('malicious',kind)])
                with self.assertRaises(ValueError):unpack(spec,data)

    def test_duplicates_and_path_collisions(self):
        for members in [[member('bin/demo'),member('bin/demo')],[member('bin'),member('bin/demo')]]:
            _,spec,data=fixture(members=members)
            with self.assertRaises(ValueError):unpack(spec,data)

    def test_member_size_total_count_ratio_and_privileged_modes(self):
        _,spec,data=fixture()
        for limits in [ArchiveLimits(archive_bytes=1),ArchiveLimits(members=1),ArchiveLimits(file_bytes=2),ArchiveLimits(total_bytes=3,file_bytes=3),ArchiveLimits(container_bytes=100)]:
            with self.assertRaises(ValueError):unpack(spec,data,limits)
        _,spec,data=fixture(members=[member('bin/demo',data=b'0'*200000)])
        with self.assertRaises(ValueError):unpack(spec,data,ArchiveLimits(file_bytes=300000))
        _,spec,data=fixture(members=[member('bin/demo',mode=0o4755)])
        with self.assertRaises(ValueError):unpack(spec,data)

    def test_missing_content_and_sensitive_names(self):
        for members in [[member('other')],[member('bin/demo'),member('.ssh/id_rsa')]]:
            _,spec,data=fixture(members=members)
            with self.assertRaises(ValueError):unpack(spec,data)

    def test_authoritative_real_metadata_remains_blocked(self):
        bundle=load_bundle(ROOT);entries={e['id']:e for e in bundle['dependencies']}
        for id in ['kitty','neovim','plemoljp-console-nf','kotlin-lsp']:
            entry=entries[id];self.assertFalse(entry['resolved'])
            with self.assertRaises(ValueError):resolve_artifact(entry,entry['version'])
        for id in ['kitty','neovim','plemoljp-console-nf']:
            self.assertEqual(entries[id]['integrity']['kind'],'sha256');self.assertGreater(entries[id]['artifact']['size'],0)
        self.assertIsNotNone(entries['kotlin-lsp']['artifact']['url'])
        for item in artifact_plan(entries.values()):self.assertFalse(item['executable'])

class InstallationTests(unittest.TestCase):
    def test_versioned_install_verify_idempotence_and_spaces(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            self.assertIn(' ',str(lab.home));self.assertEqual(lab.install(spec,data,authorized=True)['status'],'installed')
            self.assertEqual(lab.verify(spec)['status'],'verified');before=(snapshot(lab.root),snapshot(lab.state))
            self.assertEqual(lab.install(spec,data,authorized=True)['status'],'satisfied')
            self.assertEqual(before,(snapshot(lab.root),snapshot(lab.state)))

    def test_missing_authorization_preflight_and_real_specs_write_nothing(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            before=snapshot(lab.home)
            with self.assertRaises(ValueError):lab.install(spec,data)
            with self.assertRaises(ValueError):lab.install(replace(spec,synthetic=False),data,authorized=True)
            lab.diagnostic['compatibility']['status']='unsupported'
            with self.assertRaises(ValueError):lab.install(spec,data,authorized=True)
            self.assertEqual(before,snapshot(lab.home))

    def test_bad_artifact_writes_no_cache_or_state(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            before=snapshot(lab.home)
            with self.assertRaises(ValueError):lab.install(spec,data[:-1],authorized=True)
            self.assertEqual(before,snapshot(lab.home))

    def test_interruption_during_preparation_quarantines_and_resumes(self):
        _,spec,data=fixture()
        def stop(phase,id):
            if phase=='preparing_file':raise Interrupted()
        with InstallLab(fault=stop) as lab:
            with self.assertRaises(Interrupted):lab.install(spec,data,authorized=True)
            stages=list((lab.root/'staging').iterdir());self.assertEqual(len(stages),1)
            lab.fault=lambda phase,id:None
            self.assertEqual(lab.install(spec,data,authorized=True)['status'],'installed');lab.verify(spec)
            self.assertTrue(list((lab.root/'quarantine').iterdir()))

    def test_interruption_after_publish_adopted_without_rewriting(self):
        _,spec,data=fixture()
        def stop(phase,id):
            if phase=='after_publish':raise Interrupted()
        with InstallLab(fault=stop) as lab:
            with self.assertRaises(Interrupted):lab.install(spec,data,authorized=True)
            payload=lab.root/lab.destination(spec)/'payload/bin/demo';info=payload.stat()
            lab.fault=lambda phase,id:None
            self.assertEqual(lab.install(spec,data,authorized=True)['status'],'resumed')
            self.assertEqual((info.st_ino,info.st_mtime_ns),(payload.stat().st_ino,payload.stat().st_mtime_ns))

    def test_failure_before_activate_resume_and_rollback(self):
        _,a,data=fixture();_,b,other=fixture('1.1.0')
        with InstallLab() as lab:
            lab.install(a,data,authorized=True);lab.activate(a,authorized=True);lab.install(b,other,authorized=True)
            before=(lab.root/'selections/demo-tool.json').read_bytes()
            def stop(phase,id):
                if phase=='before_activate':raise Interrupted()
            lab.fault=stop
            with self.assertRaises(Interrupted):lab.activate(b,authorized=True)
            self.assertEqual(before,(lab.root/'selections/demo-tool.json').read_bytes())
            lab.fault=lambda phase,id:None;lab.activate(b,authorized=True)
            self.assertEqual(lab.rollback(b,authorized=True)['status'],'recovered')
            self.assertEqual(before,(lab.root/'selections/demo-tool.json').read_bytes());lab.verify(a);lab.verify(b)

    def test_cancel_before_activation_preserves_previous_selection(self):
        _,a,data=fixture();_,b,other=fixture('1.1.0')
        with InstallLab() as lab:
            lab.install(a,data,authorized=True);lab.activate(a,authorized=True);lab.install(b,other,authorized=True)
            def stop(phase,id):
                if phase=='before_activate':raise Interrupted()
            lab.fault=stop
            with self.assertRaises(Interrupted):lab.activate(b,authorized=True)
            self.assertEqual(lab.rollback(b,authorized=True)['status'],'recovered')
            self.assertEqual(json.loads((lab.root/'selections/demo-tool.json').read_text())['version'],'1.0.0')

    def test_recovery_quarantines_only_owned_version(self):
        _,a,data=fixture();_,b,other=fixture('1.1.0')
        with InstallLab() as lab:
            lab.install(a,data,authorized=True);lab.install(b,other,authorized=True)
            foreign=lab.root/'unrelated.txt';foreign.write_bytes(b'foreign fixture')
            result=lab.recover_installation(b,authorized=True);self.assertEqual(result['status'],'recovered')
            self.assertTrue((lab.root/result['quarantine']).is_dir());lab.verify(a);self.assertEqual(foreign.read_bytes(),b'foreign fixture')

    def test_recovery_preserves_later_file_edits(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            lab.install(spec,data,authorized=True);file=lab.root/lab.destination(spec)/'payload/bin/demo';file.write_bytes(b'later user edit')
            self.assertEqual(lab.recover_installation(spec,authorized=True)['status'],'conflict');self.assertEqual(file.read_bytes(),b'later user edit')

    def test_later_selection_edit_blocks_rollback(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            lab.install(spec,data,authorized=True);lab.activate(spec,authorized=True)
            pointer=lab.root/'selections/demo-tool.json';pointer.write_bytes(b'foreign selection')
            self.assertEqual(lab.rollback(spec,authorized=True)['status'],'conflict');self.assertEqual(pointer.read_bytes(),b'foreign selection')

    def test_existing_destination_and_foreign_owner(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            destination=lab.root/lab.destination(spec);destination.mkdir(parents=True);sentinel=destination/'foreign';sentinel.write_bytes(b'keep')
            with self.assertRaises(ValueError):lab.install(spec,data,authorized=True)
            self.assertEqual(sentinel.read_bytes(),b'keep')
        with InstallLab() as lab:
            with SafeRoot(lab.state,create=True,private=True) as storage:
                store=StateStore(storage)
                with store.lock():
                    record=lab.empty_state();record['owners'][spec.id]={'owner':'mason','method':'release'};store.save(record)
            with self.assertRaises(ValueError):lab.install(spec,data,authorized=True)
            self.assertFalse((lab.root/lab.destination(spec)).exists())

    def test_empty_destination_created_at_publication_is_not_overwritten(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            def collision(phase,id):
                if phase=='before_publish':(lab.root/lab.destination(spec)).mkdir(parents=True)
            lab.fault=collision
            with self.assertRaises(ValueError):lab.install(spec,data,authorized=True)
            self.assertEqual(list((lab.root/lab.destination(spec)).iterdir()),[])

    def test_symlinked_staging_never_writes_outside(self):
        _,spec,data=fixture()
        with InstallLab() as lab:
            outside=lab.home/'outside';outside.mkdir();sentinel=outside/'sentinel';sentinel.write_bytes(b'keep')
            (lab.root/'staging').symlink_to(outside,target_is_directory=True)
            with self.assertRaises((OSError,ValueError)):lab.install(spec,data,authorized=True)
            self.assertEqual(list(outside.iterdir()),[sentinel]);self.assertEqual(sentinel.read_bytes(),b'keep')

    def test_incomplete_installation_and_changed_staging_block(self):
        _,spec,data=fixture()
        def stop(phase,id):
            if phase=='preparing_file':raise Interrupted()
        with InstallLab(fault=stop) as lab:
            with self.assertRaises(Interrupted):lab.install(spec,data,authorized=True)
            with self.assertRaises(ValueError):lab.verify(spec)
            stage=next((lab.root/'staging').iterdir());foreign=stage/'foreign.txt';foreign.write_bytes(b'keep user edit');lab.fault=lambda phase,id:None
            with self.assertRaises(ValueError):lab.install(spec,data,authorized=True)
            self.assertEqual(foreign.read_bytes(),b'keep user edit')

    def test_same_version_different_artifact_is_conflict(self):
        _,spec,data=fixture()
        _,changed,other=fixture(members=[member('bin/demo',data=b'different fixture')])
        with InstallLab() as lab:
            lab.install(spec,data,authorized=True);before=snapshot(lab.root)
            with self.assertRaises(ValueError):lab.install(changed,other,authorized=True)
            self.assertEqual(before,snapshot(lab.root))

class CacheAndContractTests(unittest.TestCase):
    def test_corrupt_cached_artifact_blocks_new_version(self):
        _,a,data=fixture();_,b,other=fixture('1.1.0')
        with InstallLab() as lab:
            lab.install(a,data,authorized=True)
            cache=lab.root/'artifacts'/(a.sha256+'.bin');cache.write_bytes(b'corrupt fixture cache');before=snapshot(lab.root)
            with self.assertRaises(ValueError):lab.install(b,other,authorized=True)
            self.assertEqual(before,snapshot(lab.root));lab.verify(a)

    def test_cache_reuse_and_selection_idempotence(self):
        _,a,data=fixture();_,b,other=fixture('1.1.0')
        with InstallLab() as lab:
            lab.install(a,data,authorized=True);cache=lab.root/'artifacts'/(a.sha256+'.bin');info=cache.stat()
            lab.install(b,other,authorized=True)
            self.assertEqual((info.st_ino,info.st_mtime_ns),(cache.stat().st_ino,cache.stat().st_mtime_ns))
            lab.activate(b,authorized=True);before=(snapshot(lab.root),snapshot(lab.state))
            self.assertEqual(lab.activate(b,authorized=True)['status'],'satisfied')
            self.assertEqual(before,(snapshot(lab.root),snapshot(lab.state)))

    def test_manifest_commands_private_urls_and_unreviewed_license_rejected(self):
        entry,_,_=fixture()
        for field,value in [('command','UNEXPECTED_COMMAND'),('url','local-source://laboratory/archive?credential=synthetic'),('license_status','unverified')]:
            changed=copy.deepcopy(entry);changed['artifact'][field]=value
            with self.assertRaises(ValueError):resolve(changed)
        disabled=copy.deepcopy(entry);disabled['enabled']=False
        with self.assertRaises(ValueError):resolve(disabled)

if __name__=='__main__':unittest.main()
