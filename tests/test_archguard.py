import ast
import io
import os
import re
import subprocess
import sys
import sysconfig
import tempfile
import time
import tokenize
import unittest
from importlib.machinery import PathFinder
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class ArchguardTest(unittest.TestCase):
    def test_skill_frontmatter_budget_and_links(self):
        text = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        lines = text.splitlines()
        self.assertLessEqual(len(lines), 120, 'SKILL.md must stay <= 120 lines')
        self.assertTrue(text.startswith('---\n'), 'SKILL.md missing YAML frontmatter')
        frontmatter = text.split('---\n', 2)[1]
        self.assertIn('name: ai-native-garden', frontmatter)
        self.assertIn('description:', frontmatter)
        for rel in re.findall(r'\]\(\./(references/[^)]+)\)', text):
            self.assertTrue((ROOT / rel).is_file(), f'Broken link in SKILL.md: {rel}')

    def test_references_budget_and_balanced_fences(self):
        refs = sorted((ROOT / 'references').rglob('*.md'))
        self.assertGreaterEqual(len(refs), 7)
        for path in refs:
            text = path.read_text(encoding='utf-8')
            self.assertLessEqual(len(text.splitlines()), 220, f'{path.name} exceeds 220 lines')
            fences = sum(1 for line in text.splitlines() if line.startswith('```'))
            self.assertEqual(fences % 2, 0, f'Unbalanced code fence in {path.name}')

    def test_scripts_stdlib_only_and_py38_grammar(self):
        py_files = [
            ROOT / 'scripts' / 'audit-slop.py',
            ROOT / 'hooks' / 'garden_hook.py',
            ROOT / 'tools' / 'render_hosts.py',
            *sorted((ROOT / 'scripts' / 'garden_audit').glob('*.py')),
        ]
        local = {p.stem for p in py_files} | {'garden_audit', '__future__'}
        known = set(sys.builtin_module_names) | local
        stdlib = sysconfig.get_path('stdlib')
        for path in py_files:
            text = path.read_text(encoding='utf-8')
            tree = ast.parse(text, feature_version=(3, 8))
            lines = text.splitlines()
            self.assertLessEqual(len(lines), 350, f'{path.name} exceeds 350 lines')
            comments = sum(
                1 for tok in tokenize.generate_tokens(io.StringIO(text).readline)
                if tok.type == tokenize.COMMENT and not tok.string.startswith('#!')
            )
            self.assertLessEqual(comments, 0.05 * max(len(lines), 1), f'{path.name} comment ratio > 5%')
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
                    mods = [node.module]
                else:
                    continue
                for mod in mods:
                    top = mod.split('.')[0]
                    if top not in known:
                        self.assertIsNotNone(
                            PathFinder.find_spec(top, [stdlib, str(Path(stdlib) / 'lib-dynload')]),
                            f'Non-stdlib import {top} in {path.name}',
                        )

    def test_install_script_payload_isolation(self):
        with tempfile.TemporaryDirectory() as tmp:
            env = dict(os.environ, HOME=tmp)
            proc = subprocess.run(
                ['sh', str(ROOT / 'install.sh'), '--agent', 'claude,agents'],
                cwd=str(ROOT), env=env, capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
            for rel in ('.claude/skills/ai-native-garden', '.agents/skills/ai-native-garden'):
                dest = Path(tmp) / rel
                self.assertTrue((dest / 'SKILL.md').is_file())
                self.assertTrue((dest / 'scripts' / 'audit-slop.py').is_file())
                self.assertTrue((dest / 'scripts' / 'garden_audit' / 'cli.py').is_file())
                self.assertTrue((dest / 'hooks' / 'garden_hook.py').is_file())
                self.assertTrue((dest / 'references' / 'playbook.md').is_file())
                self.assertTrue((dest / 'references' / 'daily-driver.md').is_file())
                self.assertTrue((dest / 'references' / 'prose-ablation.md').is_file())
                self.assertTrue((dest / 'references' / 'large-repos.md').is_file())
                self.assertFalse((dest / '.git').exists())
                self.assertFalse((dest / 'tests').exists())
                self.assertFalse((dest / 'assets').exists())
                self.assertFalse((dest / 'rust').exists())
                self.assertFalse((dest / 'tools').exists())
                self.assertFalse((dest / 'bench').exists())
            for sat in ('garden-review', 'garden-audit', 'garden-transform'):
                sat_dir = Path(tmp) / '.claude' / 'skills' / sat
                self.assertTrue((sat_dir / 'SKILL.md').is_file())
                self.assertTrue((sat_dir / '.garden-managed').is_file())
            sat_cli = Path(tmp) / '.claude' / 'skills' / 'garden-review' / '..' / 'ai-native-garden' / 'scripts' / 'audit-slop.py'
            ver = subprocess.run([sys.executable, '-B', str(sat_cli), '--engine', 'python', '--version'], capture_output=True, text=True)
            self.assertEqual(ver.returncode, 0, ver.stderr)
            self.assertIn('4.1.0', ver.stdout)
            custom = Path(tmp) / '.agents' / 'skills' / 'garden-review'
            (custom / '.garden-managed').unlink()
            (custom / 'custom.txt').write_text('keep me', encoding='utf-8')
            un = subprocess.run(
                ['sh', str(ROOT / 'install.sh'), '--agent', 'claude,agents', '--uninstall'],
                cwd=str(ROOT), env=env, capture_output=True, text=True,
            )
            self.assertEqual(un.returncode, 0, un.stderr or un.stdout)
            self.assertFalse((Path(tmp) / '.claude' / 'skills' / 'ai-native-garden').exists())
            self.assertFalse((Path(tmp) / '.claude' / 'skills' / 'garden-review').exists())
            self.assertTrue((custom / 'custom.txt').is_file())

    def test_satellite_skills_and_host_manifests(self):
        for sat in ('garden-review', 'garden-audit', 'garden-transform'):
            path = ROOT / 'skills' / sat / 'SKILL.md'
            self.assertTrue(path.is_file(), f'Missing satellite skill: {sat}')
            text = path.read_text(encoding='utf-8')
            self.assertLessEqual(len(text.splitlines()), 60, f'{sat} SKILL.md exceeds 60 lines')
            self.assertIn(f'name: {sat}', text.split('---\n', 2)[1])
        proc = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'tools' / 'render_hosts.py'), '--check'],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr or proc.stdout)
        hook_ok = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'hooks' / 'garden_hook.py'), 'SessionStart', str(ROOT)],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(hook_ok.returncode, 0, hook_ok.stderr)
        self.assertIn('Garden Brief:', hook_ok.stdout)
        hook_miss = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'hooks' / 'garden_hook.py'), 'SessionStart', '/nonexistent/path/xyz'],
            cwd=str(ROOT), capture_output=True, text=True,
        )
        self.assertEqual(hook_miss.returncode, 0)
        self.assertEqual(hook_miss.stdout, '')

    def test_auditor_latency_budget(self):
        import json
        budgets = json.loads((ROOT / 'budgets.json').read_text(encoding='utf-8'))
        start = time.monotonic()
        proc = subprocess.run(
            [sys.executable, '-B', str(ROOT / 'scripts' / 'audit-slop.py'), '--engine', 'python', str(ROOT), '--format', 'json'],
            capture_output=True, text=True,
        )
        elapsed_ms = (time.monotonic() - start) * 1000
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertLess(elapsed_ms, budgets['python_self_audit_ms'], f'Python budget exceeded: {elapsed_ms:.1f}ms')
        rust_bin = ROOT / 'rust' / 'target' / 'release' / 'garden-audit'
        if rust_bin.is_file() and os.access(rust_bin, os.X_OK):
            with tempfile.TemporaryDirectory() as tmp:
                snap = Path(tmp) / 'hot.json'
                snap.write_bytes(subprocess.check_output([str(rust_bin), str(ROOT), '--snapshot']))
                t0 = time.monotonic()
                subprocess.run([str(rust_bin), '--brief', '--from', str(snap)], capture_output=True, check=True)
                snap_ms = (time.monotonic() - t0) * 1000
                self.assertLess(snap_ms, budgets['rust_brief_from_snapshot_ms'], f'Rust snapshot brief exceeded budget: {snap_ms:.1f}ms')


if __name__ == '__main__':
    unittest.main()
