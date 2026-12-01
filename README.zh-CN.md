<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.jpg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.jpg" />
    <img src="./assets/hero-dark.jpg" alt="ai-native-garden — 从混沌乱码穿过汝窑天青门禁，化为有序深模块与留白园林" width="100%" />
  </picture>
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>Your codebase is the prompt.</strong> 代码库，是 Agent 唯一认真读的 Prompt。<br/>
  <sub>别再往 AGENTS.md 里堆规矩——把任意仓库一键改造成自检、极速、零烂代码的工程精品。</sub>
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <strong>简体中文</strong> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>双引擎：Rust + Python</code> · <code>MIT</code>
</p>

---

## 为什么 AI 编程规模化后会崩盘？（四大真实痛点）

AI 让写代码趋近免费，**验证与架构成了全部成本**。几乎每个团队都会撞上这四堵墙：

- **文档规矩越写越长，AI 越看越无视**：上下文一膨胀，`AGENTS.md` / `CLAUDE.md` 的遵从率断崖下跌；仓库里只要还有旧烂代码，Agent 就会照着抄。
- **同一种低级错，反反复复犯五遍**：每次 Review 发现问题就往文档补一条提醒，结果第二天另一个 Agent 照样踩进同一个坑。
- **「纸面门禁」在骗你**：仓库里躺着 `.eslintrc` / `.golangci.yml`，但 CI 从没调用过，或者被 `continue-on-error` / `|| true` 静默吞掉失败。
- **人工 Review 被生成速度彻底碾压**：AI 一次吐几千行 Diff，靠人眼逐行把关只会陷入低信任死循环，最后满库 AI Slop。

---

## `ai-native-garden` 的独特价值（为什么它不是又一份 Prompt 模板）

它是一套**可直接执行的工程驾驭套件**——把土豆姐（`@poteto`）信任金字塔、OpenAI / Anthropic / Hashimoto / Stripe 的 Harness Engineering、TigerStyle、Ousterhout 深模块与**宋代极简美学**融于一炉：

| 独特能力 | 工程实现 |
| :--- | :--- |
| **30× 双引擎审计内核** | **纯 Rust 极速引擎**（`garden-audit`：禁 `unsafe`、生产零 `unwrap/panic`、`rayon` 多核并行、纯 Rust 真 Python AST）+ **零依赖 Python 3.8+ 兜底**，双跑 **100% 逐字节等价**。 |
| **真实 CI 调用图追踪** | 不靠容易误报的字符串 grep，而是沿 `.github/workflows` → `Makefile` → `scripts/*.sh` → `package.json` → 工具二进制做字面调用图追踪，精准揪出**纸面门禁**与静默吞错。 |
| **诚实评分（未知恒为 0）** | 五维 0–100 Agent Readiness 评分（`L1`–`L5`）。未提供同提交验证证据或证据过期的项一律得 `0` 分——沉默永不等于通过。 |
| **符号级防置换棘轮** | 按 `(规则, 文件, 符号, 特征)` 锁定历史债务（脱离行号漂移）。修掉旧债 A 绝不能换取新增 B；新代码 100% 严格拦截，旧债渐进清零至 `{}`。 |
| **六步一键彻底改造** | 任意 Coding Agent 按 `Survey → Triage → Unify → Harden → Prove → Prune` 端到端闭环执行，每条新规则必须经过**故意写错自证拦截**才算交付。 |

---

## 30 秒一键安装

**方式一 · 标准 Agent Skills CLI（推荐）**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**方式二 · 零依赖通用脚本（自动识别本机所有 Agent）**

```sh
# 轻量零依赖版（开箱即用，Python 3.8+）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# 满血双引擎版（加装 30x 原生 Rust 二进制 garden-audit 到 ~/.local/bin）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

自动支持 **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`**（可选 `--all`、`--agent claude,cursor`、`--project`、`--uninstall`）。

安装后，对任意 Agent 说一句即可启动全仓改造：

```text
用 ai-native-garden 给这个仓库做体检，并按六步闭环彻底改造
```

或直接在终端只读体验体检：

```sh
garden-audit <repo-root>                             # 原生 Rust（10 万行 ~34ms）
python3 scripts/audit-slop.py <repo-root>            # 自动优先 Rust，未安装则回退 Python
```

---

## 一键六步闭环与改造前后

<p align="center">
  <img src="./assets/garden-loop-zh.svg" alt="一键六步改造闭环与改造前后量化对比" width="100%" />
</p>

---

## 倒置信任金字塔

<p align="center">
  <img src="./assets/trust-pyramid-zh.svg" alt="倒置信任金字塔：L1 写不出 → L2 编不过 → L3 测不过 → L4 仅兜底" width="100%" />
