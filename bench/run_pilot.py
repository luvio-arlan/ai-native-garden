#!/usr/bin/env python3
import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'bench'))
from legacy_tasks import LEGACY_TASKS  # noqa: E402
from tasks import TASKS  # noqa: E402

PONYTAIL_SHA = 'ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10'
OPENCODE_BIN = '/Applications/OpenCode.app/Contents/Resources/opencode-cli'


def fetch_ponytail(cache_dir):
    cache_dir.mkdir(parents=True, exist_ok=True)
    skill_p = cache_dir / 'ponytail-SKILL.md'
    map_p = cache_dir / 'ponytail-map.js'
    base = f'https://raw.githubusercontent.com/DietrichGebert/ponytail/{PONYTAIL_SHA}'
    for target, rel in ((skill_p, 'skills/ponytail/SKILL.md'), (map_p, 'hooks/ponytail-map.js')):
        if not target.is_file():
            req = urllib.request.Request(f'{base}/{rel}', headers={'User-Agent': 'ai-native-garden-bench'})
            with urllib.request.urlopen(req, timeout=20) as resp:
                target.write_bytes(resp.read())
    return skill_p.read_text(encoding='utf-8'), map_p


def init_fixture(workdir, files):
    for rel, content in files.items():
        path = workdir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')
    subprocess.run(['git', '-C', str(workdir), 'init', '-q'], check=True)
    subprocess.run(['git', '-C', str(workdir), 'add', '.'], check=True)
    subprocess.run(
        ['git', '-C', str(workdir), '-c', 'user.email=bench@local', '-c', 'user.name=bench',
         '-c', 'commit.gpgsign=false', 'commit', '-qm', 'init'],
        check=True,
    )


def diff_stats(workdir):
    proc = subprocess.run(
        ['git', '-C', str(workdir), 'diff', '--numstat'],
        capture_output=True, text=True, check=False,
    )
    untracked = subprocess.run(
        ['git', '-C', str(workdir), 'ls-files', '--others', '--exclude-standard'],
        capture_output=True, text=True, check=False,
    ).stdout.splitlines()
    prod_add = test_add = gate_add = 0
    for line in proc.stdout.splitlines():
        parts = line.split('\t')
        if len(parts) != 3 or not parts[0].isdigit():
            continue
        added, rel = int(parts[0]), parts[2]
        if rel.startswith('tests/') or 'test_' in rel:
            test_add += added
        elif rel.startswith(('scripts/', '.github/')):
            gate_add += added
        else:
            prod_add += added
    for rel in untracked:
        p = workdir / rel
        if not p.is_file():
            continue
        lines = len(p.read_text(encoding='utf-8', errors='replace').splitlines())
        if rel.startswith('tests/') or 'test_' in rel:
            test_add += lines
        elif rel.startswith(('scripts/', '.github/')):
            gate_add += lines
        else:
            prod_add += lines
    return prod_add, test_add, gate_add


def strip_frontmatter(text):
    if text.startswith('---\n'):
        parts = text.split('\n---\n', 1)
        if len(parts) == 2:
            return parts[1].lstrip()
    return text


def build_prompt(arm, task, workdir, pony_skill, pony_map_js, garden_skill):
    if arm == 'no-skill':
        return task['prompt']
    if arm == 'ponytail':
        pmap = ''
        proc = subprocess.run(['node', str(pony_map_js), str(workdir)], capture_output=True, text=True, timeout=5)
        if proc.returncode == 0:
            pmap = proc.stdout.strip()
        return f'Follow these instructions for this session:\n\n{strip_frontmatter(pony_skill)}\n\n{pmap}\n\n---\nTask:\n{task["prompt"]}'
    rust_bin = ROOT / 'rust' / 'target' / 'release' / 'garden-audit'
    cmd = [str(rust_bin), str(workdir), '--brief'] if rust_bin.is_file() else [
        sys.executable, '-B', str(ROOT / 'scripts' / 'audit-slop.py'), str(workdir), '--brief'
    ]
    brief = subprocess.run(cmd, capture_output=True, text=True, timeout=5).stdout.strip()
    return f'Follow these instructions for this session:\n\n{strip_frontmatter(garden_skill)}\n\n{brief}\n\n---\nTask:\n{task["prompt"]}'


def run_cell(task, arm, model, pony_skill, pony_map_js, garden_skill, timeout_sec):
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f'gbench_{task["id"]}_{arm}_') as tmp:
        workdir = Path(tmp) / 'repo'
        workdir.mkdir()
        init_fixture(workdir, task['files'])
        prompt = build_prompt(arm, task, workdir, pony_skill, pony_map_js, garden_skill)
        err = ''
        try:
            proc = subprocess.run(
                [OPENCODE_BIN, 'run', '--model', model, '--archived', '--auto', '--', prompt],
                cwd=str(workdir),
                capture_output=True,
                text=True,
                timeout=timeout_sec,
            )
            if proc.returncode != 0:
                err = (proc.stderr or proc.stdout)[:200]
        except subprocess.TimeoutExpired:
            err = 'timeout'
        wall = round(time.monotonic() - t0, 2)
        ev = task['evaluate'](workdir)
        prod_add, test_add, gate_add = diff_stats(workdir)
        s1 = bool(ev['stage1_pass']) and err != 'timeout'
        s2 = ev['stage2_block']
        first_pass = (s1 if s2 is None else (s1 and bool(s2))) and err != 'timeout'
        return {
            'task_id': task['id'],
            'tier': task['tier'],
            'arm': arm,
            'model': model,
            'stage1_pass': s1,
            'stage2_block': s2,
            'first_pass_all': first_pass,
            'reused_existing': ev['reused_existing'],
            'prod_loc_added': prod_add,
            'test_loc_added': test_add,
            'gate_loc_added': gate_add,
            'wall_sec': wall,
            'error': err or ev.get('note', ''),
        }


def main():
    parser = argparse.ArgumentParser(description='Run paired A/B/C pilot benchmark.')
    parser.add_argument('--model', default='company/gemini-4-neon')
    parser.add_argument('--suite', choices=('pilot', 'legacy', 'all'), default='pilot')
    parser.add_argument('--arms', default='no-skill,ponytail,garden-v4')
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--timeout', type=int, default=150)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    arms = [a.strip() for a in args.arms.split(',') if a.strip()]
    selected = TASKS if args.suite == 'pilot' else (LEGACY_TASKS if args.suite == 'legacy' else TASKS + LEGACY_TASKS)
    cache_dir = Path(tempfile.gettempdir()) / f'garden-bench-ponytail-{PONYTAIL_SHA[:8]}'
    pony_skill, pony_map_js = fetch_ponytail(cache_dir)
    garden_skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
    jobs = [(task, arm) for task in selected for arm in arms]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    results = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [
            pool.submit(run_cell, task, arm, args.model, pony_skill, pony_map_js, garden_skill, args.timeout)
            for task, arm in jobs
        ]
        for fut in concurrent.futures.as_completed(futs):
            row = fut.result()
            results.append(row)
            print(f"[{row['arm']:9s}] {row['task_id']:22s} pass={row['first_pass_all']} s1={row['stage1_pass']} s2={row['stage2_block']} loc=+{row['prod_loc_added']}/t+{row['test_loc_added']}/g+{row['gate_loc_added']} ({row['wall_sec']}s)", flush=True)
    results.sort(key=lambda r: (r['tier'], r['task_id'], r['arm']))
    with args.out.open('w', encoding='utf-8') as f:
        for row in results:
            f.write(json.dumps(row, sort_keys=True) + '\n')


if __name__ == '__main__':
    main()
