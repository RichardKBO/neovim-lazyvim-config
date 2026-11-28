"""Pure ownership reconciliation. No manager commands, probes, installs or PATH activation."""
import copy
import hashlib
import re
from urllib.parse import unquote
from .manifest import ManifestError, ROSLYN, dependency_order, validate_version
from .filesystem import relative_parts
from .state import canonical

POLICY_FLAGS = {'automatic_installation', 'automatic_updates', 'floating_versions',
                'overwrite_existing', 'remove_shared', 'path_activation', 'select_latest', 'real_execution'}
OWNER_METHODS = {'apt': {'apt'}, 'bootstrap': {'release', 'build'}, 'lazy': {'git', 'lazy-locked'},
                 **{x: {x} for x in ('mise', 'sdkman', 'rustup', 'swiftly', 'pipx', 'npm', 'gem', 'dotnet-tool', 'mason')},
                 'cargo': set(), 'uv': set()}


def need(value, code):
    if not value:
        raise ManifestError(code)


def strings(values):
    return isinstance(values, list) and all(isinstance(x, str) and x for x in values) and len(values) == len(set(values))


def portable(value):
    if value is None:
        return
    need(isinstance(value, str), 'management_path_type')
    match = re.fullmatch(r'\$\{(HOME|XDG_CONFIG_HOME|XDG_DATA_HOME|XDG_STATE_HOME|REPO)\}/(.+)', value)
    need(match is not None and '${' not in match[2] and '\\' not in match[2], 'management_path_not_portable')
    try:
        relative_parts(match[2])
    except ValueError:
        raise ManifestError('management_path_unsafe') from None


def location(value):
    need(isinstance(value, dict) and set(value) == {'root', 'basis', 'path_entries'}, 'management_location_fields')
    need(value['basis'] in {'proposal', 'pending', 'host-owned', 'consumer-source'}, 'management_location_basis')
    portable(value['root'])
    need(strings(value['path_entries']), 'management_path_entries')
    for entry in value['path_entries']:
        portable(entry)


def effective_entries(entries, management, plugins):
    """Manager provider edges supplement declared edges without changing the inventory."""
    result = copy.deepcopy(entries)
    for entry in result:
        provider = management['managers'][entry['owner']]['provider']
        parents = set(entry['depends_on'])
        if provider['kind'] in {'dependency', 'component'} and provider['id'] != entry['id']:
            parents.add(provider['id'])
        elif provider['kind'] == 'plugin':
            parents.update(plugins[provider['id']]['depends_on'])
            parents.add('lazy.nvim')
        entry['depends_on'] = sorted(parents)
    return result


