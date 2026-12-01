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
compatibility: Requires Python 3.8+ for scripts/audit-slop.py (zero external dependencies).
metadata:
  author: luvio-arlan
  version: "3.0.0"
---

# ai-native-garden · AI 时代的代码库园艺

> **Your codebase is the prompt.** 代码库，是 Agent 唯一认真读的 Prompt。
> 删一行文档，加一道门禁；让错误**写不出、编不过、测不过**。**少即是信。**

## 1. 六法 · Six Engineering Laws

| 法则 | 原则 | 机器强制手段 | 验收指标 |
|---|---|---|---|
| **一 · 删繁就简** | **Singular Deep Primitive** | 易错原语全仓只留唯一安全封装；按独立变化决策拆深模块，不拆浅层碎片 | 裸调用 = 0 |
| **二 · 留白清净** | **Context Budget & Hygiene** | 守上下文预算（单文件 ≤ 800 行、目录 ≤ 20 文件、注释 ≤ 5%）；清死代码，棘轮归 `{}` | 棘轮 = `{}` |
| **三 · 克制入码** | **Code over Prose** | 同错二犯必升 L1–L3；Error-Driven 报错自带修复路径；规则入码即删对应文档 | `AGENTS.md` 60 秒读完 |
| **四 · 器以载道** | **Single Blocking Gate** | 本地、CI、发版共用唯一入口；成功静默、失败详尽；零 silent skip、零纸面门禁 | Paper Linter = 0 |
| **五 · 疾如风徐如林** | **Bounded & Measured Speed** | 外部边界全设上限（输入/并发/重试/带取消超时）；热路径设查询/分配/体积预算并双跑等价 | 越界必拒，预算必检 |
| **六 · 素雅百川** | **Semantic Aesthetics & Polyglot** | UI 零魔数（语义令牌、明暗成对、克制留白）；方法论语言无关，兼容并包，一页适配新栈 | 魔数 = 0，新栈 ≤ 1 页 |

## 2. 信任金字塔（由底向上，禁止跳级堆文档）

1. **L1 · 架构与 API 边界（写不出）**：收窄导出面、单向依赖 DAG、深模块藏复杂度、外部边界有界。
2. **L2 · 静态分析与严格类型（编不过）**：原生 AST 守卫 / 极速 Linter / 严格类型，报错写明「为何禁 + 改用何处」。
3. **L3 · 确定性验证与运行闭环（测不过）**：统一门禁、零 skip、Golden Parity / 契约漂移 / 差分等价 / 隔离 E2E。
4. **L4 · 极简规则入口（仅兜底）**：全仓唯一 `AGENTS.md` 作为地图与门禁索引，绝不复制多份规则副本。

## 3. 一键彻底改造协议（One-Shot 6-Phase Loop）

对**任意技术栈、任意规模仓库**按序执行；未达退出条件不得进入下一阶段：

1. **Survey · 量化体检**
   - 运行本 Skill 目录自带零依赖审计脚本（自动优先调用本机 `garden-audit` Rust 极速引擎，未安装时无缝回退零依赖 Python；先定位本 `SKILL.md` 同级 `scripts/audit-slop.py`）：
     ```sh
     python3 "<skill-dir>/scripts/audit-slop.py" "<repo-root>" --format md
     ```
   - 如需建立防回退基线，加 `--write-baseline .garden-baseline.json`（只读审计不执行目标代码）。
   - **退出条件**：获得五维 Readiness 评分（L1–L5）、瓶颈维度、Paper Linter 与高危热区清单。
2. **Triage · 杠杆定级**
   - 选出最高杠杆缺陷，按「瓶颈能力 → 对应法则 → L1→L4 层级 → ROI」排定 P0 / P1 / P2；严禁先写文档。
   - **退出条件**：明确本次落地的最小高价值闭环清单（每项绑定可验证指标）。
3. **Unify · 统一门禁**
   - 建立本地与 CI 共用的唯一阻塞门禁脚本（如 `scripts/verify.sh`）；所有纸面门禁要么真接入阻塞执行，要么删除。
   - 清理 `continue-on-error`、`|| true`、手工测试白名单与静默 skip。
   - **退出条件**：单一门禁全绿、零 skip、Paper Linter = 0。
4. **Harden · 硬约束入码**
   - 按技术栈读取对应适配器，落地 L1 封装 / 依赖边界与 L2 静态规则（含 Error-Driven 报错文案）。
   - 存量债务用符号级 Ratchet 锁基线只降不升；性能改造必立确定性预算并跑差分等价测试。
   - **退出条件（负样本自证）**：故意构造违规代码，确认门禁以预期报错文案拦截，随后还原。
5. **Prove · 运行态闭环**
   - 补齐跨端 Golden Parity / DTO 契约漂移检查、边界/并发测试（`-race`/property-based）及隔离一键 E2E。
   - 产出同 revision 验证证据，确认 Agent 能在干净环境中自主复现并证明通过。
   - **退出条件**：全量门禁与运行态验证全绿。
6. **Prune · 修剪留白**
   - 凡已被 L1–L3 拦截的条款，立即从 `AGENTS.md` 删除；下调或清空棘轮至 `{}`；删死代码与多余规则副本。
   - 重新运行 `audit-slop.py` 对照初始基线，确认 `git status` 洁净无敏感/临时文件。
   - **退出条件**：Readiness 评分与关键指标全面改善，无新增债务。

## 4. 按需深读路由（Progressive Disclosure）

仅在需要对应细节时读取本 Skill 同级 `references/`：

- 决策树、报错文案、棘轮清零与 `AGENTS.md` 瘦身 → [references/playbook.md](./references/playbook.md)
- 深模块、TigerStyle 有界设计、极致性能预算与宋韵 UI 令牌 → [references/architecture-and-performance.md](./references/architecture-and-performance.md)
- 五维 0–100 评分细则、L1–L5 门槛与 CI 证据规范 → [references/readiness-rubric.md](./references/readiness-rubric.md)
- 技术栈硬约束适配器：
  - Go + Vue 3 / TS + MySQL + Playwright → [references/stacks/go-vue.md](./references/stacks/go-vue.md)
  - TypeScript / React / Next.js / Node → [references/stacks/typescript-react.md](./references/stacks/typescript-react.md)
  - Python (`ruff` / `pyright` / `pytest` / `asyncio`) → [references/stacks/python.md](./references/stacks/python.md)
  - Rust (`clippy` / `cargo-deny` / `proptest`) → [references/stacks/rust.md](./references/stacks/rust.md)
  - 其他栈（Java / Swift / C++ 等）：沿用六法与统一门禁模板，以该栈原生编译器 + AST/Lint 落 L1–L3。

## 5. 不可妥协红线 & 交付验收

- **严禁以文档代门禁**：同错出现第二次，必须落入 L1/L2/L3。
- **严禁纸面门禁与静默降级**：未接 CI 的配置视为不存在；缺依赖或失败必须显式报错。
- **严禁无证交付**：无「负样本拦截记录 + 唯一门禁全绿 + Before/After 指标表」不算完成。
- **严禁脏交付与破坏性迁移**：不提交密钥/快照/临时脚本/多余规则副本；数据库迁移只扩不缩。
