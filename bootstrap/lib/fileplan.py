"""Typed file plans. No subprocesses, package operations or automatic asset discovery."""
from dataclasses import dataclass
from pathlib import Path
import re
from .filesystem import LIMIT, SafeRoot, SafetyError, fingerprint, relative_parts, valid_mode
from .state import canonical
from .transaction import FileTransaction


class FilePlanError(ValueError):
    pass


def ensure(condition, code):
    if not condition:
        raise FilePlanError(code)


@dataclass(frozen=True)
class FileOperation:
    id: str
    kind: str
    config_id: str
    asset_id: str
    sha256: str
    mode: int
    depends_on: tuple
    expected: object = None
    expected_alternatives: tuple = ()

    def summary(self):
        result = {'id': self.id, 'kind': self.kind, 'config_id': self.config_id,
                  'asset_id': self.asset_id, 'sha256': self.sha256, 'mode': self.mode,
                  'depends_on': list(self.depends_on)}
        if self.kind == 'file.replace':
            result['expected'] = dict(self.expected)
            if self.expected_alternatives:
                result['expected_alternatives'] = [None if item is None else dict(item) for item in self.expected_alternatives]
        return result


def parse_operations(config):
    """Strict schema; only asset identifiers/hashes are public, never asset bytes."""
    try:
        records = config.get('operations', [])
        ensure(isinstance(records, list), 'invalid_file_operations')
        configurations = {entry['id']: entry for entry in config['files']}
        ensure(len(configurations) == len(config['files']), 'duplicate_configuration')
        operations = {}
        required = {'id', 'kind', 'config_id', 'asset_id', 'sha256', 'mode', 'depends_on'}
        destinations = set()
        for record in records:
            ensure(isinstance(record, dict), 'invalid_file_operation')
            ensure(required <= record.keys() and set(record) <= required | {'expected', 'expected_alternatives', 'reviewed'}, 'unknown_operation_field')
            for key in ['id', 'config_id', 'asset_id']:
                ensure(isinstance(record[key], str) and re.fullmatch('[a-z][a-z0-9_-]*', record[key]), 'invalid_operation_identifier')
            ensure(record['id'] not in operations, 'duplicate_operation')
            ensure(record['kind'] in {'file.ensure', 'file.replace'}, 'unknown_operation_kind')
            ensure(record['config_id'] in configurations, 'configuration_not_allowlisted')
            entry = configurations[record['config_id']]
            ensure(entry['policy'] != 'reviewed-blocks-only', 'raw_configuration_not_supported')
            ensure(entry['policy'] in {'preserve', 'template-after-review'}, 'unknown_preservation_policy')
            if entry['policy'] == 'template-after-review':
                ensure(record.get('reviewed') is True, 'template_review_required')
            ensure(entry['destination'] not in destinations, 'duplicate_destination')
            destinations.add(entry['destination'])
            # Validate syntax without expanding or probing a user's directories.
            template = entry['destination']
            root, separator, suffix = template.partition('/')
            ensure(separator and root in {'${HOME}', '${XDG_CONFIG_HOME}', '${XDG_DATA_HOME}', '${REPO}'}, 'unknown_destination_root')
            relative_parts(suffix)
            ensure(isinstance(record['sha256'], str) and re.fullmatch('[a-f0-9]{64}', record['sha256']), 'invalid_asset_digest')
            ensure(type(record['mode']) is int and record['mode'] in {0o600, 0o644}, 'non_configuration_mode')
            dependencies = record['depends_on']
            ensure(isinstance(dependencies, list) and all(isinstance(x, str) for x in dependencies) and
                   len(set(dependencies)) == len(dependencies), 'invalid_operation_dependencies')
            expected = record.get('expected')
            if record['kind'] == 'file.replace':
                ensure(entry['policy'] == 'template-after-review' and record.get('reviewed') is True, 'replacement_not_approved')
                alternatives = record.get('expected_alternatives', [])
                ensure(isinstance(alternatives, list) and len(alternatives) <= 4, 'invalid_precondition_alternatives')
                seen = set()
                for index, candidate in enumerate([expected] + alternatives):
                    if candidate is None and index > 0:
                        ensure(b'null' not in seen, 'duplicate_precondition')
                        seen.add(b'null')
                        continue
                    ensure(isinstance(candidate, dict) and set(candidate) == {'sha256', 'size', 'mode'}, 'replacement_requires_precondition')
                    ensure(isinstance(candidate['sha256'], str) and re.fullmatch('[a-f0-9]{64}', candidate['sha256']), 'invalid_precondition')
                    ensure(type(candidate['size']) is int and 0 <= candidate['size'] <= LIMIT, 'invalid_precondition')
                    valid_mode(candidate['mode'])
                    key = canonical(candidate)
                    ensure(key not in seen, 'duplicate_precondition')
                    seen.add(key)
            else:
                alternatives = []
                ensure('expected' not in record and 'expected_alternatives' not in record, 'unexpected_precondition')
            operations[record['id']] = FileOperation(record['id'], record['kind'], record['config_id'],
                record['asset_id'], record['sha256'], record['mode'], tuple(dependencies), expected, tuple(alternatives))
        ordered, visiting, done = [], set(), set()
        def visit(identifier):
            ensure(identifier in operations, 'missing_operation_dependency')
            ensure(identifier not in visiting, 'operation_cycle')
            if identifier in done:
                return
            visiting.add(identifier)
            for parent in sorted(operations[identifier].depends_on):
                visit(parent)
            visiting.remove(identifier)
            done.add(identifier)
            ordered.append(operations[identifier])
        for identifier in sorted(operations):
            visit(identifier)
        return tuple(ordered)
    except (KeyError, TypeError, AttributeError, SafetyError):
        raise FilePlanError('invalid_file_operation_schema') from None



