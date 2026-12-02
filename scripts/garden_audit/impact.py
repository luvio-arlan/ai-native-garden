import re
import subprocess
from collections import defaultdict
from dataclasses import asdict

from .brief import EXT_MAP, extract_exports
from .discovery import STACK
from .lexing import foreign_source, python_source
from .shortcuts import stable_id


IDENT_RE = re.compile(r'[A-Za-z_$][A-Za-z0-9_$]*')
DYNAMIC_NOTE = 'dynamic dispatch, reflection, and runtime-only references'
MAX_INPUT_BYTES = 16 * 1024 * 1024


def bounded_read_bytes(path):
    if not path.is_file():
        raise ValueError('not a regular file: ' + str(path))
    with path.open('rb') as stream:
        raw = stream.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError('file exceeds 16 MiB: ' + str(path))
    return raw


def parse_changed_files0(path):
    raw = bounded_read_bytes(path)
    out, seen = [], set()
    for part in raw.split(b'\x00'):
        if not part:
            continue
        rel = part.decode('utf-8', 'strict')
        if rel.startswith('/') or '\\' in rel or '..' in rel.split('/'):
            raise ValueError('invalid relative path in --changed-files0: ' + rel)
        norm = '/'.join(p for p in rel.split('/') if p and p != '.')
        if norm and norm not in seen:
            seen.add(norm)
            out.append(('M', norm, None))
    out.sort()
    return out


def parse_git_name_status(raw):
    tokens = [t.decode('utf-8', 'replace') for t in raw.split(b'\x00')]
    entries = []
    i = 0
    while i < len(tokens):
        status = tokens[i]
        i += 1
        if not status:
            continue
        code = status[:1]
        if code in ('R', 'C'):
            if i + 1 >= len(tokens):
                break
            old_path, new_path = tokens[i], tokens[i + 1]
            i += 2
            entries.append((code, new_path, old_path))
        else:
            if i >= len(tokens):
                break
            entries.append((code, tokens[i], None))
            i += 1
    entries.sort(key=lambda r: (r[1], r[0], r[2] or ''))
    return entries


def resolve_commit(root, rev):
    proc = subprocess.run(
        ['git', '-C', str(root), 'rev-parse', '--verify', '--end-of-options', rev + '^{commit}'],
        capture_output=True,
    )
    if proc.returncode != 0:
        raise ValueError('invalid git commit revision: ' + rev)
    return proc.stdout.decode('utf-8', 'strict').strip()


def git_changed(root, base, head):
    if base:
        base_sha = resolve_commit(root, base)
        head_sha = resolve_commit(root, head or 'HEAD')
        cur_head = resolve_commit(root, 'HEAD')
        if head_sha != cur_head:
            raise ValueError('--head must match current working tree HEAD for accurate symbol inspection')
        proc = subprocess.run(
            ['git', '-C', str(root), 'diff', '--relative', '--name-status', '-z', base_sha, head_sha, '--', '.'],
            capture_output=True,
        )
        if proc.returncode != 0:
            raise ValueError('git diff failed for --base ' + base)
        return parse_git_name_status(proc.stdout), []
    proc = subprocess.run(
        ['git', '-C', str(root), 'diff', '--relative', '--name-status', '-z', 'HEAD', '--', '.'],
        capture_output=True,
    )
    if proc.returncode != 0:
        return [], ['no git diff available; pass --base SHA or --changed-files0']
    entries = parse_git_name_status(proc.stdout)
    seen = {rel for _, rel, _ in entries}
    untracked = subprocess.run(
        ['git', '-C', str(root), 'ls-files', '--others', '--exclude-standard', '-z', '--', '.'],
        capture_output=True,
    )
    if untracked.returncode == 0:
        for part in untracked.stdout.split(b'\x00'):
            if not part:
                continue
            rel = part.decode('utf-8', 'replace')
            if rel not in seen:
                seen.add(rel)
                entries.append(('A', rel, None))
    entries.sort(key=lambda r: (r[1], r[0], r[2] or ''))
    return entries, []


