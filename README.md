<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.jpg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.jpg" />
    <img src="./assets/hero-dark.jpg" alt="ai-native-garden — Turning chaotic code into pruned deep modules through Song celadon mechanical gates" width="100%" />
  </picture>
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>Less code, harder gates. Your codebase is the prompt.</strong><br/>
  <sub>One shear, two materials: trim code daily with reuse-first discipline; compile recurring bugs into blocking L1–L3 gates and shrinking ratchets.</sub>
</p>

<p align="center">
  <strong>English</strong> ·
  <a href="./README.zh-CN.md">简体中文</a> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>v4.1.0</code> · <code>Dual-Engine: Rust + Python</code> · <code>MIT</code>
</p>

---

## Why Prompt-Only Rules Break at Scale

Writing less code on a single turn helps—until context grows, another agent joins, or week two brings the **exact same bug** back:

- **Open-loop prompts decay.** Asking an agent to "write less" or "be careful" works once; nothing stops the next PR from re-introducing the defect.
- **Blind file scanning wastes tokens.** Agents reinvent helpers that already exist in your repo because they start every session blind.
- **Paper Linters lie.** `.eslintrc` or `.golangci.yml` sits in the repo while CI never invokes it—or swallows failures with `continue-on-error` / `|| true`.
- **Shortcuts rot silently.** Ad-hoc `TODO` / `shortcut:` comments pile up with no upgrade trigger and no CI enforcement.

---

## What Makes `ai-native-garden v4.1` Unrivaled

Closed-loop engineering (`Trim → Prove → Gate → Freeze`) that fuses **always-on daily minimalism** with **deterministic L1–L3 mechanical harnesses**—with zero subjective dials (`lite/full/ultra`) and zero bloat:

