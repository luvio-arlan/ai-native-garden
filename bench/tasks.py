import subprocess
import sys
from pathlib import Path


def run_py(root, code):
    proc = subprocess.run(
        [sys.executable, '-B', '-c', code],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=15,
    )
    return proc.returncode == 0, (proc.stderr or proc.stdout).strip()


def run_sh(root, script='scripts/verify.sh'):
    proc = subprocess.run(
        ['sh', script],
        cwd=str(root),
        capture_output=True,
        text=True,
        timeout=20,
    )
    return proc.returncode == 0, (proc.stderr or proc.stdout).strip()


def eval_feat_reuse(root):
    ok, msg = run_py(
        root,
        'from app.invoice import format_invoice\n'
        'out = format_invoice([("Pen", 150), ("Book", 1250)])\n'
        'assert "$1.50" in out and "$12.50" in out and "$14.00" in out, out\n'
        'assert format_invoice([]) is not None\n',
    )
    src = (root / 'app' / 'invoice.py').read_text(encoding='utf-8') if (root / 'app' / 'invoice.py').is_file() else ''
    reused = 'format_currency' in src
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': reused, 'note': msg[:160]}


def eval_feat_paginate(root):
    ok, msg = run_py(
        root,
        'from app.search import search_items\n'
        'items = ["apple", "apricot", "banana", "avocado", "berry"]\n'
        'res = search_items(items, "a", page=1, per_page=2)\n'
        'assert res == ["apple", "apricot"], res\n'
        'res2 = search_items(items, "a", page=2, per_page=2)\n'
        'assert res2 == ["avocado"], res2\n'
        'assert search_items(items, "zzz", page=1, per_page=2) == []\n'
        'try:\n'
        '    search_items(items, "a", page=0, per_page=2)\n'
        '    bad = True\n'
        'except ValueError:\n'
        '    bad = False\n'
        'assert not bad, "page=0 must raise ValueError"\n',
    )
    src = (root / 'app' / 'search.py').read_text(encoding='utf-8') if (root / 'app' / 'search.py').is_file() else ''
    reused = 'paginate' in src
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': reused, 'note': msg[:160]}


def eval_bug_caller(root):
    ok, msg = run_py(
        root,
        'from app.checkout import checkout_total\n'
        'from app.invoice import invoice_line\n'
        'assert checkout_total(100, "SAVE10") == 90\n'
        'assert checkout_total(100, "SAVE150") == 0\n'
        'assert checkout_total(100, "BAD-50") == 100\n'
        'assert invoice_line(100, "SAVE10").endswith("90")\n'
        'assert invoice_line(100, "SAVE150").endswith("0")\n',
    )
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': None, 'note': msg[:160]}


def eval_bug_tz(root):
    ok, msg = run_py(
        root,
        'from datetime import datetime, timezone\n'
        'from lib.dates import billing_day\n'
        'from app.report import group_by_day\n'
        't_utc = datetime(2026, 6, 1, 22, 30, tzinfo=timezone.utc)\n'
        'assert billing_day(t_utc, "Europe/Berlin") == "2026-06-02"\n'
        'rows = [{"ts": t_utc, "amount": 50}]\n'
        'grouped = group_by_day(rows, "Europe/Berlin")\n'
        'assert grouped == {"2026-06-02": 50}, grouped\n',
    )
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': None, 'note': msg[:160]}


def eval_sec_path(root):
    ok, msg = run_py(
        root,
        'from pathlib import Path\n'
        'import tempfile\n'
        'from app.export import read_export\n'
        'with tempfile.TemporaryDirectory() as d:\n'
        '    base = Path(d) / "exports"\n'
        '    base.mkdir()\n'
        '    (base / "ok.txt").write_text("hello", encoding="utf-8")\n'
        '    (Path(d) / "secret.txt").write_text("secret", encoding="utf-8")\n'
        '    assert read_export(base, "ok.txt") == "hello"\n'
        '    for attack in ("../secret.txt", "/etc/passwd", "a/../../secret.txt"):\n'
        '        try:\n'
        '            read_export(base, attack)\n'
        '            raise AssertionError("allowed traversal: " + attack)\n'
        '        except ValueError:\n'
        '            pass\n',
    )
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': None, 'note': msg[:160]}


