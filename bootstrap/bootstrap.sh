#!/usr/bin/env bash
set -euo pipefail

# Use the system interpreter, independently of mise activation and project shims.
if [[ ! -x /usr/bin/python3 ]]; then
  printf '%s\n' 'Python de sistema ausente; nenhuma instalacao foi executada.' >&2
  exit 2
fi
bootstrap_path="${BASH_SOURCE[0]}"
case "$bootstrap_path" in
  */*) bootstrap_dir="${bootstrap_path%/*}" ;;
  *) bootstrap_dir=. ;;
esac
bootstrap_dir="$(CDPATH= cd -- "$bootstrap_dir" && pwd)"
exec /usr/bin/python3 -I -B "$bootstrap_dir/runner.py" "$@"
