#!/usr/bin/env sh
set -eu

ROOT="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)"
cd "${ROOT}"

sh -n install.sh
sh -n scripts/verify.sh

python3 -B -m py_compile scripts/audit-slop.py scripts/garden_audit/*.py hooks/garden_hook.py tools/render_hosts.py tests/test_*.py
python3 -B tools/render_hosts.py --check

if [ "${GARDEN_SKIP_RUST:-0}" != "1" ]; then
  cd rust
  cargo clippy --all-targets -- -D warnings
  cargo test
  cargo build --release
  cd ..
  GARDEN_AUDIT_BIN="${ROOT}/rust/target/release/garden-audit" python3 -m unittest discover -s tests -p 'test_audit_slop.py' -v
fi

python3 -m unittest discover -s tests -p 'test_*.py' -v

python3 scripts/audit-slop.py . --engine python --format json > /dev/null
python3 scripts/audit-slop.py . --engine python --check > /dev/null
python3 scripts/audit-slop.py . --engine python --prose --check > /dev/null
if [ -x "${ROOT}/rust/target/release/garden-audit" ]; then
  "${ROOT}/rust/target/release/garden-audit" . --format json > /dev/null
  "${ROOT}/rust/target/release/garden-audit" . --check > /dev/null
  "${ROOT}/rust/target/release/garden-audit" . --prose --check > /dev/null
fi

sh install.sh --dry-run --all > /dev/null
sh install.sh --dry-run --project . > /dev/null

echo "verify: all gates passed"
