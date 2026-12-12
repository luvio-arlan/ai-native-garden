---
name: garden-audit
description: >-
  Deterministic full-repository AI-readiness and risk audit. Combines 34ms static CI call-graph
  tracing (Paper Linters, masked exits, symbol ratchets, shortcut debt) with targeted semantic
  tracing of critical flows. Read-only.
  中英通用：毫秒级确定性全仓体检 + 真实 CI 调用图追踪 + 统一债务账本（Ratchet + 捷径）。
license: MIT
---

# garden-audit

Follow core invariants in `ai-native-garden` (`SKILL.md`). Read-only: diagnose and rank, edit nothing.

## 1. Run Deterministic Engines First

```sh
garden-audit "<repo>" --format md
garden-audit "<repo>" --debt --format md
garden-audit "<repo>" --prose --format md
# Zero-dep Python fallback:
python3 "<skill-dir>/../ai-native-garden/scripts/audit-slop.py" "<repo>" --format md
python3 "<skill-dir>/../ai-native-garden/scripts/audit-slop.py" "<repo>" --debt --format md
python3 "<skill-dir>/../ai-native-garden/scripts/audit-slop.py" "<repo>" --prose --format md
```

## 2. Build the Causal Chain

Never just dump raw lint lines. Connect machine evidence into a causal chain:
`Limiting capability → Missing / Paper Gate → Broken CI edge → Highest-leverage P0 repair`.

For critical paths (auth, money, data writes, shared state, entrypoints), read the real code flow end to end and surface **implicit invariants** (prove/assert them or give a concrete failing counterexample); on large repos, go deep where failure costs most and explicitly declare unread slices under `Not checked:`.

## 3. Output Format

1. `What this repo does:` (2–3 sentences, scale profile: Small vs. Large/Monorepo, assumed load).
2. Readiness summary (`L1`–`L5`, `verified / 100`, `unknown_potential`, Paper Linters, Shortcut Debt, Prose context tax in bytes).
3. Ranked findings (**Must fix** / **Should fix** / **Nice to have**, ≤ 20 items, stable `#NNN` IDs, each with **Fact / Problem / Fix / If skipped**).
4. `Verdict:` exact first PR to open + `Not checked:`.
