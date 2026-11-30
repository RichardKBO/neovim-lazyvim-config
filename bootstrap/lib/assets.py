"""Reviewed text assets only. No downloads, executable manifest fields or private discovery."""
import json
from pathlib import Path
import re
from .filesystem import SafeRoot, SafetyError, relative_parts, sha
from .fileplan import FilePlanError, config_for_profile, ensure, parse_operations


class AssetError(ValueError):
    pass


def check(condition, code):
    if not condition:
        raise AssetError(code)


def validate_catalog(catalog):
    try:
        check(catalog['schema_version'] == 1 and isinstance(catalog['assets'], list), 'invalid_asset_catalog')
        seen = set()
        for asset in catalog['assets']:
            check(set(asset) == {'id', 'path', 'sha256', 'kind', 'origin', 'license', 'license_file'}, 'unknown_asset_field')
            check(isinstance(asset['id'], str) and re.fullmatch('[a-z][a-z0-9_-]*', asset['id']) and asset['id'] not in seen, 'duplicate_or_invalid_asset')
            seen.add(asset['id'])
            relative_parts(asset['path'])
            check(asset['path'].startswith(('bootstrap/assets/', 'bootstrap/profiles/', 'formatters/')), 'asset_source_not_allowed')
            check(isinstance(asset['sha256'], str) and re.fullmatch('[a-f0-9]{64}', asset['sha256']), 'asset_digest_missing')
            check(asset['kind'] == 'text' and asset['origin'] == 'project-reviewed' and
                  asset['license'] == 'Apache-2.0' and asset['license_file'] == 'LICENSE', 'unreviewed_asset')
        for artifact in catalog.get('external_artifacts', []):
            check(artifact.get('included') is False and artifact.get('status') == 'blocked', 'external_artifact_not_authorized')
            check(artifact.get('unresolved') and artifact.get('sha256') is None, 'external_artifact_state_invalid')
    except (KeyError, TypeError, AttributeError, SafetyError):
        raise AssetError('invalid_asset_catalog') from None


def validate_asset_bindings(config, catalog, profiles):
    validate_catalog(catalog)
    entries = {asset['id']: asset for asset in catalog['assets']}
    check(set(config.get('operations_by_profile', {})) <= set(profiles), 'unknown_asset_profile')
    for profile in profiles:
        try:
            operations = parse_operations(config_for_profile(config, profile))
        except FilePlanError:
            raise AssetError('invalid_profile_file_plan') from None
        for operation in operations:
            check(operation.asset_id in entries, 'asset_missing_or_blocked')
            check(operation.sha256 == entries[operation.asset_id]['sha256'], 'operation_asset_digest_mismatch')


def resolve_assets(repo, catalog, identifiers):
    validate_catalog(catalog)
    entries = {asset['id']: asset for asset in catalog['assets']}
    requested = set(identifiers)
    check(requested <= entries.keys(), 'asset_missing_or_blocked')
    resolved = {}
    try:
        with SafeRoot(Path(repo)) as source:
            for identifier in sorted(requested):
                entry = entries[identifier]
                record = source.read(entry['path'])
                check(record is not None and sha(record[0]) == entry['sha256'], 'asset_integrity')
                check(b'\x00' not in record[0], 'binary_asset_not_authorized')
                record[0].decode('utf-8')
                resolved[identifier] = record[0]
    except (OSError, SafetyError, UnicodeError):
        raise AssetError('unsafe_or_unavailable_asset') from None
    return resolved


def validate_workspaces(catalog):
    try:
        check(catalog['schema_version'] == 1 and catalog['create_initial_projects'] is False, 'initial_projects_not_authorized')
        for key, entry in catalog['roots'].items():
            check(re.fullmatch('[a-z][a-z0-9_-]*', key) and re.fullmatch('NVIM_[A-Z_]+_ROOT', entry['environment']), 'invalid_workspace_root')
            check(entry['default'].startswith('${HOME}/'), 'workspace_default_not_portable')
            relative_parts(entry['default'][8:])
        for command, entry in catalog['shortcuts'].items():
            check(re.fullmatch('[a-z][a-z0-9-]*', command) and entry['root'] in catalog['roots'], 'invalid_workspace_shortcut')
            if entry['relative']:
                relative_parts(entry['relative'])
    except (KeyError, TypeError, AttributeError, SafetyError):
        raise AssetError('invalid_workspace_catalog') from None


def resolve_workspace(catalog, command, home, overrides=None):
    validate_workspaces(catalog)
    check(command in catalog['shortcuts'], 'unknown_workspace_shortcut')
    home = Path(home)
    check(home.is_absolute() and '..' not in home.parts, 'invalid_workspace_home')
    shortcut = catalog['shortcuts'][command]
    root = catalog['roots'][shortcut['root']]
    values = {} if overrides is None else overrides
    path = values.get(root['environment']) or str(home / root['default'][8:])
    check(isinstance(path, (str, Path)) and not any(ord(c) < 32 for c in str(path)), 'invalid_workspace_path')
    path = Path(path)
    check(path.is_absolute() and '..' not in path.parts, 'invalid_workspace_path')
    relative_parts('/'.join(path.parts[1:]))
    return path / shortcut['relative'] if shortcut['relative'] else path
