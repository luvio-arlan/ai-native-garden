# ai-native-garden

中文 · [English](./README.en.md)

> **Your codebase is the prompt.** 代码库，是 Agent 唯一认真读的 Prompt。

AI 让写代码趋近免费，验证与架构成了全部成本。
别再往文档里堆规矩——让错误**写不出、编不过、测不过**。
删一行文档，加一道门禁。**少即是信，凡入库者，皆应精品。**

---

## 30 秒一键安装

**方式一 · 标准 Agent Skills CLI（推荐）**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**方式二 · 零依赖通用脚本（自动识别本机所有 Agent）**

```sh
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh
```

支持 **Antigravity · Claude Code · Codex · Cursor · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`**（可追加 `--all`、`--agent claude,cursor`、`--project` 或 `--uninstall`）。

安装后，对任意 Coding Agent 说一句即可启动全仓改造：

```text
用 ai-native-garden 给这个仓库做体检，并按六步闭环彻底改造
```

或直接零依赖体验静态审计（Python 3.8+，只读不写盘）：

```sh
python3 scripts/audit-slop.py <repo-root>            # Markdown 体检报告
python3 scripts/audit-slop.py <repo-root> --format json
```

---

## 改造前后 · Before → After

```text
Paper Linters    3 ──▶ 0        # 配置存在却从未被 CI 阻塞调用的空壳归零
God Files       12 ──▶ 0        # 按独立变化决策重拆深模块，消除上下文污染
逃生舱 / 裸调用  47 ──▶ 0        # as any / _ = Exec / unwrap / 魔数 z-index 清零
AGENTS.md      240 ──▶ 38 行    # 已入机检的说教全删，60 秒读完且零副本漂移
Readiness       L1 ──▶ L4 / L5  # 五维 0–100 诚信评分，沉默与未知永不得分
```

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

## 倒置信任金字塔 · Trust Pyramid

```text
L1  架构与 API 边界       ──▶  错误「写不出」   收窄导出面 · 深模块 · 有界执行
L2  静态分析与严格类型    ──▶  错误「编不过」   AST 守卫 · 极速 Lint · 严类型
L3  确定性验证与运行态    ──▶  错误「测不过」   单一门禁 · 契约对账 · 隔离 E2E
L4  极简规则入口          ──▶  仅兜底地图       唯一 AGENTS.md（≤ 60 秒读完）
```

> 铁律：**同错二犯必入机检，同错三犯必拆 API。** 无负样本拦截证明的规则不算交付。

---

## 六步一键改造闭环

`Survey 量化体检` → `Triage 杠杆定级` → `Unify 统一门禁` → `Harden 硬约束入码` → `Prove 运行态自证` → `Prune 修剪留白`

每一步均设硬性退出条件：先拿证据，再定杠杆，再造门禁，故意写错验证拦截，最后删多余文档、清棘轮基线。

---

## 多语言引擎与适配器矩阵

| 维度 | 能力范围 | 深度参考 |
|---|---|---|
| **零依赖审计引擎** | `scripts/audit-slop.py`：调用图追踪真/假门禁、字符串脱敏词法、Python AST 复杂度、符号级防置换棘轮（`--baseline`/`--check`）、五维 0–100 诚信评分（`--evidence`） | [readiness-rubric.md](./references/readiness-rubric.md) |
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