def build_diff(root, inv, graph, findings, delta, base=None, head=None, changed_files0=None):
    notes = []
    if changed_files0 is not None:
        entries = parse_changed_files0(changed_files0)
    else:
        entries, notes = git_changed(root, base, head)
    changed_rows = []
    changed_set = set()
    symbol_defs = []
    target_symbols = set()
    for code, rel, old_path in entries:
        changed_set.add(rel)
        changed_rows.append({'old_path': old_path, 'rel_path': rel, 'status': code})
        if code == 'D' or rel not in inv.files:
            notes.append('deleted or absent file: ' + rel)
            continue
        item = inv.files[rel]
        if item.role != 'prod':
            continue
        if item.path.suffix not in EXT_MAP:
            notes.append('unsupported language for symbol impact: ' + rel)
            continue
        for sym in extract_exports(item.path.suffix, inv.text(rel)):
            if len(sym) >= 3:
                symbol_defs.append((item.workspace, rel, sym))
                target_symbols.add(sym)
    symbol_defs.sort()
    prod_hits = defaultdict(list)
    test_hits = defaultdict(set)
    if target_symbols:
        for rel in sorted(inv.files):
            item = inv.files[rel]
            if item.role not in ('prod', 'test') or item.path.suffix not in STACK:
                continue
            text = inv.text(rel)
            src = python_source(text) if item.path.suffix == '.py' else foreign_source(text, item.path.suffix)
            first_line = {}
            for m in IDENT_RE.finditer(src.code):
                tok = m.group(0)
                if tok in target_symbols and tok not in first_line:
                    first_line[tok] = src.line(m.start())
            for tok, line in first_line.items():
                if item.role == 'prod':
                    prod_hits[tok].append((rel, line))
                else:
                    test_hits[tok].add(rel)
    impacts = []
    for workspace, rel, sym in symbol_defs:
        callers = [{'line': line, 'rel_path': path} for path, line in prod_hits[sym] if path != rel]
        tests = sorted(p for p in test_hits[sym] if p != rel)
        impacts.append({
            'callers': callers[:20],
            'omitted_callers': max(0, len(callers) - 20),
            'omitted_tests': max(0, len(tests) - 20),
            'rel_path': rel,
            'related_tests': tests[:20],
            'symbol': sym,
            'workspace': workspace,
        })
    scoped = [f for f in findings if f.rel_path in changed_set]
    scoped.sort(key=lambda f: (f.rule != 'gate.paper-linter', f.severity != 'high', f))
    finding_rows = [{
        'id': stable_id(f.rule, f.workspace, f.symbol),
        'line': f.line,
        'rel_path': f.rel_path,
        'rule': f.rule,
        'severity': f.severity,
        'symbol': f.symbol,
        'token': f.normalized_token,
        'workspace': f.workspace,
    } for f in scoped]
    touched_ws = sorted({inv.files[r].workspace for r in changed_set if r in inv.files}) or ['.']
    gates = [asdict(t) for t in graph.traces if t.workspace in touched_ws]
    dedup_notes = sorted(set(notes))
    dedup_notes.append(DYNAMIC_NOTE)
    return {
        'schema_version': '1.0',
        'repo': root.name,
        'revision': inv.revision,
        'changed_files': changed_rows,
        'impacts': impacts,
        'findings': finding_rows,
        'gates': gates,
        'ratchet': delta,
        'not_checked': dedup_notes,
    }


def render_diff_md(data):
    lines = [
        '# Garden Diff Impact: `{}`'.format(data['repo']),
        '',
        'Changed files: **{}** · Exported symbols: **{}** · Findings: **{}**'.format(
            len(data['changed_files']), len(data['impacts']), len(data['findings'])
        ),
        '',
        '## Findings',
    ]
    for f in data['findings']:
        lines.append('- {} `{}` ({}) · `{}:{}` · {}'.format(
            f['id'], f['rule'], f['severity'], f['rel_path'], f['line'], f['symbol']
        ))
    if not data['findings']:
        lines.append('None.')
    lines.extend(['', '## Symbol Impact'])
    for row in data['impacts']:
        c_list = ', '.join('{}:{}'.format(c['rel_path'], c['line']) for c in row['callers'][:5]) or 'none'
        if row['omitted_callers'] or len(row['callers']) > 5:
            more = row['omitted_callers'] + max(0, len(row['callers']) - 5)
            c_list += ' (+{} more)'.format(more)
        t_list = ', '.join(row['related_tests'][:5]) or 'none'
        if row['omitted_tests'] or len(row['related_tests']) > 5:
            more_t = row['omitted_tests'] + max(0, len(row['related_tests']) - 5)
            t_list += ' (+{} more)'.format(more_t)
        lines.append('- `{}` (`{}`) → callers: {} | tests: {}'.format(row['symbol'], row['rel_path'], c_list, t_list))
    if not data['impacts']:
        lines.append('No exported production symbols in changed files.')
    lines.extend(['', '## Gates'])
    for g in data['gates']:
        lines.append('- `{}` · {} · {}'.format(g['config'] or g['tool'], g['status'], ' → '.join(g['chain']) or g['tool']))
    if not data['gates']:
        lines.append('No literal lint or test paths discovered for touched workspaces.')
    lines.extend(['', '## Not Checked'])
    for note in data['not_checked']:
        lines.append('- ' + note)
    return '\n'.join(lines) + '\n'
