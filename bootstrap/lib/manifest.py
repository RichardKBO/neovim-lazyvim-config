"""Strict data validation using only the Python standard library. No probes or writes."""
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

BASELINE = '0e33ed172bc1698f03d75da95b00e995708633c3'
ROSLYN = 'd75930cc63bd5e3fb0cc9961965351e554e772f5'
LANGUAGES = {'csharp', 'cpp', 'java', 'kotlin', 'rust', 'go', 'python', 'ruby',
             'typescript', 'javascript', 'swift', 'php', 'sql', 'json', 'lua', 'shell', 'toml'}
MODULES = {'preflight', 'backup', 'base', 'kitty-fonts', 'neovim', 'preferences',
           'toolchains', 'languages', 'debug-tools', 'validation', 'recovery'}
OWNERS = {'apt', 'bootstrap', 'lazy', 'mason', 'mise', 'sdkman', 'rustup',
          'swiftly', 'pipx', 'npm', 'gem', 'dotnet-tool'}
METHODS = {'apt', 'release', 'git', 'lazy-locked', 'mason', 'mise', 'sdkman', 'rustup',
           'swiftly', 'pipx', 'npm', 'gem', 'dotnet-tool', 'build'}
ID = re.compile(r'^[a-z][a-z0-9_.-]*$')
SHA = re.compile(r'^[a-f0-9]{40}$')


class ManifestError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise ManifestError(message)


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'Duplicate JSON key')
        result[key] = value
    return result


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=no_duplicate_keys)
    except (OSError, ValueError) as exc:
        raise ManifestError('Cannot read valid JSON: ' + path.name) from exc


def validate_origin(origin):
    require(isinstance(origin, str) and bool(origin), 'Missing origin')
    parsed = urlsplit(origin)
    require(not parsed.username and not parsed.password and not parsed.query and not parsed.fragment,
            'Credentials, URL queries and fragments are not allowed in origins')
    require(parsed.scheme in {'https', 'distribution', 'local-source'}, 'Unsupported origin scheme')
    if parsed.scheme == 'https':
        require(bool(parsed.hostname), 'Invalid HTTPS origin')


def validate_version(version):
    if version is None:
        return
    require(isinstance(version, str) and bool(version), 'Invalid version')
    require(not re.search(r'latest|stable|rolling|nightly|\blts\b|[~^*<>=\s]', version, re.I),
            'Floating versions and ranges are forbidden')


def validate_dependency(entry):
    require(isinstance(entry, dict), 'Dependency must be an object')
    required = {'id', 'name', 'version', 'origin', 'architectures', 'owner', 'depends_on',
                'install', 'verification', 'recovery', 'integrity', 'module', 'languages',
                'enabled', 'resolved', 'unresolved'}
    require(required <= entry.keys(), 'Incomplete dependency entry')
    require(isinstance(entry['id'], str) and ID.fullmatch(entry['id']), 'Invalid dependency ID')
    require(isinstance(entry['name'], str) and entry['name'], 'Missing dependency name')
    validate_version(entry['version'])
    validate_origin(entry['origin'])
    require(entry['owner'] in OWNERS, 'Unknown dependency owner')
    require(entry['module'] in MODULES, 'Unknown dependency module')
    require(isinstance(entry['architectures'], list) and bool(entry['architectures']) and
            set(entry['architectures']) <= {'any', 'linux_x86_64', 'source'}, 'Invalid architecture')
    require(isinstance(entry['languages'], list) and set(entry['languages']) <= LANGUAGES,
            'Unknown dependency language')
    require(isinstance(entry['depends_on'], list) and all(isinstance(x, str) for x in entry['depends_on']),
            'Invalid dependencies')
    require(isinstance(entry['install'], dict) and entry['install'].get('method') in METHODS,
            'Unknown installation method')
    require(isinstance(entry['verification'], dict) and bool(entry['verification'].get('strategy')),
            'Missing verification strategy')
    require(isinstance(entry['recovery'], dict) and bool(entry['recovery'].get('strategy')),
            'Missing recovery strategy')
    require(type(entry['enabled']) is bool and type(entry['resolved']) is bool, 'Invalid state flag')
    require(isinstance(entry['unresolved'], list) and all(isinstance(x, str) for x in entry['unresolved']),
            'Invalid unresolved requirements')
    from .artifacts import ArtifactError, validate_artifact_metadata
    try:
        validate_artifact_metadata(entry)
    except ArtifactError as exc:
        raise ManifestError(str(exc)) from None
    integrity = entry['integrity']
    require(isinstance(integrity, dict) and integrity.get('kind') in {'sha256', 'git-commit', 'unresolved'},
            'Invalid integrity type')
    value = integrity.get('value')
    if integrity['kind'] == 'sha256':
        require(isinstance(value, str) and re.fullmatch('[a-f0-9]{64}', value), 'Invalid SHA256')
    elif integrity['kind'] == 'git-commit':
        require(isinstance(value, str) and SHA.fullmatch(value), 'Invalid commit')
    else:
        require(value is None, 'Unresolved integrity cannot contain a guessed value')
    if entry['resolved']:
        require(entry['version'] is not None and integrity['kind'] != 'unresolved' and
                not entry['unresolved'], 'Resolved dependency has missing requirements')
    else:
        require(bool(entry['unresolved']), 'Unresolved dependency needs a reason')