def validate_management(management, entries, plugins, lock, conflicts):
    need(isinstance(management, dict) and set(management) == {'schema_version', 'policy', 'managers', 'components'}, 'management_fields')
    need(management['schema_version'] == 1, 'management_schema')
    policy = management['policy']
    need(isinstance(policy, dict) and set(policy) == POLICY_FLAGS and all(v is False for v in policy.values()), 'management_automatic_effects_forbidden')
    managers = management['managers']
    need(isinstance(managers, dict) and set(managers) == set(OWNER_METHODS), 'management_manager_coverage')
    deps = {d['id']: d for d in entries}
    plugin_map = {p['name']: p for p in plugins}
    if 'lazy.nvim' in deps and 'lazy.nvim' in plugin_map:
        seed=deps['lazy.nvim'];alias=plugin_map['lazy.nvim']
        need(seed['owner']==alias['owner']=='lazy' and seed['origin']==alias['origin'] and seed['version']==lock['lazy.nvim']['commit'], 'lazy_manager_alias_conflict')
    if 'roslyn.nvim' in plugin_map:
        need(plugin_map['roslyn.nvim']['origin']=='https://github.com/RichardKBO/roslyn.nvim.git' and lock['roslyn.nvim']['commit']==ROSLYN, 'roslyn_fork_or_pin_changed')
    for name, manager in managers.items():
        need(isinstance(manager, dict) and set(manager) == {'provider', 'methods', 'roles', 'pinning', 'location', 'verification', 'recovery', 'readiness', 'pending'}, 'manager_contract_fields')
        need(strings(manager['methods']) and set(manager['methods']) == OWNER_METHODS[name], 'manager_method_mismatch')
        need(strings(manager['roles']) and strings(manager['pending']), 'manager_roles_or_pending')
        for key in ('pinning', 'verification', 'recovery'):
            need(isinstance(manager[key], str) and manager[key], 'manager_missing_strategy')
        need(manager['readiness'] in {'lab-core-available', 'contract-ready', 'audit-required'}, 'manager_readiness')
        location(manager['location'])
        provider = manager['provider']
        need(isinstance(provider, dict) and set(provider) == {'kind', 'id', 'seed'}, 'manager_provider_fields')
        need(provider['kind'] in {'dependency', 'component', 'plugin', 'host', 'internal', 'unrecorded'}, 'manager_provider_kind')
        need(provider['seed'] in {'owner-managed', 'host-platform', 'internal-engine', 'git-lock', 'bundled-seed-audit', 'component', 'plugin-lock', 'unobserved'}, 'manager_seed_policy')
        if name=='mason':
            need(provider['kind']=='plugin' and provider['id']=='mason.nvim', 'mason_provider_must_be_installer_plugin')
        if provider['kind'] in {'dependency', 'component'}:
            need(provider['id'] in deps, 'manager_provider_dependency_missing')
        elif provider['kind'] == 'plugin':
            need(provider['id'] in plugin_map and provider['id'] in lock, 'manager_provider_plugin_missing')
        else:
            need(provider['id'] is None, 'manager_provider_unrecorded_id')
        if provider['kind'] == 'dependency' and deps[provider['id']]['owner'] == name:
            need(provider['seed'] in {'git-lock', 'bundled-seed-audit'}, 'manager_self_bootstrap_unexplained')
        need('version' not in manager and 'origin' not in manager, 'manager_duplicate_version_authority')
    identities = {}
    for entry in entries:
        need(entry['owner'] in managers and entry['install']['method'] in managers[entry['owner']]['methods'], 'tool_owner_method_conflict')
        if entry['owner']=='mason':
            purl=entry.get('package_id')
            need(isinstance(purl,str) and purl.startswith('pkg:') and '@' in purl, 'mason_package_reference_missing')
            receipt_version=unquote(purl.rsplit('@',1)[1].split('?',1)[0].split('#',1)[0])
            need(receipt_version==entry['version'], 'mason_receipt_version_conflict')
        item = entry.get('integration')
        need(isinstance(item, dict) and set(item) == {'identity', 'function', 'scope', 'executables', 'configurators', 'consumers', 'location', 'path_resolution'}, 'tool_integration_fields')
        need(isinstance(item['identity'], str) and item['identity'], 'tool_identity_missing')
        need(item['identity'] not in identities, 'multiple_installation_authorities_or_versions')
        identities[item['identity']] = entry['id']
        need(isinstance(item['function'], str) and item['function'], 'tool_function_missing')
        need(item['scope'] in {'host', 'user', 'fixture-only', 'optional'}, 'tool_installation_scope')
        for key in ('executables', 'configurators', 'consumers'):
            need(strings(item[key]), 'tool_integration_list')
        need(all(re.fullmatch(r'[A-Za-z0-9_.+-]+', n) for n in item['executables']), 'executable_label_not_command')
        location(item['location'])
        resolver = item['path_resolution']
        need(isinstance(resolver, dict) and set(resolver) == {'kind', 'endpoints', 'verified'}, 'tool_resolver_fields')
        need(resolver['kind'] in {'host', 'manager-selection', 'explicit-consumer', 'project-local', 'pending'}, 'tool_resolver_kind')
        need(resolver['verified'] is False and strings(resolver['endpoints']), 'resolver_cannot_claim_probed')
        for endpoint in resolver['endpoints']:
            portable(endpoint)
    components = management['components']
    need(isinstance(components, list), 'management_components')
    component_ids = set()
    for component in components:
        need(isinstance(component, dict) and set(component) == {'id', 'dependency', 'function', 'version_field', 'availability'}, 'component_fields')
        need(component['id'] not in component_ids and component['dependency'] in deps, 'component_identity_or_provider')
        component_ids.add(component['id'])
        need(component['availability'] in {'pending', 'bundle-reviewed'}, 'component_availability')
        need(isinstance(component['function'], str) and component['function'], 'component_function')
        field = component['version_field']
        need(field is None or field == 'runtime_requirements.bundled_runtime.observed_java_version', 'component_version_authority')
        if field:
            value = deps[component['dependency']]
            for part in field.split('.'):
                need(isinstance(value, dict) and part in value, 'component_version_field_missing')
                value = value[part]
            validate_version(value)
    need(isinstance(conflicts, list), 'management_conflicts')
    names = set()
    for conflict in conflicts:
        need(isinstance(conflict, dict) and set(conflict) == {'name', 'candidates', 'policy', 'dependencies', 'components', 'plugins', 'evidence'}, 'management_conflict_fields')
        need(conflict['name'] not in names and isinstance(conflict['name'], str), 'duplicate_management_conflict')
        names.add(conflict['name'])
        for key in ('candidates', 'dependencies', 'components', 'plugins', 'evidence'):
            need(strings(conflict[key]), 'management_conflict_list')
        need(set(conflict['dependencies']) <= set(deps) and set(conflict['components']) <= component_ids and set(conflict['plugins']) <= set(plugin_map), 'management_conflict_reference')
        need(isinstance(conflict['policy'], str) and conflict['policy'], 'management_conflict_policy')
    dependency_order(effective_entries(entries, management, plugin_map))


