"""Run reviewed scenarios in self-created temporary HOME/XDG only; not production apply."""
import argparse
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from lib.assets import AssetError
from lib.fileplan import FilePlanError
from lib.manifest import ManifestError
from lib.laboratory import run_scenario


def main():
    cases = ['clean', 'existing', 'interruption', 'conflict', 'legacy', 'platform-rejection']
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenario', choices=cases + ['all'], default='all')
    parser.add_argument('--profile', choices=['asus-mint-xfce', 'desktop-legacy'], default='asus-mint-xfce')
    args = parser.parse_args()
    try:
        results = [run_scenario(Path(__file__).resolve().parents[1], case, args.profile)
                   for case in (cases if args.scenario == 'all' else [args.scenario])]
        print(json.dumps({'scope': 'laboratory only; simulated Mint release', 'results': results}, indent=2))
        return 0
    except (AssetError, FilePlanError, ManifestError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
