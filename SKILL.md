---
name: ai-native-garden
description: >-
  Transform any codebase into an Agent-Friendly, extreme-performance, zero-slop engineering masterpiece.
  Fuses Lauren Tan (@poteto) Trust Pyramid, Harness Engineering (OpenAI / Anthropic / Hashimoto / Stripe),
  TigerStyle, Ousterhout Deep Modules, and Song-minimalist engineering aesthetics.
  Activate when auditing or refactoring any repo for AI readiness, upgrading AGENTS.md prose into
  lint/type/architecture/CI hard guardrails, eliminating god files/paper linters/hot-path bottlenecks,
  building deterministic verification loops, or fixing any recurring AI coding mistake.
  中英通用：用于任意项目的一键 AI 友好架构改造、代码库体检、工程洁癖治理、极致性能优化与确定性门禁建设。
license: MIT
compatibility: Zero-dep Python 3.8+ built-in; auto-accelerates with optional native Rust binary `garden-audit`.
metadata:
  author: luvio-arlan
  version: "3.0.0"
---

# ai-native-garden

> **Your codebase is the prompt.**
> Delete a line of prose; add a blocking gate. Make defects **impossible to write, impossible to compile, impossible to pass**. **Less is trust.**

## 1. The Six Engineering Laws

| Law | Principle | Mechanical Enforcement | Acceptance Bar |
| :--- | :--- | :--- | :--- |
| **1 · Simplify** | **Singular Deep Primitive** | One safe wrapper per error-prone primitive; split deep modules by volatile decision, not arbitrary line counts | Raw calls = `0` |
| **2 · Breathing Room** | **Context Budget & Hygiene** | Files ≤ 800 LOC, dirs ≤ 20 files, comments ≤ 5%; zero dead code; retire symbol-keyed ratchet to `{}` | Ratchet = `{}` |
| **3 · Restraint** | **Code over Prose** | 2nd recurrence → L1–L3 guard with Error-Driven repair path; delete prose once enforced in code | `AGENTS.md` ≤ 60s |
| **4 · Form as Doctrine** | **Single Blocking Gate** | Local, CI, and release share one entry; silent success, verbose failure; zero silent skips or fake configs | Paper Linters = `0` |
| **5 · Swift & Bounded** | **Bounded & Measured Speed** | Bound every boundary (input, concurrency, retries, timeout with cancellation); budgets + differential equivalence | Budgets red-tested |
| **6 · Serene & Polyglot** | **Semantic Aesthetics & Core** | Zero UI magic numbers (semantic tokens, paired light/dark contrast); language-agnostic core, 1-page stack guides | Magic values = `0` |

## 2. Inverted Trust Pyramid (Bottom-Up, Never Skip to Prose)

1. **L1 · Architecture & API Boundaries (Impossible to write)**: Narrow export surface, unidirectional DAG, deep modules, explicit bounds.
2. **L2 · Static Analysis & Strict Types (Impossible to compile)**: Native AST guards / fast linters / strict types with Error-Driven messages ("why forbidden + exact replacement").
3. **L3 · Executable Verification (Impossible to pass)**: Unified blocking gate, zero skips, Golden Parity, DTO drift checks, differential equivalence, isolated E2E.
4. **L4 · Minimal Rule Map (Fallback only)**: Single root `AGENTS.md` (≤ 60s read); zero duplicate rule files (`CLAUDE.md`, `.cursorrules`).

## 3. One-Shot 6-Phase Transformation Protocol

Execute in order on **any stack or repo size**. Do not advance until the current phase's exit gate is met:

1. **Survey** — Run the bundled read-only auditor (auto-dispatches native Rust `garden-audit` when installed, seamlessly falling back to zero-dep Python; locate `scripts/audit-slop.py` beside this `SKILL.md`):
   ```sh
   python3 "<skill-dir>/scripts/audit-slop.py" "<repo-root>" --format md
   ```
   Optionally capture a symbol-keyed baseline with `--write-baseline .garden-baseline.json`.
   *Exit gate*: Baseline 5×20 Readiness score (`L1`–`L5`), limiting capability, Paper Linters, and top findings recorded.
2. **Triage** — Rank highest-leverage defects by `limiting capability → Law → L1→L4 → ROI` into P0 / P1 / P2. Never fix recurring defects with docs first.
   *Exit gate*: Smallest high-ROI intervention list with explicit verification metrics.
3. **Unify** — Establish one shared blocking gate script (e.g. `scripts/verify.sh`) invoked by both local dev and CI. Wire every Paper Linter blocking or delete it; remove `continue-on-error`, `|| true`, manual test allowlists, and silent skips.
   *Exit gate*: Unified gate green, zero skips, Paper Linters = `0`.
4. **Harden** — Load the matching stack adapter and encode L1 wrappers / DAG boundaries and L2 static rules with Error-Driven diagnostics. Freeze legacy debt with symbol-keyed ratchets; prove performance changes with deterministic budgets and differential equivalence.
   *Exit gate (Negative-Control Proof)*: Introduce a deliberate violation, verify the gate rejects it with the intended message, then revert.
5. **Prove** — Add cross-boundary Golden Parity / DTO drift checks, concurrency/property tests (`-race` / `Hypothesis` / `proptest`), and isolated one-command E2E.
   *Exit gate*: Full gate and runtime verification green from a clean state.
6. **Prune** — Delete every `AGENTS.md` rule now enforced by L1–L3, lower or empty ratchets toward `{}`, remove dead code and duplicate rule files, and re-run `audit-slop.py` against the baseline.
   *Exit gate*: Improved Readiness score, clean `git status`, zero regressions.

## 4. Progressive Disclosure Routing

Load files under `<skill-dir>/references/` strictly on demand:

- Escalation ladder, Error-Driven diagnostics, ratchet retirement, `AGENTS.md` diet → [references/playbook.md](./references/playbook.md)
- Deep Modules, TigerStyle bounds, performance budgets, Song-minimalist UI tokens → [references/architecture-and-performance.md](./references/architecture-and-performance.md)
- 5×20 Readiness rubric, L1–L5 proof gates, `--evidence` & CI exit codes → [references/readiness-rubric.md](./references/readiness-rubric.md)
- Stack adapters:
  - Go + Vue 3 / TS + MySQL + Playwright → [references/stacks/go-vue.md](./references/stacks/go-vue.md)
  - TypeScript / React / Next.js / Node → [references/stacks/typescript-react.md](./references/stacks/typescript-react.md)
  - Python (`uv` / `ruff` / `pyright` / `pytest`) → [references/stacks/python.md](./references/stacks/python.md)
  - Rust (`clippy` / `cargo-deny` / `proptest`) → [references/stacks/rust.md](./references/stacks/rust.md)
  - Other stacks (Java / Swift / C++): apply the Six Laws using that stack's native compiler, AST/lint tools, and unified gate.

## 5. Non-Negotiable Redlines & Delivery Proof

- **Never substitute prose for code**: On the 2nd recurrence of any defect, encode an L1/L2/L3 guard.
- **Never allow Paper Linters or silent skips**: Unwired configs count as absent; missing prerequisites must fail loudly.
- **Never ship without proof**: Delivery requires (1) negative-control rejection evidence, (2) green unified gate, and (3) Before/After audit delta.
- **Never ship dirty trees or destructive migrations**: Keep secrets/snapshots/duplicate rules untracked; keep DB migrations expand-only.
