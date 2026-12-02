#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / 'distribution' / 'hosts.json'


def canonical(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + '\n'


def build_outputs(meta):
    name = meta['name']
    ver = meta['version']
    desc = meta['description']
    author = meta['author']
    repo = meta['repository']
    hooks_json = {
        'hooks': {
            'SessionStart': [{
                'matcher': 'startup|resume|clear|compact',
                'hooks': [{
                    'type': 'command',
                    'command': 'python3 -B "${CLAUDE_PLUGIN_ROOT}/hooks/garden_hook.py" SessionStart',
                    'timeout': 5,
                    'statusMessage': 'Loading garden brief...',
                }],
            }],
            'SubagentStart': [{
                'hooks': [{
                    'type': 'command',
                    'command': 'python3 -B "${CLAUDE_PLUGIN_ROOT}/hooks/garden_hook.py" SubagentStart',
                    'timeout': 5,
                    'statusMessage': 'Loading workspace brief...',
                }],
            }],
        }
    }
    claude_plugin = {
        'name': name,
        'version': ver,
        'description': desc,
        'author': {'name': author, 'url': repo},
        'license': meta['license'],
        'skills': meta['skills'],
        'hooks': ['./hooks/claude-codex-hooks.json'],
    }
    claude_market = {
        '$schema': 'https://anthropic.com/claude-code/marketplace.schema.json',
        'name': name,
        'description': desc,
        'owner': {'name': author, 'url': repo},
        'plugins': [{
            'name': name,
            'description': desc,
            'source': './',
            'category': 'development',
        }],
    }
    codex_plugin = {
        'name': name,
        'version': ver,
        'description': desc,
        'author': author,
        'repository': repo,
        'license': meta['license'],
        'skills': meta['skills'],
        'hooks': './hooks/claude-codex-hooks.json',
    }
    return {
        Path('hooks/claude-codex-hooks.json'): canonical(hooks_json),
        Path('.claude-plugin/plugin.json'): canonical(claude_plugin),
        Path('.claude-plugin/marketplace.json'): canonical(claude_market),
        Path('.codex-plugin/plugin.json'): canonical(codex_plugin),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description='Render or verify Tier-1 host plugin manifests.')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    meta = json.loads(SPEC.read_text(encoding='utf-8'))
    outputs = build_outputs(meta)
    drift = []
    for rel, expected in outputs.items():
        target = ROOT / rel
        if args.check:
            current = target.read_text(encoding='utf-8') if target.is_file() else None
            if current != expected:
                drift.append(str(rel))
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(expected, encoding='utf-8')
    if drift:
        print('render_hosts: drift detected in: ' + ', '.join(drift), file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
