import json
import re
from collections import defaultdict


SHARED_DIR = re.compile(
    r'(?i)(?:^|/)(?:util|utils|helper|helpers|lib|common|shared|service|services|'
    r'component|components|hook|hooks|core|model|models|schema|schemas|api|guard|safe|runtime)(?:/|$)'
)
EXPORT_PATTERNS = {
    '.py': (re.compile(r'^(?:async\s+)?def\s+([A-Za-z][A-Za-z0-9_]*)\s*\('),
            re.compile(r'^class\s+([A-Za-z][A-Za-z0-9_]*)\b')),
    '.js': (re.compile(r'^export\s+(?:default\s+)?(?:async\s+)?(?:function\*?|class|const|let|var|interface|type|enum)\s+([A-Za-z_$][A-Za-z0-9_$]*)'),),
    '.go': (re.compile(r'^func\s+(?:\([^)]*\)\s*)?([A-Z][A-Za-z0-9_]*)\s*\('),
            re.compile(r'^type\s+([A-Z][A-Za-z0-9_]*)\b')),
    '.rs': (re.compile(r'^pub\s+(?:async\s+)?(?:fn|struct|enum|trait|type)\s+([A-Za-z][A-Za-z0-9_]*)'),),
    '.java': (re.compile(r'^\s*(?:public\s+)?(?:static\s+)?(?:final\s+)?(?:class|interface|enum|record)\s+([A-Za-z][A-Za-z0-9_]*)'),),
    '.swift': (re.compile(r'^\s*(?:public|open)\s+(?:final\s+)?(?:func|class|struct|enum|protocol|actor)\s+([A-Za-z][A-Za-z0-9_]*)'),),
}
EXT_MAP = {
    '.py': '.py', '.js': '.js', '.jsx': '.js', '.mjs': '.js', '.cjs': '.js',
    '.ts': '.js', '.tsx': '.js', '.vue': '.js', '.go': '.go', '.rs': '.rs',
    '.java': '.java', '.swift': '.swift',
}


def extract_exports(ext, text):
    key = EXT_MAP.get(ext)
    if not key:
        return []
    patterns = EXPORT_PATTERNS[key]
    names, seen = [], set()
    for line in text[:65536].splitlines():
        for pat in patterns:
            match = pat.match(line)
            if match:
                name = match.group(1)
                if not name.startswith('_') and name not in seen:
                    seen.add(name)
                    names.append(name)
                break
    return names


def reuse_map(inv):
    grouped = defaultdict(list)
    for rel in sorted(inv.files):
        item = inv.files[rel]
        if item.role != 'prod' or item.path.suffix not in EXT_MAP:
            continue
        names = extract_exports(item.path.suffix, inv.text(rel))
        if names:
            directory = str(item.path.parent)
            grouped[directory].append(names)
    rows = []
    for directory, per_file in grouped.items():
        cap = 1 if len(per_file) > 8 else 3
        symbols, seen = [], set()
        for names in per_file:
            for name in names[:cap]:
                if name not in seen:
                    seen.add(name)
                    symbols.append(name)
        rows.append((0 if SHARED_DIR.search(directory) else 1, -len(per_file), directory, symbols[:12]))
    rows.sort()
    return [{'dir': directory, 'symbols': symbols} for _, _, directory, symbols in rows]


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + '\n'


def build_brief(root, inv, graph, findings, shortcuts, delta, ratings, budget_bytes):
    caps, total, unknown, maturity = ratings
    has_agents = any(f.path.name == 'AGENTS.md' and f.role == 'prod' for f in inv.files.values())
    bloated = any(f.rule == 'repo.bloated-agents' for f in findings)
    has_blocking = any(t.status == 'reachable_blocking' for t in graph.traces)
    paper_configs = sorted({t.config or t.tool for t in graph.traces if t.status == 'unreachable' and t.kind == 'static'})
    mode = 'drive' if (has_agents and not bloated and has_blocking and not paper_configs) else 'audit'
    blocking_entries = sorted({
        t.shared_entry or (t.chain[0] if t.chain else t.tool)
        for t in graph.traces if t.status == 'reachable_blocking'
    })
    weak = min(caps, key=lambda c: c.verified)
    missing = next((c for c in weak.checks if c.status != 'pass'), None)
    next_repair = 'All checks passing'
    if missing:
        next_repair = missing.evidence if missing.status == 'fail' else 'Supply revision-matched ' + missing.name + ' proof'
    debt = {
        'baseline_new': len(delta['new']),
        'baseline_worsened': len(delta['worsened']),
        'debt_markers': sum(f.rule == 'repo.debt-marker' for f in findings),
        'findings_total': len(findings),
        'high_count': sum(f.severity == 'high' for f in findings),
        'paper_linters': sum(f.rule == 'gate.paper-linter' for f in findings),
        'shortcuts_no_trigger': sum(f.rule == 'ledger.no-trigger' for f in findings),
        'shortcuts_total': len(shortcuts),
    }
    return {
        'schema_version': '1.0',
        'repo': root.name,
        'mode': mode,
        'revision': inv.revision,
        'maturity': maturity,
        'verified_score': total,
        'unknown_potential': unknown,
        'limiting': weak.name,
        'next_repair': next_repair,
        'blocking_entries': blocking_entries,
        'paper_configs': paper_configs,
        'debt': debt,
        'reuse': reuse_map(inv),
        'truncated_reuse_dirs': 0,
    }