def management_order(bundle, selected=None):
    if bundle.get('management') is None:
        return dependency_order(bundle['dependencies'], selected)
    effective = effective_entries(bundle['dependencies'], bundle['management'], {p['name']: p for p in bundle['plugins']})
    return dependency_order(effective, selected)


def installation_order(entries, plugins, managers):
    """A plugin can provide a package manager, so package and plugin nodes share a DAG."""
    nodes=[]
    for d in entries:
        parents=['dependency:'+n for n in d['depends_on']]
        provider=managers[d['owner']]['provider']
        if provider['kind']=='plugin':
            parents.append('dependency:lazy.nvim' if provider['id']=='lazy.nvim' else 'plugin:'+provider['id'])
        nodes.append({'id':'dependency:'+d['id'],'depends_on':sorted(set(parents))})
    for p in plugins:
        if p['name']=='lazy.nvim':continue
        nodes.append({'id':'plugin:'+p['name'],'depends_on':sorted({'dependency:'+n for n in p['depends_on']}|{'dependency:lazy.nvim'})})
    return dependency_order(nodes)


def reconcile_requests(entries, requests):
    """Compare optional consumer requests to canonical pins; never pick a winner/latest."""
    deps = {d['id']: d for d in entries}
    conflicts = []
    for item in requests:
        need(isinstance(item, dict) and set(item) == {'dependency', 'version', 'installer'}, 'ownership_request_fields')
        need(item['dependency'] in deps, 'ownership_request_unknown_tool')
        validate_version(item['version'])
        d = deps[item['dependency']]
        if item['version'] != d['version']:
            conflicts.append({'id': d['id'], 'reason': 'version request conflicts with canonical pin'})
        if item['installer'] != d['owner']:
            conflicts.append({'id': d['id'], 'reason': 'installation authority conflict'})
    return sorted(conflicts, key=lambda c: (c['id'], c['reason']))


