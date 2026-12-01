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
- `rust/` (`garden-audit` native accelerator) must enforce `unsafe_code = "forbid"`, deny `unwrap_used`/`expect_used`/`panic` in production code, pass `cargo clippy --all-targets -- -D warnings`, and preserve **100% byte-identical JSON/Markdown parity** with the Python engine (`tests/test_differential_parity.py`).
- `install.sh` must stay strict POSIX `sh` (`sh -n install.sh` clean) and never copy `.git/`, `tests/`, `assets/`, or `rust/` into user skill directories.
- Do not add duplicate agent rule files (`CLAUDE.md`, `.cursorrules`, `.cursor/rules/*`).

## Map

- Skill instructions: `SKILL.md`
- Playbook & stack adapters: `references/`
- Dual-engine auditor: `scripts/audit-slop.py`, `scripts/garden_audit/` (zero-dep Python), `rust/` (native Rust accelerator)
- Golden, parity & archguard tests: `tests/`
