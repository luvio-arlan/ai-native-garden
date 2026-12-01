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

<table>
  <thead>
    <tr>
      <th align="left" width="26%">Differentiator</th>
      <th align="left" width="74%">How It Works</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Dual-Engine Auditor</strong><br/><sub>30× Rust · Zero-Dep Python</sub></td>
      <td>Ships a <strong>30× faster native Rust binary</strong> (<code>garden-audit</code>: <code>forbid(unsafe)</code>, zero prod <code>unwrap</code>/<code>panic</code>, Rayon parallel scan, pure-Rust Python AST) + a <strong>zero-dep Python 3.8+ fallback</strong>, verified <strong>100% byte-identical</strong>.</td>
    </tr>
    <tr>
      <td><strong>Real CI Call-Graph</strong><br/><sub>Exposes Paper Linters</sub></td>
      <td>Traces literal edges (<code>.github/workflows</code> → <code>Makefile</code> → <code>scripts/*.sh</code> → <code>package.json</code> → tool binary) instead of naive grep, exposing dead <strong>Paper Linters</strong> and masked exits.</td>
    </tr>
    <tr>
      <td><strong>Honest Scoring</strong><br/><sub>Unknown &amp; Stale = 0</sub></td>
      <td>Five-dimension 0–100 Agent Readiness rubric (<code>L1</code>–<code>L5</code>). Unverified claims and stale commit evidence always score <code>0</code>—silence never passes.</td>
    </tr>
    <tr>
      <td><strong>Symbol-Keyed Ratchet</strong><br/><sub>Line-Number Free</sub></td>
      <td>Freezes legacy debt by <code>(rule, file, symbol, token)</code> without line numbers. Fixing A can never buy a new B; new code is 100% strict while old debt shrinks to <code>{}</code>.</td>
    </tr>
    <tr>
      <td><strong>6-Phase Protocol</strong><br/><sub>Red-Tested Delivery</sub></td>
      <td>Any coding agent runs <code>Survey → Triage → Unify → Harden → Prove → Prune</code> end-to-end, proving every new guard red on a deliberate violation before shipping.</td>
    </tr>
  </tbody>
</table>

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

<table>
  <thead>
    <tr>
      <th align="left" width="25%">Law</th>
      <th align="left" width="57%">Enforceable Invariant</th>
      <th align="left" width="18%">Bar</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>1 · Simplify</strong><br/><sub>Singular Deep Primitive</sub></td>
      <td>Expose one safe wrapper per error-prone primitive; split deep modules by volatile decision, not line slicing.</td>
      <td>Raw calls = <code>0</code></td>
    </tr>
    <tr>
      <td><strong>2 · Breathing Room</strong><br/><sub>Context Budget &amp; Hygiene</sub></td>
      <td>Default file ≤ 800 LOC (single-axis Deep Modules exempt), dir ≤ 20 files, impl comments ≤ 5% (doc comments exempt); freeze legacy debt via symbol ratchet.</td>
      <td>Ratchet = <code>{}</code></td>
    </tr>
    <tr>
      <td><strong>3 · Restraint</strong><br/><sub>Code over Prose</sub></td>
      <td>2nd recurrence → L1–L3 guard with Error-Driven repair path; delete prose the moment code enforces it.</td>
      <td><code>AGENTS.md</code> ≤ 60s</td>
    </tr>
    <tr>
      <td><strong>4 · Form as Doctrine</strong><br/><sub>Single Blocking Gate</sub></td>
      <td>Local, CI, and release share one entry; silent success, verbose failure; zero skips and zero fake configs.</td>
      <td>Paper Linters = <code>0</code></td>
    </tr>
    <tr>
      <td><strong>5 · Swift &amp; Bounded</strong><br/><sub>Bounded &amp; Measured Speed</sub></td>
      <td>Bound every boundary (input, concurrency, retries, timeout with cancellation); enforce budgets + parity tests.</td>
      <td>Budgets red-tested</td>
    </tr>
    <tr>
      <td><strong>6 · Serene &amp; Polyglot</strong><br/><sub>Semantic Aesthetics &amp; Core</sub></td>
      <td>Zero UI magic numbers (semantic tokens, paired light/dark contrast); language-agnostic core, 1-page stack guides.</td>
      <td>Magic values = <code>0</code></td>
    </tr>
  </tbody>
</table>

---

## Measured Speed & Stack Matrix

Real Apple Silicon benchmark across 400 polyglot files (~100k LOC: TS + Go + Python + Rust):

| Benchmark | Zero-Dep Python | Native Rust (`garden-audit`) | Speedup | Parity |
| :--- | ---: | ---: | ---: | :---: |
| Self-audit (`ai-native-garden`) | `115.6 ms` | **`20.9 ms`** | **5.5×** | 100% byte-identical |
| 400-file (~100k LOC) Monorepo | `1,036.3 ms` | **`34.2 ms`** | **30.3×** | 100% byte-identical |

<table>
  <thead>
    <tr>
      <th align="left" width="22%">Stack / Module</th>
      <th align="left" width="56%">Built-In Recipes &amp; Enforcement</th>
      <th align="left" width="22%">Guide</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Playbook &amp; Craft</strong></td>
      <td>Escalation ladder, Error-Driven diagnostics, Deep Modules, TigerStyle bounds, semantic tokens</td>
      <td><a href="./references/playbook.md">playbook</a> · <a href="./references/architecture-and-performance.md">arch-perf</a></td>
    </tr>
    <tr>
      <td><strong>Large Repos &amp; Monorepos</strong></td>
      <td>Mandatory baseline freeze, 1-slice multi-PR rollout, tiered <code>--affected</code>/<code>--full</code> gates, symlink multi-tool compat</td>
      <td><a href="./references/large-repos.md">large-repos</a></td>
    </tr>
    <tr>
      <td><strong>Readiness Rubric</strong></td>
      <td>Exact 5×20 scoring checks, L1–L5 proof gates, <code>--baseline</code> &amp; <code>--evidence</code> CI schemas</td>
      <td><a href="./references/readiness-rubric.md">readiness-rubric</a></td>
    </tr>
    <tr>
      <td><strong>Go + Vue 3 / TS</strong></td>
      <td>Native Go <code>archguard</code> AST, zero-dep <code>lint-arch.mjs</code>, Golden Parity, DTO drift, isolated E2E</td>
      <td><a href="./references/stacks/go-vue.md">go-vue</a></td>
    </tr>
    <tr>
      <td><strong>TypeScript / React</strong></td>
      <td>Strict <code>tsconfig</code>, <code>oxlint</code>/<code>Biome</code>, banning <code>useEffect</code> misuse, feature-sliced DAG, gzip budgets</td>
      <td><a href="./references/stacks/typescript-react.md">typescript-react</a></td>
    </tr>
    <tr>
      <td><strong>Python</strong></td>
      <td><code>uv --frozen</code>, <code>ruff</code> + <code>pyright</code> strict, <code>import-linter</code>, async-blocking &amp; <code>Hypothesis</code> invariants</td>
      <td><a href="./references/stacks/python.md">python</a></td>
    </tr>
    <tr>
      <td><strong>Rust</strong></td>
      <td>Workspace crate DAG, <code>clippy</code> denying prod <code>unwrap</code>/<code>panic</code>, <code>cargo-deny</code>, <code>proptest</code>/<code>miri</code></td>
      <td><a href="./references/stacks/rust.md">rust</a></td>
    </tr>
    <tr>
      <td><strong>Any Other Stack</strong></td>
      <td>Java, Swift, C++, etc. get full repo auditing &amp; 6-phase workflow; PRs welcome (≤ 1 page/stack)</td>
      <td><a href="./SKILL.md">SKILL.md</a></td>
    </tr>
  </tbody>
</table>

---

## Lineage

Built in the spirit of *海纳百川* (synthesizing the finest engineering craft without dogma):

- **Core Inspiration**: Lauren Tan ([@poteto](https://github.com/poteto)), *All Code Is Slop (Except Mine)* (AI Engineer CODE Summit 2026)
- **Engineering Consensus**: OpenAI *Harness Engineering* · Anthropic & Boris Cherny *Effective Harnesses* · Mitchell Hashimoto *Engineer the Harness* · Stripe *Minions* · Factory.ai *Agent Readiness* · TigerBeetle *TigerStyle* · John Ousterhout *Deep Modules* · Kent Beck *Tidy First?* · Simon Willison & Armin Ronacher
- **Tri-Model Co-Creation**: Architected, implemented, and cross-verified by **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5**

## License

[MIT](./LICENSE)
