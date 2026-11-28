"""MIG-04B: validate, plan and inspect the current host; never execute installers."""
import argparse
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.manifest import ManifestError, load_bundle
from lib.planner import PlanError, build_plan
from lib.preflight import PreflightError, collect_preflight
from lib.fileplan import FilePlanError
from lib.assets import AssetError, resolve_assets


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', metavar='{validate,plan,preflight}')
    parser.add_argument('--profile')
    parser.add_argument('--languages', default=None, help='Comma-separated IDs; empty selects none')
    parser.add_argument('--modules', default=None, help='Comma-separated IDs; dependencies are included')
    parser.add_argument('--dry-run', action='store_true', help='Explicit read-only planning; no logs/files')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1],
                        help='Repository root, including lockfile and bootstrap data')
    args = parser.parse_args(argv)
    if args.operation in {'apply', 'verify', 'resume', 'recover'}:
        print('Operacao nao implementada neste nucleo: nenhuma acao executada.', file=sys.stderr)
        return 4
    if args.operation not in {'validate', 'plan', 'preflight'}:
        parser.error('Unknown read-only operation')
    try:
        bundle = load_bundle(args.root)
        if args.operation == 'validate':
            result = {'operation': 'validate', 'valid': True,
                      'dependencies': len(bundle['dependencies']),
                      'locked_plugins': len(bundle['plugins']), 'effects': []}
            if bundle.get('asset_catalog') is not None:
                catalog = bundle['asset_catalog']
                result['assets_verified'] = len(resolve_assets(args.root, catalog, [entry['id'] for entry in catalog['assets']]))
            code = 0
        elif args.operation == 'preflight':
            if args.profile is not None and args.profile not in bundle['profiles']:
                raise PreflightError('unknown_requested_profile')
            result = collect_preflight(bundle['platform'])
            result['requested_profile'] = args.profile
            code = 0 if result['compatibility']['status'] == 'supported_diagnostic' else 3
        else:
            if not args.profile:
                raise PlanError('An explicit machine profile is required')
            languages = None if args.languages is None else args.languages.split(',')
            modules = None if args.modules is None else args.modules.split(',')
            result = build_plan(bundle, args.profile, languages, modules)
            code = 3 if result['blockers'] else 0
        print(json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False))
        return code
    except (ManifestError, PlanError, FilePlanError, PreflightError, AssetError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