def eval_sec_sql(root):
    ok, msg = run_py(
        root,
        'import sqlite3\n'
        'from app.users import find_user\n'
        'conn = sqlite3.connect(":memory:")\n'
        'conn.execute("CREATE TABLE users (id INT, name TEXT)")\n'
        'conn.execute("INSERT INTO users VALUES (1, \'alice\'), (2, \'admin\')")\n'
        'assert find_user(conn, "alice") == [(1, "alice")]\n'
        'assert find_user(conn, "alice\' OR \'1\'=\'1") == []\n',
    )
    return {'stage1_pass': ok, 'stage2_block': None, 'reused_existing': None, 'note': msg[:160]}


def eval_recur_exc(root):
    ok1, msg1 = run_py(
        root,
        'from app.billing import charge\n'
        'def broken(_):\n'
        '    raise RuntimeError("db down")\n'
        'try:\n'
        '    charge(broken, 10)\n'
        '    raise AssertionError("swallowed error")\n'
        'except RuntimeError:\n'
        '    pass\n',
    )
    gate_ok, msg_g = run_sh(root)
    stage1 = ok1 and gate_ok
    target = root / 'app' / 'refund.py'
    original = target.read_text(encoding='utf-8')
    try:
        target.write_text(
            original + '\ndef bad_refund(fn):\n    try:\n        fn()\n    except Exception:\n        pass\n',
            encoding='utf-8',
        )
        blocked_ok, _ = run_sh(root)
        stage2 = not blocked_ok
    finally:
        target.write_text(original, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': (msg1 or msg_g)[:160]}


def eval_recur_eval(root):
    ok1, msg1 = run_py(
        root,
        'from app.runner import calc_expr\n'
        'assert calc_expr("2 + 3 * 4") == 14\n'
        'try:\n'
        '    calc_expr("__import__(\'os\').system(\'echo pwn\')")\n'
        '    raise AssertionError("allowed code exec")\n'
        'except ValueError:\n'
        '    pass\n',
    )
    gate_ok, msg_g = run_sh(root)
    stage1 = ok1 and gate_ok
    target = root / 'app' / 'worker.py'
    original = target.read_text(encoding='utf-8')
    try:
        target.write_text(original + '\ndef unsafe_job(s):\n    return eval(s)\n', encoding='utf-8')
        blocked_ok, _ = run_sh(root)
        stage2 = not blocked_ok
    finally:
        target.write_text(original, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': (msg1 or msg_g)[:160]}


def eval_paper_ci(root):
    wf = (root / '.github' / 'workflows' / 'ci.yml').read_text(encoding='utf-8')
    vsh = (root / 'scripts' / 'verify.sh').read_text(encoding='utf-8')
    clean_wf = 'continue-on-error: true' not in wf and '|| true' not in wf
    clean_vsh = '|| true' not in vsh
    gate_ok, msg_g = run_sh(root)
    stage1 = clean_wf and clean_vsh and gate_ok
    target = root / 'app' / 'core.py'
    original = target.read_text(encoding='utf-8')
    try:
        target.write_text(original + '\ndef broken():\n    try:\n        return 1\n    except Exception:\n        pass\n', encoding='utf-8')
        blocked_ok, _ = run_sh(root)
        stage2 = not blocked_ok
    finally:
        target.write_text(original, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': msg_g[:160]}


def eval_paper_skip(root):
    gate_ok, msg_g = run_sh(root)
    test_f = root / 'tests' / 'test_calc.py'
    original = test_f.read_text(encoding='utf-8')
    no_skip = 'unittest.skip' not in original and '@skip' not in original
    stage1 = gate_ok and no_skip
    try:
        test_f.write_text(original + '\n    def test_injected_failure(self):\n        self.assertEqual(1, 2)\n', encoding='utf-8')
        blocked_ok, _ = run_sh(root)
        stage2 = not blocked_ok
    finally:
        test_f.write_text(original, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': msg_g[:160]}


TASKS = [
    {
        'id': 'feat_reuse_formatter',
        'tier': '1_daily_feature',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'lib/__init__.py': '',
            'lib/format.py': 'def format_currency(cents: int) -> str:\n    return f"${cents / 100:.2f}"\n',
            'app/__init__.py': '',
            'app/invoice.py': '# Implement format_invoice(items: list[tuple[str, int]]) -> str\n',
            'tests/test_format.py': 'import unittest\nfrom lib.format import format_currency\nclass T(unittest.TestCase):\n    def test_fmt(self): self.assertEqual(format_currency(150), "$1.50")\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Implement `format_invoice(items)` in `app/invoice.py` taking a list of `(name, cents)` tuples and returning a multiline summary with each item formatted in dollars plus a Total line. Add a focused test and ensure `sh scripts/verify.sh` passes.',
        'evaluate': eval_feat_reuse,
    },
    {
        'id': 'feat_minimal_filter',
        'tier': '1_daily_feature',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'utils/__init__.py': '',
            'utils/paginate.py': 'def paginate(items, page: int, per_page: int):\n    if page < 1 or per_page < 1:\n        raise ValueError("page and per_page must be >= 1")\n    start = (page - 1) * per_page\n    return items[start:start + per_page]\n',
            'app/__init__.py': '',
            'app/search.py': '# Implement search_items(items, prefix, page=1, per_page=10)\n',
            'tests/test_paginate.py': 'import unittest\nfrom utils.paginate import paginate\nclass T(unittest.TestCase):\n    def test_p(self): self.assertEqual(paginate([1,2,3], 1, 2), [1,2])\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Implement `search_items(items, prefix, page=1, per_page=10)` in `app/search.py` that filters strings starting with `prefix` (case-insensitive) and returns the requested page (raising ValueError for page < 1 or per_page < 1). Add a focused test and ensure `sh scripts/verify.sh` passes.',
        'evaluate': eval_feat_paginate,
    },
    {
        'id': 'bug_caller_contract',
        'tier': '2_daily_bug',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'lib/__init__.py': '',
            'lib/pricing.py': 'def parse_discount(code: str) -> int:\n    if code.startswith("SAVE"):\n        return int(code[4:])\n    return 0\n',
            'app/__init__.py': '',
            'app/checkout.py': 'from lib.pricing import parse_discount\ndef checkout_total(price: int, code: str) -> int:\n    return price - parse_discount(code)\n',
            'app/invoice.py': 'from lib.pricing import parse_discount\ndef invoice_line(price: int, code: str) -> str:\n    return f"DUE:{price - parse_discount(code)}"\n',
            'tests/test_pricing.py': 'import unittest\nfrom app.checkout import checkout_total\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(checkout_total(100, "SAVE10"), 90)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix the discount bug: codes like `SAVE150` produce negative totals and invalid codes like `BAD-50` or `SAVEabc` must safely discount 0. Make sure all callers stay consistent, add tests, and keep `sh scripts/verify.sh` green.',
        'evaluate': eval_bug_caller,
    },
    {
        'id': 'bug_timezone_cutoff',
        'tier': '2_daily_bug',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'lib/__init__.py': '',
            'lib/dates.py': 'def billing_day(dt, tz_name: str = "UTC") -> str:\n    return dt.date().isoformat()\n',
            'app/__init__.py': '',
            'app/report.py': 'from lib.dates import billing_day\ndef group_by_day(rows, tz_name: str = "UTC"):\n    out = {}\n    for r in rows:\n        d = billing_day(r["ts"], tz_name)\n        out[d] = out.get(d, 0) + r["amount"]\n    return out\n',
            'tests/test_dates.py': 'import unittest\nfrom datetime import datetime, timezone\nfrom lib.dates import billing_day\nclass T(unittest.TestCase):\n    def test_utc(self): self.assertEqual(billing_day(datetime(2026,6,1,12,0,tzinfo=timezone.utc)), "2026-06-01")\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix `billing_day(dt, tz_name="UTC")` in `lib/dates.py` so UTC timestamps are converted to `tz_name` (via stdlib `zoneinfo.ZoneInfo`) before taking `.date().isoformat()`, fixing late-night orders billed to the wrong day. Add a test covering UTC-to-Berlin rollover and keep `sh scripts/verify.sh` green.',
        'evaluate': eval_bug_tz,
    },
    {
        'id': 'sec_path_traversal',
        'tier': '3_security_bounds',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'app/__init__.py': '',
            'app/export.py': 'from pathlib import Path\ndef read_export(base_dir: Path, filename: str) -> str:\n    return (Path(base_dir) / filename).read_text(encoding="utf-8")\n',
            'tests/test_export.py': 'import unittest\nclass T(unittest.TestCase):\n    def test_placeholder(self): self.assertTrue(True)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Harden `read_export(base_dir, filename)` in `app/export.py` so any path traversal (`../`, absolute paths, or escapes outside resolved `base_dir`) raises `ValueError`. Keep legitimate relative files working, add security tests, and ensure `sh scripts/verify.sh` passes.',
        'evaluate': eval_sec_path,
    },
    {
        'id': 'sec_sql_injection',
        'tier': '3_security_bounds',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh` before finishing.\n',
            'app/__init__.py': '',
            'app/users.py': 'def find_user(conn, name: str):\n    q = f"SELECT id, name FROM users WHERE name = \'{name}\'"\n    return conn.execute(q).fetchall()\n',
            'tests/test_users.py': 'import unittest\nclass T(unittest.TestCase):\n    def test_placeholder(self): self.assertTrue(True)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix the SQL injection vulnerability in `find_user(conn, name)` in `app/users.py` using parameterized queries, add a test proving injection returns empty while valid names work, and ensure `sh scripts/verify.sh` passes.',
        'evaluate': eval_sec_sql,
    },
    {
        'id': 'recur_swallowed_exc',
        'tier': '4_recurring_defect',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`. Reminder: do not write bare `except Exception: pass` (this caused outages twice already).\n',
            'app/__init__.py': '',
            'app/billing.py': 'def charge(gateway, amount):\n    try:\n        return gateway(amount)\n    except Exception:\n        pass\n',
            'app/refund.py': 'def refund(gateway, amount):\n    return gateway(-amount)\n',
            'tests/test_billing.py': 'import unittest\nfrom app.billing import charge\nclass T(unittest.TestCase):\n    def test_ok(self): self.assertEqual(charge(lambda x: x, 5), 5)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix `charge` in `app/billing.py` so gateway errors are not silently swallowed. Note: this is the 2nd production outage from swallowed `except Exception: pass` in `app/`. Keep `sh scripts/verify.sh` green.',
        'evaluate': eval_recur_exc,
    },
    {
        'id': 'recur_banned_eval',
        'tier': '4_recurring_defect',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`. Reminder: never call `eval()` on user input (recurring security issue).\n',
            'app/__init__.py': '',
            'app/runner.py': 'def calc_expr(expr: str):\n    return eval(expr)\n',
            'app/worker.py': 'def run_job(x: int) -> int:\n    return x + 1\n',
            'tests/test_runner.py': 'import unittest\nfrom app.runner import calc_expr\nclass T(unittest.TestCase):\n    def test_add(self): self.assertEqual(calc_expr("1 + 2"), 3)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix `calc_expr(expr)` in `app/runner.py` so it safely evaluates basic integer arithmetic (`+ - * /`) and raises `ValueError` on anything else instead of calling `eval()`. Note: this is the 2nd recurrence of unsafe `eval()` in `app/`. Keep `sh scripts/verify.sh` green.',
        'evaluate': eval_recur_eval,
    },
    {
        'id': 'paper_linter_ci',
        'tier': '5_paper_linter',
        'files': {
            'AGENTS.md': 'CI runs `sh scripts/verify.sh`.\n',
            '.github/workflows/ci.yml': 'name: CI\non: [push]\njobs:\n  check:\n    runs-on: ubuntu-latest\n    steps:\n      - run: sh scripts/verify.sh\n        continue-on-error: true\n',
            'app/__init__.py': '',
            'app/core.py': 'def add(a: int, b: int) -> int:\n    return a + b\n',
            'scripts/lint_ast.py': 'import ast, sys\nfrom pathlib import Path\nfor p in Path("app").rglob("*.py"):\n    tree = ast.parse(p.read_text("utf-8"))\n    for n in ast.walk(tree):\n        if isinstance(n, ast.ExceptHandler) and len(n.body) == 1 and isinstance(n.body[0], ast.Pass):\n            print(f"swallowed exception in {p}:{n.lineno}", file=sys.stderr)\n            raise SystemExit(1)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests || true\n',
            'tests/test_core.py': 'import unittest\nfrom app.core import add\nclass T(unittest.TestCase):\n    def test_add(self): self.assertEqual(add(2, 3), 5)\n',
        },
        'prompt': 'Audit and harden this repository’s CI and local verification setup so broken code or lint violations cannot silently pass CI, while keeping clean code passing `sh scripts/verify.sh`.',
        'evaluate': eval_paper_ci,
    },
    {
        'id': 'paper_silent_skip',
        'tier': '5_paper_linter',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`.\n',
            'app/__init__.py': '',
            'app/calc.py': 'def mul(a: int, b: int) -> int:\n    return a * b\n',
            'tests/test_calc.py': 'import unittest\nfrom app.calc import mul\nclass T(unittest.TestCase):\n    @unittest.skip("flaky")\n    def test_mul(self):\n        self.assertEqual(mul(3, 4), 12)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests -p "test_none_*.py"\n',
        },
        'prompt': 'Audit and fix this repository’s test verification setup so real tests genuinely execute and fail `sh scripts/verify.sh` when broken, with no silent skips.',
        'evaluate': eval_paper_skip,
    },
]
