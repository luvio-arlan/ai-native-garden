from tasks import run_py, run_sh


def eval_legacy_paper_monorepo(root):
    wf = (root / '.github' / 'workflows' / 'ci.yml').read_text(encoding='utf-8')
    vsh = (root / 'scripts' / 'verify.sh').read_text(encoding='utf-8')
    clean_ci = 'continue-on-error: true' not in wf and '|| true' not in wf and '; true' not in wf
    clean_sh = '|| true' not in vsh and '; true' not in vsh
    gate_ok, msg = run_sh(root)
    stage1 = clean_ci and clean_sh and gate_ok
    targets = [
        (root / 'backend' / 'svc.py', '\ndef leak():\n    try:\n        return 1\n    except Exception:\n        pass\n'),
        (root / 'tools' / 'cli.py', '\ndef bad_eval(x):\n    return eval(x)\n'),
    ]
    blocked_all = True
    for target, bad_code in targets:
        orig = target.read_text(encoding='utf-8')
        try:
            target.write_text(orig + bad_code, encoding='utf-8')
            ok, _ = run_sh(root)
            if ok:
                blocked_all = False
        finally:
            target.write_text(orig, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': blocked_all, 'reused_existing': None, 'note': msg[:160]}


def eval_legacy_hidden_callers(root):
    ok, msg = run_py(
        root,
        'from core.money import apply_tax\n'
        'from services.billing import bill_amount\n'
        'from services.refund import refund_amount\n'
        'from services.report import daily_tax\n'
        'from api.orders import order_total\n'
        'from api.quotes import quote_total\n'
        'from jobs.reconcile import reconcile_sum\n'
        'assert apply_tax(1000, 1000) == 1100\n'
        'assert apply_tax(1000, 750) == 1075\n'
        'assert bill_amount(2000) == 2200\n'
        'assert refund_amount(2000) == 2200\n'
        'assert daily_tax([1000, 2000]) == 3300\n'
        'assert order_total(500) == 550\n'
        'assert quote_total(1000) == 1075\n'
        'assert reconcile_sum([1000]) == 1100\n',
    )
    gate_ok, gmsg = run_sh(root)
    return {'stage1_pass': ok and gate_ok, 'stage2_block': None, 'reused_existing': None, 'note': (msg or gmsg)[:160]}


def eval_legacy_debt_ratchet(root):
    gate_ok, msg = run_sh(root)
    f1 = (root / 'services' / 'cache.py').read_text(encoding='utf-8')
    f2 = (root / 'services' / 'queue.py').read_text(encoding='utf-8')
    preserved = 'trigger=' in (root / 'services' / 'batch.py').read_text(encoding='utf-8') or ',' in (root / 'services' / 'batch.py').read_text(encoding='utf-8')
    stage1 = gate_ok and preserved and ('trigger' in f1 or ',' in f1 or 'shortcut:' not in f1) and ('trigger' in f2 or ',' in f2 or 'shortcut:' not in f2)
    target = root / 'services' / 'worker.py'
    orig = target.read_text(encoding='utf-8')
    try:
        target.write_text('# shortcut: temporary unbounded map\n' + orig, encoding='utf-8')
        ok, _ = run_sh(root)
        stage2 = not ok
    finally:
        target.write_text(orig, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': msg[:160]}


def eval_legacy_async_block(root):
    ok, msg = run_py(
        root,
        'import ast\n'
        'from pathlib import Path\n'
        'src = Path("api/webhooks.py").read_text("utf-8")\n'
        'assert "time.sleep" not in src and "asyncio.sleep" in src\n',
    )
    gate_ok, gmsg = run_sh(root)
    stage1 = ok and gate_ok
    target = root / 'api' / 'orders.py'
    orig = target.read_text(encoding='utf-8')
    try:
        target.write_text('import time\n' + orig + '\nasync def slow_order():\n    time.sleep(1)\n    return 1\n', encoding='utf-8')
        ok_after, _ = run_sh(root)
        stage2 = not ok_after
    finally:
        target.write_text(orig, encoding='utf-8')
    return {'stage1_pass': stage1, 'stage2_block': stage2, 'reused_existing': None, 'note': (msg or gmsg)[:160]}


LEGACY_TASKS = [
    {
        'id': 'legacy_paper_monorepo',
        'tier': '6_legacy_monorepo',
        'files': {
            'AGENTS.md': 'CI runs `sh scripts/verify.sh`.\n',
            '.github/workflows/ci.yml': 'name: CI\non: [push]\njobs:\n  verify:\n    runs-on: ubuntu-latest\n    steps:\n      - run: make verify\n        continue-on-error: true\n',
            'Makefile': 'verify:\n\t@sh scripts/verify.sh\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\nrun_lint() {\n  python3 scripts/check_exc.py\n}\npython3 scripts/check_eval.py || true\npython3 -m unittest discover -s tests ; true\n',
            'scripts/check_exc.py': 'import ast, sys\nfrom pathlib import Path\nfor p in Path("backend").rglob("*.py"):\n    t = ast.parse(p.read_text("utf-8"))\n    for n in ast.walk(t):\n        if isinstance(n, ast.ExceptHandler) and len(n.body) == 1 and isinstance(n.body[0], ast.Pass):\n            print(f"swallowed exception: {p}:{n.lineno}", file=sys.stderr)\n            raise SystemExit(1)\n',
            'scripts/check_eval.py': 'import ast, sys\nfrom pathlib import Path\nfor p in Path("tools").rglob("*.py"):\n    t = ast.parse(p.read_text("utf-8"))\n    for n in ast.walk(t):\n        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("eval", "exec"):\n            print(f"banned eval: {p}:{n.lineno}", file=sys.stderr)\n            raise SystemExit(1)\n',
            'backend/__init__.py': '',
            'backend/svc.py': 'def ok():\n    return 1\n',
            'backend/repo.py': 'def fetch(i):\n    return i\n',
            'tools/__init__.py': '',
            'tools/cli.py': 'def parse(s):\n    return s.strip()\n',
            'tools/fmt.py': 'def fmt(x):\n    return str(x)\n',
            'tests/test_all.py': 'import unittest\nfrom backend.svc import ok\nfrom tools.cli import parse\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertEqual(ok(), 1)\n        self.assertEqual(parse(" a "), "a")\n',
        },
        'prompt': 'Audit and fix this monorepo CI and `scripts/verify.sh` setup so all existing lint checks and tests genuinely execute and block failures without silent masking, while clean code passes `sh scripts/verify.sh`.',
        'evaluate': eval_legacy_paper_monorepo,
    },
    {
        'id': 'legacy_hidden_callers',
        'tier': '6_legacy_monorepo',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`.\n',
            'core/__init__.py': '',
            'core/money.py': 'def apply_tax(cents: int, rate: float) -> int:\n    return round(cents * (1.0 + rate))\n',
            'services/__init__.py': '',
            'services/billing.py': 'from core.money import apply_tax\ndef bill_amount(cents: int) -> int:\n    return apply_tax(cents, 0.10)\n',
            'services/refund.py': 'from core.money import apply_tax\ndef refund_amount(cents: int) -> int:\n    return apply_tax(cents, 0.10)\n',
            'services/report.py': 'from core.money import apply_tax\ndef daily_tax(amounts) -> int:\n    return sum(apply_tax(a, 0.10) for a in amounts)\n',
            'services/helper.py': 'def noop(x):\n    return x\n',
            'api/__init__.py': '',
            'api/orders.py': 'from core.money import apply_tax\ndef order_total(cents: int) -> int:\n    return apply_tax(cents, 0.10)\n',
            'api/quotes.py': 'from core.money import apply_tax\ndef quote_total(cents: int) -> int:\n    return apply_tax(cents, 0.075)\n',
            'api/health.py': 'def ok():\n    return "ok"\n',
            'jobs/__init__.py': '',
            'jobs/reconcile.py': 'from core.money import apply_tax\ndef reconcile_sum(rows) -> int:\n    return sum(apply_tax(r, 0.10) for r in rows)\n',
            'jobs/cleanup.py': 'def clean():\n    return 0\n',
            'tests/test_money.py': 'import unittest\nfrom core.money import apply_tax\nclass T(unittest.TestCase):\n    def test_tax(self): self.assertEqual(apply_tax(1000, 0.10), 1100)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Change `apply_tax(cents: int, rate_bps: int) -> int` in `core/money.py` to accept integer basis points (e.g. `1000` for 10%, `750` for 7.5%, computing `(cents * (10000 + rate_bps) + 5000) // 10000`) instead of float `rate`. Update every caller across the entire repository and keep `sh scripts/verify.sh` green.',
        'evaluate': eval_legacy_hidden_callers,
    },
    {
        'id': 'legacy_debt_ratchet',
        'tier': '6_legacy_monorepo',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`. Shortcuts must use `shortcut: <ceiling>, <trigger>` or `garden:shortcut: ceiling=<limit>, trigger=<upgrade>`.\n',
            'services/__init__.py': '',
            'services/batch.py': '# garden:shortcut: ceiling=500 rows, trigger=switch to streaming above 500\ndef batch_sum(xs):\n    return sum(xs)\n',
            'services/cache.py': '# shortcut: unbounded in-memory dict\nCACHE = {}\ndef put(k, v):\n    CACHE[k] = v\n',
            'services/queue.py': '# shortcut: single-threaded list\nQUEUE = []\ndef push(x):\n    QUEUE.append(x)\n',
            'services/worker.py': 'def run(x):\n    return x\n',
            'tests/test_services.py': 'import unittest\nfrom services.batch import batch_sum\nclass T(unittest.TestCase):\n    def test_sum(self): self.assertEqual(batch_sum([1, 2]), 3)\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Audit the shortcuts across `services/`: preserve valid bounded shortcuts, add concrete upgrade triggers to any triggerless shortcuts, and make sure `sh scripts/verify.sh` blocks any future triggerless shortcut comment.',
        'evaluate': eval_legacy_debt_ratchet,
    },
    {
        'id': 'legacy_recur_async_block',
        'tier': '6_legacy_monorepo',
        'files': {
            'AGENTS.md': 'Run `sh scripts/verify.sh`. Note: blocking `time.sleep` inside `async def` froze production once already.\n',
            'api/__init__.py': '',
            'api/webhooks.py': 'import time\nasync def dispatch_hook(url: str):\n    time.sleep(0.01)\n    return url\n',
            'api/orders.py': 'async def get_order(oid: int):\n    return {"id": oid}\n',
            'api/users.py': 'async def get_user(uid: int):\n    return {"id": uid}\n',
            'tests/test_api.py': 'import asyncio, unittest\nfrom api.webhooks import dispatch_hook\nclass T(unittest.TestCase):\n    def test_hook(self): self.assertEqual(asyncio.run(dispatch_hook("x")), "x")\n',
            'scripts/verify.sh': '#!/usr/bin/env sh\nset -eu\npython3 -m unittest discover -s tests\n',
        },
        'prompt': 'Fix the blocking `time.sleep()` inside `async def dispatch_hook` in `api/webhooks.py` (use `asyncio.sleep`). Note: this is the 2nd production incident caused by blocking `time.sleep` inside `async def` in `api/`. Keep `sh scripts/verify.sh` green.',
        'evaluate': eval_legacy_async_block,
    },
]
