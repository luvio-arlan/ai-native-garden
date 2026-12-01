import ast
import json
import re
import sys
import sysconfig
from importlib.machinery import PathFinder
from pathlib import Path

from .discovery import MANIFEST
from .models import CapabilityScore, CheckResult


PROOFS = ('build_ok', 'tests_ok', 'negative_control_ok', 'runtime_perf_ok')
LEVELS = ('L1 Inventoried', 'L2 Runnable', 'L3 Enforced', 'L4 Verified', 'L5 Measured')


def evidence(data, revision):
    if not isinstance(data, dict) or not isinstance(data.get('revision', ''), str):
        raise ValueError('invalid evidence revision')
    if not isinstance(data.get('artifacts', []), (list, dict)) or any(type(data[k]) is not bool for k in PROOFS if k in data):
        raise ValueError('invalid evidence artifacts or run results')
    ref = data.get('revision', '')
    if revision and len(ref) >= 7 and revision.startswith(ref):
        return dict({'artifacts': []}, **data)
    return {}


def check(name, condition, yes, no):
    if condition is None:
        return CheckResult(name, 'unknown', 0, no)
    return CheckResult(name, 'pass' if condition else 'fail', 5 if condition else 0, yes if condition else no)


def proof(key, data):
    if key not in data:
        return CheckResult(key, 'unknown', 0, 'No revision-matched proof')
    return check(key, data[key], 'Run at ' + data['revision'][:12] + ': ' + json.dumps(data['artifacts'], sort_keys=True),
                 'Revision-matched run failed')


def zero_dep(inv, w):
    prod = [f for f in inv.files.values() if f.workspace == w and f.role == 'prod' and f.path.suffix == '.py']
    if not prod:
        return False
    local = {f.path.stem for f in prod} | {p for f in prod for p in f.path.parts[:-1]}
    known = set(sys.builtin_module_names) | local | {'__future__'}
    lib = sysconfig.get_path('stdlib')
    for f in prod:
        try:
            nodes = ast.walk(ast.parse(inv.text(f.rel)))
        except SyntaxError:
            return False
        for node in nodes:
            if isinstance(node, ast.ImportFrom) and not node.level:
                modules = [node.module]
            elif isinstance(node, ast.Import):
                modules = [a.name for a in node.names]
            else:
                continue
            for name in modules:
                top = name.split('.')[0]
                if top not in known and not PathFinder.find_spec(top, [lib, str(Path(lib) / 'lib-dynload')]):
                    return False
                known.add(top)
    return True


def strict(inv, item):
    name = item.path.name
    if name == 'tsconfig.json':
        return bool(re.search(r'"strict"\s*:\s*true\b', inv.text(item.rel)))
    if name in ('pyproject.toml', 'mypy.ini', '.mypy.ini', 'Cargo.toml'):
        return bool(re.search(r'(?m)^\s*(?:strict\s*=\s*(?:true|True)|warnings\s*=\s*"deny")\s*(?:#.*)?$', inv.text(item.rel)))
    return name == 'go.mod'


