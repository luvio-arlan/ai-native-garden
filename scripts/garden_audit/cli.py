import argparse
import json
import os
import sys
import tempfile
from dataclasses import asdict
from pathlib import Path

from . import adapters, brief, debt, impact, prose, ratchet, sarif, scoring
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
    parser.add_argument('--format', choices=('md', 'json', 'sarif'), default='md')
    parser.add_argument('--brief', action='store_true')
    parser.add_argument('--snapshot', action='store_true')
    parser.add_argument('--diff', action='store_true')
    parser.add_argument('--debt', action='store_true')
    parser.add_argument('--prose', action='store_true')
    parser.add_argument('--capture-evidence', action='store_true')
    parser.add_argument('--budget-bytes', type=int, default=2048)
    parser.add_argument('--prose-budget-bytes', type=int, default=None)
    parser.add_argument('--base', type=str, default=None)
    parser.add_argument('--head', type=str, default=None)
    parser.add_argument('--as-of', type=str, default=None)
    for flag in ('baseline', 'write-baseline', 'evidence', 'changed-files0', 'receipt', 'from'):
        parser.add_argument('--' + flag, type=Path, metavar='FILE')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    try:
        modes = sum(bool(x) for x in (args.brief, args.snapshot, args.diff, args.debt, args.prose, args.capture_evidence))
        if modes > 1:
            raise ValueError('mutually exclusive mode flags: --brief, --snapshot, --diff, --debt, --prose, --capture-evidence')
        if args.format == 'sarif' and modes > 0:
            raise ValueError('--format sarif is only supported in audit mode')
        if args.budget_bytes < 256:
            raise ValueError('expected --budget-bytes >= 256')
        if args.prose_budget_bytes is not None:
            if not args.prose:
                raise ValueError('--prose-budget-bytes requires --prose')
            if args.prose_budget_bytes < 1:
                raise ValueError('expected --prose-budget-bytes >= 1')
        from_snap = getattr(args, 'from')
        if from_snap is not None:
            if not args.brief:
                raise ValueError('--from FILE requires --brief')
            summary, snap_failed = brief.load_snapshot(json.loads(from_snap.read_text('utf-8')))
            if args.check and snap_failed is None:
                raise ValueError('snapshot missing check_failed semantic flag for --check')
            out = brief.render_brief_json(summary, args.budget_bytes) if args.format == 'json' else brief.render_brief_md(summary, args.budget_bytes)
            sys.stdout.write(out)
            return int(args.check and bool(snap_failed))
        root = args.path.resolve()
        if not root.is_dir() or args.limit < 1:
            raise ValueError('expected a readable directory and a positive line limit')
        if args.capture_evidence:
            if not args.receipt:
                raise ValueError('--capture-evidence requires --receipt FILE')
            out = debt.capture_evidence(root, json.loads(args.receipt.read_text('utf-8')))
            sys.stdout.write(canonical(out))
            return 0
        previous = ratchet.load(json.loads(args.baseline.read_text('utf-8'))) if args.baseline else None
        inv = Inventory(root)
        data = scoring.evidence(json.loads(args.evidence.read_text('utf-8')), inv.revision) if args.evidence else {}
        graph = Gates(inv)
        raw_items, shortcuts = adapters.inspect_all(inv, args.limit)
        items = sorted(raw_items + list(graph.findings))
        current = ratchet.counts(items)
        delta = ratchet.compare(previous, current)
        if args.debt:
            ledger = debt.build_debt(root, inv, shortcuts, items, delta, args.as_of)
            sys.stdout.write(canonical(ledger) if args.format == 'json' else debt.render_debt_md(ledger))
            s = ledger['summary']
            failed = bool(s['no_trigger'] or s['trigger_met'] or (previous is not None and (s['ratchet_new'] or s['ratchet_worsened'])))
            return int(args.check and failed)
        if args.prose:
            report_prose = prose.build_prose(root, inv, items, args.prose_budget_bytes)
            sys.stdout.write(canonical(report_prose) if args.format == 'json' else prose.render_prose_md(report_prose))
            s = report_prose['summary']
            failed = bool(s['duplicate_rules'] or s['bloated_agents'] or s['budget_exceeded'])
            return int(args.check and failed)
        if args.diff:
            diff_data = impact.build_diff(root, inv, graph, items, delta, args.base, args.head, args.changed_files0)
            sys.stdout.write(canonical(diff_data) if args.format == 'json' else impact.render_diff_md(diff_data))
            failed = bool(delta['new'] or delta['worsened']) if previous is not None else any(
                f['severity'] == 'high' or f['rule'] in ('gate.paper-linter', 'ledger.no-trigger') for f in diff_data['findings']
            )
            return int(args.check and failed)
        ratings = scoring.score(inv, graph, items, delta, data)
        if args.snapshot:
            summary = brief.build_brief(root, inv, graph, items, shortcuts, delta, ratings, 16384)
            snap_failed = bool(delta['new'] or delta['worsened']) if previous is not None else any(
                f.rule in ('gate.paper-linter', 'ledger.no-trigger') for f in items
            )
            sys.stdout.write(brief.render_snapshot_json(summary, snap_failed))
            return 0
        if args.brief:
            summary = brief.build_brief(root, inv, graph, items, shortcuts, delta, ratings, args.budget_bytes)
            out = brief.render_brief_json(summary, args.budget_bytes) if args.format == 'json' else brief.render_brief_md(summary, args.budget_bytes)
            sys.stdout.write(out)
            failed = (delta['new'] or delta['worsened']) if previous is not None else any(
                f.rule in ('gate.paper-linter', 'ledger.no-trigger') for f in items
            )
            return int(args.check and bool(failed))
        report = AuditReport('2.0', inv.revision, inv.workspaces, graph.traces, items, delta, *ratings)
        if args.write_baseline:
            save(args.write_baseline, ratchet.baseline(current))
        if args.format == 'sarif':
            sys.stdout.write(canonical(sarif.build_sarif(items)))
        else:
            sys.stdout.write(canonical(asdict(report)) if args.format == 'json' else markdown(report, root))
        failed = (delta['new'] or delta['worsened']) if previous is not None else any(
            f.rule in ('gate.paper-linter', 'ledger.no-trigger') for f in items
        )
        return int(args.check and bool(failed))
    except (ValueError, OSError, RecursionError) as exc:
        print('audit-slop: ' + str(exc), file=sys.stderr)
        return 2