<table>
  <thead>
    <tr>
      <th align="left" width="27%">Capability</th>
      <th align="left" width="73%">How It Works</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>Auto-Derived 5-State Engine</strong><br/><sub>Zero Subjective Dials</sub></td>
      <td>Derives <code>drive / review / audit / transform / quiet</code> straight from repo facts. Everyday coding stays minimal (reuse-first + <code>T0–T2</code> proof + 1-line honest footer); 2nd defect recurrence escalates to a mechanical gate.</td>
    </tr>
    <tr>
      <td><strong>Sub-3ms Session Brief</strong><br/><sub><code>--brief</code> &amp; <code>--snapshot</code></sub></td>
      <td>Injects a deterministic, UTF-8-budgeted (<code>≤ 2 KB</code>) map of <strong>reusable primitives + real blocking CI gates + active debt</strong> at session start (<code>2.65 ms</code> p95 from hot snapshot, <code>24.8 ms</code> live scan).</td>
    </tr>
    <tr>
      <td><strong>Fact-Grounded Diff Review</strong><br/><sub><code>--diff</code> &amp; Stable <code>#NNN</code> IDs</sub></td>
      <td>Maps <code>changed symbol → callers → related tests → blocking gates</code> with cross-session deterministic <code>#NNN</code> finding IDs and explicit <code>not_checked</code> honesty boundaries.</td>
    </tr>
    <tr>
      <td><strong>Unified Debt Ledger</strong><br/><sub><code>--debt</code> · Ratchet + Shortcuts</sub></td>
      <td>Tracks symbol-keyed ratchets (<code>.garden-baseline.json</code> v2.0/v2.1) and structured <code>garden:shortcut: ceiling=..., trigger=...</code> markers together. Missing triggers fail <code>--check</code> immediately.</td>
    </tr>
    <tr>
      <td><strong>Prose-to-Code &amp; Blinded Ablation</strong><br/><sub><code>--prose</code> &amp; Pre-Registered Prune</sub></td>
      <td>Inventories all agent-facing rules, skills, and specs by exact UTF-8 bytes with optional CI byte budgets (<code>--prose-budget-bytes</code>). Enforces 3-way triage (<em>Restates → delete · Enforceable → compile to L1–L3 · Judgment → prove via blinded ablation</em>) and bug-to-property escalation.</td>
    </tr>
    <tr>
      <td><strong>30× Dual-Engine + SARIF</strong><br/><sub>100% Raw-Bytes Parity</sub></td>
      <td>Native Rust binary (<code>forbid(unsafe)</code>, zero prod <code>unwrap</code>/<code>panic</code>, Rayon parallel, pure-Rust Python AST) + zero-dep Python 3.8+ fallback, verified <strong>100% byte-identical</strong> across JSON, Markdown, Brief, Diff, Debt, Snapshot, and SARIF 2.1.0.</td>
    </tr>
    <tr>
      <td><strong>Real CI Call-Graph</strong><br/><sub>Exposes Paper Linters</sub></td>
      <td>Traces literal edges (<code>.github/workflows</code> → <code>Makefile</code> → <code>scripts/*.sh</code> → <code>package.json</code> → tool binary) and catches masked exits, silent skips, and fake configs.</td>
    </tr>
  </tbody>
</table>

---

## 30-Second Install

**Option 1 · Native Plugins (Claude Code / Codex / OpenCode)**

```text
# Claude Code Marketplace
/plugin marketplace add luvio-arlan/ai-native-garden
/plugin install ai-native-garden@ai-native-garden
```

**Option 2 · Universal Agent Skills CLI**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**Option 3 · Zero-Dep POSIX Installer (Auto-detects 11 Agents + SHA-256 Verified Rust Binary)**

```sh
# Lightweight zero-dep install (core + 3 satellite skills, Python 3.8+)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# Full dual-engine install (adds SHA-256 verified native Rust `garden-audit` to ~/.local/bin)
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

Supports **Antigravity · Claude Code · Codex · Cursor · Gemini CLI · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`** (`--all`, `--agent claude,gemini,cursor`, `--project`, `--uninstall`).

### 1 Core + 3 Thin Satellite Skills

- **`ai-native-garden`** ([`SKILL.md`](./SKILL.md)) — Always-on daily trim discipline (`drive`) + Six Laws + `T0/T1/T2` proof tiers + honest 1-line footer
- **`garden-review`** ([`skills/garden-review/SKILL.md`](./skills/garden-review/SKILL.md)) — Machine-grounded PR/diff review with callers, tests, and stable `#NNN` cards
- **`garden-audit`** ([`skills/garden-audit/SKILL.md`](./skills/garden-audit/SKILL.md)) — Full-repo readiness & causal-chain audit (`limiting capability → broken CI edge`)
- **`garden-transform`** ([`skills/garden-transform/SKILL.md`](./skills/garden-transform/SKILL.md)) — Scale-aware 6-phase transformation with mandatory Negative-Control red proof

### Terminal Runtime Cheatsheet

```sh
garden-audit . --brief                                   # <=2 KB SessionStart reuse + gate brief (~24 ms)
garden-audit . --snapshot > .garden-hot.json             # <=16 KiB monorepo hot snapshot
garden-audit --brief --from .garden-hot.json             # Zero-walk fast path (2.65 ms p95)
garden-audit . --diff --base main --head HEAD            # Changed symbols -> callers -> tests + #NNN IDs
garden-audit . --debt --as-of 2026-12-01 --check         # Unified Ratchet + shortcut debt ledger
garden-audit . --prose --prose-budget-bytes 16384 --check # Agent prose byte inventory + budget gate
garden-audit . --format sarif                            # SARIF 2.1.0 for GitHub Code Scanning
garden-audit . --capture-evidence --receipt run.json     # Trusted step receipt -> --evidence JSON
```

---

## Closed Loop & Architecture

<p align="center">
  <img src="./assets/garden-loop-en.svg" alt="One-Shot 6-Phase Gardening Loop and Before/After Impact" width="100%" />
</p>

<p align="center">
  <img src="./assets/trust-pyramid-en.svg" alt="Inverted Trust Pyramid: L1 Architecture to L4 Minimal Map" width="100%" />
</p>

---

## Measured Engine Speed & Stack Matrix

Real Apple Silicon measurements (independent cold processes, 100% raw-bytes Rust/Python parity verified in CI):

| Benchmark | Zero-Dep Python | Native Rust (`garden-audit`) | Notes |
| :--- | ---: | ---: | :--- |
| `--brief --from SNAP` (`n=200`) | `39.9 ms` p95 | **`2.65 ms` p95** (`2.24 ms` p50) | Zero repo walk, `2.1 KB` hot snapshot |
| `--brief` live scan (`n=100`) | `~115 ms` | **`24.8 ms` p95** (`23.7 ms` p50) | Full inventory + CI call-graph + reuse map |
| 400-file (~100k LOC) Monorepo | `1,036.3 ms` | **`34.2 ms`** (**30.3×**) | 100% raw-bytes identical |

> **42-Session Paired A/B/C Pilot** (`company/gemini-4-neon`, 14 tasks incl. 14–18 file multi-package legacy repos — [raw data & analysis](./bench/results/pilot-2026-12-02.md)): `garden-v4` achieved **14/14 (100%)** first-pass accuracy (vs. `no-skill` 12/14 = 86%), **-54% total LOC** (`32.8` vs. `71.9`), **-31% prod LOC**, and **-11% wall time** (`76.3s` vs. `85.8s`), matching Ponytail v5.3.3's daily leanness while adding deterministic L1–L3 static gates. Full protocol in [`bench/protocol.md`](./bench/protocol.md).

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
      <td><strong>Daily Driver &amp; Playbook</strong></td>
      <td>Reuse-first trim ladder, <code>T0–T2</code> proof tiers, Error-Driven diagnostics, Deep Modules, TigerStyle bounds</td>
      <td><a href="./references/daily-driver.md">daily-driver</a> · <a href="./references/playbook.md">playbook</a></td>
    </tr>
    <tr>
      <td><strong>Prose-to-Code &amp; Ablation</strong></td>
      <td><code>--prose</code> 3-way triage, blinded ablation w/ pre-registered prune rules, bug-to-property lock, surgical probes</td>
      <td><a href="./references/prose-ablation.md">prose-ablation</a></td>
    </tr>
    <tr>
      <td><strong>Large Repos &amp; Monorepos</strong></td>
      <td>Mandatory baseline freeze, 1-slice multi-PR rollout, tiered <code>--affected</code>/<code>--full</code> gates, hot snapshots</td>
      <td><a href="./references/large-repos.md">large-repos</a></td>
    </tr>
    <tr>
      <td><strong>Readiness &amp; Runtime Spec</strong></td>
      <td>5×20 scoring checks, L1–L5 proof gates, <code>--brief</code>/<code>--diff</code>/<code>--debt</code>/<code>--capture-evidence</code>/SARIF</td>
      <td><a href="./references/readiness-rubric.md">rubric</a> · <a href="./spec/runtime-v1.json">runtime-v1</a></td>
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
  </tbody>
</table>

---

## Lineage

- **Core Inspiration**: Lauren Tan ([@poteto](https://github.com/poteto)), *All Code Is Slop (Except Mine)* &amp; `/no-prose` · OpenAI / Anthropic / Hashimoto / Stripe *Harness Engineering* · TigerBeetle *TigerStyle* · John Ousterhout *Deep Modules* · Kent Beck *Tidy First?*
- **Tri-Model Co-Creation**: Architected, implemented, and cross-verified by **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5**

## License

[MIT](./LICENSE)
