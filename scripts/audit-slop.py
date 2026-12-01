#!/usr/bin/env python3
import os
import shutil
import sys
from pathlib import Path

from garden_audit.cli import main

VERSION = '3.0.0'


def parse_engine(argv):
    engine = os.environ.get('GARDEN_ENGINE', 'auto')
    forwarded = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg == '--engine' and i + 1 < len(argv):
            engine = argv[i + 1]
            i += 2
            continue
        if arg.startswith('--engine='):
            engine = arg.split('=', 1)[1]
            i += 1
            continue
        forwarded.append(arg)
        i += 1
    return engine, forwarded


def find_rust_binary():
    env_bin = os.environ.get('GARDEN_AUDIT_BIN', '').strip()
    if env_bin:
        candidate = Path(env_bin)
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    base = Path(__file__).resolve().parents[1]
    for candidate in (base / 'bin' / 'garden-audit', base / 'rust' / 'target' / 'release' / 'garden-audit'):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return shutil.which('garden-audit')


def dispatch(argv):
    engine, forwarded = parse_engine(argv)
    if engine not in ('auto', 'rust', 'python'):
        print('audit-slop: invalid --engine (expected auto, rust, or python)', file=sys.stderr)
        return 2
    if engine != 'python':
        binary = find_rust_binary()
        if binary:
            os.execv(binary, [binary, *forwarded])
        if engine == 'rust':
            print('audit-slop: Rust engine not found. Install via `sh install.sh --with-rust` or `cargo build --release --manifest-path rust/Cargo.toml`.', file=sys.stderr)
            return 2
    if '--version' in forwarded:
        print('garden-audit ' + VERSION + ' (python)')
        return 0
    return main(forwarded)


if __name__ == '__main__':
    raise SystemExit(dispatch(sys.argv[1:]))