SNAPSHOT_KIND = 'garden-hot-v1'
SNAPSHOT_MAX_BYTES = 16384
SNAPSHOT_REQUIRED = (
    'repo', 'mode', 'maturity', 'verified_score', 'unknown_potential',
    'limiting', 'next_repair', 'blocking_entries', 'paper_configs', 'debt', 'reuse',
)
DEBT_INT_KEYS = (
    'baseline_new', 'baseline_worsened', 'debt_markers', 'findings_total',
    'high_count', 'paper_linters', 'shortcuts_no_trigger', 'shortcuts_total',
)


def fit_reuse_prefix(reuse, budget_bytes, render_fn):
    n = len(reuse)
    if len(render_fn(reuse, 0).encode('utf-8')) <= budget_bytes:
        return render_fn(reuse, 0)
    if len(render_fn([], n).encode('utf-8')) > budget_bytes:
        return None
    lo, hi = 0, n - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if len(render_fn(reuse[:mid], n - mid).encode('utf-8')) <= budget_bytes:
            lo = mid
        else:
            hi = mid - 1
    return render_fn(reuse[:lo], n - lo)


def render_snapshot_json(data, check_failed=False):
    reuse = list(data['reuse'])

    def render_fn(items, omitted):
        payload = dict(data)
        payload['snapshot_kind'] = SNAPSHOT_KIND
        payload['check_failed'] = bool(check_failed)
        payload['reuse'] = items
        payload['truncated_reuse_dirs'] = omitted
        return canonical(payload)

    text = fit_reuse_prefix(reuse, SNAPSHOT_MAX_BYTES, render_fn)
    if text is None:
        raise ValueError('snapshot exceeds 16 KiB hot budget')
    return text


def load_snapshot(raw):
    if (not isinstance(raw, dict)
            or raw.get('schema_version') != '1.0'
            or raw.get('snapshot_kind') != SNAPSHOT_KIND
            or not all(k in raw for k in SNAPSHOT_REQUIRED)
            or not isinstance(raw['reuse'], list)
            or not isinstance(raw['debt'], dict)):
        raise ValueError('invalid garden snapshot schema')
    for k in ('repo', 'mode', 'maturity', 'limiting', 'next_repair'):
        if not isinstance(raw[k], str):
            raise ValueError('invalid garden snapshot schema')
    if raw.get('revision') is not None and not isinstance(raw['revision'], str):
        raise ValueError('invalid garden snapshot schema')
    for k in ('verified_score', 'unknown_potential'):
        if type(raw[k]) is not int or raw[k] < 0 or raw[k] > 100:
            raise ValueError('invalid garden snapshot schema')
    for k in ('blocking_entries', 'paper_configs'):
        if not isinstance(raw[k], list) or not all(isinstance(x, str) for x in raw[k]):
            raise ValueError('invalid garden snapshot schema')
    for k in DEBT_INT_KEYS:
        val = raw['debt'].get(k)
        if type(val) is not int or val < 0:
            raise ValueError('invalid garden snapshot debt field: ' + k)
    for row in raw['reuse']:
        if (not isinstance(row, dict) or not isinstance(row.get('dir'), str)
                or not isinstance(row.get('symbols'), list)
                or not all(isinstance(s, str) for s in row['symbols'])):
            raise ValueError('invalid garden snapshot reuse entry')
    check_failed = raw.get('check_failed')
    if check_failed is not None and type(check_failed) is not bool:
        raise ValueError('invalid garden snapshot check_failed flag')
    cleaned = dict(raw)
    cleaned.pop('snapshot_kind', None)
    cleaned.pop('check_failed', None)
    return cleaned, check_failed


def render_brief_json(data, budget_bytes):
    reuse = list(data['reuse'])

    def render_fn(items, omitted):
        payload = dict(data)
        payload['reuse'] = items
        payload['truncated_reuse_dirs'] = omitted
        return canonical(payload)

    text = fit_reuse_prefix(reuse, budget_bytes, render_fn)
    if text is None:
        raise ValueError('brief exceeds --budget-bytes')
    return text


def render_brief_md(data, budget_bytes):
    rev = data['revision'][:12] if data['revision'] else 'none'
    header = '# Garden Brief: `{}` | mode={} | {} ({}/100) | rev={}'.format(
        data['repo'], data['mode'], data['maturity'], data['verified_score'], rev
    )
    blocking = ', '.join(data['blocking_entries']) if data['blocking_entries'] else 'unknown'
    paper = ', '.join(data['paper_configs']) if data['paper_configs'] else 'none'
    gate_line = 'Gate: blocking={} | paper={}'.format(blocking, paper)
    d = data['debt']
    debt_line = 'Debt: findings={} (high={}, paper={}, markers={}, shortcuts={}, no-trigger={})'.format(
        d['findings_total'], d['high_count'], d['paper_linters'],
        d['debt_markers'], d['shortcuts_total'], d['shortcuts_no_trigger'],
    )
    next_line = 'Next: {} -> {}'.format(data['limiting'], data['next_repair'])
    reuse = list(data['reuse'])

    def assemble(items, omitted, include_debt, include_next):
        lines = [header, gate_line]
        if include_debt:
            lines.append(debt_line)
        if include_next:
            lines.append(next_line)
        if items:
            lines.append('Reuse:')
            for row in items:
                lines.append('- `{}/`: {}'.format(row['dir'], ', '.join(row['symbols'])))
            if omitted:
                lines.append('(... {} more dirs omitted)'.format(omitted))
        return '\n'.join(lines) + '\n'

    text = fit_reuse_prefix(reuse, budget_bytes, lambda items, omitted: assemble(items, omitted, True, True))
    if text is not None:
        return text
    for include_debt, include_next in ((True, False), (False, False)):
        text = assemble([], len(reuse), include_debt, include_next)
        if len(text.encode('utf-8')) <= budget_bytes:
            return text
    raise ValueError('brief exceeds --budget-bytes')
