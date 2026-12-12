SECONDARY_RULE_NAMES = frozenset({
    'CLAUDE.md', 'GEMINI.md', 'COPILOT.md',
    '.cursorrules', '.windsurfrules', '.clinerules', '.roorules',
})
RULE_DIRS = (
    '/.cursor/rules/', '/.windsurf/rules/', '/.clinerules/',
    '/.roo/rules/', '/.kiro/steering/', '/.github/instructions/',
)
SKILL_DIRS = (
    '/skills/', '/.claude/skills/', '/.agents/skills/', '/.codex/skills/',
    '/.cursor/skills/', '/.gemini/skills/', '/.opencode/skills/',
)
SPEC_NAMES = frozenset({'ARCHITECTURE.md', 'CONVENTIONS.md', 'CONTRIBUTING.md'})
SPEC_DIRS = ('/docs/', '/specs/', '/spec/', '/adr/', '/rfcs/', '/references/')
FLAG_MAP = {
    'repo.duplicate-rules': 'duplicate-rule',
    'repo.bloated-agents': 'bloated-agents',
}


def is_secondary_rule(rel_path, name):
    padded = '/' + rel_path
    return (name in SECONDARY_RULE_NAMES
            or rel_path == '.github/copilot-instructions.md'
            or any(seg in padded for seg in RULE_DIRS))


def classify_prose(rel_path, name):
    if name == 'AGENTS.md' or is_secondary_rule(rel_path, name):
        return 'rule'
    padded = '/' + rel_path
    if name == 'SKILL.md' or (rel_path.endswith('.md') and any(seg in padded for seg in SKILL_DIRS)):
        return 'skill'
    if name in SPEC_NAMES or (rel_path.endswith(('.md', '.txt')) and any(seg in padded for seg in SPEC_DIRS)):
        return 'spec'
    return None


def build_prose(root, inv, findings, budget_bytes=None):
    if budget_bytes is not None and budget_bytes < 1:
        raise ValueError('expected --prose-budget-bytes >= 1')
    per_file_flags = {}
    duplicate_rules = 0
    bloated_agents = 0
    for f in findings:
        if f.rule == 'repo.duplicate-rules':
            duplicate_rules += 1
        elif f.rule == 'repo.bloated-agents':
            bloated_agents += 1
        tag = FLAG_MAP.get(f.rule)
        if tag:
            per_file_flags.setdefault(f.rel_path, set()).add(tag)
    rows = []
    totals = {'rule': [0, 0], 'skill': [0, 0], 'spec': [0, 0]}
    total_bytes = 0
    total_lines = 0
    for rel in sorted(inv.files):
        item = inv.files[rel]
        if item.role != 'prod':
            continue
        cat = classify_prose(rel, item.path.name)
        if cat is None:
            continue
        text = inv.text(rel)
        nbytes = len(text.encode('utf-8'))
        nlines = len(text.splitlines())
        total_bytes += nbytes
        total_lines += nlines
        totals[cat][0] += 1
        totals[cat][1] += nbytes
        rows.append({
            'bytes': nbytes,
            'category': cat,
            'flags': sorted(per_file_flags.get(rel, ())),
            'lines': nlines,
            'rel_path': rel,
            'workspace': item.workspace,
        })
    rows.sort(key=lambda r: (-r['bytes'], r['rel_path']))
    return {
        'schema_version': '1.0',
        'repo': root.name,
        'revision': inv.revision,
        'budget_bytes': budget_bytes,
        'files': rows,
        'summary': {
            'bloated_agents': bloated_agents,
            'budget_exceeded': bool(budget_bytes is not None and total_bytes > budget_bytes),
            'duplicate_rules': duplicate_rules,
            'files_total': len(rows),
            'rule_bytes': totals['rule'][1],
            'rule_files': totals['rule'][0],
            'skill_bytes': totals['skill'][1],
            'skill_files': totals['skill'][0],
            'spec_bytes': totals['spec'][1],
            'spec_files': totals['spec'][0],
            'total_bytes': total_bytes,
            'total_lines': total_lines,
        },
    }


def render_prose_md(data):
    s = data['summary']
    budget = data['budget_bytes']
    if budget is None:
        budget_str = 'none'
    else:
        status = 'EXCEEDED' if s['budget_exceeded'] else 'OK'
        budget_str = '{} / {} B ({})'.format(s['total_bytes'], budget, status)
    lines = [
        '# Garden Prose Inventory: `{}`'.format(data['repo']),
        '',
        'Files: **{}** · Total: **{} B** ({} lines) · Rules: {} B ({}) · Skills: {} B ({}) · Specs: {} B ({}) · Budget: {}'.format(
            s['files_total'], s['total_bytes'], s['total_lines'],
            s['rule_bytes'], s['rule_files'], s['skill_bytes'], s['skill_files'],
            s['spec_bytes'], s['spec_files'], budget_str,
        ),
        '',
    ]
    if data['files']:
        lines.extend(['| Category | Path | Bytes | Lines | Flags |', '|---|---|---:|---:|---|'])
        for row in data['files']:
            flags = ', '.join(row['flags']) if row['flags'] else '-'
            lines.append('| {} | `{}` | {} | {} | {} |'.format(
                row['category'], row['rel_path'], row['bytes'], row['lines'], flags
            ))
    else:
        lines.append('No agent-facing prose files discovered.')
    lines.extend([
        '',
        'Triage: Restates code (delete) | Mechanically enforceable (compile to L1-L3, delete) | Judgment call (keep only after blinded ablation beats pre-registered prune threshold).',
    ])
    return '\n'.join(lines) + '\n'
