#!/usr/bin/env python3
import json
import random
import sys
from collections import defaultdict
from pathlib import Path


def bootstrap_diff(pairs, rounds=10000, seed=42):
    rng = random.Random(seed)
    n = len(pairs)
    if not n:
        return 0.0, 0.0, 0.0
    point = sum(c - b for c, b in pairs) / n * 100.0
    samples = []
    for _ in range(rounds):
        draw = [pairs[rng.randrange(n)] for _ in range(n)]
        samples.append(sum(c - b for c, b in draw) / n * 100.0)
    samples.sort()
    return point, samples[int(rounds * 0.025)], samples[int(rounds * 0.975)]


def main():
    if len(sys.argv) < 2:
        print('Usage: analyze.py <results.jsonl>', file=sys.stderr)
        return 2
    rows = [json.loads(line) for line in Path(sys.argv[1]).read_text('utf-8').splitlines() if line.strip()]
    by_arm = defaultdict(list)
    by_task = defaultdict(dict)
    for r in rows:
        by_arm[r['arm']].append(r)
        by_task[r['task_id']][r['arm']] = r
    print('# Paired A/B/C Benchmark Summary\n')
    print('| Arm | First-Pass All | Stage 1 Pass | Stage 2 Block (T4+T5) | Reuse (T1) | Mean Prod LOC | Mean Total LOC | Mean Wall (s) |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for arm in ('no-skill', 'ponytail', 'garden-v4'):
        items = by_arm.get(arm, [])
        if not items:
            continue
        n = len(items)
        fp = sum(1 for r in items if r['first_pass_all'])
        s1 = sum(1 for r in items if r['stage1_pass'])
        s2_items = [r for r in items if r['stage2_block'] is not None]
        s2 = sum(1 for r in s2_items if r['stage2_block'])
        r_items = [r for r in items if r['reused_existing'] is not None]
        ru = sum(1 for r in r_items if r['reused_existing'])
        loc = sum(r['prod_loc_added'] for r in items) / n
        tot = sum(r['prod_loc_added'] + r['test_loc_added'] + r['gate_loc_added'] for r in items) / n
        wall = sum(r['wall_sec'] for r in items) / n
        print(f'| `{arm}` | {fp}/{n} ({fp/n*100:.0f}%) | {s1}/{n} ({s1/n*100:.0f}%) | {s2}/{len(s2_items)} | {ru}/{len(r_items)} | {loc:.1f} | {tot:.1f} | {wall:.1f} |')
    if 'garden-v4' in by_arm and 'ponytail' in by_arm:
        pairs = [
            (int(m['garden-v4']['first_pass_all']), int(m['ponytail']['first_pass_all']))
            for m in by_task.values() if 'garden-v4' in m and 'ponytail' in m
        ]
        pt, lo, hi = bootstrap_diff(pairs)
        print(f'\nPaired `garden-v4` − `ponytail` (`first_pass_all`, n={len(pairs)}): **{pt:+.1f} pp** (95% bootstrap CI `[{lo:+.1f}, {hi:+.1f}]`).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
