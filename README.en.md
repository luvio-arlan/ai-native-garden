<p align="center">
  <img src="./assets/hero-banner.jpg" alt="ai-native-garden — Turning chaotic code into pruned deep modules through mechanical gates" width="100%" />
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>Your codebase is the prompt.</strong><br/>
  <sub>When AI makes writing code free, verification and architecture are the entire cost. Delete a line of prose; add a blocking gate. Less is trust.</sub>
</p>

<p align="center">
  <a href="./README.md">中文</a> ·
  <strong>English</strong> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>Dual-Engine: Rust + Zero-Dep Python</code> · <code>MIT</code>
</p>

---

## 30-Second Install

**Option 1 · Standard Agent Skills CLI (Recommended)**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**Option 2 · Zero-Dependency Universal Installer (Auto-detects your agents)**

```sh
# Lightweight zero-dep install (works everywhere with Python 3.8+)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# Full dual-engine install (adds native 30x Rust binary `garden-audit` into ~/.local/bin)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

Supports **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`** (flags: `--all`, `--agent claude,cursor`, `--project`, `--link`, `--uninstall`).

Trigger an end-to-end transformation in any coding agent:

```text
Audit and transform this repository with ai-native-garden
```

Or run the read-only auditor directly (auto-dispatches to native Rust `garden-audit` when installed, seamlessly falling back to zero-dep Python with **100% byte-identical JSON & Markdown output**):

```sh
garden-audit <repo-root>                             # Native Rust (~34ms on 100k LOC)
python3 scripts/audit-slop.py <repo-root>            # Transparent dual-engine (--engine auto|rust|python)
```

---

## One-Shot Loop & Impact

<p align="center">
  <img src="./assets/garden-loop-en.svg" alt="One-Shot 6-Phase Gardening Loop and Before/After Impact" width="100%" />
</p>

---

## Inverted Trust Pyramid

<p align="center">
  <img src="./assets/trust-pyramid-en.svg" alt="Inverted Trust Pyramid: L1 Architecture -> L2 Static -> L3 Executable -> L4 Minimal Map" width="100%" />
</p>

---

## The Six Engineering Laws

Fusing **Song Dynasty minimalist aesthetics** (restraint, breathing room, zero ornament), **engineering cleanliness**, **extreme performance**, and **inclusive polyglot synthesis**—every aesthetic principle compiles down to a machine-checkable invariant:

| Law | Principle | Mechanical Enforcement | Acceptance Bar |
|---|---|---|---|
| **1 · Simplify** | **Singular Deep Primitive** | One safe wrapper per error-prone primitive; deep modules split by volatile decision, not arbitrary line slicing | Raw calls = 0 |
| **2 · Breathing Room** | **Context Budget & Hygiene** | Files ≤ 800 LOC, dirs ≤ 20 files, comments ≤ 5%; symbol-keyed ratchet retired to `{}` | Ratchet = `{}` |
| **3 · Restraint** | **Code over Prose** | On the 2nd recurrence, encode as L1–L3 with Error-Driven repair paths; delete enforced prose immediately | `AGENTS.md` ≤ 60s read |
| **4 · Form as Doctrine** | **Single Blocking Gate** | Local, CI, and release share one entry; silent success, verbose failure; zero silent skips | Paper Linters = 0 |
| **5 · Swift & Bounded** | **Bounded & Measured Speed** | Bound every external boundary (input, concurrency, retries, timeout with cancellation); enforce budgets + differential equivalence | Bounds & budgets red-tested |
| **6 · Serene & Polyglot** | **Semantic Aesthetics & Core** | Zero UI magic numbers (semantic tokens, paired light/dark contrast); language-agnostic core, 1-page stack adapters | Magic numbers = 0, stack ≤ 1 page |

---

## Polyglot Auditor & Stack Matrix

| Component | Capabilities | Reference |
|---|---|---|
| **Dual-Engine Auditor** | **Rust engine** (`rust/`: `forbid(unsafe)`, zero prod `unwrap`/`panic`, `rayon` parallelism, pure-Rust Python AST — **34ms / 30.3× faster** on 100k LOC) + **Zero-dep Python engine** (`scripts/audit-slop.py`), proved **100% byte-identical**; literal CI call-graph Paper-Linter tracer, symbol-keyed ratchet & 5×20 honest rubric | [readiness-rubric.md](./references/readiness-rubric.md) |
| **Playbook & Craft** | Escalation ladder, Error-Driven diagnostics, Deep Modules, TigerStyle bounds, differential equivalence, semantic UI tokens | [playbook.md](./references/playbook.md) · [architecture-and-performance.md](./references/architecture-and-performance.md) |
| **Go + Vue 3 / TS** | Native Go `archguard` AST, zero-dep `lint-arch.mjs`, Golden Parity, DTO drift gate, expand-only migrations, isolated E2E | [go-vue.md](./references/stacks/go-vue.md) |
| **TypeScript / React** | Strict `tsconfig`, `oxlint`/`Biome`, banning `useEffect` misuse, feature-sliced DAG, semantic tokens & gzip budgets | [typescript-react.md](./references/stacks/typescript-react.md) |
| **Python** | `uv --frozen`, `ruff` + `pyright` strict, `import-linter`, no bare `except`/async blocking, `Hypothesis` invariants | [python.md](./references/stacks/python.md) |
| **Rust** | Workspace crate DAG, `clippy` denying `unwrap`/`panic` in prod, `cargo-deny`, bounded concurrency, `proptest`/`miri`/`criterion` | [rust.md](./references/stacks/rust.md) |
| **Any Other Stack** | Java, Swift, C++, etc. get repo-level auditing & full 6-phase workflow; PRs welcome for `references/stacks/<stack>.md` (≤ 1 page) | [SKILL.md](./SKILL.md) |

---

## Lineage

Built in the spirit of *海纳百川* (synthesizing the finest engineering craft without dogma):

- **Core Inspiration**: Lauren Tan ([@poteto](https://github.com/poteto)), *All Code Is Slop (Except Mine)* (AI Engineer CODE Summit 2026)
- **Global Engineering Consensus**: OpenAI *Harness Engineering* · Anthropic & Boris Cherny *Effective Harnesses* · Mitchell Hashimoto *Engineer the Harness* · Stripe *Minions* · Factory.ai *Agent Readiness* · TigerBeetle *TigerStyle* · John Ousterhout *A Philosophy of Software Design* · Kent Beck *Tidy First?* · Simon Willison & Armin Ronacher
- **Tri-Model Co-Creation**: Architected, implemented, and cross-verified by **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5**

## License

[MIT](./LICENSE)