def dependency_order(entries, selected=None):
    ids = [entry['id'] for entry in entries]
    require(len(ids) == len(set(ids)), 'Duplicate dependency ID')
    mapping = {entry['id']: entry for entry in entries}
    done, visiting, result = set(), set(), []

    def visit(identifier):
        require(identifier in mapping, 'Unknown dependency reference')
        require(identifier not in visiting, 'Dependency cycle')
        if identifier in done:
            return
        visiting.add(identifier)
        for parent in mapping[identifier]['depends_on']:
            visit(parent)
        visiting.remove(identifier)
        done.add(identifier)
        result.append(identifier)

    for identifier in sorted(mapping if selected is None else selected):
        visit(identifier)
    return result


def validate_profile(profile):
    require(isinstance(profile, dict) and profile.get('schema_version') == 1, 'Invalid profile schema')
    require(isinstance(profile.get('id'), str) and ID.fullmatch(profile['id']), 'Invalid profile ID')
    require(profile.get('target_architecture') == 'linux_x86_64', 'Unsupported declared target')
    require(isinstance(profile.get('languages'), list) and set(profile['languages']) <= LANGUAGES,
            'Invalid profile languages')
    require(profile.get('existing_policy') == 'preserve', 'Existing configurations must be preserved')
    if 'workspaces' in profile:
        require(isinstance(profile['workspaces'], dict) and profile['workspaces'].get('create_initial_projects') is False,
                'Automatic initial projects are not authorized')
    visual = profile.get('visual', {})
    require(visual.get('kitty_background_opacity') == 0.70, 'Unexpected opacity baseline')
    require(visual.get('nvim_statusline_style') == 'bubbles_lego', 'Unexpected style baseline')
    require(visual.get('font_family') == 'PlemolJP Console Nerd Font', 'Unexpected font baseline')
    require(type(visual.get('t02_enabled')) is bool, 'T02 activation must be explicit')
    require(visual.get('background_blur') == 0 and visual.get('transparent_background_colors') == [],
            'Blur and extra transparent colors need separate approval')
    if profile['id'] == 'asus-mint-xfce':
        require(visual['t02_enabled'] is False, 'ASUS must not enable T02 automatically')
    if profile['id'] == 'desktop-legacy':
        require(visual['t02_enabled'] is True, 'Legacy T02 behavior must be preserved')


def validate_config(config):
    require(config.get('schema_version') == 1, 'Invalid configuration manifest schema')
    identifiers, destinations = set(), set()
    for entry in config.get('files', []):
        require(entry.get('id') not in identifiers, 'Duplicate configuration ID')
        identifiers.add(entry.get('id'))
        require(entry.get('policy') in {'preserve', 'reviewed-blocks-only', 'template-after-review'},
                'Unsafe configuration overwrite policy')
        for key in ['source', 'destination']:
            path = entry.get(key, '')
            require(isinstance(path, str) and path.startswith(('${HOME}/', '${XDG_CONFIG_HOME}/',
                    '${XDG_DATA_HOME}/', '${REPO}/')), 'Configuration path needs an approved root')
            require('..' not in Path(path).parts and not re.search(
                r'(^|/)(\.env(?:\.[^/]*)?|\.ssh|\.aws|\.codex|credentials|auth\.json|hosts\.yml)(/|$)', path),
                'Secret or escaping configuration path')
        require(entry['destination'] not in destinations, 'Duplicate configuration destination')
        destinations.add(entry['destination'])
    from .fileplan import FilePlanError, parse_operations
    try:
        parse_operations(config)
        from .fileplan import config_for_profile
        variants = config.get('operations_by_profile', {})
        require(isinstance(variants, dict), 'Invalid profile operation map')
        for profile in variants:
            parse_operations(config_for_profile(config, profile))
    except FilePlanError as exc:
        raise ManifestError('Invalid file operations: ' + str(exc)) from None