</p>

---

## 六法 · Six Engineering Laws

将**宋代极简美学**（删繁就简、留白、克制、素雅）、**工程洁癖**、**极致性能**与**海纳百川**落成可机器检验的六条铁律：

| 法则 | 机器强制不变量 | 验收红线 |
| :--- | :--- | :--- |
| **一 · 删繁就简**<br><sub>Singular Deep Primitive</sub> | 易错原语全仓只留唯一安全封装；按独立易变决策拆深模块，不拆浅层碎片。 | 裸调用 = `0` |
| **二 · 留白清净**<br><sub>Context Budget & Hygiene</sub> | 守住单文件 ≤ 800 行、目录 ≤ 20 文件、注释 ≤ 5%；符号级棘轮渐进清零。 | 棘轮 = `{}` |
| **三 · 克制入码**<br><sub>Code over Prose</sub> | 同错二犯必升 L1–L3，Error-Driven 报错自带修复路径；规则入码即删对应文档。 | 60 秒读完 |
| **四 · 器以载道**<br><sub>Single Blocking Gate</sub> | 本地、CI、发版走同一入口；成功静默、失败详尽；零 silent skip、零假配置。 | 纸面门禁 = `0` |
| **五 · 疾如风徐如林**<br><sub>Bounded & Measured Speed</sub> | 外部边界全设上限（输入/并发/重试/带取消超时）；热路径定预算并做差分等价。 | 越界必拒 |
| **六 · 素雅百川**<br><sub>Semantic Aesthetics & Core</sub> | UI 零魔数（语义令牌、明暗成对、克制留白）；方法论语言无关，一页适配新栈。 | 魔数 = `0` |

---

## 双引擎实测与技术栈矩阵

Apple Silicon 实测（400 个多语言文件 / ~10 万行：TS + Go + Python + Rust）：

| 实测场景 | 零依赖 Python | 原生 Rust（`garden-audit`） | 提速 | 等价性 |
| :--- | ---: | ---: | ---: | :---: |
| 本仓库自审 | `115.6 ms` | **`20.9 ms`** | **5.5×** | 100% 逐字节一致 |
| 400 文件（~10 万行）Monorepo | `1,036.3 ms` | **`34.2 ms`** | **30.3×** | 100% 逐字节一致 |

| 技术栈 / 模块 | 开箱即用护栏与深度手册 | 入口 |
| :--- | :--- | :--- |
| **方法论与架构性能** | 纠错决策树、Error-Driven 文案、深模块、TigerStyle 边界、差分等价、宋韵 UI 令牌 | [playbook](./references/playbook.md) · [arch-perf](./references/architecture-and-performance.md) |
| **评分与 CI 接入** | 五维 5×20 细则、L1–L5 累积证明门槛、`--baseline` 与 `--evidence` 契约 | [readiness-rubric](./references/readiness-rubric.md) |
| **Go + Vue 3 / TS** | Go 原生 `archguard` AST、零依赖 `lint-arch.mjs`、Golden Parity、DTO 漂移、隔离 E2E | [go-vue](./references/stacks/go-vue.md) |
| **TypeScript / React** | 严格 `tsconfig`、`oxlint`/`Biome`、禁危险 `useEffect`、特征切片 DAG、分包 gzip 预算 | [typescript-react](./references/stacks/typescript-react.md) |
| **Python** | `uv --frozen`、`ruff` + `pyright` strict、`import-linter`、禁 async 阻塞、`Hypothesis` | [python](./references/stacks/python.md) |
| **Rust** | Workspace crate DAG、`clippy` 生产禁 `unwrap`/`panic`、`cargo-deny`、`proptest`/`miri` | [rust](./references/stacks/rust.md) |
| **其他技术栈** | Java / Swift / C++ 等天然支持仓库级审计与六步改造；欢迎 PR 新增适配器（≤ 1 页） | [SKILL.md](./SKILL.md) |

---

## 思想源流 · Lineage

海纳百川，取百家工程之实，去一切门户之见：

- **核心启发**：Lauren Tan（[@poteto](https://github.com/poteto)）《All Code Is Slop (Except Mine)》（AI Engineer CODE Summit 2026）
- **全球工程共识**：OpenAI *Harness Engineering* · Anthropic & Boris Cherny *Effective Harnesses* · Mitchell Hashimoto *Engineer the Harness* · Stripe *Minions* · Factory.ai *Agent Readiness* · TigerBeetle *TigerStyle* · John Ousterhout *Deep Modules* · Kent Beck *Tidy First?* · Simon Willison & Armin Ronacher
- **三模型异构共创**：由 **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5** 协同架构、实现与交叉验证

## License

[MIT](./LICENSE)