def config_for_profile(config, profile):
    variants = config.get('operations_by_profile', {})
    ensure(isinstance(variants, dict), 'invalid_profile_operations')
    if not variants:
        return config
    ensure(profile in variants and isinstance(variants[profile], list), 'profile_operations_missing')
    result = dict(config)
    result.pop('operations_by_profile', None)
    result['operations'] = list(config.get('operations', [])) + list(variants[profile])
    return result


def declarative_file_plan(config, selected=True):
    from .filesystem import sha
    operations = parse_operations(config)
    return {'schema_version': 1, 'scope': 'regular-files-only', 'materialized': False,
            'config_sha256': sha(canonical(config)),
            'operations': [operation.summary() for operation in operations] if selected else []}


def prepare_planned_files(plan, config, roots, assets, state_root):
    ensure(isinstance(plan, dict) and plan.get('operation') == 'plan' and
           plan.get('effects') == [] and plan.get('executable') is False, 'invalid_declarative_plan')
    config = config_for_profile(config, plan.get('profile'))
    selected = 'preferences' in plan.get('modules', [])
    ensure(plan.get('file_plan') == declarative_file_plan(config, selected), 'file_plan_binding_changed')
    subset = dict(config)
    if not selected:
        subset['operations'] = []
    return prepare_files(subset, roots, assets, state_root)


