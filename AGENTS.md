# AGENTS.md

Single source of truth for contributors and coding agents working on `ai-native-garden`.

## Verification Gate (Required)

Run the unified blocking gate before every commit (local and CI invoke the exact same script):

```sh
sh scripts/verify.sh
```

## Architecture Boundaries

- `SKILL.md` is the progressive-disclosure entry point: keep it `<= 120` lines with valid `agentskills.io` YAML frontmatter; satellite skills (`skills/garden-*/SKILL.md`) stay `<= 60` lines with zero duplicated doctrine.
- `scripts/audit-slop.py`, `scripts/garden_audit/`, `hooks/garden_hook.py`, and `tools/render_hosts.py` must stay **Python 3.8+ stdlib only** (zero third-party imports) and **read-only** except explicit `--write-baseline`.
- `rust/` (`garden-audit` native accelerator) must enforce `unsafe_code = "forbid"`, deny `unwrap_used`/`expect_used`/`panic` in production code, pass `cargo clippy --all-targets -- -D warnings`, and preserve **100% raw-bytes parity** with Python across all modes in `spec/runtime-v1.json` (`tests/test_differential_parity.py`).
- Host plugin manifests (`.claude-plugin/`, `.codex-plugin/`, `hooks/claude-codex-hooks.json`) are rendered from `distribution/hosts.json` via `tools/render_hosts.py --check`.
- `install.sh` must stay strict POSIX `sh` (`sh -n install.sh` clean) and never copy `.git/`, `tests/`, `assets/`, `rust/`, `tools/`, or `bench/` into user skill directories.
- Do not add duplicate agent rule files (`CLAUDE.md`, `.cursorrules`, `.cursor/rules/*`).

## Map

- Core & satellite skills: `SKILL.md`, `skills/garden-{review,audit,transform}/SKILL.md`
- Playbook, daily-driver & stack adapters: `references/`
- Dual-engine runtime (`--brief`, `--diff`, `--debt`, `--prose`, `--capture-evidence`, `--snapshot`, `--format sarif`): `scripts/audit-slop.py`, `scripts/garden_audit/`, `rust/src/`, `spec/runtime-v1.json`
- Native host manifests & fail-open hooks: `distribution/hosts.json`, `tools/render_hosts.py`, `hooks/garden_hook.py`, `.claude-plugin/`, `.codex-plugin/`, `.opencode/`
- Golden, bytes-parity & archguard tests: `tests/`
