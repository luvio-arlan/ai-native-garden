# AGENTS.md

Single source of truth for contributors and coding agents working on `ai-native-garden`.

## Verification Gate (Required)

Run the unified blocking gate before every commit (local and CI invoke the exact same script):

```sh
sh scripts/verify.sh
```

## Architecture Boundaries

- `SKILL.md` is the progressive-disclosure entry point: keep it `<= 120` lines with valid `agentskills.io` YAML frontmatter.
- `scripts/audit-slop.py` and `scripts/garden_audit/` must stay **Python 3.8+ stdlib only** (zero third-party imports) and **read-only** except explicit `--write-baseline`.
- `install.sh` must stay strict POSIX `sh` (`sh -n install.sh` clean) and never copy `.git/` or `tests/` into user skill directories.
- Do not add duplicate agent rule files (`CLAUDE.md`, `.cursorrules`, `.cursor/rules/*`).

## Map

- Skill instructions: `SKILL.md`
- Playbook & stack adapters: `references/`
- Polyglot auditor engine: `scripts/audit-slop.py`, `scripts/garden_audit/`
- Golden fixture tests: `tests/test_audit_slop.py`
