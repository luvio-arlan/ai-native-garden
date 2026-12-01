import argparse
import json
import os
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from . import adapters, ratchet, scoring
from .discovery import Inventory
from .gates import Gates
from .models import AuditReport


def canonical(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=False, indent=2) + '\n'


def save(path, data):
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
        try:
            stream.write(canonical(data))
            stream.close()
            os.replace(temp, path)
        finally:
            if temp.exists():
                temp.unlink()


def markdown(report, root):
    rows = ['# Codebase Garden Audit: `{}`'.format(root.name), '',
            '**{}** · Verified **{}/100** · Unknown potential **{}**'.format(
                report.maturity, report.verified_score, report.unknown_potential), '',
            '| Capability | Verified | Unknown potential |', '|---|---:|---:|']
    for c in report.capabilities:
        rows.append('| {} | {}/20 | {} |'.format(c.name, c.verified, c.unknown_potential))
    weak = min(report.capabilities, key=lambda c: c.verified)
    missing = next((c for c in weak.checks if c.status != 'pass'), None)
    if missing:
        rows.extend(['', '**Limiting capability:** ' + weak.name,
                     '**Evidence:** ' + next((c.evidence for c in weak.checks if c.points), 'No passing checks'),
                     '**Next repair:** ' + (missing.evidence if missing.status == 'fail' else 'Supply revision-matched ' + missing.name + ' proof')])
    rows.extend(['', '## Gates'])
    for gate in report.gates:
        rows.append('- `{}` · {} · {}'.format(gate.config or gate.tool, gate.status,
                                              ' → '.join(gate.chain) or gate.tool))
    if not report.gates:
        rows.append('No literal lint or test paths discovered.')
    delta = ', '.join('{} {}'.format(len(values), key) for key, values in report.ratchet.items())
    rows.extend(['', '## Findings ({})'.format(len(report.findings))])
    if any(report.ratchet.values()):
        rows.append('Baseline keys: ' + delta)
    ordered = sorted(report.findings, key=lambda f: (f.rule != 'gate.paper-linter', f.severity != 'high', f))
    for f in ordered[:12]:
        rows.append('- `{}` · `{}:{}` · {}'.format(f.rule, f.rel_path, f.line, f.symbol))
    if len(ordered) > 12:
        rows.append('See `--format json` for all findings.')
    if not ordered:
        rows.append('None.')
    return '\n'.join(rows) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Audit repository guardrails and readiness.')
    parser.add_argument('path', nargs='?', default='.', type=Path)
    parser.add_argument('--limit', type=int, default=800)
    parser.add_argument('--format', choices=('md', 'json'), default='md')
    for flag in ('baseline', 'write-baseline', 'evidence'):
        parser.add_argument('--' + flag, type=Path, metavar='FILE')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    try:
        root = args.path.resolve()
        if not root.is_dir() or args.limit < 1:
            raise ValueError('expected a readable directory and a positive line limit')
        previous = ratchet.load(json.loads(args.baseline.read_text('utf-8'))) if args.baseline else None
        inv = Inventory(root)
        data = scoring.evidence(json.loads(args.evidence.read_text('utf-8')), inv.revision) if args.evidence else {}
        graph = Gates(inv)
        items = sorted(adapters.findings(inv, args.limit) + list(graph.findings))
        current = ratchet.counts(items)
        delta = ratchet.compare(previous, current)
        ratings = scoring.score(inv, graph, items, delta, data)
        report = AuditReport('2.0', inv.revision, inv.workspaces, graph.traces, items, delta, *ratings)
        if args.write_baseline:
            save(args.write_baseline, ratchet.baseline(current))
        sys.stdout.write(canonical(asdict(report)) if args.format == 'json' else markdown(report, root))
        failed = (delta['new'] or delta['worsened']) if previous is not None else any(f.rule == 'gate.paper-linter' for f in items)
        return int(args.check and bool(failed))
    except (ValueError, OSError, RecursionError) as exc:
        print('audit-slop: ' + str(exc), file=sys.stderr)
        return 2