def _load_bundle(root):
    root = Path(root)
    directory = root / 'bootstrap/manifests'
    deps = read_json(directory / 'dependencies.json')
    require(deps.get('schema_version') == 1 and deps.get('baseline_sha') == BASELINE, 'Unexpected baseline')
    entries = deps.get('dependencies')
    require(isinstance(entries, list) and bool(entries), 'Missing dependencies')
    for entry in entries:
        validate_dependency(entry)
    dependency_order(entries)
    lock = read_json(root / 'lazy-lock.json')
    sources = read_json(directory / 'plugin-sources.json')
    require(sources.get('schema_version') == 1 and sources.get('baseline_sha') == BASELINE,
            'Invalid plugin manifest baseline')
    plugins = sources.get('plugins', [])
    require(len(plugins) == len(lock) and {p.get('name') for p in plugins} == set(lock),
            'Plugin sources must cover the lockfile exactly')
    for plugin in plugins:
        validate_origin(plugin.get('origin'))
        name = plugin['name']
        require(plugin.get('owner') == 'lazy' and plugin.get('lock_key') == name and
                type(plugin.get('enabled')) is bool, 'Invalid plugin ownership or lock reference')
        require(plugin.get('architectures') == ['any'] and
                plugin.get('depends_on') == ['git', 'neovim'] and
                plugin.get('install', {}).get('method') == 'lazy-locked' and
                bool(plugin.get('verification', {}).get('strategy')) and
                bool(plugin.get('recovery', {}).get('strategy')), 'Incomplete plugin contract')
        require(isinstance(lock[name], dict) and isinstance(lock[name].get('commit'), str) and
                SHA.fullmatch(lock[name]['commit']), 'Invalid locked plugin commit')
    roslyn = next((p for p in plugins if p['name'] == 'roslyn.nvim'), {})
    require(roslyn.get('origin') == 'https://github.com/RichardKBO/roslyn.nvim.git' and
            lock.get('roslyn.nvim', {}).get('commit') == ROSLYN, 'Roslyn fork/pin changed')
    lazy = next((entry for entry in entries if entry['id'] == 'lazy.nvim'), {})
    require(lazy.get('version') == lock.get('lazy.nvim', {}).get('commit'), 'Lazy bootstrap pin differs')
    config = read_json(directory / 'config-files.json')
    validate_config(config)
    platform = read_json(directory / 'platforms/linuxmint.json')
    require(platform.get('schema_version') == 1 and platform.get('id') == 'linuxmint' and
            isinstance(platform.get('approved_releases'), list), 'Invalid Mint platform contract')
    profiles = {}
    for name in ['desktop-legacy', 'asus-mint-xfce']:
        profile = read_json(root / ('bootstrap/profiles/' + name + '.json'))
        validate_profile(profile)
        require(profile['id'] == name, 'Profile filename and ID differ')
        profiles[name] = profile
    asset_catalog = None
    if (directory / 'assets.json').exists():
        from .assets import AssetError, validate_asset_bindings
        asset_catalog = read_json(directory / 'assets.json')
        try:
            validate_asset_bindings(config, asset_catalog, profiles)
        except AssetError as exc:
            raise ManifestError(str(exc)) from None
    management = deps.get('management')
    if management is not None:
        from .ownership import validate_management
        validate_management(management, entries, plugins, lock, deps.get('ownership_conflicts'))
    else:
        require(not any('integration' in entry for entry in entries), 'Management contract missing for integrated inventory')
    return {'dependencies': entries, 'plugins': plugins, 'lock': lock,
            'profiles': profiles, 'platform': platform, 'config': config, 'asset_catalog': asset_catalog,
            'management': management, 'ownership_conflicts': deps.get('ownership_conflicts', [])}


def load_bundle(root):
    try:
        return _load_bundle(root)
    except (TypeError, KeyError, AttributeError) as exc:
        raise ManifestError('Malformed manifest structure') from exc
