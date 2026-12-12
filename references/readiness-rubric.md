# 就绪评分 · Agent Readiness Rubric

> 分数只认证据。无证据的检查记为 `unknown`，`unknown` 得 0 分，并计入「未知潜力」。

## 1. 评分表 · 5 Capabilities × 20 pts = 100

每项能力 **4 条检查 × 5 分**。`pass` 得 5，`fail` 与 `unknown` 均得 0 —— **无部分分**。

### B · `boundaries` 架构边界（20）

| 检查 | 5 pts 判据 | 失败处方 |
|---|---|---|
| `single rule entry` | 仓库根仅 `AGENTS.md`，无 `repo.duplicate-rules` / `repo.bloated-agents`（symlink 指针自动放行） | 合并规则至单一 `AGENTS.md`（≤ 200 行）；多工具共存改用 symlink |
| `file and directory sizes` | 无 `repo.oversized`、`repo.flat-directory` | 拆巨型文件与扁平高密度目录 |
| `architecture guard` | 存在 `archguard` / `lint-arch` / `dependency-cruiser` / `importlinter` / `archunit` 之一 | 落一条可运行的架构守卫 |
| `repository hygiene` | 无 `repo.tracked-secret`、`repo.debt-marker` | 清密钥名与 `TODO/FIXME/HACK` |

### S · `setup` 环境可复现（20）

| 检查 | 5 pts 判据 | 失败处方 |
|---|---|---|
| `dependency setup` | 每个活跃 workspace 有 manifest + lockfile（或零第三方依赖） | 声明可复现依赖 |
| `unified command` | CI 调用的本地入口唯一，且为共享入口 | 从 CI 调本地 verify 入口 |
| `environment hygiene` | 无跟踪密钥；有 `.env` 则须有 `.env.example` | 取消跟踪密钥并补示例 |
| `build_ok`（证据） | 同 revision 证据文件 `build_ok: true` | 在目标 revision 上真实构建并留证 |

### T · `static` 静态约束（20）

| 检查 | 5 pts 判据 | 失败处方 |
|---|---|---|
| `configured linter` | 每个活跃 workspace 都有已识别 linter 配置 | 配置 workspace linter |
| `strict compiler` | `tsconfig` `strict:true`；`pyproject`/`mypy.ini`/`Cargo.toml` 严格项；`go.mod` 天然通过 | 开启严格编译/类型 |
| `blocking lint` | lint 路径在 CI 中断言可达且阻塞（非 `unknown`） | 把 linter 接入阻塞 CI |
| `escape hatches and regressions` | 无 `high` 严重级逃生舱，且无新增/恶化 | 修逃生舱与基线回退 |

### V · `verification` 可执行验证（20）

| 检查 | 5 pts 判据 | 失败处方 |
|---|---|---|
| `test sources` | 每个活跃 workspace 有对应语言的测试源码 | 补自动化测试 |
| `shared blocking tests` | 测试经**同一**本地入口在 CI 中阻塞运行 | 让测试走共享阻塞门禁 |
| `tests_ok`（证据） | 同 revision `tests_ok: true` | 在目标 revision 上真实跑测 |
| `negative_control_ok`（证据） | 同 revision `negative_control_ok: true` | 做负样本自证并留证 |

### R · `runtime` 运行态（20）

| 检查 | 5 pts 判据 | 失败处方 |
|---|---|---|
| `performance budget` | 存在预算守卫或 `budget.json` / `.size-limit.json` / `lighthouserc.json` | 声明性能预算 |
| `runtime harness` | 有 E2E / `playwright.config` / `fuzz_*` / race / 压测 Harness | 补运行态覆盖 |
| `hot paths` | 无 `hot-path` 严重级发现 | 处理热路径告警 |
| `runtime_perf_ok`（证据） | 同 revision `runtime_perf_ok: true` | 在目标 revision 上实测并留证 |

> `verified_score = Σ capability.verified`；`unknown_potential = 5 × unknown 检查数`。
> 报告同时输出两者 —— **未知潜力高说明分数被沉默拉低，而非仓库真好。**

---

## 2. 累积等级 · Cumulative Proof Gates

等级**只升不降序**：逐档校验 `total ≥ 阈值` **且** 该档前置条件成立；一旦断档即停。

