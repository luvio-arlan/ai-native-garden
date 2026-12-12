import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CLI = Path(__file__).resolve().parents[1] / 'scripts' / 'audit-slop.py'
CI = '.github/workflows/check.yaml'


class AuditTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'repo'
        self.root.mkdir()

    def put(self, name, text=''):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def cli(self, *args, status=0):
        override = os.environ.get('GARDEN_AUDIT_BIN', '').strip()
        cmd = [override, str(self.root), *map(str, args)] if override else [
            sys.executable, str(CLI), '--engine', 'python', str(self.root), *map(str, args)
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, status, proc.stderr or proc.stdout)
        return proc.stdout

    def report(self, *args, status=0):
        return json.loads(self.cli('--format', 'json', *args, status=status))

    def rules(self):
        return [f['rule'] for f in self.report()['findings']]

    def workflow(self, command, extra=''):
        self.put(CI, 'jobs:\n  check:\n    steps:\n      - run: ' + command + '\n' + extra)

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True).strip()

    def commit(self):
        self.git('init', '-q')
        self.git('add', '.')
        self.git('-c', 'user.email=test@local', '-c', 'user.name=fixture', '-c', 'commit.gpgsign=false',
                 'commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def test_literal_chain_across_four_entrypoints(self):
        self.workflow('make verify')
        self.put('Makefile', 'verify: check\ncheck:\n\t@sh scripts/verify.sh\n')
        self.put('scripts/verify.sh', 'npm run lint\n')
        self.put('package.json', '{"scripts":{"lint":"eslint src"}}')
        self.put('eslint.config.js')
        trace, = self.report('--check')['gates']
        self.assertEqual(trace['chain'], [CI, 'Makefile:verify', 'Makefile:check', 'scripts/verify.sh', 'package.json:lint', 'eslint'])
        self.assertEqual(trace['status'], 'reachable_blocking')
        self.assertEqual(trace['shared_entry'], 'Makefile:verify')

    def test_paper_cannot_be_redeemed_by_unreachable_text(self):
        self.put('ruff.toml')
        self.put('scripts/unused.sh', 'ruff check .')
        self.put('scripts/audit-slop.py', 'print("ruff check .")')
        self.put('scripts/verify.sh', '# ruff check .\necho "ok; ruff check ."\ncat <<EOF\nruff check .\nEOF\n')
        self.workflow('sh scripts/verify.sh')
        self.assertEqual(self.report('--check', status=1)['gates'][0]['status'], 'unreachable')
        self.cli()
        self.put('scripts/verify.sh', '"$LINTER" check .')
        self.assertEqual(self.report('--check')['gates'][0]['status'], 'unknown')

    def test_nonblocking_propagates_through_calls(self):
        self.put('biome.json', '{}')
        for extra, suffix in [('        continue-on-error: true\n', ''), ('', ' || true'), ('', '; true')]:
            with self.subTest(extra=extra, suffix=suffix):
                self.workflow('sh scripts/verify.sh', extra)
                self.put('scripts/verify.sh', 'npx biome ci .' + suffix)
                self.assertEqual(self.report('--check')['gates'][0]['status'], 'reachable_nonblocking')

    def test_shell_failure_masking_and_literal_function_edges(self):
        self.workflow('sh scripts/verify.sh')
        self.put('ruff.toml')
        body = 'lint() {\n  ruff check .\n}\n' + 'echo "notes:\nruff check .\n"\n'
        self.put('scripts/verify.sh', body)
        self.assertEqual(self.report()['gates'][0]['status'], 'unreachable')
        self.put('scripts/verify.sh', body + 'lint\necho done\n')
        self.assertEqual(self.report()['gates'][0]['status'], 'reachable_nonblocking')
        self.put('scripts/verify.sh', 'set -e\n' + body + 'lint\necho done\n')
        self.assertEqual(self.report()['gates'][0]['status'], 'reachable_blocking')

    def test_config_override_cannot_pay_for_other_config(self):
        self.put('ruff.toml')
        self.put('other/ruff.toml')
        self.workflow('ruff check --config other/ruff.toml .')
        traces = self.report('--check', status=1)['gates']
        self.assertEqual({t['config']: t['status'] for t in traces},
                         {'ruff.toml': 'unreachable', 'other/ruff.toml': 'reachable_blocking'})

    def test_workspace_ci_directory_and_test_skip(self):
        self.put('web/package.json', '{"scripts":{"test":"vitest --passWithNoTests"}}')
        self.put('web/vitest.config.ts')
        self.put('backend/go.mod', 'module example.local/demo\n')
        self.workflow('|\n          npm test', '        working-directory: web\n')
        data = self.report()
        self.assertEqual(data['gates'][0]['workspace'], 'web')
        self.assertEqual({f['rule'] for f in data['findings']}, {'gate.test-skip', 'gate.race-gap'})
        self.workflow('go test -race ./...', '        working-directory: backend\n')
        self.assertNotIn('gate.race-gap', self.rules())

    def test_code_and_comment_strings_are_inert(self):
        marker = 'TO' + 'DO'
        self.put('a.ts', 'const notes = `// @ts-ignore\nas any; fetch(); ' + marker + '`;\nconst pattern = /as any/;\n')
        self.put('a.py', 's = "# type: ignore ' + marker + '"\n')
        self.put('a.go', 'var doc = `\n//nolint\n_ = json.Unmarshal()\n`\n')
        self.put('a.rs', 'const DOC: &str = r###" demo "x.unwrap()" "###;\n')
        self.put('a.java', 'String s = """\ncatch (Exception e) {}\n""";\n')
        self.put('a.vue', '<script>const s = "z-index: 88"</script>')
        self.assertFalse(set(self.rules()) - {'gate.race-gap'})

    def test_python_ast_scopes_and_comments(self):
        self.put('core.py', 'import time\nasync def api():\n    time.sleep(1)\n'
                 '    def sync():\n        time.sleep(2)\n    try: work()\n    except Exception: pass\n'
                 '    for a in items:\n        for b in items: print(a, b)\n'
                 'x = 1  # type: ignore\ny = 1  # type: ignore[arg-type]\n')
        hits = [(f['rule'], f['symbol']) for f in self.report()['findings']]
        self.assertEqual(hits.count(('python.async-blocking', 'api')), 1)
        self.assertIn(('python.swallowed-exception', 'api'), hits)
        self.assertIn(('python.repeated-scan', 'api'), hits)
        self.assertEqual(hits.count(('python.type-ignore', '<module>')), 1)
        self.put('core.py', 'def deep(x):\n' + ''.join('    ' * n + 'if x:\n' for n in range(1, 11)) + '    ' * 11 + 'pass\n')
        self.assertEqual(set(self.rules()), {'python.complexity', 'python.nesting'})

    def test_vue_script_style_and_suppressions(self):
        self.put('A.vue', '<script>\nfunction ui() {\n// @ts-ignore\n/* eslint-disable */\n'
                 'const x = a as unknown as A;\n rows.map(x => items.filter(f));\n' + 'watch(x);\n' * 5 +
                 '}\n</script>\n<style>.x { z-index: 50; background: var(--ink); color: white; }</style>')
        self.put('tokens.css', '.token {z-index: 90;}')
        rules = self.rules()
        self.assertTrue({'js.unsafe-cast', 'js.loop-scan', 'js.effect-hotspot', 'css.dark-ink'} <= set(rules))
        self.assertEqual(rules.count('js.unscoped-suppression'), 2)
        self.assertEqual(rules.count('css.raw-z-index'), 1)

    def test_go_rust_java_loop_context(self):
        self.put('api/a.go', 'func run() {\n//nolint\n_ = ctx\n_ = json.Unmarshal(data, &v)\n'
                 'for _, x := range xs { db.QueryContext(ctx, x); go func() {}() }\n}\n')
        self.put('l.rs', '#![allow(dead_code)]\nfn x() { for a in items { a.clone().unwrap(); } }\n'
                 '#[cfg(test)]\nmod tests { fn ok() { x.unwrap(); } }')
        self.put('J.java', 'class J { @SuppressWarnings("all") void run() {\n for (int i=0;i<n;i++) {stmt.executeQuery(sql);}\n'
                 'try { run(); } catch (Exception e) {}\n} }')
        rules = self.rules()
        self.assertTrue({'go.bare-nolint', 'go.loop-query', 'go.loop-goroutine', 'go.handler-sql',
                         'rust.crate-allow', 'rust.loop-clone', 'java.empty-catch', 'java.loop-jdbc',
                         'java.broad-suppression'} <= set(rules), rules)
        self.assertEqual(rules.count('rust.unwrap'), 1)
        self.assertEqual(rules.count('go.discard-error'), 1)

    def test_ratchet_line_shift_symbol_swap_growth_and_resolution(self):
        def code(name, n=1):
            return 'function ' + name + '() {\n' + 'use(x as any);\n' * n + '}\n'
        baseline = self.root.parent / 'baseline.json'
        self.put('app.ts', code('one'))
        self.cli('--write-baseline', baseline)
        self.assertNotIn('line', json.loads(baseline.read_text())['entries'][0])
        self.put('app.ts', '\n\n' + code('one'))
        args = ('--baseline', baseline, '--check')
        self.assertEqual(len(self.report(*args)['ratchet']['unchanged']), 1)
        self.put('app.ts', code('one').replace('x as', 'y as'))
        self.assertEqual(len(self.report(*args, status=1)['ratchet']['new']), 1)
        self.put('app.ts', code('two'))
        diff = self.report(*args, status=1)['ratchet']
        self.assertEqual(diff['resolved'][0]['symbol'], 'one')
        self.assertEqual(diff['new'][0]['symbol'], 'two')
        self.put('app.ts', code('one', 2))
        self.assertEqual(self.report(*args, status=1)['ratchet']['worsened'][0]['after'], 2)
        self.put('app.ts')
        self.assertEqual(self.report(*args)['ratchet']['resolved'][0]['after'], 0)

    def test_evidence_tiers_and_unknown_potential(self):
        self.put('AGENTS.md', 'One entry.')
        self.put('main.py', 'print(1)')
        self.put('tests/test_archguard.py', 'def test_ok(): assert True')
        self.put('pyproject.toml', '[tool.mypy]\nstrict = true\n')
        self.put('budgets.json', '{}')
        self.put('scripts/verify.sh', 'set -e\nmypy .\npython3 -m unittest discover -s tests\n')
        self.workflow('sh scripts/verify.sh')
        rev = self.commit()
        report = self.report()
        self.assertEqual(report['maturity'], 'L3 Enforced')
        self.assertEqual(report['unknown_potential'], 20)
        checks = [row for c in report['capabilities'] for row in c['checks']]
        self.assertEqual(len(checks), 20)
        self.assertTrue(all(row['points'] == 0 for row in checks if row['status'] == 'unknown'))
        proof = dict(revision=rev, build_ok=True, tests_ok=True, negative_control_ok=True,
                     runtime_perf_ok=False, artifacts=['run.log'])
        path = self.put('run.json', json.dumps(proof))
        self.assertEqual(self.report('--evidence', path)['maturity'], 'L4 Verified')
        proof['runtime_perf_ok'] = True
        self.put('run.json', json.dumps(proof))
        self.assertEqual(self.report('--evidence', path)['maturity'], 'L5 Measured')
        proof['revision'] = '0' * 40
        self.put('run.json', json.dumps(proof))
        self.assertEqual(self.report('--evidence', path)['unknown_potential'], 20)

    def test_inventory_hygiene_and_isolation(self):
        for directory in ('test', 'fixtures', 'generated', 'vendor', 'node_modules'):
            self.put(directory + '/sample.ts', 'x as never;')
        external = self.root.parent / 'external.ts'
        external.write_text('x as never;')
        os.symlink(external, self.root / 'escape.ts')
        self.put('AGENTS.md', 'rule\n' * 201)
        self.put('.cursor/rules/a.md')
        self.put('.env')
        self.commit()
        self.put('private.key')
        for i in range(20):
            self.put('src/mod%d.js' % i, 'let x;\n')
        self.put('src/mod0.js', '// TO' + 'DO: remove\nlet x;\n')
        data = self.report('--limit', '1')
        self.assertEqual({f['rule'] for f in data['findings']}, {'repo.debt-marker', 'repo.comment-ratio',
                         'repo.tracked-secret', 'repo.bloated-agents', 'repo.duplicate-rules', 'repo.flat-directory', 'repo.oversized'})
        self.assertEqual(data['workspaces'][0]['files']['fixture'], 1)
        self.assertEqual(sum(f['rule'] == 'repo.tracked-secret' for f in data['findings']), 1)

    def test_large_repo_cache_skip_doc_comments_and_rule_symlinks(self):
        for cache_dir in ('.turbo', '.nx', 'bazel-out', '.svelte-kit'):
            self.put(cache_dir + '/sample.ts', 'x as never;')
        self.put('AGENTS.md', 'Single source of truth.\n')
        os.symlink(self.root / 'AGENTS.md', self.root / 'CLAUDE.md')
        self.put('api.ts', '/**\n * Public API.\n * @param x input\n */\nexport function f(x: number) { return x; }\n')
        self.put('lib.rs', '//! Module docs.\n/// Public API.\npub fn f() -> u32 { 1 }\n')
        self.put('debt.ts', '/** TO' + 'DO: tidy */\nexport const a = 1;\n')
        self.put('noisy.ts', '//// divider\n// impl note\nexport const b = 2;\n')
        findings = [(f['rule'], f['rel_path']) for f in self.report()['findings']]
        self.assertEqual(findings, [('repo.comment-ratio', 'noisy.ts'), ('repo.debt-marker', 'debt.ts')])

    def test_cli_contract_and_stability(self):
        self.assertTrue(os.access(CLI, os.X_OK))
        self.assertTrue(self.cli().startswith('# Codebase Garden Audit:'))
        text = self.cli('--format', 'json')
        self.assertEqual(text, self.cli('--format', 'json'))
        self.assertEqual(json.loads(text)['schema_version'], '2.0')
        self.assertEqual(set(json.loads(text)), {'schema_version', 'revision', 'workspaces', 'gates', 'findings',
                         'ratchet', 'capabilities', 'verified_score', 'unknown_potential', 'maturity'})
        self.assertEqual(list(self.root.iterdir()), [])
        bad = self.put('bad', '[')
        self.cli('--baseline', bad, status=2)
        self.cli('--evidence', bad, status=2)
        self.cli('--limit', '0', status=2)
        self.put('package.json', '[]')
        self.cli(status=2)
        self.root = self.root / 'missing'
        self.cli(status=2)

    def test_shortcuts_baseline_21_and_brief_budget(self):
        self.put('AGENTS.md', 'Single source.\n')
        self.put('scripts/verify.sh', 'set -e\nruff check .\npytest\n')
        self.put('ruff.toml')
        self.workflow('sh scripts/verify.sh')
        self.put('lib/safe.py',
                 '# garden:shortcut: ceiling=500 items, trigger=switch to stream at 500\n'
                 'def safe_parse(x):\n    return x\n')
        self.put('app/rotting.ts',
                 '// shortcut: linear scan only\n'
                 'export function findItem(xs: number[]) { return xs[0]; }\n')
        report = self.report('--check', status=1)
        rules = [f['rule'] for f in report['findings']]
        self.assertIn('ledger.no-trigger', rules)
        self.assertNotIn('repo.comment-ratio', rules)
        brief_md = self.cli('--brief', '--budget-bytes', '512')
        self.assertLessEqual(len(brief_md.encode('utf-8')), 512)
        self.assertIn('mode=drive', brief_md)
        self.assertIn('`lib/`', brief_md)
        brief_json = json.loads(self.cli('--brief', '--format', 'json', '--budget-bytes', '1024'))
        self.assertEqual(brief_json['schema_version'], '1.0')
        self.assertEqual(brief_json['mode'], 'drive')
        self.assertEqual(brief_json['debt']['shortcuts_total'], 2)
        self.assertEqual(brief_json['debt']['shortcuts_no_trigger'], 1)
        self.cli('--brief', '--budget-bytes', '100', status=2)
        b21 = self.root.parent / 'b21.json'
        b21.write_text(json.dumps({
            'schema_version': '2.1',
            'entries': [{
                'rule': 'ledger.no-trigger', 'workspace': '.', 'rel_path': 'app/rotting.ts',
                'symbol': '<module>', 'normalized_token': 'linear scan only', 'count': 1,
                'intent': {'ceiling': 'linear scan only', 'trigger': 'add index at 1k'},
            }],
        }), encoding='utf-8')
        self.assertEqual(len(self.report('--baseline', b21, '--check')['ratchet']['unchanged']), 1)

    def test_diff_debt_and_capture_evidence_contracts(self):
        self.put('lib/math.py',
                 '# garden:shortcut: ceiling=100 items, trigger=replace before 2026-06-01\n'
                 'def compute_price(x):\n    return x * 2\n')
        self.put('app/order.py', 'from lib.math import compute_price\nval = compute_price(3)\n')
        self.put('tests/test_math.py', 'from lib.math import compute_price\nassert compute_price(2) == 4\n')
        rev1 = self.commit()
        self.put('lib/math.py',
                 '# garden:shortcut: ceiling=100 items, trigger=replace before 2026-06-01\n'
                 'def compute_price(x):\n    return x * 3\n')
        rev2 = self.commit()
        diff_json = json.loads(self.cli('--diff', '--base', rev1, '--head', rev2, '--format', 'json'))
        self.assertEqual(diff_json['schema_version'], '1.0')
        self.assertEqual(diff_json['impacts'][0]['symbol'], 'compute_price')
        self.assertEqual(diff_json['impacts'][0]['callers'][0]['rel_path'], 'app/order.py')
        self.assertEqual(diff_json['impacts'][0]['related_tests'], ['tests/test_math.py'])
        debt_ok = json.loads(self.cli('--debt', '--as-of', '2026-01-01', '--format', 'json', '--check'))
        self.assertEqual(debt_ok['summary']['unverified'], 1)
        debt_due = json.loads(self.cli('--debt', '--as-of', '2026-07-01', '--format', 'json', '--check', status=1))
        self.assertEqual(debt_due['summary']['trigger_met'], 1)
        receipt = self.root.parent / 'receipt.json'
        receipt.write_text(json.dumps({
            'revision': rev2[:12], 'tree_dirty': False,
            'steps': [{'id': 'build', 'status': 'passed', 'artifact': 'b.log'},
                      {'id': 'tests', 'status': 'passed', 'artifact': 't.log'}],
        }), encoding='utf-8')
        ev = json.loads(self.cli('--capture-evidence', '--receipt', receipt))
        self.assertTrue(ev['build_ok'] and ev['tests_ok'])
        self.assertNotIn('runtime_perf_ok', ev)
        receipt.write_text(json.dumps({
            'revision': rev2[:12], 'tree_dirty': True,
            'steps': [{'id': 'build', 'status': 'passed'}],
        }), encoding='utf-8')
        ev_dirty = json.loads(self.cli('--capture-evidence', '--receipt', receipt))
        self.assertNotIn('build_ok', ev_dirty)
        receipt.write_text(json.dumps({
            'revision': '0' * 12, 'tree_dirty': False,
            'steps': [{'id': 'build', 'status': 'passed'}],
        }), encoding='utf-8')
        ev_stale = json.loads(self.cli('--capture-evidence', '--receipt', receipt))
        self.assertNotIn('build_ok', ev_stale)
        sarif = json.loads(self.cli('--format', 'sarif'))
        self.assertEqual(sarif['version'], '2.1.0')
        self.assertEqual(sarif['runs'][0]['tool']['driver']['name'], 'ai-native-garden')
        snap = self.root.parent / 'hot.json'
        snap.write_text(self.cli('--snapshot'), encoding='utf-8')
        self.assertEqual(self.cli('--brief', '--from', snap), self.cli('--brief'))
        self.cli('--brief', '--format', 'sarif', status=2)
        self.cli('--from', snap, status=2)
        bad_snap = self.root.parent / 'bad_snap.json'
        bad_snap.write_text(json.dumps({
            'schema_version': '1.0', 'snapshot_kind': 'garden-hot-v1',
            'repo': 'x', 'mode': 'drive', 'maturity': 'L1', 'verified_score': 0, 'unknown_potential': 0,
            'limiting': 'setup', 'next_repair': 'x', 'blocking_entries': [], 'paper_configs': [],
            'debt': {}, 'reuse': [],
        }), encoding='utf-8')
        self.cli('--brief', '--from', bad_snap, status=2)
        self.cli('--debt', '--as-of', '2026-02-31', status=2)
        self.cli('--debt', '--as-of', '\uff12\uff10\uff12\uff16-01-01', status=2)
        evil_out = self.root.parent / 'evil.txt'
        self.cli('--diff', '--base', f'--output={evil_out}', status=2)
        self.assertFalse(evil_out.exists())
        self.put('app/new_untracked.py', '# shortcut: no trigger yet\ndef extra():\n    return 1\n')
        untracked_diff = json.loads(self.cli('--diff', '--format', 'json', '--check', status=1))
        self.assertIn('app/new_untracked.py', [c['rel_path'] for c in untracked_diff['changed_files']])
        self.put('src/a#b.py', '# shortcut: missing trigger\nx = 1\n')
        sarif_hash = json.loads(self.cli('--format', 'sarif'))
        uris = [r['locations'][0]['physicalLocation']['artifactLocation']['uri'] for r in sarif_hash['runs'][0]['results']]
        self.assertIn('src/a%23b.py', uris)
        fps = [r['partialFingerprints']['gardenFingerprint'] for r in sarif_hash['runs'][0]['results']]
        self.assertEqual(len(fps), len(set(fps)))
        base_file = self.root.parent / 'b_snap.json'
        self.cli('--write-baseline', base_file)
        snap_base = self.root.parent / 'hot_base.json'
        snap_base.write_text(self.cli('--snapshot', '--baseline', base_file), encoding='utf-8')
        self.cli('--brief', '--from', snap_base, '--check', status=0)
        nogit = self.root.parent / 'nogit'
        nogit.mkdir()
        r_ng = self.root.parent / 'r_ng.json'
        r_ng.write_text(json.dumps({
            'revision': 'abcdef123456', 'tree_dirty': False,
            'steps': [{'id': 'build', 'status': 'passed'}],
        }), encoding='utf-8')
        self.root = nogit
        ev_ng = json.loads(self.cli('--capture-evidence', '--receipt', r_ng))
        self.assertNotIn('build_ok', ev_ng)

    def test_prose_inventory_budget_and_expanded_duplicate_rules(self):
        self.put('AGENTS.md', '单一真源。\n')
        os.symlink(self.root / 'AGENTS.md', self.root / 'GEMINI.md')
        self.put('skills/demo/SKILL.md', '---\nname: demo\n---\n# Demo\n')
        self.put('docs/architecture.md', '# Arch\nKeep it deep.\n')
        self.put('README.md', '# Ignored landing page\n')
        data = json.loads(self.cli('--prose', '--format', 'json', '--check'))
        self.assertEqual(data['schema_version'], '1.0')
        self.assertEqual([r['rel_path'] for r in data['files']], ['skills/demo/SKILL.md', 'docs/architecture.md', 'AGENTS.md'])
        total = data['summary']['total_bytes']
        self.assertEqual(total, sum(len((self.root / r['rel_path']).read_text('utf-8').encode('utf-8')) for r in data['files']))
        self.cli('--prose', '--prose-budget-bytes', str(total), '--check', status=0)
        over = json.loads(self.cli('--prose', '--format', 'json', '--prose-budget-bytes', str(total - 1), '--check', status=1))
        self.assertTrue(over['summary']['budget_exceeded'])
        self.put('.github/copilot-instructions.md', 'duplicate prose\n')
        dup = json.loads(self.cli('--prose', '--format', 'json', '--check', status=1))
        self.assertEqual(dup['summary']['duplicate_rules'], 1)
        dup_row = next(r for r in dup['files'] if r['rel_path'] == '.github/copilot-instructions.md')
        self.assertEqual(dup_row['flags'], ['duplicate-rule'])
        self.put('AGENTS.md', 'rule\n' * 201)
        bloated = json.loads(self.cli('--prose', '--format', 'json', '--check', status=1))
        self.assertEqual(bloated['summary']['bloated_agents'], 1)
        self.cli('--prose-budget-bytes', '100', status=2)
        self.cli('--prose', '--prose-budget-bytes', '0', status=2)
        self.cli('--prose', '--format', 'sarif', status=2)
        self.cli('--prose', '--brief', status=2)


if __name__ == '__main__':
    unittest.main()
