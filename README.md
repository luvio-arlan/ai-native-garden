<p align="center">
  <img src="./assets/hero-banner.jpg" alt="ai-native-garden — 从混沌乱码穿过精密门禁，化为有序深模块与留白园林" width="100%" />
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>Your codebase is the prompt.</strong> 代码库，是 Agent 唯一认真读的 Prompt。<br/>
  <sub>AI 让写代码趋近免费，验证与架构成了全部成本。删一行文档，加一道门禁。少即是信，凡入库者，皆应精品。</sub>
</p>

<p align="center">
  <strong>中文</strong> ·
  <a href="./README.en.md">English</a> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>Dual-Engine: Rust + Zero-Dep Python</code> · <code>MIT</code>
</p>

---

## 30 秒一键安装

**方式一 · 标准 Agent Skills CLI（推荐）**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**方式二 · 零依赖通用脚本（自动识别本机所有 Agent）**

```sh
# 极简零依赖（开箱即用，Python 3.8+）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# 满血双引擎（加装 Rust 30x 原生加速二进制 garden-audit 到 ~/.local/bin）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

支持 **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`**（可追加 `--all`、`--agent claude,cursor`、`--project` 或 `--uninstall`）。

安装后，对任意 Coding Agent 说一句即可启动全仓改造：

```text
用 ai-native-garden 给这个仓库做体检，并按六步闭环彻底改造
```

或直接运行只读静态审计（检测到 `garden-audit` 自动切换 Rust 极速引擎，否则无缝回退零依赖 Python，两者 JSON / Markdown **100% 逐字节等价**）：

```sh
garden-audit <repo-root>                             # 原生 Rust 极速引擎（~34ms 扫 10 万行）
python3 scripts/audit-slop.py <repo-root>            # 透明双引擎调度（--engine auto|rust|python）
```

---

## 一键六步闭环与改造前后 · One-Shot Loop & Impact

<p align="center">
  <img src="./assets/garden-loop-zh.svg" alt="一键六步改造闭环与改造前后量化对比" width="100%" />
</p>

---

## 倒置信任金字塔 · Inverted Trust Pyramid

<p align="center">
  <img src="./assets/trust-pyramid-zh.svg" alt="倒置信任金字塔：L1 写不出 → L2 编不过 → L3 测不过 → L4 仅兜底" width="100%" />
</p>

---

## 六法 · Six Engineering Laws

融合**宋代极简美学**（删繁就简、留白、克制、素雅）、**工程洁癖**、**极致性能**与**海纳百川**的开源精神——每一条美学都落成可机器验证的硬约束：

| 法则 | 核心公理 | 机器强制手段 | 验收红线 |
|---|---|---|---|
| **一 · 删繁就简** | **Singular Deep Primitive** | 易错原语全仓只留唯一安全封装；按独立易变决策拆深模块，不拆浅层碎片 | 裸调用 = 0 |
| **二 · 留白清净** | **Context Budget & Hygiene** | 单文件 ≤ 800 行、目录 ≤ 20 文件、注释 ≤ 5%；符号级棘轮渐进清零 | 棘轮 = `{}` |
| **三 · 克制入码** | **Code over Prose** | 同错二犯必升机检，Error-Driven 报错自带修复路径；规则入码即删文档 | `AGENTS.md` 60 秒读完 |
| **四 · 器以载道** | **Single Blocking Gate** | 本地、CI、发版走同一入口；成功静默、失败详尽；零 silent skip | Paper Linter = 0 |
| **五 · 疾如风徐如林** | **Bounded & Measured Speed** | 外部边界必设上限（输入/并发/重试/带取消超时）；热路径定预算并跑差分等价 | 越界必拒，预算必检 |
| **六 · 素雅百川** | **Semantic Aesthetics & Polyglot** | UI 严守语义令牌与明暗成对（零色值/`z-index` 魔数）；语言无关，一页适配新栈 | 魔数 = 0，新栈 ≤ 1 页 |

---

## 多语言引擎与适配器矩阵

| 维度 | 能力范围 | 深度参考 |
|---|---|---|
| **双引擎审计内核** | **Rust 引擎**（`rust/`：`forbid(unsafe)` + 生产零 `unwrap/panic` + `rayon` 多核并行 + 纯 Rust Python AST，10 万行多语言仓 **34ms / 30.3× 提速**）与 **零依赖 Python 引擎**（`scripts/audit-slop.py`）双跑 **100% 逐字节等价**；含调用图真/假门禁追踪、符号级防置换棘轮与五维 0–100 诚信评分 | [readiness-rubric.md](./references/readiness-rubric.md) |
| **方法论与架构性能** | 纠错决策树、Error-Driven 文案、Ousterhout 深模块、TigerStyle 边界安全、差分等价优化、宋韵 UI 令牌 | [playbook.md](./references/playbook.md) · [architecture-and-performance.md](./references/architecture-and-performance.md) |
| **Go + Vue 3 / TS** | Go 原生 `archguard` AST、零依赖 `lint-arch.mjs`、Golden Parity、DTO 漂移门禁、Gate 1/2 迁移红线、一键隔离 E2E | [go-vue.md](./references/stacks/go-vue.md) |
| **TypeScript / React** | 严格 `tsconfig`、`oxlint`/`Biome`、禁危险 `useEffect`、特征切片 DAG、语义令牌与分包 gzip 预算 | [typescript-react.md](./references/stacks/typescript-react.md) |
| **Python** | `uv --frozen`、`ruff` + `pyright` strict、`import-linter`、禁裸 `except`/async 阻塞、`Hypothesis` 不变量 | [python.md](./references/stacks/python.md) |
| **Rust** | Workspace crate DAG、`clippy` 生产禁 `unwrap`/`panic`、`cargo-deny`、有界并发、`proptest`/`miri`/`criterion` | [rust.md](./references/stacks/rust.md) |
| **其他技术栈** | Java / Swift / C++ 等天然支持仓库级审计与六法改造；欢迎提 PR 贡献 `references/stacks/<stack>.md`（≤ 1 页） | [SKILL.md](./SKILL.md) |

---

## 思想源流 · Lineage

海纳百川，取百家工程之实，去一切门户之见：

- **核心启发**：Lauren Tan（[@poteto](https://github.com/poteto)）《All Code Is Slop (Except Mine)》（AI Engineer CODE Summit 2026）
- **海外顶级工程共识**：OpenAI *Harness Engineering* · Anthropic & Boris Cherny *Effective Harnesses* · Mitchell Hashimoto *Engineer the Harness* · Stripe *Minions* · Factory.ai *Agent Readiness* · TigerBeetle *TigerStyle* · John Ousterhout *A Philosophy of Software Design* · Kent Beck *Tidy First?* · Simon Willison & Armin Ronacher
- **三模型异构共创**：由 **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5** 协同架构、实现与交叉验证

## License

[MIT](./LICENSE)
