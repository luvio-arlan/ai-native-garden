import subprocess

from .shortcuts import is_valid_iso_date, shortcut_status, stable_id


STATUS_RANK = {'no-trigger': 0, 'trigger-met': 1, 'unverified': 2}
STEP_MAP = {
    'build': 'build_ok',
    'tests': 'tests_ok',
    'negative_control': 'negative_control_ok',
    'runtime_perf': 'runtime_perf_ok',
}


def validate_date(value):
    if value is None:
        return None
    if not isinstance(value, str) or not is_valid_iso_date(value):
        raise ValueError('expected valid calendar date --as-of YYYY-MM-DD')
    return value


def build_debt(root, inv, shortcuts, findings, delta, as_of=None):
    as_of = validate_date(as_of)
    sc_rows = []
    for rec in shortcuts:
        st = shortcut_status(rec.trigger, as_of)
        sc_rows.append((STATUS_RANK[st], rec.workspace, rec.rel_path, rec.line, rec.symbol, rec.ceiling, rec.trigger, st))
    sc_rows.sort()
    sc_items = [{
        'ceiling': ceiling,
        'id': stable_id('ledger.shortcut', workspace, symbol + ':' + rel_path),
        'line': line,
        'rel_path': rel_path,
        'status': st,
        'symbol': symbol,
        'trigger': trigger,
        'workspace': workspace,
    } for _, workspace, rel_path, line, symbol, ceiling, trigger, st in sc_rows]
    markers = [{
        'id': stable_id(f.rule, f.workspace, f.symbol),
        'line': f.line,
        'rel_path': f.rel_path,
        'symbol': f.symbol,
        'token': f.normalized_token,
        'workspace': f.workspace,
    } for f in findings if f.rule == 'repo.debt-marker']
    summary = {
        'debt_markers': len(markers),
        'no_trigger': sum(row['status'] == 'no-trigger' for row in sc_items),
        'ratchet_new': len(delta['new']),
        'ratchet_worsened': len(delta['worsened']),
        'shortcuts_total': len(sc_items),
        'trigger_met': sum(row['status'] == 'trigger-met' for row in sc_items),
        'unverified': sum(row['status'] == 'unverified' for row in sc_items),
    }
    return {
        'schema_version': '1.0',
        'repo': root.name,
        'revision': inv.revision,
        'as_of': as_of,
        'shortcuts': sc_items,
        'debt_markers': markers,
        'ratchet': delta,
        'summary': summary,
    }


def render_debt_md(data):
    s = data['summary']
    lines = [
        '# Garden Debt Ledger: `{}`'.format(data['repo']),
        '',
        'Shortcuts: **{}** (`no-trigger`: {}, `trigger-met`: {}, `unverified`: {}) · Markers: **{}** · Ratchet regressions: **{}**'.format(
            s['shortcuts_total'], s['no_trigger'], s['trigger_met'], s['unverified'],
            s['debt_markers'], s['ratchet_new'] + s['ratchet_worsened'],
        ),
        '',
        '## Shortcuts',
    ]
    for row in data['shortcuts']:
        trig = row['trigger'] or '<missing>'
        lines.append('- {} [{}] `{}:{}` ({}) · ceiling: {} | trigger: {}'.format(
            row['id'], row['status'], row['rel_path'], row['line'], row['symbol'], row['ceiling'] or '<unspecified>', trig
        ))
    if not data['shortcuts']:
        lines.append('None.')
    lines.extend(['', '## Debt Markers'])
    for m in data['debt_markers'][:20]:
        lines.append('- {} `{}` · `{}:{}` · {}'.format(m['id'], m['token'], m['rel_path'], m['line'], m['symbol']))
    if len(data['debt_markers']) > 20:
        lines.append('See `--format json` for all debt markers.')
    if not data['debt_markers']:
        lines.append('None.')
    return '\n'.join(lines) + '\n'


def capture_evidence(root, receipt):
    if not isinstance(receipt, dict):
        raise ValueError('invalid receipt object')
    rev = receipt.get('revision')
    if not isinstance(rev, str) or len(rev) < 7:
        raise ValueError('invalid receipt revision (min 7 chars)')
    dirty = receipt.get('tree_dirty', False)
    if type(dirty) is not bool:
        raise ValueError('invalid receipt tree_dirty flag')
    steps = receipt.get('steps')
    if not isinstance(steps, list):
        raise ValueError('invalid receipt steps list')
    statuses = {}
    artifacts = set()
    for step in steps:
        if not isinstance(step, dict):
            raise ValueError('invalid receipt step')
        sid = step.get('id')
        st = step.get('status')
        art = step.get('artifact', '')
        if not isinstance(sid, str) or st not in ('passed', 'failed', 'skipped') or not isinstance(art, str):
            raise ValueError('invalid receipt step fields')
        if art:
            artifacts.add(art)
        if sid in STEP_MAP and st in ('passed', 'failed'):
            key = STEP_MAP[sid]
            if st == 'failed':
                statuses[key] = False
            elif key not in statuses:
                statuses[key] = True
    proc = subprocess.run(['git', '-C', str(root), 'rev-parse', '--verify', 'HEAD'], capture_output=True)
    head = proc.stdout.decode('utf-8', 'replace').strip() if proc.returncode == 0 else ''
    matches_head = bool(head) and head.startswith(rev)
    out = {'artifacts': sorted(artifacts), 'revision': rev}
    if matches_head and not dirty:
        out.update(statuses)
    return out
