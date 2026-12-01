# Stack · Go + Vue 3 / TypeScript / MySQL / Playwright

> 后端约束写进 `go test`，前端约束写进零依赖 AST 脚本。配置文件躺在仓库里不跑，等于不存在。

## 0. 目录与边界基线

| 层 | 路径 | 允许依赖 | 硬禁 |
|---|---|---|---|
| `domain` | `internal/domain` | 仅 stdlib | SQL / HTTP / 框架 |
| `app` | `internal/app` | `domain` + `store` 接口 | 反向依赖 `api` |
| `api` | `internal/api` | `app`、`domain` | `database/sql`、直触 `Service.DB` |
| `store` | `internal/store` | `domain`、`database/sql` | 被 `domain` 引用 |
| `cmd` | `cmd/*` | `api` 装配 | 业务逻辑 |

---

## 1. 后端 · Go 原生 `archguard` AST 测试

**拒绝纸面 `.golangci.yml`。** 核心约束写进 `server/internal/archguard/*_test.go` —— 随 `go test ./...` 零配置必跑。

### 1.1 全仓扫描（`internal/` + `cmd/`）

| 规则 | 阈值 | 例外 |
|---|---|---|
| 单文件行数 | ≤ 850（默认） | 存量走符号级棘轮；单变化轴深模块/生成代码禁机械拆分 |
| 注释占比 | ≤ 5% | GoDoc 公共 API 注释除外 |
| `TODO` / `FIXME` / `HACK` | = 0 | — |
| 包发现方式 | `go list ./internal/...` 动态发现 | **禁手写固定包名单**（否则新包永久逃逸） |

### 1.2 分层与穿透（depguard + no-api-db-bypass）

| 守卫 | 断言 |
|---|---|
| `depguard` | `domain` 纯函数：零内部包 / 零 `database/sql` / 零 HTTP |
| `no-api-db-bypass` | `api` 层禁 `database/sql`，禁直接访问 `Service.DB` 字段 |
| `no-reverse-dependency` | `app` 不得 import `api` |

### 1.3 资源零泄漏（按查询/请求计数）

| 守卫 | 机制 | 真实事故 |
|---|---|---|
| `sqlclosecheck` | 函数内每次 `Query`/`QueryContext` 必须匹配**同次数** `Close()` | 同函数变量重用导致漏关 |
| `rowserrcheck` | 每次 `Query` 必须匹配**同次数** `rows.Err()` 检查 | 遍历中途错误被吞 |
| `http-body-close` | 每次 `Do`/`Get`/`Post`/`Head` 的 `resp` 若未作为返回值交出，必须在本函数内 `resp.Body.Close()` | 连接泄漏、池耗尽 |

计数而非"存在性"检查 —— 只查"有没有 Close"会放过第二个 Query。

### 1.4 零静默吞错

| 守卫 | 禁止 |
|---|---|
| `no-unchecked-scan-or-unmarshal` | 裸调用 `rows.Scan` / `json.Unmarshal` / `.Decode` / `.Commit` |
| `no-risky-discard` | `_ =` 丢弃 `Commit` / `Unmarshal` / `Decode` / `Scan` / `Exec` 的 error |

### 1.5 DDL Parity 守卫

离线脚本（`provision` / `init.sql`）若含兜底 `CREATE TABLE IF NOT EXISTS`：用测试解析 `migrations/*.sql`，断言列与索引与最新迁移 **100% 一致**。

```go
func TestProvisionSessionsDDLParity(t *testing.T) { /* 解析 migrations → 对比脚本 */ }
```

### 1.6 竞态与安全

| 门禁 | 覆盖范围 |
|---|---|
| `go test -race ./...` | 至少覆盖含互斥锁 / 缓存 / 流式并发的 `app`、`service` 包 |
| `-race` 全仓开关 | `--full` 模式跑全仓 `go test -race` |
| `govulncheck ./...` | 常态化，进 CI |

---

## 2. 前端 · 零依赖 `lint-arch.mjs`（`typescript` AST）

### 2.1 禁止清单

| 保护目标 | 规则 | Error-Driven 报错方向 |
|---|---|---|
| 易错原生异步加载 | 禁 `defineAsyncComponent`（仅 `versionGuard.ts` 豁免） | 改用 `safeAsyncComponent(...)`：发版后旧 chunk 404 可暂存草稿自愈刷新 |
| 绕过统一 API 客户端 | 禁业务代码直调 `fetch(`（仅 `api/client.ts`、`api/ai.ts` 豁免） | 经 `@/api` 发起请求以统一鉴权/超时/401 |
| 视图网状耦合 | 禁 `src/views/<A>/*` 导入 `../<B>/*` | 共享逻辑下沉 `src/shared/` 或 `src/ui/` |
| TS 逃生舱 | 禁 `as any`、`as never`、`as unknown as T`、`@ts-ignore`、`@ts-expect-error` | 补泛型约束或类型守卫 |
| `z-index` 魔数 | 禁 CSS `z-index >= 50`（仅 `tokens.css` 豁免）及数字 `:z-index` prop | 用 `--z-modal` / `--z-modal-nested` / `--z-popover` |
| 深色 `--ink` 失配 | 同规则块内 `background: var(--ink)` + `#fff`/`white`/`var(--bg)`/`var(--text-on-accent)` | 改用 `color: var(--text-on-ink)` |
| 未净化 HTML / 脏离开 | `v-html` 必经 sanitizer；`beforeunload` 必配 `registerDirtyCheck` | XSS 净化 + 版本热更前脏数据保护 |
| 巨型 scoped CSS 复用 | 禁子组件共享巨型 scoped CSS（`no-shared-huge-scoped-css`） | 抽 `ui/` 原子组件 |
| 全局后代污染 | `no-scoped-global-descendant`（禁 scoped 块内写 `html.lite` 等全局后代） | 全局态进 `tokens.css` 或根级类 |
| 抽屉硬切 | `drawer-collapse-requires-motion` | 保留过渡，尊重 `prefers-reduced-motion` |
| O(N²) 与包体积 | 禁循环内 `lines.filter` / `new Map([...])`；清零孤儿 `.vue`；分包 gzip 预算 | `indexLinesByOrg`、原地写入、`safeAsyncComponent` 拆分 |
| 文件与副作用膨胀 | 单文件 ≤ 800 行（默认）、≤ 4 `watch`、实现注释 ≤ 5% | 按独立变化轴拆 composable / subcomponent（单轴优先内部提函数）；用 `computed` 或事件替代 `watch` |

