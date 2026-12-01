import json
import os
import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CLI = ROOT / 'scripts' / 'audit-slop.py'
RUST_BIN = ROOT / 'rust' / 'target' / 'release' / 'garden-audit'


class DifferentialParityTest(unittest.TestCase):
    def run_cmd(self, cmd, env=None):
        proc = subprocess.run(cmd, cwd=str(ROOT), env=env, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        return proc.stdout

    def test_python_version_and_explicit_engine(self):
        out = self.run_cmd([sys.executable, str(CLI), '--engine', 'python', '--version'])
        self.assertEqual(out.strip(), 'garden-audit 3.0.0 (python)')

    def test_invalid_engine_exits_2(self):
        proc = subprocess.run(
            [sys.executable, str(CLI), '--engine', 'bogus', str(ROOT)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 2)

    @unittest.skipUnless(RUST_BIN.is_file() and os.access(RUST_BIN, os.X_OK), 'Rust binary not built')
    def test_rust_and_python_byte_identical_on_repo(self):
        for fmt in ('json', 'md'):
            py_out = self.run_cmd([sys.executable, str(CLI), '--engine', 'python', str(ROOT), '--format', fmt])
            for threads in ('1', '4', '8'):
                env = dict(os.environ, RAYON_NUM_THREADS=threads)
                rs_out = self.run_cmd([str(RUST_BIN), str(ROOT), '--format', fmt], env=env)
                self.assertEqual(py_out, rs_out, f'Mismatch for format={fmt} threads={threads}')
                if fmt == 'json':
                    parsed = json.loads(rs_out)
                    self.assertEqual(parsed['schema_version'], '2.0')

    @unittest.skipUnless(RUST_BIN.is_file() and os.access(RUST_BIN, os.X_OK), 'Rust binary not built')
    def test_auto_dispatch_prefers_rust_and_falls_back(self):
        env_rust = dict(os.environ, GARDEN_AUDIT_BIN=str(RUST_BIN))
        ver_auto = self.run_cmd([sys.executable, str(CLI), '--version'], env=env_rust)
        self.assertEqual(ver_auto.strip(), 'garden-audit 3.0.0 (rust)')
        ver_py = self.run_cmd([sys.executable, str(CLI), '--engine', 'python', '--version'], env=env_rust)
        self.assertEqual(ver_py.strip(), 'garden-audit 3.0.0 (python)')


if __name__ == '__main__':
    unittest.main()
