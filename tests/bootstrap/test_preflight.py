import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'bootstrap'))
from lib.preflight import (PreflightError, collect_preflight, environment_paths,
                           parse_os_release, scan_commands, space_at)


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='mig04b preflight ')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.home = self.root / 'home with spaces'
        self.home.mkdir(mode=0o700)
        self.release = self.root / 'os-release'
        self.release.write_text('ID=linuxmint\nID_LIKE="ubuntu debian"\nVERSION_ID="22.3"\n')
        self.env = {'HOME': str(self.home), 'PATH': '/nonexistent', 'XDG_CURRENT_DESKTOP': 'XFCE', 'XDG_SESSION_TYPE': 'x11'}
        self.policy = {'id': 'linuxmint', 'approved_releases': ['22.3']}

    def collect(self, env=None, policy=None, machine='x86_64', platform_name='linux'):
        return collect_preflight(self.policy if policy is None else policy,
            self.env if env is None else env, self.release, machine, platform_name)

    def test_approved_mint_fixture_is_diagnostic_only(self):
        result = self.collect()
        self.assertEqual(result['compatibility']['status'], 'supported_diagnostic')
        self.assertFalse(result['compatibility']['production_qualified'])
        self.assertFalse(result['compatibility']['installations_allowed'])
        self.assertEqual(result['effects'], [])
        self.assertEqual(result['notebook_identity']['status'], 'not_detected')
        self.assertFalse(result['profile_activated'])

    def test_actual_policy_does_not_approve_unknown_notebook_release(self):
        result = self.collect(policy={'id': 'linuxmint', 'approved_releases': []})
        self.assertEqual(result['compatibility']['status'], 'not_approved')

    def test_ubuntu_or_id_like_is_not_mint(self):
        self.release.write_text('ID=ubuntu\nID_LIKE="linuxmint debian"\nVERSION_ID=22.3\n')
        self.assertEqual(self.collect()['compatibility']['status'], 'unsupported')

    def test_unapproved_release_and_architecture(self):
        self.release.write_text('ID=linuxmint\nVERSION_ID=99\n')
        self.assertEqual(self.collect()['compatibility']['status'], 'unsupported')
        self.assertEqual(self.collect(machine='aarch64')['compatibility']['status'], 'unsupported')

    def test_architecture_alias(self):
        self.assertEqual(self.collect(machine='AMD64')['architecture']['value'], 'x86_64')

    def test_missing_release_file(self):
        self.release.unlink()
        result = self.collect()
        self.assertEqual(result['distribution']['id']['status'], 'not_detected')
        self.assertEqual(result['compatibility']['status'], 'inconclusive')

    def test_missing_version_is_not_approved(self):
        self.release.write_text('ID=linuxmint\n')
        self.assertEqual(self.collect()['compatibility']['status'], 'inconclusive')

    def test_nonlinux_fields_not_applicable(self):
        result = self.collect(platform_name='darwin')
        self.assertEqual(result['distribution']['id']['status'], 'not_applicable')
        self.assertEqual(result['compatibility']['status'], 'unsupported')

    def test_release_parser_never_executes_shell(self):
        marker = self.root / 'never-created'
        text = 'ID=linuxmint\nVERSION_ID=22.3\nOTHER=$(touch ' + str(marker) + ')\n'
        self.assertEqual(parse_os_release(text)['ID'], 'linuxmint')
        self.assertFalse(marker.exists())

    def test_invalid_release_data_and_policy(self):
        self.release.write_bytes(b'\xff\xfe')
        self.assertEqual(self.collect()['distribution']['id']['status'], 'not_detected')
        with self.assertRaises(PreflightError):
            self.collect(policy={'id': 'ubuntu', 'approved_releases': ['22.3']})

    def test_home_missing_or_invalid_is_not_echoed(self):
        for env in [{}, {'HOME': 'relative-SYNTHETIC_SECRET'}, {'HOME': '/tmp/../escape'}]:
            result = self.collect(env=env)
            self.assertNotEqual(result['paths']['HOME']['status'], 'observed')
            self.assertNotIn('SYNTHETIC_SECRET', json.dumps(result))
            self.assertEqual(result['free_space']['HOME']['status'], 'not_applicable')

    def test_xdg_defaults_and_invalid_values(self):
        result = environment_paths(self.env)
        self.assertEqual(result['XDG_CONFIG_HOME']['value'], str(self.home / '.config'))
        self.assertEqual(result['XDG_STATE_HOME']['source'], 'default_from_home')
        result = environment_paths({**self.env, 'XDG_CONFIG_HOME': '', 'XDG_DATA_HOME': 'relative'})
        self.assertEqual(result['XDG_CONFIG_HOME']['status'], 'observed')
        self.assertEqual(result['XDG_DATA_HOME']['status'], 'invalid')

    def test_existing_file_cannot_be_home_or_xdg_directory(self):
        path = self.root / 'regular-file'
        path.write_bytes(b'x')
        self.assertEqual(environment_paths({'HOME': str(path)})['HOME']['status'], 'invalid')
        self.assertEqual(environment_paths({**self.env, 'XDG_DATA_HOME': str(path)})['XDG_DATA_HOME']['status'], 'invalid')

    def test_no_directories_created_for_missing_xdg(self):
        result = self.collect()
        self.assertEqual(result['free_space']['XDG_DATA_HOME']['status'], 'observed')
        self.assertFalse((self.home / '.local').exists())
        self.assertFalse((self.home / '.state').exists())

    def test_path_conflicts_detected_without_running_binaries(self):
        directories = [self.root / 'bin one', self.root / 'bin two']
        for path in directories:
            path.mkdir()
            executable = path / 'git'
            executable.write_text('#!/bin/sh\nexit 91\n')
            executable.chmod(0o755)
        result = scan_commands(os.pathsep.join(map(str, directories)))
        self.assertTrue(result['commands']['git']['conflict'])
        self.assertEqual(len(result['commands']['git']['candidates']), 2)

    def test_path_aliases_deduplicated_and_relative_entries_rejected(self):
        directory = self.root / 'bin'
        directory.mkdir()
        executable = directory / 'git'
        executable.write_bytes(b'not actually executable code')
        executable.chmod(0o755)
        alias = self.root / 'alias'
        alias.symlink_to(directory, target_is_directory=True)
        result = scan_commands(str(directory) + ':' + str(alias) + ':relative:')
        self.assertEqual(len(result['commands']['git']['candidates']), 1)
        self.assertEqual(result['rejected_path_entries'], 2)

    def test_invalid_graphical_variables_not_echoed(self):
        result = self.collect(env={**self.env, 'DESKTOP_SESSION': 'SYNTHETIC SECRET\n'})
        self.assertEqual(result['graphical']['DESKTOP_SESSION']['status'], 'invalid')
        self.assertNotIn('SYNTHETIC', json.dumps(result))

    def test_never_reads_unrelated_secret_environment(self):
        class Restricted(dict):
            def __iter__(self):
                raise AssertionError('No environment dump')
            def __getitem__(self, key):
                if key == 'UNRELATED_SECRET':
                    raise AssertionError('No secret lookup')
                return super().__getitem__(key)
        result = self.collect(env=Restricted({**self.env, 'UNRELATED_SECRET': 'do not read'}))
        self.assertEqual(result['distribution']['id']['value'], 'linuxmint')

    def test_no_external_commands_network_or_writes(self):
        before = sorted(str(p) for p in self.home.rglob('*'))
        with mock.patch('subprocess.Popen', side_effect=AssertionError('process')), \
             mock.patch('os.system', side_effect=AssertionError('shell')), \
             mock.patch('socket.socket', side_effect=AssertionError('network')), \
             mock.patch.object(Path, 'write_text', side_effect=AssertionError('write')):
            self.collect()
            self.collect()
        self.assertEqual(before, sorted(str(p) for p in self.home.rglob('*')))

    def test_space_errors_are_reported_not_executed(self):
        with mock.patch('os.statvfs', side_effect=PermissionError('synthetic')):
            self.assertEqual(space_at(str(self.home))['status'], 'not_detected')

    def test_system_python_version_requires_no_invocation(self):
        result = self.collect()['python']
        self.assertEqual(result['running_version']['status'], 'observed')
        self.assertTrue(result['minimum_python_met'])
        self.assertIn(result['system_version']['status'], ['observed', 'not_detected'])


if __name__ == '__main__':
    unittest.main()
