#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "${ROOT}"

sh -n install.sh
sh -n scripts/verify.sh

python3 -m py_compile scripts/audit-slop.py scripts/garden_audit/*.py tests/test_audit_slop.py
python3 -m unittest discover -s tests -p 'test_*.py' -v

python3 scripts/audit-slop.py . --format json > /dev/null
python3 scripts/audit-slop.py . --check > /dev/null

sh install.sh --dry-run --all > /dev/null
sh install.sh --dry-run --project . > /dev/null

echo "verify: all gates passed"
