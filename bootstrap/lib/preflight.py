"""Read-only current-host diagnosis. No subprocess, shell, installer or notebook inference."""
import os
from pathlib import Path
import platform
import re
import shlex
import stat
import sys

ESSENTIALS = ('git', 'curl', 'tar', 'unzip', 'rg', 'fd', 'fdfind', 'python3')


class PreflightError(ValueError):
    pass


def field(value=None, status='not_detected', **extra):
    return {'status': status, 'value': value, **extra}


def parse_os_release(text):
    result = {}
    allowed = {'ID', 'ID_LIKE', 'VERSION_ID'}
    for line in text.splitlines():
        key, separator, value = line.partition('=')
        if not separator or key not in allowed:
            continue
        try:
            tokens = shlex.split(value, comments=True, posix=True)
        except ValueError:
            continue
        if len(tokens) != 1 or key in result:
            continue
        value = tokens[0]
        if key == 'ID_LIKE':
            words = value.split()
            if all(re.fullmatch('[a-zA-Z0-9_.-]+', word) for word in words):
                result[key] = words
        elif re.fullmatch('[a-zA-Z0-9_.-]+', value):
            result[key] = value
    return result


def os_release(path):
    try:
        # /etc/os-release may legitimately point to /usr/lib/os-release.
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_CLOEXEC)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > 65536:
                return {}
            data = os.read(fd, 65537)
            return parse_os_release(data.decode('utf-8')) if len(data) <= 65536 else {}
        finally:
            os.close(fd)
    except (OSError, UnicodeError):
        return {}


def valid_absolute(value):
    return (isinstance(value, str) and bool(value) and not any(ord(c) < 32 for c in value) and
            Path(value).is_absolute() and '..' not in Path(value).parts)


def path_field(value, source):
    try:
        info = Path(value).stat()
    except FileNotFoundError:
        return field(str(Path(value)), 'observed', source=source, exists=False)
    except OSError:
        return field(reason='path_unavailable')
    if not stat.S_ISDIR(info.st_mode):
        return field(status='invalid', reason='not_a_directory')
    return field(str(Path(value)), 'observed', source=source, exists=True)


def environment_paths(environ):
    result = {}
    home = environ.get('HOME')
    if not valid_absolute(home):
        result['HOME'] = field(status='invalid' if home is not None else 'not_detected')
    else:
        result['HOME'] = path_field(home, 'environment')
    defaults = {'XDG_CONFIG_HOME': '.config', 'XDG_DATA_HOME': '.local/share',
                'XDG_STATE_HOME': '.local/state', 'XDG_CACHE_HOME': '.cache'}
    for key, suffix in defaults.items():
        value = environ.get(key)
        if value is None or value == '':
            result[key] = (path_field(str(Path(home) / suffix), 'default_from_home')
                           if valid_absolute(home) else field(status='not_detected'))
        elif valid_absolute(value):
            result[key] = path_field(value, 'environment')
        else:
            result[key] = field(status='invalid')
    return result


def scan_commands(path_value):
    directories, rejected = [], 0
    # Relative/empty PATH segments are not searched; do not expose their raw values.
    for segment in (path_value or '').split(os.pathsep):
        if not valid_absolute(segment):
            rejected += 1
        elif segment not in directories:
            directories.append(segment)
    commands = {}
    for name in ESSENTIALS:
        candidates, resolved = [], set()
        for directory in directories:
            candidate = Path(directory) / name
            try:
                if candidate.is_file() and os.access(candidate, os.X_OK):
                    actual = str(candidate.resolve(strict=True))
                    if actual not in resolved:
                        candidates.append({'path': str(candidate), 'resolved': actual})
                        resolved.add(actual)
            except (OSError, RuntimeError):
                continue
        commands[name] = {'status': 'observed' if candidates else 'not_detected',
                          'selected': candidates[0] if candidates else None,
                          'candidates': candidates, 'conflict': len(candidates) > 1}
    return {'commands': commands, 'rejected_path_entries': rejected}


def space_at(path):
    if not valid_absolute(path):
        return field(status='not_applicable', reason='no_valid_path')
    candidate = Path(path)
    try:
        while not candidate.exists() and candidate != candidate.parent:
            candidate = candidate.parent
        info = os.statvfs(candidate)
        return field(info.f_bavail * info.f_frsize, 'observed', unit='bytes',
                     probe_path=str(candidate), target_exists=Path(path).exists())
    except OSError:
        return field(reason='space_unavailable')


