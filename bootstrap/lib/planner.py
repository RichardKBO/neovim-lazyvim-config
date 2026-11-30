"""Pure plan construction. No command execution, filesystem mutation or hardware probing."""
from pathlib import Path
from .manifest import LANGUAGES, ManifestError, dependency_order
from .fileplan import declarative_file_plan, config_for_profile
from .artifacts import artifact_plan
from .ownership import management_order, management_plan

MODULE_DEPENDENCIES = {
    'preflight': [], 'backup': ['preflight'], 'base': ['backup'],
    'kitty-fonts': ['base'], 'neovim': ['base'],
    'preferences': ['kitty-fonts', 'neovim'], 'toolchains': ['base'],
    'languages': ['neovim', 'toolchains'], 'debug-tools': ['languages'],
    'validation': ['preferences', 'debug-tools'], 'recovery': ['preflight'],
}


class PlanError(ValueError):
    pass


def normalize_selection(values, allowed, label):
    result = sorted(set(value.strip() for value in values if value.strip()))
    if not set(result) <= set(allowed):
        raise PlanError('Unknown ' + label + ' selection')
    return result


def module_order(selected):
    done, visiting, result = set(), set(), []

    def visit(name):
        if name not in MODULE_DEPENDENCIES or name in visiting:
            raise PlanError('Invalid module graph')
        if name in done:
            return
        visiting.add(name)
        for dependency in MODULE_DEPENDENCIES[name]:
            visit(dependency)
        visiting.remove(name)
        done.add(name)
        result.append(name)

    for name in sorted(selected):
        visit(name)
    return result


def expand_managed_path(template, home, xdg_config=None, xdg_data=None, repo=None):
    """Literal root substitution; never eval, shell expansion or variable interpolation."""
    roots = {'${HOME}': Path(home), '${XDG_CONFIG_HOME}': Path(xdg_config or Path(home) / '.config'),
             '${XDG_DATA_HOME}': Path(xdg_data or Path(home) / '.local/share')}
    if repo is not None:
        roots['${REPO}'] = Path(repo)
    for token, root in roots.items():
        if template.startswith(token + '/'):
            relative = Path(template[len(token) + 1:])
            if '..' in relative.parts or '${' in str(relative) or relative.is_absolute():
                raise PlanError('Unsafe managed path')
            return root / relative
    raise PlanError('Unknown managed path root')


def build_plan(bundle, profile_name, languages=None, modules=None):
    if profile_name not in bundle['profiles']:
        raise PlanError('Unknown machine profile')
    profile = bundle['profiles'][profile_name]
    languages = normalize_selection(profile['languages'] if languages is None else languages,
                                    LANGUAGES, 'language')
    requested = ['validation'] if modules is None else normalize_selection(modules, MODULE_DEPENDENCIES, 'module')
    if not requested:
        raise PlanError('At least one module is required')
    order = module_order(requested)
    selected = [entry['id'] for entry in bundle['dependencies'] if entry['enabled'] and
                entry['module'] in order and (not entry['languages'] or set(entry['languages']) & set(languages))]
    identifiers = management_order(bundle, selected)
    entries = {entry['id']: entry for entry in bundle['dependencies']}
    blockers = []
    for identifier in identifiers:
        entry = entries[identifier]
        if not entry['enabled']:
            blockers.append({'id': identifier, 'reason': 'required dependency is disabled'})
        if profile['target_architecture'] not in entry['architectures'] and not set(entry['architectures']) & {'any', 'source'}:
            blockers.append({'id': identifier, 'reason': 'target architecture unsupported'})
        if not entry['resolved']:
            blockers.append({'id': identifier, 'reason': 'dependency unresolved', 'missing': entry['unresolved']})
    if 'base' in order and not bundle['platform']['approved_releases']:
        blockers.append({'id': 'linuxmint', 'reason': 'installed release and package versions not approved'})
    blockers.extend({'id': module, 'reason': 'module execution not implemented in this core'} for module in order)
    plugins = []
    if 'neovim' in order:
        plugins = [{'name': plugin['name'], 'origin': plugin['origin'],
                    'commit': bundle['lock'][plugin['lock_key']]['commit']}
                   for plugin in sorted(bundle['plugins'], key=lambda p: p['name']) if plugin['enabled']]
    ownership = management_plan(bundle, identifiers, [p['name'] for p in plugins])
    blockers.extend(ownership.get('blockers', []))
    return {'operation': 'plan', 'profile': profile_name, 'languages': languages,
            'modules': order, 'dependency_order': identifiers,
            'dependencies': [{'id': name, 'version': entries[name]['version'],
                              'owner': entries[name]['owner'], 'resolved': entries[name]['resolved']}
                             for name in identifiers],
            'plugins': plugins, 'visual': profile['visual'],
            'execution_policy': {'sequential_heavy_operations': True, 'overwrite_existing': False,
                                 'implicit_updates': False, 'sudo': False},
            'file_plan': declarative_file_plan(config_for_profile(bundle['config'], profile_name), selected='preferences' in order),
            'artifact_plan': artifact_plan([entries[name] for name in identifiers]),
            'management_plan': ownership,
            'machine_probed': False, 'executable': False, 'effects': [], 'blockers': blockers}
