import re
from collections import defaultdict
from pathlib import PurePosixPath

from .commands import commands, join, workflows
from .configs import Definitions, STATIC, TEST
from .models import Finding, GateTrace


def executable(argv, cwd):
    args = list(argv)
    while args and (args[0] in ('env', 'exec', 'command') or re.match(r'^\w+=', args[0])):
        args.pop(0)
    if args[:2] in (['uv', 'run'], ['poetry', 'run'], ['pipenv', 'run']):
        args = args[2:]
    if not args:
        return '', [], cwd
    cmd, args = args[0], args[1:]
    if cmd in ('npm', 'pnpm', 'yarn', 'npx'):
        if args[:1] in (['--prefix'], ['--dir'], ['-C']) and len(args) >= 2:
            cwd, args = join(cwd, args[1]), args[2:]
        if cmd == 'npx' or args[:1] in (['exec'], ['dlx']):
            if cmd != 'npx':
                args = args[1:]
            args = [a for a in args if a not in ('--', '--no-install', '--yes')]
            return (args[0], args[1:], cwd) if args else ('', [], cwd)
        if args[:1] in (['run'], ['run-script']):
            args = args[1:]
        if args:
            return join(cwd, 'package.json') + ':' + args[0], [], cwd
    if cmd in ('python', 'python3') and args[:1] == ['-m'] and len(args) >= 2:
        return args[1], args[2:], cwd
    if cmd in ('bash', 'sh'):
        if args[:1] == ['-c']:
            return 'shell-command', args[1:2], cwd
        if not args or args[0].startswith('-'):
            return '', [], cwd
        return join(cwd, args[0]), args[1:], cwd
    if cmd == 'make':
        if args[:1] == ['-C'] and len(args) >= 2:
            cwd, args = join(cwd, args[1]), args[2:]
        return 'make-targets', args, cwd
    if cmd in ('.', 'source') and args:
        return join(cwd, args[0]), args[1:], cwd
    if cmd.endswith('.sh'):
        return join(cwd, cmd), args, cwd
    if cmd in ('go', 'cargo', 'swift', 'mvn', 'gradle', './gradlew', 'node') and args:
        cmd = 'gradle' if cmd == './gradlew' else cmd
        return cmd + ' ' + args[0], args[1:], cwd
    return cmd, args, cwd