### 2.2 `tsconfig.json`

```json
{
  "compilerOptions": {
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "noImplicitReturns": true,
    "noUncheckedIndexedAccess": true
  }
}
```

### 2.3 体积预算

```text
check-bundle-budget.mjs
  ├─ 入口 chunk gzip ≤ 预算
  ├─ 每个异步分包 gzip ≤ 预算
  └─ 超限 → 非 0 退出 + 打印超限分片与建议拆分点
```

---

## 3. 跨端单一真源 · Golden Parity + DTO 漂移

### 3.1 业务算法 Golden Parity

当同一规则必须前后端各写一份（实时交互所需），**绝不靠人工同步**：

1. 仓库根 `testdata/parity/<feature>.json`：覆盖全部边界（`null` / 空 / 极值 / 异常态）的输入与期望输出。
2. Go 单测读该 JSON 跑后端实现，全字段断言。
3. Vitest 读同一 JSON 跑前端实现，全字段断言。
4. 任一端改公式未同步 → 门禁 1 秒内必红。

| 要点 | 要求 |
|---|---|
| 单一 fixture | 前后端读同一个文件，禁各自维护期望值 |
| 全字段比较 | 逐字段断言，禁抽样 |
| 边界覆盖 | 空、极值、异常态缺失即视为无效 fixture |

### 3.2 API DTO 契约漂移门禁

- `tygo`（Go struct → TS interface）或 OpenAPI 生成 `web/src/api.generated.ts`。
- 门禁内重新生成后 `git diff --exit-code web/src/api.generated.ts`，有漂移即阻断。

---

## 4. 高频隐藏 Bug → 门禁速查

| 隐藏 Bug | L1/L2 静态拦截 | L3 运行/构建门禁 |
|---|---|---|
| 嵌套弹窗遮挡 | `tokens.css` 语义 `--z-*` + `z-index-token-only` | — |
| 深色浅字浅底 | `--text-on-ink` + `no-dark-mode-ink-mismatch` | — |
| `html.lite` 白屏 / 抽屉硬切 | `no-scoped-global-descendant` + `drawer-collapse-requires-motion` | 构建产物禁裸 `html.lite` + Playwright 抽屉测试 |
| 条件弹窗拖垮首屏 | `no-shared-huge-scoped-css` + `safeAsyncComponent` | `check-bundle-budget.mjs` |
| `Body.Close` / 多次 `Query` 漏关 | Go `archguard` 按变量计数 | CI + `--full` 全仓 `-race` |
| 兜底建表缺历史列 | 解析 `migrations/*.sql` | `TestProvisionSessionsDDLParity` |

---

## 5. 统一门禁 · Single Entry

本地快检、GitHub CI、发版脚本**调用同一个入口**（如 `scripts/verify.sh`）。

| 原则 | 做法 |
|---|---|
| 禁测试白名单 | 默认全量包；超长压测用原生 `if testing.Short() { t.Skip() }` 隔离 |
| 强制集成测试 | 始终注入 `CI=true`；缺测试库直接报错退出 |
| 常态化安全 | 全量门禁 + CI 必跑 `go test -race` 与 `govulncheck ./...` |
| 动态包发现 | `go list ./internal/...`，不用固定清单 |
| 迁移检查含工作区 | `git diff` 必须含未提交/未跟踪迁移，不止 `TAG..HEAD` |

---

## 6. 生产红线 · Gate 1 / Gate 2

### Gate 1 · 仓库洁净

- Git 禁跟踪 `.env`、密钥、数据快照、压缩包、多余规则副本。
- 生产高危开关双重锁定（代码开关 + 部署变量，两处独立）。

### Gate 2 · 迁移只扩不缩

对照上一正式 Tag：

| 禁止 | 允许 |
|---|---|
| 修改旧迁移文件 | 新增迁移文件 |
| `DROP` / `RENAME` / `TRUNCATE` | `ADD COLUMN`（可空或带默认） |
| `MODIFY` / `CHANGE COLUMN`（破坏性改型） | 新增索引 |

目的：保证单换代码即可秒级回滚，无需回滚 schema。

---

## 7. 一键隔离 E2E

单命令脚本自动完成：

```text
分配空闲端口 → 创建独立测试 schema → 启后端 → 启前端 → 跑 Playwright
  → 失败输出 trace / 截图路径
  → trap 自动回收进程与临时 schema
```

| 要求 | 理由 |
|---|---|
| 零人工步骤 | Agent 改完 UI 后可独立自证 |
| 端口与 schema 动态 | 并行与本地重复执行不冲突 |
| `trap` 回收 | 不留僵尸进程、不污染下次运行 |
| 失败给 trace | 失败可诊断，而非只报"超时" |
