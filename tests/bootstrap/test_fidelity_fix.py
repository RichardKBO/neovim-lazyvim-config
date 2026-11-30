"""MIG-04C-FIX: approved T02 and shell fidelity, disposable HOME/XDG only."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
sys.dont_write_bytecode = True
from test_assets_e2e import ROOT, NVIM, supported, snapshot
from lib.assets import AssetError, resolve_assets
from lib.fileplan import FilePlanError, config_for_profile, parse_operations
from lib.manifest import load_bundle
from lib.state import canonical
from lib.transaction import TransactionError

APPROVED_HOOK = b'-- Politica unica: lua/config/transparency.lua. Ver docs/transparencia.md.\nrequire("config.transparency").setup()\n'
DESTINATIONS = {
 'cpp-nvim':('projects','C++'), 'python-nvim':('projects','Python'),
 'java-nvim':('projects','Java'), 'ruby-nvim':('projects','Ruby'),
 'rust-nvim':('projects','Rust'), 'go-nvim':('projects','Go'),
 'kotlin-nvim':('projects','Kotlin'), 'cs-nvim':('rider',''),
 'php-nvim':('projects','PhP'), 'swift-nvim':('projects','Swift'),
 'ts-nvim':('projects','TypeScript'), 'html-nvim':('projects','HTML'),
 'css-nvim':('projects','CSS'), 'sql-nvim':('sql',''),
 'nvim-sqlite':('sql','SQLite'), 'nvim-mysql':('sql','MySQL')}

class FidelityFixTests(unittest.TestCase):
    def nvim(self, lab, script=None, fixture=False, style=None):
        self.assertIsNotNone(NVIM, 'Real installed Neovim required; no installation authorized')
        path = ROOT / 'tests/bootstrap/fixtures/transparency-approved.lua' if fixture else lab.container / 'profile-test.lua'
        if not fixture:path.write_text(script)
        env = dict(lab.env)
        if style is not None:env['NVIM_STATUSLINE_STYLE'] = style
        process = subprocess.run([NVIM, '--headless', '-u', 'NONE', '-i', 'NONE', '-l', str(path)],
            env=env, cwd=lab.roots['REPO'], text=True, capture_output=True, timeout=20)
        self.assertEqual(process.returncode, 0, process.stdout + process.stderr)
        return process

    def test_approved_policy_and_regression_fixture_are_exact(self):
        bundle = load_bundle(ROOT); provenance = bundle['asset_catalog']['reviewed_t02']
        asset = (ROOT/'bootstrap/assets/neovim/transparency.lua').read_bytes()
        self.assertEqual(hashlib.sha256(asset).hexdigest(), provenance['implementation_sha256'])
        self.assertEqual(hashlib.sha256(APPROVED_HOOK).hexdigest(), provenance['entrypoint_sha256'])
        fixture = ROOT / provenance['reference_test']
        self.assertEqual(hashlib.sha256(fixture.read_bytes()).hexdigest(), provenance['reference_test_sha256'])
        gate = (ROOT/'bootstrap/assets/neovim/transparencia.lua').read_text()
        self.assertNotIn('NVIM_STATUSLINE_STYLE', gate)
        self.assertIn('require("config.transparency").setup()', gate)
        self.assertNotIn('nvim_create_autocmd', gate)
        self.assertNotIn('nvim_set_hl', gate)

    def test_real_neovim_profiles_missing_profile_and_style_independence(self):
        for profile in ['desktop-legacy', 'asus-mint-xfce', 'missing']:
            for style in [None, 'bubbles_lego']:
                with self.subTest(profile=profile, style=style), supported('desktop-legacy' if profile=='missing' else profile) as lab:
                    lab.prepare().transaction().apply()
                    if profile=='missing':(lab.home/'.config/nvim-bootstrap/machine-profile.json').unlink()
                    enabled = profile!='asus-mint-xfce'
                    script = """local root = vim.fn.getcwd()
vim.opt.rtp:prepend(root)
local groups = {'Normal','NormalFloat','SnacksPickerList','StatusLine'}
for _, name in ipairs(groups) do vim.api.nvim_set_hl(0,name,{fg=0xabcdef,bg=0x123456,italic=true}) end
local selection={fg=0xaabbcc,bg=0x224466,bold=true}
vim.api.nvim_set_hl(0,'lualine_a_normal',selection)
local before=vim.api.nvim_get_hl(0,{name='lualine_a_normal'})
dofile(root..'/after/plugin/kitty-statusline.lua')
dofile(root..'/after/plugin/transparencia.lua')
vim.wait(100)
local enabled=ENABLED
for _, name in ipairs(groups) do
 local hl=vim.api.nvim_get_hl(0,{name=name})
 assert((enabled and hl.bg==nil) or (not enabled and hl.bg==0x123456),name..' profile mismatch')
 assert(hl.fg==0xabcdef and hl.italic,name..' attributes changed')
