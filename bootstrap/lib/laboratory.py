"""Disposable-only integration harness. No caller-supplied HOME or production executor."""
import json
import tempfile
from pathlib import Path
from .assets import AssetError, check, resolve_assets, validate_workspaces
from .fileplan import config_for_profile, parse_operations, prepare_planned_files
from .filesystem import SafeRoot, fingerprint, relative_parts
from .manifest import load_bundle
from .planner import build_plan
from .preflight import collect_preflight


class FixtureLab:
    def __init__(self, repo, profile='asus-mint-xfce', fixture_id='linuxmint', fixture_version='22.3', approved_releases=()):
        self.repo = Path(repo)
        self.bundle = load_bundle(self.repo)
        check(profile in self.bundle['profiles'], 'unknown_lab_profile')
        self.profile = profile
        self.config = config_for_profile(self.bundle['config'], profile)
        self.operations = parse_operations(self.config)
        self.fixture_id, self.fixture_version = fixture_id, fixture_version
        self.fixture_policy = {'id': 'linuxmint', 'approved_releases': list(approved_releases)}
        self.prepared = None

    def __enter__(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='mig04c disposable ', dir='/tmp')
        try:
            self.container = Path(self.temporary.name)
            self.home = self.container / 'home with spaces'
            self.home.mkdir(mode=0o700)
            self.roots = {'HOME': self.home, 'XDG_CONFIG_HOME': self.home / '.config',
                          'XDG_DATA_HOME': self.home / '.local/share', 'REPO': self.home / '.config/nvim'}
            self.state = self.home / '.local/state/nvim-bootstrap/fixture-run'
            self.env = {'HOME': str(self.home), 'XDG_CONFIG_HOME': str(self.roots['XDG_CONFIG_HOME']),
                        'XDG_DATA_HOME': str(self.roots['XDG_DATA_HOME']),
                        'XDG_STATE_HOME': str(self.home / '.local/state'), 'XDG_CACHE_HOME': str(self.home / '.cache'),
                        'PATH': '/usr/local/bin:/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE': '1'}
            self.release = self.container / 'fixture-os-release'
            self.release.write_text('ID=' + self.fixture_id + '\nVERSION_ID=' + self.fixture_version + '\nID_LIKE="ubuntu debian"\n')
            # Clone-like fixture structure, not a productive mkdir executor.
            with SafeRoot(self.home) as target:
                for operation in self.operations:
                    relative = self.relative_destination(operation.config_id)
                    with target.parent(relative, create=True):
                        pass
            # Model the existing versioned baseline; never copy a personal configuration.
            with SafeRoot(self.repo) as source:
                for relative in ['after/plugin/transparencia.lua', 'after/plugin/kitty-statusline.lua', 'formatters/java-allman.xml']:
                    record = source.read(relative)
                    check(record is not None, 'baseline_fixture_missing')
                    self.put_existing('.config/nvim/' + relative, record[0], 0o644)
            return self
        except BaseException:
            self.temporary.cleanup()
            raise

    def __exit__(self, *args):
        self.temporary.cleanup()

    def relative_destination(self, config_id):
        entry = next(entry for entry in self.config['files'] if entry['id'] == config_id)
        token, _, suffix = entry['destination'].partition('/')
        relative_parts(suffix)
        destination = self.roots[token[2:-1]] / suffix
        check(destination.is_relative_to(self.home), 'lab_destination_escape')
        return str(destination.relative_to(self.home))

    def put_existing(self, relative, data, mode=0o644):
        with SafeRoot(self.home) as target:
            current = target.read(relative)
            target.write(relative, data, mode, None if current is None else current[1], create_parents=True)

    def prepare(self):
        self.platform = collect_preflight(self.fixture_policy, self.env, self.release, 'x86_64', 'linux')
        check(self.platform['compatibility']['status'] == 'supported_diagnostic', 'fixture_platform_not_approved')
        self.plan = build_plan(self.bundle, self.profile, [], ['preferences'])
        self.assets = resolve_assets(self.repo, self.bundle['asset_catalog'], [op.asset_id for op in self.operations])
        validate_workspaces(json.loads(self.assets['workspaces']))
        self.prepared = prepare_planned_files(self.plan, self.bundle['config'], self.roots, self.assets, self.state)
        return self.prepared

    def verify_files(self):
        check(self.prepared is not None, 'lab_not_prepared')
        checked = 0
        with SafeRoot(self.home) as target:
            for action in self.prepared.actions:
                record = target.read(action['path'])
                check(record is not None and record[1] == fingerprint(action['data'], action['mode']), 'lab_file_verification_failed')
                checked += 1
        return {'verified_files': checked, 'preserved': [d['id'] for d in self.prepared.decisions if d['status'] == 'preserved'],
                'global_plan_executable': self.plan['executable'], 'fixture_only': True}


def run_scenario(repo, scenario, profile='asus-mint-xfce'):
    if scenario == 'platform-rejection':
        with FixtureLab(repo, profile) as lab:
            try:
                lab.prepare()
            except AssetError as exc:
                check(str(exc) == 'fixture_platform_not_approved' and not lab.state.exists(), 'unexpected_platform_result')
                return {'scenario': scenario, 'result': 'APROVADO', 'scope': 'fixture; platform rejected before API execution'}
            raise AssetError('unapproved_fixture_was_accepted')
    selected = 'desktop-legacy' if scenario == 'legacy' else profile
    with FixtureLab(repo, selected, approved_releases=['22.3']) as lab:
        if scenario == 'existing':
            lab.put_existing('.config/nvim/tema-atual.json', b'{"nome":"User-selected theme"}\n')
            lab.put_existing('.config/kitty/kitty.conf', b'# User configuration\n')
        prepared = lab.prepare()
        tx = prepared.transaction()
        check(tx is not None, 'missing_fixture_transaction')
        if scenario == 'interruption':
            class Interrupted(BaseException):
                pass
            def fault(phase, identifier):
                if phase == 'before_replace' and identifier == 'kitty-config':
                    raise Interrupted()
            try:
                prepared.transaction(fault).apply()
            except Interrupted:
                pass
            check(tx.resume()['status'] == 'completed', 'resume_failed')
        else:
            check(tx.apply()['status'] == 'completed', 'apply_failed')
        verification = lab.verify_files()
        checkpoint = (lab.state / 'state.json').read_bytes()
        next_plan = lab.prepare()
        check(next_plan.transaction() is None, 'second_application_not_noop')
        check((lab.state / 'state.json').read_bytes() == checkpoint, 'checkpoint_changed_on_noop')
        if scenario == 'conflict':
            lab.put_existing('.clang-format', b'# Later user edit\n')
            recovery = tx.recover()
            check(recovery['status'] == 'conflict' and 'clang-format' in recovery['conflicts'], 'recovery_conflict_not_preserved')
            check((lab.home / '.clang-format').read_bytes() == b'# Later user edit\n', 'user_edit_lost')
        else:
            recovery = tx.recover()
            check(recovery['status'] == 'recovered', 'recovery_failed')
            check(not (lab.home / '.config/nvim/lua/config/machine_profile.lua').exists(), 'created_file_not_recovered')
        return {'scenario': scenario, 'result': 'APROVADO', 'scope': 'disposable HOME/XDG',
                'profile': selected, 'operations': len(lab.operations), 'idempotent': True,
                'recovery': recovery['status'], **verification}
