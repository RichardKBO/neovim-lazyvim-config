"""MIG-05E: pure ownership contracts only; never run installed managers or Neovim."""
import copy
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'bootstrap'))
from lib.manifest import load_bundle, ManifestError, read_json
from lib.ownership import management_plan, management_order, validate_management, reconcile_requests, portable
from lib.planner import build_plan


class OwnershipTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.base=load_bundle(ROOT)
    def setUp(self):self.bundle=copy.deepcopy(self.base)
    def entry(self,id):return next(d for d in self.bundle['dependencies'] if d['id']==id)
    def validate(self):
        b=self.bundle;validate_management(b['management'],b['dependencies'],b['plugins'],b['lock'],b['ownership_conflicts'])

    def test_complete_88_dependencies_62_plugins_14_managers(self):
        plan=management_plan(self.bundle)
        self.assertEqual(plan['inventory_counts'],{'dependencies':88,'plugins':62})
        self.assertEqual(len(plan['rows']),150);self.assertEqual(len(plan['managers']),14)
        for row in plan['rows']:
            for key in ('function','version','installer','origin','mechanism','pinning','dependencies','order_index','location','path_resolution','conflicts','verification','update_recovery'):
                self.assertIn(key,row)
            self.assertFalse(row['executable'])

    def test_lazy_seed_alias_is_one_installation_unit(self):
        plan=management_plan(self.bundle);rows=[r for r in plan['rows'] if r['id']=='lazy.nvim']
        self.assertEqual(len(rows),2);self.assertEqual({r['installation_node'] for r in rows},{'dependency:lazy.nvim'})
        self.assertEqual(len(plan['installation_nodes']),149)
        self.assertEqual(len(set(plan['installation_nodes'])),149)
        self.assertEqual(rows[0]['version'],rows[1]['version'])

    def test_lazy_alias_origin_version_and_owner_conflicts_rejected(self):
        for field,value in [('origin','https://github.com/other/lazy.nvim.git'),('version','0'*40),('owner','bootstrap')]:
            self.setUp();self.entry('lazy.nvim')[field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ManifestError,'lazy_manager_alias_conflict'):self.validate()

    def test_single_authority_rejects_alias_with_other_version_or_owner(self):
        duplicate=copy.deepcopy(self.entry('node'));duplicate['id']='another-node';duplicate['version']='1.2.3'
        self.bundle['dependencies'].append(duplicate)
        with self.assertRaisesRegex(ManifestError,'multiple_installation_authorities_or_versions'):self.validate()

    def test_owner_method_conflict_rejected(self):
        self.entry('node')['owner']='apt'
        with self.assertRaisesRegex(ManifestError,'tool_owner_method_conflict'):self.validate()

    def test_consumer_version_and_owner_requests_do_not_choose_winner(self):
        d=self.entry('node');before=copy.deepcopy(self.bundle)
        issues=reconcile_requests(self.bundle['dependencies'],[
            {'dependency':'node','version':d['version'],'installer':'mise'},
            {'dependency':'node','version':'1.2.3','installer':'apt'}])
        self.assertEqual({i['reason'] for i in issues},{'version request conflicts with canonical pin','installation authority conflict'})
        self.assertEqual(before,self.bundle)
        self.assertTrue(management_plan(self.bundle,requests=[{'dependency':'node','version':'1.2.3','installer':'mise'}])['request_conflicts'])

    def test_floating_requests_and_unknown_tools_rejected(self):
        for version in ('latest','stable','nightly','^24','24.*'):
            with self.assertRaises(ValueError):reconcile_requests(self.bundle['dependencies'],[{'dependency':'node','version':version,'installer':'mise'}])
        with self.assertRaises(ValueError):reconcile_requests(self.bundle['dependencies'],[{'dependency':'unknown','version':'1.0','installer':'mise'}])

    def test_mason_package_version_mismatch_is_not_silently_accepted(self):
        self.entry('mason-clangd')['version']='99.0.0'
        with self.assertRaisesRegex(ManifestError,'mason_receipt_version_conflict'):self.validate()

    def test_lock_commit_does_not_pin_mason_executables(self):
        before=management_plan(self.bundle)
        self.bundle['lock']['mason.nvim']['commit']='1'*40
        after=management_plan(self.bundle)
        a=next(r for r in before['rows'] if r['id']=='mason-clangd')
        b=next(r for r in after['rows'] if r['id']=='mason-clangd')
        self.assertEqual(a['version'],b['version']);self.assertFalse(b['artifact_resolved'])
        manager=next(m for m in after['managers'] if m['id']=='mason');self.assertEqual(manager['manager_version'],'1'*40)

    def test_roslyn_fork_and_commit_are_preserved(self):
        p=next(p for p in self.bundle['plugins'] if p['name']=='roslyn.nvim')
        self.assertEqual(p['origin'],'https://github.com/RichardKBO/roslyn.nvim.git')
        self.assertEqual(self.bundle['lock']['roslyn.nvim']['commit'],'d75930cc63bd5e3fb0cc9961965351e554e772f5')
        self.bundle['lock']['roslyn.nvim']['commit']='2'*40
        with self.assertRaisesRegex(ManifestError,'roslyn_fork_or_pin_changed'):self.validate()

    def test_manager_provider_edges_and_package_host_order(self):
        order=management_order(self.bundle)
        for parent,child in [('mise','node'),('node','npm'),('npm','mason-pyright'),('sdkman','gradle'),('jdk','gradle'),('rustup','rust-toolchain'),('rust-toolchain','mason-rust-analyzer'),('swiftly','swift'),('python-system','pipx'),('pipx','meson'),('ruby','solargraph-legacy'),('lazy.nvim','mason-clangd'),('dotnet','roslyn-server')]:
            self.assertLess(order.index(parent),order.index(child))

    def test_mason_plugin_provider_precedes_its_package_nodes(self):
        plan=management_plan(self.bundle);units=plan['installation_nodes']
        for row in plan['rows']:
            if row['kind']=='dependency' and row['installer']=='mason':
                self.assertLess(units.index('dependency:lazy.nvim'),units.index('plugin:mason.nvim'))
                self.assertLess(units.index('plugin:mason.nvim'),units.index(row['installation_node']))
                self.assertEqual(row['order_index'],units.index(row['installation_node']))

    def test_manager_provider_cycle_rejected(self):
        self.bundle['management']['managers']['bootstrap']['provider']={'kind':'component','id':'node','seed':'component'}
        with self.assertRaisesRegex(ManifestError,'Dependency cycle'):self.validate()

    def test_missing_manager_dependency_or_plugin_rejected(self):
        for manager in ('mise','mason'):
            self.setUp();self.bundle['management']['managers'][manager]['provider']['id']='not-recorded'
            with self.assertRaises(ManifestError):self.validate()

    def test_disabled_provider_is_blocker_not_automatically_enabled(self):
        next(p for p in self.bundle['plugins'] if p['name']=='mason.nvim')['enabled']=False
        plan=management_plan(self.bundle)
        self.assertIn({'id':'mason','reason':'manager provider plugin disabled'},plan['blockers'])
        self.assertFalse(next(p for p in self.bundle['plugins'] if p['name']=='mason.nvim')['enabled'])

    def test_configurator_cannot_replace_mason_installer(self):
        self.bundle['management']['managers']['mason']['provider']['id']='mason-lspconfig.nvim'
        with self.assertRaisesRegex(ManifestError,'mason_provider_must_be_installer_plugin'):self.validate()

    def test_optional_and_fixture_inputs_stay_separate(self):
        plan=management_plan(self.bundle);rows={r['id']:r for r in plan['rows'] if r['kind']=='dependency'}
        for id in ('python-mise-optional','jdk21-optional','solargraph-legacy','codex-optional','copilot-optional','cmake-language-server-legacy'):
            self.assertFalse(rows[id]['enabled']);self.assertFalse(rows[id]['selected'])
        for id in ('typescript-fixture','tsx-fixture'):
            self.assertEqual(rows[id]['installation_scope'],'fixture-only');self.assertEqual(rows[id]['installation_disposition'],'fixture-reference-only')
            self.assertIsNone(rows[id]['location']['root'])

    def test_uv_is_explicit_gap_and_cargo_not_independent_install(self):
        plan=management_plan(self.bundle);managers={m['id']:m for m in plan['managers']}
        self.assertIsNone(managers['uv']['manager_version']);self.assertIsNone(managers['uv']['origin'])
        self.assertIsNone(managers['cargo']['manager_version']);self.assertEqual(managers['cargo']['provider_version'],self.entry('rust-toolchain')['version'])
        self.assertIsNone(managers['cargo']['origin']);self.assertEqual(managers['cargo']['provider_origin'],self.entry('rust-toolchain')['origin'])
        self.assertIsNone(managers['gem']['origin']);self.assertEqual(managers['gem']['provider_origin'],self.entry('ruby')['origin'])
        self.assertNotIn('uv',{d['id'] for d in self.bundle['dependencies']})
        self.assertEqual(self.entry('meson')['owner'],'pipx')

    def test_jdk_compiler_and_kotlin_server_runtime_are_separate(self):
        plan=management_plan(self.bundle)
        self.assertEqual(self.entry('jdk')['owner'],'apt');self.assertEqual(self.entry('kotlin')['owner'],'sdkman')
        server=next(r for r in plan['rows'] if r['kind']=='dependency' and r['id']=='kotlin-lsp')
        self.assertEqual(server['version'],'271.2085.0');self.assertEqual(server['installer'],'bootstrap')
        self.assertNotIn('jdk',server['dependencies']);self.assertFalse(server['artifact_resolved'])
        self.assertTrue(any(c['id']=='kotlin-jbr' and c['availability']=='bundle-reviewed' for c in plan['components']))

    def test_all_automatic_policy_flags_are_false_and_cannot_be_enabled(self):
        for key in self.bundle['management']['policy']:
            changed=copy.deepcopy(self.bundle['management']);changed['policy'][key]=True
            with self.assertRaisesRegex(ManifestError,'management_automatic_effects_forbidden'):
                validate_management(changed,self.bundle['dependencies'],self.bundle['plugins'],self.bundle['lock'],self.bundle['ownership_conflicts'])

    def test_portable_paths_only_and_no_evaluation(self):
        portable('${HOME}/.local/bin');portable('${XDG_DATA_HOME}/nvim-bootstrap/tools/node')
        for value in ('/home/richard/tool','/mnt/Dados/sdk','${HOME}/../escape','${HOME}/.ssh/key','${HOME}/${SHELL}/file','${HOME}/a\\b','$(touch something)'):
            with self.subTest(path=value),self.assertRaises(ValueError):portable(value)
        self.entry('node')['integration']['location']['root']='/opt/node'
        with self.assertRaises(ValueError):self.validate()

    def test_contract_fields_do_not_accept_command_recipes(self):
        self.entry('node')['integration']['command']='do not execute'
        with self.assertRaisesRegex(ManifestError,'tool_integration_fields'):self.validate()
        self.setUp();self.bundle['management']['managers']['mise']['version']='999.0'
        with self.assertRaisesRegex(ManifestError,'manager_contract_fields'):self.validate()

    def test_conflict_references_and_duplicate_groups_rejected(self):
        self.bundle['ownership_conflicts'][0]['dependencies'].append('not-a-tool')
        with self.assertRaisesRegex(ManifestError,'management_conflict_reference'):self.validate()
        self.setUp();self.bundle['ownership_conflicts'].append(copy.deepcopy(self.bundle['ownership_conflicts'][0]))
        with self.assertRaisesRegex(ManifestError,'duplicate_management_conflict'):self.validate()

    def test_known_clangd_node_jdk_rust_and_consumer_conflicts_are_pending(self):
        plan=management_plan(self.bundle);names={c['name'] for c in plan['known_conflicts']}
        self.assertTrue({'clangd','node-ruby','jdk-runtimes','rust-analyzer','roslyn-endpoint','npm-seed','kotlin-active-selection','mason-auto-install','lazy-bootstrap'}<=names)
        self.assertTrue(all(not r['path_resolution']['verified'] for r in plan['rows']))

    def test_plan_idempotence_input_immutability_and_reordering(self):
        before=copy.deepcopy(self.bundle);first=management_plan(self.bundle);second=management_plan(self.bundle)
        self.assertEqual(first,second);self.assertEqual(before,self.bundle)
        self.bundle['dependencies'].reverse();self.bundle['plugins'].reverse()
        self.assertEqual(first,management_plan(self.bundle))

    def test_pure_planner_calls_no_process_network_write_or_environment_mutation(self):
        before_env=dict(os.environ)
        with mock.patch('subprocess.Popen',side_effect=AssertionError('process')),mock.patch('socket.socket',side_effect=AssertionError('network')),mock.patch.object(Path,'write_text',side_effect=AssertionError('write')):
            plan=build_plan(self.bundle,'asus-mint-xfce',['rust','cpp'])
        self.assertFalse(plan['executable']);self.assertEqual(plan['effects'],[]);self.assertEqual(before_env,dict(os.environ))
        self.assertFalse(plan['management_plan']['executable'])

    def test_language_selection_controls_selected_flags_without_losing_matrix(self):
        plan=build_plan(self.bundle,'asus-mint-xfce',['go'])
        self.assertNotIn('dotnet',plan['dependency_order'])
        rows=plan['management_plan']['rows'];self.assertEqual(len(rows),150)
        self.assertFalse(next(r for r in rows if r['id']=='dotnet')['selected'])
        base=build_plan(self.bundle,'asus-mint-xfce',[],['base'])
        self.assertFalse(any(r['selected'] for r in base['management_plan']['rows'] if r['kind']=='plugin'))

    def test_unknown_selected_tool_or_plugin_rejected(self):
        with self.assertRaises(ManifestError):management_plan(self.bundle,['not-known'])
        with self.assertRaises(ManifestError):management_plan(self.bundle,selected_plugins=['not-known'])

    def test_removing_management_cannot_silently_disable_validation(self):
        original=read_json
        def altered(path):
            value=original(path)
            if path.name=='dependencies.json':value.pop('management')
            return value
        with mock.patch('lib.manifest.read_json',side_effect=altered),self.assertRaisesRegex(ManifestError,'Management contract missing'):
            load_bundle(ROOT)

    def test_legacy_data_without_integration_remain_readonly(self):
        original=read_json
        def legacy(path):
            value=original(path)
            if path.name=='dependencies.json':
                value.pop('management')
                for entry in value['dependencies']:entry.pop('integration')
            return value
        with mock.patch('lib.manifest.read_json',side_effect=legacy):bundle=load_bundle(ROOT)
        plan=build_plan(bundle,'asus-mint-xfce',['rust'])
        self.assertFalse(plan['management_plan']['available']);self.assertFalse(plan['executable']);self.assertEqual(plan['effects'],[])


if __name__=='__main__':unittest.main()