class Gates:
    def __init__(self, inv):
        self.inv = inv
        self.defs = Definitions(inv)
        self.paths = defaultdict(list)
        self.dynamic = set()
        self.shared = set()
        self.findings = set()
        self.budgets = set()
        self.harness = set()
        self.race = set()
        self.roots = {w.path for w in inv.workspaces}
        self.seen = set()
        for rel, item in inv.files.items():
            if str(item.path.parent) == '.github/workflows' and item.path.suffix in ('.yaml', '.yml'):
                for body, cwd, soft in workflows(inv.text(rel)):
                    self.walk(body, cwd, soft, [rel], '')
        self.traces = self.results()
        for w in inv.workspaces:
            if 'go' in w.stacks and w.path not in self.race:
                self.issue('gate.race-gap', w.path, w.path, 'go test -race ./...')

    def workspace(self, cwd):
        path = PurePosixPath(cwd)
        return next((str(p) for p in (path, *path.parents) if str(p) in self.roots), '.')

    def issue(self, rule, workspace, rel, token):
        self.findings.add(Finding(rule, workspace, rel, '<gate>', token, 1, 'warning'))

    def walk(self, body, cwd, soft, chain, shared):
        script = chain[-1].endswith('.sh') or 'package.json:' in chain[-1]
        for argv, masked in commands(body, script):
            if argv[0] == 'cd' and len(argv) == 2:
                if argv[1] in ('$ROOT', '${ROOT}') and re.search(r'(?m)^ROOT=.*dirname.*\$0.*\/\.\.', body):
                    cwd = str(PurePosixPath(chain[-1]).parent.parent)
                else:
                    cwd = join(cwd, argv[1])
                continue
            if argv[0] in ('return', 'exit') and not masked:
                break
            cmd, args, base = executable(argv, cwd)
            weak = soft or masked
            w = self.workspace(base)
            if cmd == 'shell-command' and args and args[0] not in chain:
                self.walk(args[0], base, weak, chain + [args[0]], shared)
            elif cmd == 'make-targets':
                for target in args:
                    self.follow(join(base, 'Makefile') + ':' + target, base, weak, chain, shared)
            elif cmd in self.defs.scripts:
                self.follow(cmd, base, weak, chain, shared)
            elif chain[-1].split(':')[0].endswith('.sh') and chain[-1].split(':')[0] + ':' + cmd in self.defs.scripts:
                self.follow(chain[-1].split(':')[0] + ':' + cmd, base, weak, chain, shared)
            elif '$' in cmd or cmd in ('eval', 'source', '.') or '$' in base:
                self.dynamic.add(w)
            elif cmd in STATIC | TEST:
                if any(a in ('--help', '-h', '--version', '--list-tests', '--collect-only') for a in args):
                    continue
                if cmd == 'ruff' and args[:1] != ['check']:
                    continue
                if cmd == 'biome' and args[:1] not in (['ci'], ['lint'], ['check']):
                    continue
                if cmd == 'golangci-lint' and args[:1] != ['run']:
                    continue
                weak |= any(a in ('--exit-zero', '--passWithNoTests') for a in args)
                if cmd in TEST and (weak or any(a in ('-short', '--skip', '--passWithNoTests') for a in args)):
                    self.issue('gate.test-skip', w, chain[-1], cmd)
                if cmd == 'go test' and any(a.startswith('./') for a in args) and './...' not in args:
                    self.issue('gate.test-skip', w, chain[-1], 'partial go test package list')
                if cmd == 'go test' and '-race' in args and not weak:
                    self.harness.add(w)
                    if './...' in args:
                        self.race.add(w)
                selected = ''
                for i, arg in enumerate(args[:-1]):
                    if arg in ('--config', '--config-file', '-c', '--project', '-p'):
                        selected = join(base, args[i + 1])
                        break
                self.paths[w, cmd].append((weak, shared, chain + [cmd], selected))
            elif cmd in ('size-limit', 'bundlesize', 'lhci'):
                self.budgets.add(w)
            elif cmd in ('playwright', 'cypress'):
                self.harness.add(w)

    def follow(self, node, cwd, soft, chain, shared):
        if node not in self.defs.scripts or node in chain:
            if '$' in node:
                self.dynamic.add(self.workspace(cwd))
            return
        base, body = self.defs.scripts[node]
        shared = shared or node
        state = (node, base or cwd, soft, shared)
        if state in self.seen:
            return
        self.seen.add(state)
        if not soft and node in self.defs.local:
            self.shared.add(shared)
        self.walk(body, base if base is not None else cwd, soft, chain + [node], shared)

    def results(self):
        configs = self.defs.configs.copy()
        configured = {(w, tool) for w, tool, _ in configs}
        for w, tool in self.paths:
            if (w, tool) not in configured:
                configs.add((w, tool, ''))
        traces = []
        for w, tool, config in sorted(configs):
            paths = [p for p in self.paths[w, tool] if not p[3] or not config or p[3] == config]
            if paths:
                weak, shared, chain, _ = min(paths, key=lambda p: (p[0], not p[1], len(p[2]), p[2]))
                status = 'reachable_nonblocking' if weak else 'reachable_blocking'
            else:
                status = 'unknown' if w in self.dynamic else 'unreachable'
                chain, shared = [], ''
            kind = 'test' if tool in TEST else 'static'
            if status == 'unreachable' and kind == 'static':
                self.issue('gate.paper-linter', w, config, tool)
            traces.append(GateTrace(w, tool, kind, config, status, chain, shared))
        return traces