def normalize_roots(roots):
    ensure(isinstance(roots, dict) and 'HOME' in roots, 'home_root_required')
    result = {}
    for key, value in roots.items():
        ensure(key in {'HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'REPO'}, 'unknown_path_root')
        ensure(isinstance(value, (str, Path)) and str(value) and not any(ord(c) < 32 for c in str(value)), 'invalid_path_root')
        path = Path(value)
        ensure(path.is_absolute() and '..' not in path.parts, 'invalid_path_root')
        relative_parts('/'.join(path.parts[1:]))
        result[key] = path
    result.setdefault('XDG_CONFIG_HOME', result['HOME'] / '.config')
    result.setdefault('XDG_DATA_HOME', result['HOME'] / '.local/share')
    return result


@dataclass(frozen=True)
class PreparedFiles:
    target: Path
    state: Path
    actions: tuple
    decisions: tuple
    plan_sha256: str

    def summary(self):
        return {'scope': 'regular-files-only', 'plan_sha256': self.plan_sha256,
                'decisions': [dict(decision) for decision in self.decisions],
                'has_changes': any(d['status'] == 'ready' for d in self.decisions),
                'blocked': any(d['status'] == 'blocked' for d in self.decisions), 'effects': []}

    def transaction(self, fault=None):
        summary = self.summary()
        ensure(not summary['blocked'], 'file_plan_blocked')
        if not summary['has_changes']:
            return None
        actions = [dict(action) for action in self.actions]
        return FileTransaction(self.target, self.state, actions,
                               {action['id']: action['path'] for action in actions}, fault=fault)


def prepare_files(config, roots, assets, state_root):
    """Read-only adapter. Reads only approved destinations; never reads source assets from disk.

    One HOME anchor is supported. XDG/REPO destinations outside it fail closed.
    The resulting transaction is an internal API; callers must authorize its execution.
    """
    operations = parse_operations(config)
    roots = normalize_roots(roots)
    state_root = Path(state_root)
    ensure(state_root.is_absolute() and '..' not in state_root.parts, 'invalid_state_root')
    configurations = {entry['id']: entry for entry in config['files']}
    normalized = []
    for operation in operations:
        ensure(isinstance(assets, dict) and operation.asset_id in assets, 'reviewed_asset_missing')
        data = assets[operation.asset_id]
        ensure(isinstance(data, bytes) and len(data) <= LIMIT and fingerprint(data, operation.mode)['sha256'] == operation.sha256,
               'asset_integrity')
        token, _, suffix = configurations[operation.config_id]['destination'].partition('/')
        ensure(token[2:-1] in roots, 'destination_root_missing')
        destination = roots[token[2:-1]] / suffix
        ensure(destination.is_relative_to(roots['HOME']), 'destination_outside_anchor')
        path = str(destination.relative_to(roots['HOME']))
        relative_parts(path)
        normalized.append((operation, path, data))
    ensure(len({path for _, path, _ in normalized}) == len(normalized), 'aliased_destination')
    decisions, actions, outcomes = [], [], {}
    try:
        with SafeRoot(roots['HOME']) as target:
            # Reject unsafe paths/parents across the whole plan, not after partial preparation.
            actual = {}
            for operation, path, data in normalized:
                with target.parent(path):
                    pass
                actual[operation.id] = target.read(path)
            for operation, path, data in normalized:
                current = actual[operation.id]
                metadata = None if current is None else current[1]
                desired = fingerprint(data, operation.mode)
                if any(outcomes[parent] not in {'ready', 'satisfied'} for parent in operation.depends_on):
                    status = 'blocked'
                elif metadata == desired:
                    status = 'satisfied'
                elif operation.kind == 'file.replace':
                    status = 'ready' if metadata in (operation.expected, *operation.expected_alternatives) else 'blocked'
                else:
                    status = 'ready' if metadata is None else 'preserved'
                outcomes[operation.id] = status
                decisions.append({'id': operation.id, 'kind': operation.kind, 'status': status,
                                  'preexisting': current is not None})
                if status in {'ready', 'satisfied'}:
                    actions.append({'id': operation.id, 'path': path, 'data': data,
                                    'mode': operation.mode, 'expected': metadata})
    except (OSError, SafetyError):
        raise FilePlanError('unsafe_or_unavailable_destination') from None
    from .filesystem import sha
    return PreparedFiles(roots['HOME'], state_root, tuple(actions), tuple(decisions),
                         sha(canonical(declarative_file_plan(config))))
