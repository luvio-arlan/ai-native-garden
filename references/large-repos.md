# 大型仓库与 Monorepo 渐进落地协议 · Large Repos & Monorepos

> 原则：**先冻存量、只卡增量、单切片推进、同入口分层。** 绝不在活跃大仓里搞“全仓一键大重构”。

## 1. 何时启用大仓模式 · Scale Classification

命中任一条件，即自动切入**大仓渐进模式**（禁止 One-Shot 全仓改造）：

| 信号 | 中小 / 新仓模式 | 大仓 / Monorepo 渐进模式 |
|---|---|---|
| 活跃 workspace 数 | `≤ 1` | `> 1`（多服务 / 多包 / 多端） |
| 生产代码规模 | `< 50k LOC` | `≥ 50k LOC` |
| 团队协作密度 | 单人或小团队 | 多小组并行提 PR，主干高频合入 |
| 全量测试/构建耗时 | `< 2 min` | `≥ 2 min`（PR 无法全量阻塞） |

---

## 2. 大仓五条不可逾越护栏 · Five Guardrails

### 2.1 先冻后治（Baseline Mandatory）
- 在修改任何 lint、CI、代码之前，**必须**先落库符号级基线：
  ```sh
  python3 "<skill-dir>/scripts/audit-slop.py" . --write-baseline .garden-baseline.json
  ```
- 存量旧债由基线冻结；CI 通过 `--baseline .garden-baseline.json --check` **只阻断 `new` 与 `worsened`**，确保零误伤其他团队正在进行的 PR。

### 2.2 单切片爆炸半径上限（Scoped Vertical Rollout）
- 每个 PR 只治理 **1 个试点 workspace 或 1 条垂直业务切片**（如 `services/billing`），绝不跨团队顺手改造无关目录。
- **Tidy First 铁律**：结构改造（拆 God Object / 改目录）与业务行为改动严格分 PR；单次结构 PR 触碰文件控制在可审阅边界内（建议 `≤ 20` 个文件），不破坏整仓 `git blame`。
- 存量文件中的超长模块仅在**需要修改该文件且确认存在多个独立变化轴**时才拆分，遵循 Law 1（深模块优先于行数）。

### 2.3 同入口分层门禁（Single Entry, Tiered Scope）
大仓不能在每个 PR 上跑 30 分钟全量 E2E，也不能因此分裂出两套互不一致的本地/CI 脚本。**解法：同一入口，不同范围参数。**

```sh
# 同一入口 scripts/verify.sh，按参数切换范围（本地与 CI 共用）
sh scripts/verify.sh --affected   # PR / 本地快检：仅受影响 workspace + diff 级 lint/单测 + audit --check
sh scripts/verify.sh --full       # Merge Queue / Nightly / Release：全仓 lint + 全量测试(-race) + 集成/E2E
```

| 生态 | `--affected` 典型实现 | `--full` 典型实现 |
|---|---|---|
| JS/TS Monorepo | `turbo run lint test --affected` / `nx affected -t lint,test` | `turbo run lint test` |
| Go 多模块 | 按 `git diff` 定位变更 module 跑 `go test ./...` | 全仓 `go test -race ./...` + `govulncheck` |
| Rust Workspace | `cargo test -p <changed-crates>` + `clippy` | `cargo clippy/test --workspace --all-targets` |
| Python 多包 | `ruff check <changed>` + `pytest <affected-pkg>` | 全仓 `ruff` + `pyright` + `pytest` |

> 审计器说明：`audit-slop.py` 会遍历 `.github/workflows/*.yml` 中的全部工作流；只要 Merge Queue / Main / Nightly 工作流通过同一共享入口运行 `--full` 全量阻断检查，仓库即可同时享有 **PR 秒级反馈** 与 **L3–L5 完整证明**。

### 2.4 多工具共存不破协（Single Source + Symlink）
大团队常同时存在 Claude Code、Cursor、Codex 等多工具用户，**禁止粗暴删除队友依赖的配置文件**：
- 根目录 `AGENTS.md` 为唯一真源（`≤ 200` 行，60 秒读完）。
- 如需兼容其他工具，改用**符号链接**指向真源（`ln -s AGENTS.md CLAUDE.md` / `ln -s AGENTS.md .cursorrules`）。
- `audit-slop.py`（Python 与 Rust 双引擎）自动跳过符号链接，不会误报 `repo.duplicate-rules`。

### 2.5 显式豁免与边界（No Blind Dogma）
| 对象 | 处理方式 |
|---|---|
| `vendor/`、`third_party/`、`generated/`、`*.pb.*`、`*.generated.*`、`.turbo/`、`.nx/`、`bazel-out/` | 审计器自动跳过或归类为非 prod，不计入生产指标 |
| 公共 API 文档注释（Rust/Swift `///`、`//!`、JSDoc/Javadoc `/** ... */`、Python docstring） | 自动不计入 5% 注释占比（但其中的 `TODO/FIXME` 仍拦截） |
| 单变化轴深模块（状态机、协议表、解析器内核） | 受 Law 1 保护，禁止仅因超过 800 行做机械切片；必要时调 `--limit` 或符号级基线留档 |

---

## 3. 存量 Paper Linter 安全转正四步法

大仓里常见的 `continue-on-error: true` 或闲置 linter，**禁止直接删掉 `continue-on-error` 硬切全仓阻断**，必须按四步无痛转正：

1. **量化存量**：离线跑一次该 linter，确认违规集中在哪些存量文件/符号。
2. **冻结存量**：用工具原生基线（如 `golangci-lint --new-from-rev`、`eslint` 存量棘轮、`audit-slop --write-baseline`）锁住历史违规。
3. **增量阻断**：删除 `continue-on-error`，仅对新增/变更文件或基线外回归启用硬阻断，并做一次**负样本自证**。
4. **有机清债**：采用童子军原则——只在实际触及某老文件时顺手压低它的棘轮值。

---

## 4. 大仓多 PR 演进路线 · Multi-PR Sequence

```text
PR 1 · 零侵入建基线
  └─ 落库 .garden-baseline.json + CI 接入 audit-slop --baseline --check（只拦回归，0 业务改动）

PR 2 · 统一分层门禁入口
  └─ 建立 scripts/verify.sh（--affected / --full）+ 接管 1 个试点 workspace 的 Paper Linter

PR 3 · 试点切片硬化（L1–L3）
  └─ 在试点 workspace 补 DAG/边界守卫、负样本自证、Parity/并发测试，删掉已入码的 AGENTS.md 条文

PR 4..N · 逐包复制与棘轮收缩
  └─ 团队按季度或业务迭代把试点模板复制到其他 workspace，逐步下调基线计数
```

---

## 5. AI 在大仓中的六条禁令 · Agent Anti-Patterns

- ❌ 未先执行 `--write-baseline` 就改动 CI 门禁或开启新 lint 规则。
- ❌ 在全仓执行 `eslint --fix .` / `ruff check --fix .` 等跨团队批量格式化。
- ❌ 仅因“超过 800 行”跨包机械拆分未被本次任务触及的老文件。
- ❌ 未经团队确认直接删除非符号链接的 `CLAUDE.md` / `.cursorrules`。
- ❌ 把原本秒级/分钟级的 PR affected CI 改成 30 分钟全量 E2E 阻塞。
- ❌ 在同一个 PR 里同时混入结构重构、门禁改造与业务功能变更。
