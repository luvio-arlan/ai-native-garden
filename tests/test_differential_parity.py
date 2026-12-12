import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts' / 'audit-slop.py'
RUST_BIN = ROOT / 'rust' / 'target' / 'release' / 'garden-audit'


class DifferentialParityTest(unittest.TestCase):
    def run_raw(self, cmd, env=None, expect=0):
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True)
        self.assertEqual(proc.returncode, expect, proc.stderr.decode('utf-8', 'replace') or proc.stdout.decode('utf-8', 'replace'))
        return proc.stdout

    def test_python_version_and_explicit_engine(self):
        out = self.run_raw([sys.executable, str(CLI), '--engine', 'python', '--version'])
        self.assertEqual(out.strip(), b'garden-audit 4.1.0 (python)')

    def test_invalid_engine_exits_2(self):
        self.run_raw([sys.executable, str(CLI), '--engine', 'bogus', str(ROOT)], expect=2)

    @unittest.skipUnless(RUST_BIN.is_file() and os.access(RUST_BIN, os.X_OK), 'Rust binary not built')
    def test_rust_and_python_byte_identical_on_repo(self):
        for extra in (
            ['--format', 'json'],
            ['--format', 'md'],
            ['--format', 'sarif'],
            ['--snapshot'],
            ['--brief', '--format', 'md'],
            ['--brief', '--format', 'json'],
            ['--brief', '--format', 'md', '--budget-bytes', '512'],
            ['--brief', '--format', 'json', '--budget-bytes', '1024'],
            ['--prose', '--format', 'md'],
            ['--prose', '--format', 'json'],
            ['--prose', '--format', 'md', '--prose-budget-bytes', '200000', '--check'],
        ):
            py_out = self.run_raw([sys.executable, str(CLI), '--engine', 'python', str(ROOT), *extra])
            for threads in ('1', '4', '8'):
                env = dict(os.environ, RAYON_NUM_THREADS=threads)
                rs_out = self.run_raw([str(RUST_BIN), str(ROOT), *extra], env=env)
                self.assertEqual(py_out, rs_out, f'Byte mismatch for {extra} threads={threads}')
                if '--format' in extra and extra[extra.index('--format') + 1] == 'json':
                    parsed = json.loads(rs_out.decode('utf-8'))
                    expected_ver = '1.0' if ('--brief' in extra or '--prose' in extra) else '2.0'
                    self.assertEqual(parsed['schema_version'], expected_ver)
                if '--format' in extra and extra[extra.index('--format') + 1] == 'sarif':
                    parsed = json.loads(rs_out.decode('utf-8'))
                    self.assertEqual(parsed['version'], '2.1.0')
        with tempfile.TemporaryDirectory() as tmp:
            snap = Path(tmp) / 'snap.json'
            snap_bytes = self.run_raw([str(RUST_BIN), str(ROOT), '--snapshot'])
            snap.write_bytes(snap_bytes)
            for fmt in ('md', 'json'):
                live = self.run_raw([str(RUST_BIN), str(ROOT), '--brief', '--format', fmt])
                py_from = self.run_raw([sys.executable, str(CLI), '--engine', 'python', '--brief', '--from', str(snap), '--format', fmt])
                rs_from = self.run_raw([str(RUST_BIN), '--brief', '--from', str(snap), '--format', fmt])
                self.assertEqual(py_from, rs_from)
                self.assertEqual(live, rs_from)

    @unittest.skipUnless(RUST_BIN.is_file() and os.access(RUST_BIN, os.X_OK), 'Rust binary not built')
    def test_rust_and_python_byte_identical_on_synthetic_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'synth'
            (repo / 'utils').mkdir(parents=True)
            (repo / 'app').mkdir(parents=True)
            (repo / 'AGENTS.md').write_text('Single source · 唯一真源.\n', encoding='utf-8')
            (repo / 'GEMINI.md').write_text('Duplicate rule.\n', encoding='utf-8')
            (repo / 'docs').mkdir()
            (repo / 'docs' / 'spec.md').write_text('# Spec\nDetails.\n', encoding='utf-8')
            (repo / 'utils' / 'safe.ts').write_text(
                '// garden:shortcut: ceiling=1000 rows, trigger=batch > 500\n'
                'export function safeFetch(url: string) { return url; }\n'
                'export const LIMIT = 1000;\n',
                encoding='utf-8',
            )
            (repo / 'app' / 'calc.py').write_text(
                '# shortcut: in-memory cache without eviction\n'
                'def compute_total(xs):\n    return sum(xs)\n',
                encoding='utf-8',
            )
            (repo / 'app' / 'caller.ts').write_text(
                'import { safeFetch } from "../utils/safe";\n'
                'export function run() { return safeFetch("/api"); }\n',
                encoding='utf-8',
            )
            (repo / 'tests').mkdir()
            (repo / 'tests' / 'test_safe.ts').write_text(
                'test("safe", () => safeFetch("/x"));\n',
                encoding='utf-8',
            )
            changed_f = Path(tmp) / 'changed.bin'
            changed_f.write_bytes(b'utils/safe.ts\x00app/calc.py\x00missing.ts\x00')
            receipt_f = Path(tmp) / 'receipt.json'
            receipt_f.write_text(json.dumps({
                'revision': 'abcdef123456',
                'tree_dirty': False,
                'steps': [
                    {'id': 'build', 'status': 'passed', 'artifact': 'build.log'},
                    {'id': 'tests', 'status': 'passed', 'artifact': 'test.log'},
                    {'id': 'negative_control', 'status': 'skipped'},
                    {'id': 'runtime_perf', 'status': 'failed', 'artifact': 'perf.log'},
                ],
            }), encoding='utf-8')
            for extra, code in (
                (['--format', 'json'], 0),
                (['--format', 'md'], 0),
                (['--brief', '--format', 'md', '--budget-bytes', '512'], 0),
                (['--brief', '--format', 'json', '--budget-bytes', '1024'], 0),
                (['--brief', '--check'], 1),
                (['--brief', '--budget-bytes', '128'], 2),
                (['--debt', '--format', 'json'], 0),
                (['--debt', '--format', 'md'], 0),
                (['--debt', '--as-of', '2026-12-02', '--check'], 1),
                (['--debt', '--as-of', 'bad-date'], 2),
                (['--debt', '--as-of', '2026-02-31'], 2),
                (['--debt', '--as-of', '\uff12\uff10\uff12\uff16-01-01'], 2),
                (['--diff', '--changed-files0', str(changed_f), '--format', 'json'], 0),
                (['--diff', '--changed-files0', str(changed_f), '--format', 'md'], 0),
                (['--diff', '--changed-files0', str(changed_f), '--check'], 1),
                (['--capture-evidence', '--receipt', str(receipt_f)], 0),
                (['--prose', '--format', 'md'], 0),
                (['--prose', '--format', 'json'], 0),
                (['--prose', '--format', 'md', '--prose-budget-bytes', '10', '--check'], 1),
                (['--prose', '--format', 'json', '--prose-budget-bytes', '1024', '--check'], 1),
                (['--prose', '--prose-budget-bytes', '0'], 2),
                (['--prose-budget-bytes', '100'], 2),
                (['--brief', '--debt'], 2),
                (['--prose', '--brief'], 2),
            ):
                py_out = self.run_raw([sys.executable, str(CLI), '--engine', 'python', str(repo), *extra], expect=code)
                rs_out = self.run_raw([str(RUST_BIN), str(repo), *extra], expect=code)
                self.assertEqual(py_out, rs_out, f'Fixture byte mismatch for {extra}')

    @unittest.skipUnless(RUST_BIN.is_file() and os.access(RUST_BIN, os.X_OK), 'Rust binary not built')
    def test_auto_dispatch_prefers_rust_and_falls_back(self):
        env_rust = dict(os.environ, GARDEN_AUDIT_BIN=str(RUST_BIN))
        ver_auto = self.run_raw([sys.executable, str(CLI), '--version'], env=env_rust)
        self.assertEqual(ver_auto.strip(), b'garden-audit 4.1.0 (rust)')
        ver_py = self.run_raw([sys.executable, str(CLI), '--engine', 'python', '--version'], env=env_rust)
        self.assertEqual(ver_py.strip(), b'garden-audit 4.1.0 (python)')
        with tempfile.TemporaryDirectory() as tmp:
            for stale_ver in ('3.0.0', '4.0.0'):
                fake = Path(tmp) / f'garden-audit-{stale_ver}'
                fake.write_text(f'#!/usr/bin/env sh\necho "garden-audit {stale_ver} (rust)"\n', encoding='utf-8')
                fake.chmod(0o755)
                env_old = dict(os.environ, GARDEN_AUDIT_BIN=str(fake))
                ver_fb = self.run_raw([sys.executable, str(CLI), '--version'], env=env_old)
                self.assertEqual(ver_fb.strip(), b'garden-audit 4.1.0 (python)')
                self.run_raw([sys.executable, str(CLI), '--engine', 'rust', '--version'], env=env_old, expect=2)


if __name__ == '__main__':
    unittest.main()
