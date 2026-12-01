<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.jpg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.jpg" />
    <img src="./assets/hero-dark.jpg" alt="ai-native-garden — Turning chaotic code into pruned deep modules through Song celadon mechanical gates" width="100%" />
  </picture>
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>Your codebase is the prompt.</strong><br/>
  <sub>Stop adding prose to AGENTS.md. Turn any repo into a self-enforcing, extreme-performance, zero-slop codebase.</sub>
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>Dual-Engine: Rust + Python</code> · <code>MIT</code>
</p>

---

## The Pain: Why AI Coding Loops Break at Scale

When AI makes generating code nearly free, **verification and architecture become the entire cost**. Every team hits the same four walls:

- **Prose rules decay.** As context grows, agents ignore long `AGENTS.md` / `CLAUDE.md` checklists and copy whatever messy patterns already exist in the repo.
- **Same bug, five times.** You catch a defect in review, add another reminder to docs, and tomorrow an agent ships the exact same bug again.
- **Paper Linters lie.** `.eslintrc` or `.golangci.yml` sits in the repo while CI never invokes it—or silently swallows failures with `continue-on-error` / `|| true`.
- **Human review collapses.** Agents ship 10× more lines than humans can inspect. Manual diff policing turns into a low-trust treadmill.

---

## Why `ai-native-garden` Is Different

Not another prompt pack—it is an **executable harness skill** fusing Lauren Tan's (`@poteto`) *Trust Pyramid*, *Harness Engineering* (OpenAI / Anthropic / Hashimoto / Stripe), *TigerStyle*, *Ousterhout Deep Modules*, and **Song Dynasty minimalist aesthetics** (restraint, breathing room, zero ornament):

| Differentiator | How It Works |
| :--- | :--- |
| **Dual-Engine Auditor** | Ships a **30× faster native Rust binary** (`garden-audit`: `forbid(unsafe)`, zero prod `unwrap`/`panic`, Rayon parallel scan, pure-Rust Python AST) + a **zero-dep Python 3.8+ fallback**, verified **100% byte-identical**. |
| **Real CI Call-Graph Tracing** | Traces literal edges (`.github/workflows` → `Makefile` → `scripts/*.sh` → `package.json` → tool binary) instead of naive grep, exposing dead **Paper Linters** and masked exits. |
| **Honest `unknown = 0` Scoring** | Five-dimension 0–100 Agent Readiness rubric (`L1`–`L5`). Unverified claims and stale commit evidence always score `0`—silence never passes. |
| **Symbol-Keyed Ratchet** | Freezes legacy debt by `(rule, file, symbol, token)` without line numbers. Fixing A can never buy a new B; new code is 100% strict while old debt shrinks to `{}`. |
| **One-Shot 6-Phase Protocol** | Any coding agent runs `Survey → Triage → Unify → Harden → Prove → Prune` end-to-end, proving every new guard red on a deliberate violation before shipping. |

---

## 30-Second Install

**Option 1 · Universal Agent Skills CLI (Recommended)**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**Option 2 · Zero-Dep Installer (Auto-detects all local agents)**

```sh
# Lightweight zero-dep install (works everywhere with Python 3.8+)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# Full dual-engine install (adds native 30x Rust `garden-audit` to ~/.local/bin)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

Supports **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`** (`--all`, `--agent claude,cursor`, `--project`, `--uninstall`).

Trigger a full repository transformation in any agent:

```text
Audit and transform this repository with ai-native-garden
```

Or run the read-only auditor directly from your terminal:

```sh
garden-audit <repo-root>                             # Native Rust (~34ms on 100k LOC)
python3 scripts/audit-slop.py <repo-root>            # Auto-dispatches Rust, falls back to Python
```

---

## One-Shot Loop & Real Impact

<p align="center">
  <img src="./assets/garden-loop-en.svg" alt="One-Shot 6-Phase Gardening Loop and Before/After Impact" width="100%" />
</p>

---

## Inverted Trust Pyramid

<p align="center">
  <img src="./assets/trust-pyramid-en.svg" alt="Inverted Trust Pyramid: L1 Architecture to L4 Minimal Map" width="100%" />
</p>

---

## The Six Engineering Laws

Eastern minimalist craft (*删繁就简 · 留白 · 克制 · 器以载道 · 素雅百川*) compiled into machine-verifiable invariants:

| Law | Enforceable Invariant | Bar |
| :--- | :--- | :--- |
| **1 · Simplify**<br><sub>Singular Deep Primitive</sub> | Expose one safe wrapper per error-prone primitive; split deep modules by volatile decision, not line slicing. | Raw calls = `0` |
| **2 · Breathing Room**<br><sub>Context Budget & Hygiene</sub> | Enforce file ≤ 800 LOC, dir ≤ 20 files, comments ≤ 5%; freeze legacy debt via symbol ratchet and retire it. | Ratchet = `{}` |
| **3 · Restraint**<br><sub>Code over Prose</sub> | 2nd recurrence → L1–L3 guard with Error-Driven repair path; delete prose the moment code enforces it. | `AGENTS.md` ≤ 60s |
| **4 · Form as Doctrine**<br><sub>Single Blocking Gate</sub> | Local, CI, and release share one entry; silent success, verbose failure; zero skips and zero fake configs. | Paper Linters = `0` |
| **5 · Swift & Bounded**<br><sub>Bounded & Measured Speed</sub> | Bound every boundary (input, concurrency, retries, timeout with cancellation); enforce budgets + parity tests. | Budgets red-tested |
| **6 · Serene & Polyglot**<br><sub>Semantic Aesthetics & Core</sub> | Zero UI magic numbers (semantic tokens, paired light/dark contrast); language-agnostic core, 1-page stack guides. | Magic values = `0` |

---

## Measured Speed & Stack Matrix

Real Apple Silicon benchmark across 400 polyglot files (~100k LOC: TS + Go + Python + Rust):

| Benchmark | Zero-Dep Python | Native Rust (`garden-audit`) | Speedup | Parity |
| :--- | ---: | ---: | ---: | :---: |
| Self-audit (`ai-native-garden`) | `115.6 ms` | **`20.9 ms`** | **5.5×** | 100% byte-identical |
| 400-file (~100k LOC) Monorepo | `1,036.3 ms` | **`34.2 ms`** | **30.3×** | 100% byte-identical |

| Stack / Module | Built-In Recipes & Enforcement | Guide |
| :--- | :--- | :--- |
| **Playbook & Craft** | Escalation ladder, Error-Driven diagnostics, Deep Modules, TigerStyle bounds, semantic tokens | [playbook](./references/playbook.md) · [arch-perf](./references/architecture-and-performance.md) |
| **Readiness Rubric** | Exact 5×20 scoring checks, L1–L5 proof gates, `--baseline` & `--evidence` CI schemas | [readiness-rubric](./references/readiness-rubric.md) |
| **Go + Vue 3 / TS** | Native Go `archguard` AST, zero-dep `lint-arch.mjs`, Golden Parity, DTO drift, isolated E2E | [go-vue](./references/stacks/go-vue.md) |
| **TypeScript / React** | Strict `tsconfig`, `oxlint`/`Biome`, banning `useEffect` misuse, feature-sliced DAG, gzip budgets | [typescript-react](./references/stacks/typescript-react.md) |
| **Python** | `uv --frozen`, `ruff` + `pyright` strict, `import-linter`, async-blocking & `Hypothesis` invariants | [python](./references/stacks/python.md) |
| **Rust** | Workspace crate DAG, `clippy` denying prod `unwrap`/`panic`, `cargo-deny`, `proptest`/`miri` | [rust](./references/stacks/rust.md) |
| **Any Other Stack** | Java, Swift, C++, etc. get full repo auditing & 6-phase workflow; PRs welcome (≤ 1 page/stack) | [SKILL.md](./SKILL.md) |

---

## Lineage

Built in the spirit of *海纳百川* (synthesizing the finest engineering craft without dogma):

- **Core Inspiration**: Lauren Tan ([@poteto](https://github.com/poteto)), *All Code Is Slop (Except Mine)* (AI Engineer CODE Summit 2026)
- **Engineering Consensus**: OpenAI *Harness Engineering* · Anthropic & Boris Cherny *Effective Harnesses* · Mitchell Hashimoto *Engineer the Harness* · Stripe *Minions* · Factory.ai *Agent Readiness* · TigerBeetle *TigerStyle* · John Ousterhout *Deep Modules* · Kent Beck *Tidy First?* · Simon Willison & Armin Ronacher
- **Tri-Model Co-Creation**: Architected, implemented, and cross-verified by **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5**

## License

[MIT](./LICENSE)