def collect_preflight(policy, environ=None, release_file='/etc/os-release', machine=None, platform_name=None):
    if (not isinstance(policy, dict) or policy.get('id') != 'linuxmint' or
            not isinstance(policy.get('approved_releases'), list) or
            not all(isinstance(value, str) and re.fullmatch(r'\d+(?:\.\d+)*', value)
                    for value in policy['approved_releases'])):
        raise PreflightError('invalid_mint_policy')
    source = os.environ if environ is None else environ
    allowed = ['HOME', 'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME', 'XDG_CACHE_HOME',
               'PATH', 'XDG_CURRENT_DESKTOP', 'XDG_SESSION_TYPE', 'DESKTOP_SESSION']
    environ = {key: source[key] for key in allowed if key in source}
    platform_name = sys.platform if platform_name is None else platform_name
    release = os_release(release_file) if platform_name == 'linux' else {}
    detected = lambda key: field(release[key], 'observed') if key in release else field(
        status='not_detected' if platform_name == 'linux' else 'not_applicable')
    architecture = platform.machine() if machine is None else machine
    architecture = {'AMD64': 'x86_64', 'amd64': 'x86_64', 'arm64': 'aarch64'}.get(architecture, architecture)
    arch_field = field(architecture, 'observed') if isinstance(architecture, str) and re.fullmatch('[a-zA-Z0-9_-]+', architecture) else field()
    paths = environment_paths(environ)
    graphical = {}
    for key in ['XDG_CURRENT_DESKTOP', 'XDG_SESSION_TYPE', 'DESKTOP_SESSION']:
        value = environ.get(key)
        if value is None or value == '':
            graphical[key] = field()
        elif isinstance(value, str) and re.fullmatch('[a-zA-Z0-9_:.-]{1,80}', value):
            graphical[key] = field(value, 'observed')
        else:
            graphical[key] = field(status='invalid')
    commands = scan_commands(environ.get('PATH'))
    try:
        same_interpreter = os.path.samefile(sys.executable, '/usr/bin/python3')
    except OSError:
        same_interpreter = False
    interpreter = {'running_version': field(platform.python_version(), 'observed'),
                   'running_executable': field(sys.executable, 'observed'),
                   'system_available': os.path.isfile('/usr/bin/python3') and os.access('/usr/bin/python3', os.X_OK),
                   'system_version': field(platform.python_version(), 'observed') if same_interpreter else field(),
                   'running_is_system': same_interpreter, 'minimum_python_met': sys.version_info >= (3, 10)}
    compatibility, reasons = 'inconclusive', []
    if platform_name != 'linux':
        compatibility, reasons = 'unsupported', ['non_linux_host']
    elif release.get('ID') is None:
        reasons = ['distribution_not_detected']
    elif release['ID'] != 'linuxmint':
        compatibility, reasons = 'unsupported', ['id_must_be_linuxmint']
    elif arch_field['value'] != 'x86_64':
        compatibility, reasons = 'unsupported', ['unsupported_architecture']
    elif not release.get('VERSION_ID'):
        reasons = ['release_not_detected']
    elif not policy['approved_releases']:
        compatibility, reasons = 'not_approved', ['no_approved_mint_releases']
    elif release['VERSION_ID'] not in policy['approved_releases']:
        compatibility, reasons = 'unsupported', ['release_not_approved']
    else:
        compatibility = 'supported_diagnostic'
    if any(value['status'] != 'observed' for value in paths.values()):
        reasons.append('home_or_xdg_unavailable')
    if not interpreter['minimum_python_met']:
        reasons.append('python_too_old')
    space = {key: space_at(paths[key]['value']) for key in ['HOME', 'XDG_DATA_HOME', 'XDG_STATE_HOME']}
    return {'operation': 'preflight', 'scope': 'current-host-read-only', 'effects': [],
            'notebook_identity': field(), 'profile_activated': False,
            'distribution': {'id': detected('ID'), 'id_like': detected('ID_LIKE'), 'version': detected('VERSION_ID')},
            'architecture': arch_field, 'python': interpreter, 'paths': paths, 'graphical': graphical,
            'commands': commands['commands'], 'rejected_path_entries': commands['rejected_path_entries'],
            'free_space': space, 'package_actions': field(status='not_applicable'),
            'compatibility': {'status': compatibility, 'reasons': reasons, 'production_qualified': False,
                              'installations_allowed': False}}
