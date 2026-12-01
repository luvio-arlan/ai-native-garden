import os
import re
import subprocess
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from .models import WorkspaceAudit


SKIP = set('.git .hg .svn node_modules dist build target coverage .venv venv __pycache__ '
           '.next .nuxt .turbo .nx .svelte-kit .astro .cache storybook-static '
           'bazel-out bazel-bin bazel-testlogs '
           '.tox .nox .pytest_cache .ruff_cache .mypy_cache .gradle .build '
           'outputs tmp test-results playwright-report .gocache'.split())
MANIFEST = {'package.json': 'js', 'pyproject.toml': 'python', 'go.mod': 'go',
            'Cargo.toml': 'rust', 'pom.xml': 'java', 'build.gradle': 'java',
            'build.gradle.kts': 'java', 'Package.swift': 'swift'}
STACK = {'.py': 'python', '.rs': 'rust', '.java': 'java', '.go': 'go', '.swift': 'swift',
         '.jsx': 'react', '.tsx': 'react', '.vue': 'vue', '.ts': 'ts', '.js': 'js',
         '.mjs': 'js', '.cjs': 'js', '.css': 'css'}


def classify(path):
    parts = path.parts[:-1]
    if any(x in ('vendor', 'third_party', 'Pods') for x in parts):
        return 'vendor'
    if 'generated' in parts or re.search(r'\.(generated|gen|pb|min)\.', path.name):
        return 'generated'
    if any(x in ('fixtures', 'fixture', '__fixtures__', 'test-data', 'testdata') for x in parts):
        return 'fixture'
    if (any(x.lower() in ('test', 'tests', '__tests__', 'e2e') for x in parts)
            or re.search(r'(^test_|_test\.|\.(test|spec)\.|Tests?\.(java|swift)$)', path.name)):
        return 'test'
    return 'prod'


@dataclass
class File:
    path: PurePosixPath
    role: str
    workspace: str = '.'

    @property
    def rel(self):
        return self.path.as_posix()


def git(root, *args):
    try:
        return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL)
    except (OSError, subprocess.CalledProcessError):
        return b''


def raise_error(error):
    raise error


class Inventory:
    def __init__(self, root):
        self.root = root
        self.files = {}
        self.cache = {}
        roots = {'.'}
        for folder, dirs, names in os.walk(root, onerror=raise_error):
            directory = Path(folder)
            dirs[:] = sorted(d for d in dirs if d not in SKIP and not (directory / d).is_symlink())
            for name in sorted(names):
                source = directory / name
                if source.is_symlink() or not source.is_file():
                    continue
                path = PurePosixPath(source.relative_to(root))
                item = File(path, classify(path))
                self.files[item.rel] = item
                if name in MANIFEST and item.role == 'prod':
                    roots.add(str(path.parent))
        stacks = {w: set() for w in roots}
        counts = {w: Counter() for w in roots}
        for item in self.files.values():
            w = next(str(p) for p in item.path.parents if str(p) in roots)
            item.workspace = w
            counts[w][item.role] += 1
            stack = MANIFEST.get(item.path.name) or STACK.get(item.path.suffix)
            if stack and item.role in ('prod', 'test'):
                stacks[w].add(stack)
                if item.path.suffix == '.tsx':
                    stacks[w].add('ts')
        self.workspaces = [WorkspaceAudit(w, sorted(stacks[w] or {'other'}), dict(counts[w]))
                           for w in sorted(roots)]
        self.revision = git(root, 'rev-parse', '--verify', 'HEAD').decode().strip() or None
        self.tracked = set(os.fsdecode(git(root, 'ls-files', '-z')).split('\0'))

    def text(self, rel):
        if rel not in self.cache:
            self.cache[rel] = (self.root / rel).read_text(encoding='utf-8', errors='replace')
        return self.cache[rel]
