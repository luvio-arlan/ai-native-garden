import fnmatch
import json
import re

from .commands import functions


PATTERNS = {'eslint': ('.eslintrc*', 'eslint.config.*'), 'oxlint': ('.oxlintrc*', 'oxlint*.json'),
            'biome': ('biome.json*',), 'ruff': ('ruff.toml', '.ruff.toml'),
            'mypy': ('mypy.ini', '.mypy.ini'), 'pyright': ('pyrightconfig.json',),
            'lint-imports': ('.importlinter',), 'golangci-lint': ('.golangci.*',),
            'cargo clippy': ('clippy.toml', '.clippy.toml'), 'pytest': ('pytest.ini',),
            'vitest': ('vitest.config.*',), 'jest': ('jest.config.*',), 'tsc': ('tsconfig.json',)}
TEST = {'pytest', 'unittest', 'go test', 'cargo test', 'vitest', 'jest', 'node --test', 'swift test', 'mvn test', 'gradle test'}
STATIC = set(PATTERNS) - TEST | {'go vet', 'cargo clippy', 'swiftlint'}


class Definitions:
    def __init__(self, inventory):
        self.configs = set()
        self.scripts = {}
        self.local = set()
        for rel, item in inventory.files.items():
            if item.role != 'prod':
                continue
            name, base = item.path.name, str(item.path.parent)
            for tool, patterns in PATTERNS.items():
                if any(fnmatch.fnmatchcase(name, pat) for pat in patterns):
                    self.configs.add((item.workspace, tool, rel))
            if name == 'package.json':
                package = json.loads(inventory.text(rel))
                if not isinstance(package, dict) or not isinstance(package.get('scripts', {}), dict):
                    raise ValueError('invalid package manifest: ' + rel)
                for key, tool in [('eslintConfig', 'eslint'), ('jest', 'jest')]:
                    if key in package:
                        self.configs.add((item.workspace, tool, rel))
                for key, body in package.get('scripts', {}).items():
                    if not isinstance(body, str):
                        raise ValueError('invalid script: ' + rel + ':' + key)
                    self.add(rel + ':' + key, base, body, key)
            elif name == 'Makefile':
                for match in re.finditer(r'(?m)^([\w.-]+):([^\n]*)\n((?:\t[^\n]*(?:\n|$))*)', inventory.text(rel)):
                    key, deps, body = match.groups()
                    commands = ['make ' + d for d in deps.partition('#')[0].split()]
                    commands += [r.lstrip('\t@+') for r in body.splitlines()]
                    self.add(rel + ':' + key, base, '\n'.join(commands), key)
            elif item.path.suffix == '.sh':
                body, funcs = functions(inventory.text(rel))
                self.add(rel, None, body, item.path.stem)
                for key, implementation in funcs.items():
                    self.scripts[rel + ':' + key] = (None, implementation)
            elif name in ('pyproject.toml', 'Cargo.toml', 'setup.cfg', 'tox.ini'):
                if name == 'Cargo.toml' and re.search(r'(?m)^\s*\[\[test\]\]\s*$', inventory.text(rel)):
                    self.configs.add((item.workspace, 'cargo test', rel))
                sections = re.findall(r'(?m)^\s*\[([^\]\n]+)\]\s*(?:#.*)?$', inventory.text(rel))
                for section in sections:
                    for prefix, tool in [('tool.ruff', 'ruff'), ('tool.mypy', 'mypy'), ('mypy', 'mypy'),
                                         ('tool.pyright', 'pyright'), ('tool.importlinter', 'lint-imports'),
                                         ('tool.pytest', 'pytest'), ('tool:pytest', 'pytest'), ('lints.clippy', 'cargo clippy')]:
                        if section == prefix or section.startswith(prefix + '.'):
                            self.configs.add((item.workspace, tool, rel))

    def add(self, node, base, body, name):
        self.scripts[node] = (base, body)
        if name.lower() in ('verify', 'check', 'ci', 'test', 'lint', 'build', 'validate', 'all'):
            self.local.add(node)