end
assert(vim.deep_equal(before,vim.api.nvim_get_hl(0,{name='lualine_a_normal'})))
assert(vim.fn.exists(':TransparenciaCheck') == (enabled and 2 or 0))
assert(not pcall(vim.api.nvim_get_autocmds,{group='KittyStatuslineTransparente'}),'Old policy remains active')
vim.api.nvim_set_hl(0,'NormalFloat',{bg=0x654321})
vim.api.nvim_exec_autocmds('ColorScheme',{})
vim.api.nvim_exec_autocmds('User',{pattern='SnacksDashboardOpened'})
vim.api.nvim_exec_autocmds('SafeState',{})
vim.wait(100)
local bg=vim.api.nvim_get_hl(0,{name='NormalFloat'}).bg
assert((enabled and bg==nil) or (not enabled and bg==0x654321))
print('APPROVED_T02_PROFILE_OK')
""".replace('ENABLED', 'true' if enabled else 'false')
                    result=self.nvim(lab,script,style=style)
                    self.assertIn('APPROVED_T02_PROFILE_OK',result.stdout+result.stderr)

    def test_approved_t02_regression_with_real_neovim(self):
        for style in [None,'bubbles_lego']:
            with self.subTest(style=style), supported('desktop-legacy') as lab:
                lab.prepare().transaction().apply()
                result=self.nvim(lab,fixture=True,style=style)
                self.assertIn('idempotencia OK',result.stdout+result.stderr)

    def test_existing_approved_layout_is_compatible_and_reversible(self):
        with supported('desktop-legacy') as lab:
            policy=(ROOT/'bootstrap/assets/neovim/transparency.lua').read_bytes()
            lab.put_existing('.config/nvim/lua/config/transparency.lua',policy)
            lab.put_existing('.config/nvim/after/plugin/transparencia.lua',APPROVED_HOOK)
            (lab.home/'.config/nvim/after/plugin/kitty-statusline.lua').unlink()
            prepared=lab.prepare();self.assertFalse(prepared.summary()['blocked'])
            tx=prepared.transaction();self.assertEqual(tx.apply()['status'],'completed')
            lab.verify_files();self.assertIsNone(lab.prepare().transaction())
            self.assertEqual(tx.recover()['status'],'recovered')
            self.assertEqual((lab.home/'.config/nvim/after/plugin/transparencia.lua').read_bytes(),APPROVED_HOOK)
            self.assertEqual((lab.home/'.config/nvim/lua/config/transparency.lua').read_bytes(),policy)
            self.assertFalse((lab.home/'.config/nvim/after/plugin/kitty-statusline.lua').exists())

    def test_unexpected_module_and_both_hooks_block_without_writes(self):
        for relative in ['lua/config/transparency.lua','after/plugin/transparencia.lua','after/plugin/kitty-statusline.lua']:
            with self.subTest(relative=relative), supported() as lab:
                lab.put_existing('.config/nvim/'+relative,b'-- unreviewed user policy\n')
                prepared=lab.prepare();before=snapshot(lab.home)
                self.assertTrue(prepared.summary()['blocked'])
                with self.assertRaises(FilePlanError):prepared.transaction()
                self.assertEqual(before,snapshot(lab.home));self.assertFalse(lab.state.exists())

    def test_reviewed_hook_is_revalidated_before_first_write(self):
        with supported() as lab:
            lab.put_existing('.config/nvim/after/plugin/transparencia.lua',APPROVED_HOOK)
            tx=lab.prepare().transaction()
            lab.put_existing('.config/nvim/after/plugin/transparencia.lua',b'-- later edit\n')
            with self.assertRaises(TransactionError):tx.apply()
            self.assertFalse((lab.home/'.config/kitty/kitty.conf').exists())
            self.assertEqual((lab.home/'.config/nvim/after/plugin/transparencia.lua').read_bytes(),b'-- later edit\n')

    def test_reviewed_precondition_alternatives_have_strict_schema(self):
        base=config_for_profile(load_bundle(ROOT)['config'],'asus-mint-xfce')
        for value in ['not-list', [{}], [None,None]]:
            config=copy.deepcopy(base);op=next(o for o in config['operations'] if o['id']=='transparency-gate');op['expected_alternatives']=value
            with self.assertRaises(FilePlanError):parse_operations(config)
        config=copy.deepcopy(base);op=next(o for o in config['operations'] if o['id']=='transparency-gate');op['expected_alternatives']=[op['expected']]
        with self.assertRaises(FilePlanError):parse_operations(config)
        config=copy.deepcopy(base);op=next(o for o in config['operations'] if o['kind']=='file.ensure');op['expected_alternatives']=[None]
        with self.assertRaises(FilePlanError):parse_operations(config)

    def shell_fixture(self,lab):
        lab.prepare().transaction().apply()
        binary=lab.home/'.local/bin/nvim';binary.parent.mkdir(parents=True,exist_ok=True)
        binary.write_text('#!/bin/bash\nprintf "%s\\n" "$PWD" "$@" > "$NVIM_CAPTURE"\nexit "${NVIM_STUB_EXIT:-0}"\n');binary.chmod(0o755)
        return {**lab.env,'PATH':str(binary.parent)+':/usr/bin:/bin','NVIM_CAPTURE':str(lab.container/'nvim-capture'),'CWD_CAPTURE':str(lab.container/'caller-cwd')}

    def open_shortcut(self,lab,env,command):
        source=lab.home/'.config/nvim-bootstrap/shell/workspaces.bash'
        return subprocess.run(['/bin/bash','--noprofile','--norc','-c',
            '. "$1"; "$2" "ignored like source"; result=$?; printf "%s\\n" "$PWD" > "$CWD_CAPTURE"; exit "$result"',
            'lab',str(source),command],cwd=lab.home,env=env,capture_output=True,text=True,timeout=10)

    def test_all_16_shortcuts_match_source_destinations_cwd_and_arguments(self):
        with supported() as lab:
            env=self.shell_fixture(lab)
            roots={'projects':lab.home/'restored projects','rider':lab.home/'restored rider','sql':lab.home/'restored SQL'}
            env.update({'NVIM_PROJECTS_ROOT':str(roots['projects']),'NVIM_RIDER_ROOT':str(roots['rider']),'NVIM_SQL_ROOT':str(roots['sql'])})
            catalog=json.loads(lab.assets['workspaces']);self.assertEqual(set(catalog['shortcuts']),set(DESTINATIONS))
            for command,(root,relative) in DESTINATIONS.items():
                with self.subTest(command=command):
                    dest=roots[root]/relative;dest.mkdir(parents=True,exist_ok=True)
                    marker=dest/'exercise.txt';marker.write_bytes(b'restored study')
                    process=self.open_shortcut(lab,env,command);self.assertEqual(process.returncode,0,process.stderr)
                    self.assertEqual(Path(env['NVIM_CAPTURE']).read_text().splitlines(),[str(dest),'.'])
                    self.assertEqual(Path(env['CWD_CAPTURE']).read_text().splitlines(),[str(dest)])
                    self.assertEqual(marker.read_bytes(),b'restored study')

    def test_sql_default_remapping_and_no_project_creation(self):
        with supported() as lab:
            env=self.shell_fixture(lab)
            for command,relative in [('sql-nvim',''),('nvim-sqlite','SQLite'),('nvim-mysql','MySQL')]:
                dest=lab.home/'Projetos/SQL'/relative
                process=self.open_shortcut(lab,env,command)
                self.assertNotEqual(process.returncode,0);self.assertFalse(dest.exists())
                self.assertEqual(Path(env['CWD_CAPTURE']).read_text().splitlines(),[str(lab.home)])
                dest.mkdir(parents=True,exist_ok=True)
                self.assertEqual(self.open_shortcut(lab,env,command).returncode,0)
                self.assertEqual(Path(env['CWD_CAPTURE']).read_text().splitlines(),[str(dest)])

    def test_failed_neovim_keeps_changed_cwd_like_source(self):
        with supported() as lab:
            env=self.shell_fixture(lab);env['NVIM_STUB_EXIT']='7';dest=lab.home/'Projetos/Java';dest.mkdir(parents=True)
            self.assertEqual(self.open_shortcut(lab,env,'java-nvim').returncode,7)
            self.assertEqual(Path(env['CWD_CAPTURE']).read_text().splitlines(),[str(dest)])

    def test_idempotence_and_recovery_preserve_later_policy_edit(self):
        with supported() as lab:
            tx=lab.prepare().transaction();tx.apply();before=snapshot(lab.home)
            self.assertIsNone(lab.prepare().transaction());self.assertEqual(before,snapshot(lab.home))
            lab.put_existing('.config/nvim/lua/config/transparency.lua',b'-- later user policy\n')
            result=tx.recover();self.assertEqual(result['status'],'conflict');self.assertIn('transparency-policy',result['conflicts'])
            self.assertEqual((lab.home/'.config/nvim/lua/config/transparency.lua').read_bytes(),b'-- later user policy\n')

    def test_configuration_plan_and_journal_hashes_are_distinct(self):
        with supported() as lab:
            prepared=lab.prepare();tx=prepared.transaction();tx.apply()
            state=json.loads((lab.state/'state.json').read_text())['payload']
            self.assertEqual(state['plan_sha256'],hashlib.sha256(canonical(tx.intent)).hexdigest())
            self.assertEqual(prepared.plan_sha256,hashlib.sha256(canonical(lab.plan['file_plan'])).hexdigest())
            self.assertEqual(lab.plan['file_plan']['config_sha256'],hashlib.sha256(canonical(lab.config)).hexdigest())
            self.assertEqual(len({state['plan_sha256'],prepared.plan_sha256,lab.plan['file_plan']['config_sha256']}),3)

    def test_all_asset_digests_and_blocked_font(self):
        bundle=load_bundle(ROOT);catalog=bundle['asset_catalog']
        assets=resolve_assets(ROOT,catalog,[a['id'] for a in catalog['assets']]);self.assertEqual(len(assets),15)
        for item in catalog['assets']:self.assertEqual(hashlib.sha256(assets[item['id']]).hexdigest(),item['sha256'])
        with self.assertRaises(AssetError):resolve_assets(ROOT,catalog,['plemoljp-console-nf'])

if __name__=='__main__':unittest.main()
