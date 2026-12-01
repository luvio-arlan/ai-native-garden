# ai-native-garden

[中文](./README.md) · English

> **Your codebase is the prompt.**

When AI makes writing code nearly free, verification and architecture become the entire cost.
Stop piling prose into docs—make defects **impossible to write, impossible to compile, impossible to pass**.
Delete a line of prose; add a blocking gate. **Less is trust. Every line shipped in the AI era should be craft.**

---

## 30-Second Install

**Option 1 · Standard Agent Skills CLI (Recommended)**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**Option 2 · Zero-Dependency Universal Installer (Auto-detects your agents)**

```sh
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh
```

Supports **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`** (flags: `--all`, `--agent claude,cursor`, `--project`, `--link`, `--uninstall`).

Trigger an end-to-end transformation in any coding agent:

```text
Audit and transform this repository with ai-native-garden
```

Or run the zero-dependency, read-only static auditor directly (Python 3.8+):

```sh
python3 scripts/audit-slop.py <repo-root>            # Markdown report
python3 scripts/audit-slop.py <repo-root> --format json
```

---

## Before → After

```text
Paper Linters       3 ──▶ 0         # Configs never wired into blocking CI eliminated
God Files          12 ──▶ 0         # Split along volatile decisions into deep modules
Escape Hatches     47 ──▶ 0         # as any / _ = Exec / unwrap / magic z-index gone
AGENTS.md         240 ──▶ 38 lines  # Enforced rules pruned; 60-second map, zero duplicates
Agent Readiness    L1 ──▶ L4 / L5   # 5×20 honest rubric; unknown always scores 0
```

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

## Inverted Trust Pyramid

```text
L1  Architecture & API     ──▶  Impossible to write   Narrow surface · Deep modules · Bounded work
L2  Static & Strict Types  ──▶  Impossible to build   AST guards · Fast linters · Strict types
L3  Executable Proof       ──▶  Impossible to pass    Single gate · Parity · Isolated E2E
L4  Minimal Rule Map       ──▶  Fallback only         Single AGENTS.md (≤ 60s read)
```

> Iron rule: **2nd recurrence → machine guard; 3rd recurrence → redesign the API.** No guard ships without a negative-control proof.

---

## One-Shot 6-Phase Loop

`Survey` → `Triage` → `Unify` → `Harden` → `Prove` → `Prune`

Every phase has an explicit exit gate: gather evidence first, rank by leverage, unify the blocking gate, encode guards and prove them red on a deliberate violation, verify at runtime, then prune prose and shrink the ratchet.

---

## Polyglot Auditor & Stack Matrix

| Component | Capabilities | Reference |
|---|---|---|
| **Zero-Dep Auditor** | `scripts/audit-slop.py`: literal CI→script call-graph Paper-Linter tracer, string-aware lexers, Python AST complexity, symbol-keyed multiset ratchet (`--baseline`/`--check`), honest 5×20 L1–L5 scorer (`--evidence`) | [readiness-rubric.md](./references/readiness-rubric.md) |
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