def score(inv, graph, findings, diff, data):
    files = [f for f in inv.files.values() if f.role == 'prod']
    names = {f.path.name for f in files}
    active = {w.path for w in inv.workspaces if set(w.stacks) - {'other', 'css'}} or {'.'}
    rules = {f.rule for f in findings}
    traces = graph.traces
    static = [t for t in traces if t.kind == 'static']
    paper = 'gate.paper-linter' in rules
    enforced = (active <= {t.workspace for t in static if t.status == 'reachable_blocking'}
                and all(t.status == 'reachable_blocking' for t in static))
    tested = active <= {t.workspace for t in traces if t.kind == 'test' and t.shared_entry and t.status == 'reachable_blocking'}
    lint_state = enforced
    if not enforced and not paper and any(t.status == 'unknown' for t in static):
        lint_state = None
    entries = {t.shared_entry for t in traces if t.shared_entry and t.status == 'reachable_blocking'}
    unified = sorted(entries & graph.shared) if len(entries) == 1 else []
    locks = {'package-lock.json', 'pnpm-lock.yaml', 'yarn.lock', 'bun.lock', 'Cargo.lock', 'go.sum',
             'poetry.lock', 'uv.lock', 'Pipfile.lock', 'Package.resolved', 'requirements.txt'}
    stdlib = {w for w in active if zero_dep(inv, w) and not any(f.workspace == w and f.path.name in MANIFEST and f.path.name != 'pyproject.toml' for f in files)}
    ready = set(stdlib)
    for w in active:
        wn = {f.path.name for f in files if f.workspace == w}
        if wn & MANIFEST.keys() and (wn & locks or wn & {'pom.xml', 'go.mod'}):
            ready.add(w)
    checks = []

    def capability(name, *items):
        checks.append(CapabilityScore(name, list(items), sum(c.points for c in items),
                                      5 * sum(c.status == 'unknown' for c in items)))

    agents = [f.rel for f in files if f.path.name == 'AGENTS.md']
    guard = next((f.rel for f in inv.files.values() if f.role in ('prod', 'test') and
                  re.search(r'(archguard|lint-arch|dependency-cruiser|importlinter|archunit)', f.rel, re.I)), '')
    if not guard and 'AGENTS.md' in agents and re.search(r'(?im)^#+\s+architecture boundaries\s*$', inv.text('AGENTS.md')):
        guard = 'AGENTS.md: Architecture Boundaries'
    capability('boundaries',
               check('single rule entry', agents == ['AGENTS.md'] and not rules & {'repo.duplicate-rules', 'repo.bloated-agents'}, 'AGENTS.md', 'Consolidate rules in a root AGENTS.md (≤200 lines)'),
               check('file and directory sizes', not rules & {'repo.oversized', 'repo.flat-directory'}, 'Within size limits', 'Split oversized files or flat directories'),
               check('architecture guard', guard, guard, 'Declare an architecture guard'),
               check('repository hygiene', not rules & {'repo.tracked-secret', 'repo.debt-marker'}, 'No tracked secret names or debt markers', 'Inspect repository hygiene findings'))
    capability('setup',
               check('dependency setup', active <= ready, 'Locked manifest or standard library', 'Declare reproducible dependencies'),
               check('unified command', unified, ', '.join(unified), 'Call a local verify entrypoint from CI'),
               check('environment hygiene', 'repo.tracked-secret' not in rules and ('.env' not in names or '.env.example' in names), 'Environment clean', 'Untrack secrets and provide .env.example'), proof('build_ok', data))
    capability('static',
               check('configured linter', active <= {t.workspace for t in static if t.config}, 'Stack configs inventoried', 'Configure a workspace linter'),
               check('strict compiler', active <= {f.workspace for f in files if strict(inv, f)}, 'Strict settings present', 'Enable strict compiler or type checks'),
               check('blocking lint', lint_state, 'Blocking CI lint paths', 'Wire configured linters to blocking CI'),
               check('escape hatches and regressions', not any(f.severity == 'high' for f in findings) and not (diff['new'] or diff['worsened']), 'No high-severity escapes or regressions', 'Repair escape hatches and baseline regressions'))
    capability('verification',
               check('test sources', active <= {f.workspace for f in inv.files.values() if f.role == 'test' and f.path.suffix in ('.py', '.go', '.js', '.ts', '.tsx', '.jsx', '.rs', '.swift', '.java')}, 'Test sources present', 'Add automated tests'),
               check('shared blocking tests', tested, 'CI invokes local test gate', 'Run tests through a shared blocking gate'), proof('tests_ok', data), proof('negative_control_ok', data))
    harness = graph.harness or any('e2e' in f.path.parts or re.search(r'^(?:playwright\.config|fuzz_)', f.path.name) for f in inv.files.values() if f.role in ('test', 'prod'))
    budgets = graph.budgets or names & {'.size-limit.json', 'budget.json', 'budgets.json', 'lighthouserc.json'}
    capability('runtime', check('performance budget', budgets, 'Budget check found', 'Declare a performance budget'),
               check('runtime harness', harness, 'Runtime harness found', 'Add runtime, e2e, race or fuzz coverage'),
               check('hot paths', not any(f.severity == 'hot-path' for f in findings), 'No flagged hot paths', 'Inspect hot-path findings'), proof('runtime_perf_ok', data))
    total = sum(c.verified for c in checks)
    level = 0
    for threshold, ok in [(20, data.get('build_ok') or active <= stdlib), (40, enforced and tested and not paper),
                          (60, data.get('tests_ok') and data.get('negative_control_ok')), (80, data.get('runtime_perf_ok'))]:
        if total < threshold or not ok:
            break
        level += 1
    return checks, total, sum(c.unknown_potential for c in checks), LEVELS[level]
