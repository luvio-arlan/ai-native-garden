#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True


MAJOR_PREFIX = 'garden-audit 4.'


def is_v4_binary(path):
    try:
        proc = subprocess.run([path, '--version'], capture_output=True, text=True, timeout=0.35, check=False)
        return proc.returncode == 0 and proc.stdout.strip().startswith(MAJOR_PREFIX)
    except (OSError, subprocess.SubprocessError):
        return False


def find_engine(plugin_root):
    env_bin = os.environ.get('GARDEN_AUDIT_BIN', '').strip()
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK) and is_v4_binary(env_bin):
        return [env_bin], 0.35
    for cand in (
        plugin_root / 'bin' / 'garden-audit',
        plugin_root / 'rust' / 'target' / 'release' / 'garden-audit',
    ):
        if cand.is_file() and os.access(cand, os.X_OK) and is_v4_binary(str(cand)):
            return [str(cand)], 0.35
    which = shutil.which('garden-audit')
    if which and is_v4_binary(which):
        return [which], 0.35
    script = plugin_root / 'scripts' / 'audit-slop.py'
    if script.is_file():
        return [sys.executable, '-B', str(script), '--engine', 'python'], 1.5
    return None, 0.35


def run_hook(argv):
    event = argv[0] if argv else 'SessionStart'
    budget = '768' if event == 'SubagentStart' else '2048'
    cwd = Path(argv[1]).resolve() if len(argv) > 1 else Path.cwd()
    if not cwd.is_dir():
        return {}
    plugin_root = Path(os.environ.get('CLAUDE_PLUGIN_ROOT') or Path(__file__).resolve().parents[1])
    cmd, timeout = find_engine(plugin_root)
    if not cmd:
        return {}
    try:
        proc = subprocess.run(
            [*cmd, str(cwd), '--brief', '--format', 'md', '--budget-bytes', budget],
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return {}
    if proc.returncode != 0:
        return {}
    text = proc.stdout.decode('utf-8', 'replace').strip()
    if not text:
        return {}
    return {
        'hookSpecificOutput': {
            'hookEventName': event,
            'additionalContext': text,
        }
    }


def main(argv):
    try:
        payload = run_hook(argv)
        if payload:
            sys.stdout.write(json.dumps(payload, ensure_ascii=False) + '\n')
    except Exception:
        return 0
    return 0


if __name__ == '__main__':
    raise SystemExit(main(sys.argv[1:]))
