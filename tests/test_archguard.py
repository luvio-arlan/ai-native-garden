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
        py_files = [ROOT / 'scripts' / 'audit-slop.py', *sorted((ROOT / 'scripts' / 'garden_audit').glob('*.py'))]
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
                self.assertTrue((dest / 'references' / 'playbook.md').is_file())
                self.assertTrue((dest / 'references' / 'large-repos.md').is_file())
                self.assertFalse((dest / '.git').exists())
                self.assertFalse((dest / 'tests').exists())
                self.assertFalse((dest / 'assets').exists())
                self.assertFalse((dest / 'rust').exists())

    def test_auditor_latency_budget(self):
        start = time.monotonic()
        proc = subprocess.run(
            [sys.executable, str(ROOT / 'scripts' / 'audit-slop.py'), str(ROOT), '--format', 'json'],
            capture_output=True, text=True,
        )
        elapsed_ms = (time.monotonic() - start) * 1000
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertLess(elapsed_ms, 2000.0, f'Auditor exceeded 2000ms budget: {elapsed_ms:.1f}ms')


if __name__ == '__main__':
    unittest.main()