def management_plan(bundle, selected=None, selected_plugins=None, requests=None):
    management = bundle.get('management')
    if management is None:
        return {'available': False, 'executable': False, 'effects': []}
    validate_management(management, bundle['dependencies'], bundle['plugins'], bundle['lock'], bundle['ownership_conflicts'])
    effective = effective_entries(bundle['dependencies'], management, {p['name']: p for p in bundle['plugins']})
    order = dependency_order(effective)
    units=installation_order(effective,bundle['plugins'],management['managers'])
    deps = {d['id']: d for d in effective}
    selected = set(management_order(bundle, [d['id'] for d in bundle['dependencies'] if d['enabled']]) if selected is None else selected)
    chosen_plugins = {p['name'] for p in bundle['plugins'] if p['enabled']} if selected_plugins is None else set(selected_plugins)
    need(selected <= set(deps), 'management_selection_unknown_tool')
    need(chosen_plugins <= {p['name'] for p in bundle['plugins']}, 'management_selection_unknown_plugin')
    conflicts = bundle['ownership_conflicts']
    rows = []
    for index, identifier in enumerate(order):
        d = deps[identifier]
        integration = d['integration']
        family = management['managers'][d['owner']]
        rows.append({'id': identifier, 'kind': 'dependency', 'installation_node': 'dependency:'+identifier,
            'function': integration['function'], 'version': d['version'], 'observed_version': d.get('observed_version'),
            'version_authority': 'dependencies.json:dependencies.'+identifier+'.version',
            'version_state': 'pending' if d['version'] is None else 'fixed-reference', 'installer': d['owner'],
            'origin': d['origin'], 'mechanism': d['install']['method'], 'package_id': d.get('package_id'),
            'pinning': family['pinning'], 'integrity': copy.deepcopy(d['integrity']),
            'dependencies': d['depends_on'], 'order_index': units.index('dependency:'+identifier), 'installation_scope': integration['scope'],
            'location': copy.deepcopy(integration['location']), 'path_resolution': copy.deepcopy(integration['path_resolution']),
            'roles': {'installer': d['owner'], 'configurators': integration['configurators'], 'consumers': integration['consumers'], 'resolver': integration['path_resolution']['kind']},
            'conflicts': [c['name'] for c in conflicts if identifier in c['dependencies']],
            'verification': {'manager': family['verification'], 'tool': d['verification']['strategy'], 'proposed_executables': integration['executables'], 'runtime_probed': False},
            'update_recovery': {'automatic_updates': False, 'manager_recovery': family['recovery'], 'tool_recovery': d['recovery']['strategy'], 'remove_shared': False},
            'enabled': d['enabled'], 'selected': identifier in selected, 'artifact_resolved': d['resolved'],
            'installation_disposition': 'fixture-reference-only' if integration['scope']=='fixture-only' else 'disabled-reference' if not d['enabled'] else 'pending-managed-tool',
            'pending': list(d['unresolved'])+list(family['pending']), 'executable': False})
    plugin_nodes = []
    for p in sorted(bundle['plugins'], key=lambda p: p['name']):
        name = p['name']
        node = 'dependency:lazy.nvim' if name == 'lazy.nvim' else 'plugin:'+name
        runtime_roles = ['configuration-or-consumption; exact role requires per-plugin audit']
        if name == 'mason.nvim':
            runtime_roles = ['external-package-installer', 'PATH-provider; pending controlled activation']
        elif name in {'mason-lspconfig.nvim', 'mason-nvim-dap.nvim'}:
            runtime_roles = ['configurator', 'possible automatic installation trigger; controlled gate pending']
        elif name == 'nvim-treesitter':
            runtime_roles = ['grammar-configurator', 'grammar-installation trigger; inputs unsealed']
        rows.append({'id': name, 'kind': 'plugin', 'installation_node': node,
            'function': 'Neovim plugin; '+', '.join(runtime_roles), 'version': bundle['lock'][p['lock_key']]['commit'],
            'version_authority': 'lazy-lock.json:'+p['lock_key']+'.commit', 'version_state': 'git-pin',
            'installer': 'lazy', 'origin': p['origin'], 'mechanism': p['install']['method'],
            'pinning': 'exact origin and lock commit; never infer Mason executable versions from this pin',
            'dependencies': sorted(set(p['depends_on']+([] if name == 'lazy.nvim' else ['lazy.nvim']))),
            'order_index': units.index(node),
            'installation_scope': 'user', 'location': {'root': '${XDG_DATA_HOME}/nvim/lazy/'+name, 'basis': 'proposal', 'path_entries': []},
            'path_resolution': {'kind': 'pending', 'endpoints': [], 'verified': False},
            'roles': {'installer': 'lazy', 'configurators': runtime_roles, 'consumers': ['Neovim'], 'resolver': 'Neovim runtimepath; not shell PATH'},
            'conflicts': [c['name'] for c in conflicts if name in c['plugins']],
            'verification': p['verification'], 'update_recovery': {'automatic_updates': False, 'tool_recovery': p['recovery']['strategy'], 'remove_shared': False},
            'enabled': p['enabled'], 'selected': name in chosen_plugins, 'pending': ['Controlled activation without automatic external installs; no plugin executed'], 'executable': False})
        if name != 'lazy.nvim':
            plugin_nodes.append(node)
    manager_rows = []
    for name, family in sorted(management['managers'].items()):
        provider = family['provider']
        value = {**copy.deepcopy(family), 'id': name, 'manager_version': None, 'provider_version': None, 'origin': None, 'provider_origin': None, 'executable': False}
        if provider['kind'] in {'dependency', 'component'}:
            d = deps[provider['id']]
            value['provider_version'], value['provider_origin'] = d['version'], d['origin']
            if provider['kind'] == 'dependency':
                value['manager_version'] = d['version']
                value['origin'] = d['origin']
        elif provider['kind'] == 'plugin':
            p = next(p for p in bundle['plugins'] if p['name'] == provider['id'])
            value['manager_version'] = bundle['lock'][p['lock_key']]['commit']
            value['origin'] = p['origin']
            value['provider_origin'] = p['origin']
        manager_rows.append(value)
    result = {'available': True, 'scope': 'declarative ownership; no installation/activation',
        'inventory_counts': {'dependencies': len(deps), 'plugins': len(bundle['plugins'])},
        'policy': copy.deepcopy(management['policy']), 'managers': manager_rows, 'components': copy.deepcopy(management['components']),
        'dependency_order': order, 'installation_nodes': units,
        'rows': rows, 'known_conflicts': copy.deepcopy(conflicts),
        'request_conflicts': reconcile_requests(effective, [] if requests is None else requests), 'executable': False, 'effects': []}
    result['blockers'] = list(result['request_conflicts']) + [
        {'id': c['name'], 'reason': 'ownership/PATH/consumer selection audit pending'} for c in conflicts
        if set(c['dependencies']) & selected or set(c['plugins']) & chosen_plugins]
    for owner in sorted({deps[n]['owner'] for n in selected}):
        provider=management['managers'][owner]['provider']
        if provider['kind'] in {'dependency','component'} and not deps[provider['id']]['enabled']:
            result['blockers'].append({'id':owner,'reason':'manager provider dependency disabled'})
        elif provider['kind']=='plugin' and not next(p for p in bundle['plugins'] if p['name']==provider['id'])['enabled']:
            result['blockers'].append({'id':owner,'reason':'manager provider plugin disabled'})
    result['plan_sha256'] = hashlib.sha256(canonical(result)).hexdigest()
    return result