| 达到 | 等级 | 必要条件 |
|---|---|---|
| 基线 | **L1 Inventoried** | 默认起点；清点完成 |
| ≥ 20 分 | **L2 Runnable** | `build_ok` 为真，或全部依赖为零第三方（stdlib） |
| ≥ 40 分 | **L3 Enforced** | 每个 workspace 的 lint 与 test 路径均 `reachable_blocking`，**且**无 `gate.paper-linter` |
| ≥ 60 分 | **L4 Verified** | `tests_ok` **且** `negative_control_ok` |
| ≥ 80 分 | **L5 Measured** | `runtime_perf_ok` |

关键推论：

| 情形 | 结果 |
|---|---|
| 90 分但无证据文件 | 停在 **L1**（档位断在 L2 前置） |
| 100 分但有纸面 linter | 停在 **L2** |
| 65 分 + 全套证据 | **L4**（分数够，runtime 证据缺则不升 L5） |
| 80 分 + 全套证据 | **L5** —— 满分非必要条件，证据才是 |

判据：**等级衡量"证明到哪一层"，分数衡量"覆盖多少面"。** 两者必须同时报出。

---

## 3. 证据契约 · Evidence JSON（`--evidence FILE`）

```json
{
  "revision": "0c58735",
  "artifacts": ["build", "tests", "negative-control", "perf"],
  "build_ok": true,
  "tests_ok": true,
  "negative_control_ok": true,
  "runtime_perf_ok": true
}
```

| 字段 | 类型 | 消费检查 | 缺失后果 |
|---|---|---|---|
| `revision` | string | **全部证据的准入键** | 证据整体作废 |
| `artifacts` | list 或 dict | 仅作证据留痕，回显进 `evidence` | 缺失按 `[]` 处理 |
| `build_ok` | bool | `setup.build_ok` | `unknown` → 0 分 |
| `tests_ok` | bool | `verification.tests_ok` | `unknown` → 0 分 |
| `negative_control_ok` | bool | `verification.negative_control_ok` | `unknown` → 0 分 |
| `runtime_perf_ok` | bool | `runtime.runtime_perf_ok` | `unknown` → 0 分 |

### 为什么 `unknown` 得 0

- 静态审计只能证明"配置存在"，**不能**证明"确实跑过"。把未证明当通过，正是纸面门禁的入口。
- 三态（`pass` / `fail` / `unknown`）迫使交付方动手取证；布尔两态会让"沉默"白拿分。
- 分数不奖励声明，只奖励可复核事实。**沉默 ≠ 通过。**

### 为什么陈旧 revision 被作废

| 情形 | 判定 |
|---|---|
| `revision` 长度 ≥ 7 且是当前 revision 的**前缀** | 采纳 |
| `revision` 短于 7 位、不匹配、或缺失 | **整份证据丢弃**，四项全部回落 `unknown` |
| 类型非法（非 dict、`revision` 非 str、证明项非 bool、`artifacts` 非 list/dict） | 抛错，**exit 2** |

注意：陈旧证据**不**报错 —— 它安静地得 0 分。这是刻意的：沉默比误报更安全，也不给"改完复用旧绿报告"留后门。
`evidence` 字符串会回显 `Run at <revision 前 12 位>: {"artifacts": ...}`，可审计。

---

## 4. CLI 用法 · Usage

```sh
python3 scripts/audit-slop.py <repo-root>                                  # Markdown 审计报告
python3 scripts/audit-slop.py <repo-root> --format json|sarif              # JSON / SARIF 2.1.0
python3 scripts/audit-slop.py <repo-root> --brief --budget-bytes 2048      # SessionStart 极速双地图
python3 scripts/audit-slop.py <repo-root> --snapshot > .garden-hot.json    # 生成 <=16 KiB 热快照
python3 scripts/audit-slop.py --brief --from .garden-hot.json              # 超大仓零遍历 <5ms 快路径
python3 scripts/audit-slop.py <repo-root> --diff --base main --head HEAD   # PR 符号影响面 + #NNN 编号
python3 scripts/audit-slop.py <repo-root> --debt --as-of 2026-12-01 --check # 统一 Ratchet + 捷径账本
python3 scripts/audit-slop.py <repo-root> --prose --prose-budget-bytes 16384 --check # Agent 文本字节盘点与预算门禁
python3 scripts/audit-slop.py <repo-root> --capture-evidence --receipt r.json # 收据转 --evidence JSON
python3 scripts/audit-slop.py <repo-root> --write-baseline .garden-baseline.json
python3 scripts/audit-slop.py <repo-root> --baseline .garden-baseline.json --check
```

| 参数 | 作用 | 关键约束 |
|---|---|---|
| `--limit N` | 巨型文件行阈值，默认 `800` | `N < 1` → exit 2 |
| `--format md\|json\|sarif` | 输出格式，默认 `md` | `sarif` 仅支持审计模式；JSON 键排序、UTF-8、末尾 LF |
| `--brief` / `--snapshot` / `--from FILE` | 会话简报与热快照快路径 | `--budget-bytes >= 256`（默认 `2048`）；`--from` 跳过全仓扫描 |
| `--diff` / `--base` / `--changed-files0` | 变更符号调用方与测试影响面 | 稳定 `#NNN` 编号；动态分派诚实标 `not_checked` |
| `--debt` / `--as-of YYYY-MM-DD` | 统一 Ratchet + `garden:shortcut:` 账本 | 无 `--as-of` 不读系统时间；`no-trigger`/`trigger-met` 触发 `--check` |
| `--prose` / `--prose-budget-bytes N` | 盘点规则/技能/规范文件精确字节数 | `N >= 1`；`duplicate-rule`、`bloated-agents` 或超预算触发 `--check` |
| `--capture-evidence --receipt FILE` | 可信收据转 `--evidence` JSON | 只转化不执行命令；错 revision 或 `tree_dirty` 不授证 |
| `--baseline FILE` / `--write-baseline FILE` | 对比/写入符号级基线（兼容 `2.0`/`2.1`） | 原子写入（临时文件 + `os.replace`） |
| `--check` | 退出码门禁（0 通过 / 1 阻断 / 2 用法错） | 无基线时阻断 `gate.paper-linter` 与 `ledger.no-trigger` |

### 退出码（精确语义）

| code | 触发条件 |
|---|---|
| **0** | 未加 `--check`；或加了 `--check` 但无新增/恶化 |
| **1** | 加了 `--check` 且（有基线时 `new` 或 `worsened` 非空；无基线时存在 `gate.paper-linter`） |
| **2** | 路径不可读、`--limit < 1`、基线/证据 schema 非法、IO 错误、递归过深 |

> 两个易踩坑：① 忘记 `--check` 拿不到失败码，CI 会静默放行；② **无基线时 `--check` 只拦纸面门禁**，不拦分数与发现项 —— 要拦回退必须先有基线。

### 基线文件结构（schema 2.0）

```json
{
  "schema_version": "2.0",
  "entries": [
    { "rule": "repo.oversized", "workspace": ".", "rel_path": "src/a.ts",
      "symbol": "a.ts", "normalized_token": "a", "count": 3 }
  ]
}
```

- 键 = `(rule, workspace, rel_path, symbol, normalized_token)` 五元组 —— **符号级**，不是目录通配。
- `count` 必须为正整数；键重复或类型错 → exit 2。
- 对比产出四态：`new` / `worsened` / `unchanged` / `resolved`。**只有前两者阻断。**

---

## 5. CI 配方

```yaml
- name: Garden audit
  run: |
    python3 scripts/audit-slop.py . \
      --format json \
      --evidence .garden-evidence.json \
      --baseline .garden-baseline.json \
      --check
```

| 做法 | 要求 |
|---|---|
| 门槛固定 | 分支保护只认退出码，不认 PR 评论 |
| 证据先产 | `build_ok` / `tests_ok` 由同一 job 前序步骤真实产出后写入，`revision` 用当前 commit 短 SHA |
| 基线受审 | `--write-baseline` 由显式 PR 触发，人工 review 条目增减 |
| 成功静默 | 全绿不刷日志；失败打印完整 JSON 与 Top 发现 |
| 本地同源 | 开发机跑同一条命令（`scripts/verify.sh` 已含 `--check`；大仓可分 `--affected` 与 `--full` 模式，详见 [large-repos.md](./large-repos.md)） |
