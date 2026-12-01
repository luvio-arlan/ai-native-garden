# 架构与性能 · Architecture & Performance

> 深模块藏复杂度，有界系统拒灾难，预算可测才算快，令牌不二才叫雅。

## 1. 深模块 · Deep Modules (Ousterhout)

| 形态 | 接口 | 实现 | 判定 |
|---|---|---|---|
| **深模块 Deep** | 窄、稳定、概念少 | 厚，藏复杂度于内 | ✅ 目标 |
| **浅封装 Shallow** | 与实现同宽（几乎透传） | 薄 | ❌ 拆了没收益 |
| **God Object** | 宽、易变 | 厚但泄漏 | ❌ 拆分对象 |

### 拆分判据：按**独立易变决策**切，不按行数切

一个问题：*这两块会因不同的原因、在不同的时间、被不同的人改动吗？*

| 信号 | 结论 |
|---|---|
| 两处逻辑共享同一变化原因 | 不拆（拆了要双改） |
| 两处逻辑因业务/协议/渲染各自演进 | 拆（独立变化轴） |
| 文件超阈值但只有一条变化轴 | 不拆，做内部提函数（`private`） |
| 只是"行数太多不好看" | 禁止拆分 —— 机械切片产出浅层碎片 |

**Pull complexity downward.** 复杂度只能从调用方向实现方下沉：调用方看到窄接口，脏活（重试、缓存、校验、错误归一、超时）全部留在模块内。禁止把复杂度上推成「调用前请先记得…」。

### 深模块的三个验收指标

1. **调用方不需要知道内部结构** —— 导出面 ≤ 一个主类型 + 一两个构造函数。
2. **删掉这层，调用方变复杂** —— 否则它是中转站，删。
3. **只在模块内出现的错误类型** —— 内部异常归一化，不向调用方泄漏实现细节。

---

## 2. 有界工程 · TigerStyle Bounds

**每个外部边界都必须有显式上限。** 无界 = 把 OOM/雪崩写进设计。

| 边界 | 必设上限 | 反模式 |
|---|---|---|
| 输入 | 请求体字节数、字段长度、数组元素数、文件大小、分页 `limit` 硬顶 | `limit` 直接来自 query |
| 并发 | 工作协程/连接池/队列最大并发、每租户配额 | `go func()` 无限制 |
| 重试 | 最大次数 + 指数退避 + 抖动 + 总时长上限 | `for { retry }` |
| 超时 | **带取消**（`context` / `AbortSignal` / `time.AfterFunc`），且贯穿到子调用 | 只设超时不管退出 |
| 资源 | 打开游标数、事务数、临时文件数、内存高水位 | 依赖 GC 兜底 |
| 数值 | 整数溢出、除数零、百分比范围、时间窗口 | 相信上游已校验 |

### 三条纪律

1. **Validate untrusted input** —— 边界处一次性校验，进内部后视为可信。
2. **Assert internal invariants** —— 内部不变量用 `assert`（生产可留，开销可控），违反即崩溃优于带病运行。
3. **Fail fast** —— 超限立即拒绝并报明确错误（`400 too_large: 12MB > 8MB`），禁止静默截断、禁止降级返回半成品。

```go
// ✅ 有界 + 可取消
ctx, cancel := context.WithTimeout(ctx, 3*time.Second)
defer cancel()
sem := make(chan struct{}, 8) // 并发上限
```

```go
// ❌ 无界
for _, u := range urls { go fetch(u) }   // 无并发上限、无取消、无错误聚合
```

---

## 3. 极致性能纪律 · Deterministic Budgets

性能不是"感觉快了"，是**预算表 + 双跑等价**。

### 3.1 四类确定性预算

| 预算 | 度量 | 典型上限 | 门禁形式 |
|---|---|---|---|
| 查询数 | 单请求 SQL / RPC 次数 | 列表页 ≤ 5 | 测试内计数器断言 |
| 分配 | allocs/op（`testing.AllocsPerRun`） | 热路径 ≤ 3 | benchmark + 阈值断言 |
| 体积 | 入口与异步分片 gzip 字节 | 入口 ≤ 180 KB | 构建后脚本比对 |
| 时延 | p99（固定数据量下） | 列表 ≤ 80 ms | 基准 + 阈值，非墙钟手感 |

预算必须**写进仓库**（`budget.json` / 测试常量），超限即红；禁止只写进文档。

### 3.2 三类必删的复杂度

| 反模式 | 症状 | 处方 |
|---|---|---|
| **N+1** | 循环内查库/查 HTTP，请求数随数据线性膨胀 | 批量 IN 查询 / `JOIN` / DataLoader 合并 |
| **O(N²)** | 循环内 `filter` / `find` / 建 `Map`、字符串拼接累加 | 循环外建索引 `indexByOrg()`；`strings.Builder` |
| **每迭代分配** | 循环里 `append` 到未预分配切片、临时对象 | `make([]T, 0, n)`、复用 buffer、`sync.Pool` |

判据：**任何以数据规模为指数的路径，都被视作线上事故的预定。** 列表接口必须假设 N = 10⁴。

### 3.3 差分等价测试 · Differential Equivalence

任何优化、重写、迁移，**上线前必须证明新实现与旧实现在同一输入上输出完全一致**。

```text
fixtures/parity/<feature>.json
  → 旧实现跑一遍 → golden.json
  → 新实现跑同一批输入 → 逐字段断言相等
  → 不等即阻断（差异必须先解释：预期修正 vs 回归）
```

| 要点 | 要求 |
|---|---|
| 输入覆盖 | 空值、`null`、极值、负数、边界 N、重复项、异常态 |
| 比较粒度 | 全字段、稳定排序后比较；浮点按明确容差 |
| 时机 | 先跑绿再改代码（TDD 之于性能）；改完仍绿 |
| 双端同理 | 同一算法两端各写一份时，同一 fixture 喂两端（Golden Parity） |

性能优化不附带等价证明 = 行为未定义的重写。

---

## 4. 宋韵极简 · Song-Minimalist Aesthetics (enforceable)

极简不是审美偏好，是一组可 lint 的硬规则。

### 4.1 语义令牌唯一 · Semantic Tokens Only

| 规则 | 反例 | 正例 |
|---|---|---|
| 颜色零魔数 | `#1a1a1a`、`rgba(0,0,0,.5)` | `color: var(--ink)` |
| 间距零魔数 | `margin: 13px` | `margin: var(--space-3)`（4px 栅格） |
| 层级语义化 | `z-index: 9000` | `z-index: var(--z-modal)` |
| 字号/线宽/圆角 | `font-size: 15px` | `var(--text-sm)`、`var(--radius-md)` |

允许出现字面量的唯一位置：`tokens.css`（源文件），其余一律引用。

### 4.2 明暗成对 · Paired Tokens

每个前景令牌必须有配对的反色令牌，禁止在组件里写死白色：

```css
:root {
  --ink: #1c1c1c;              /* 深色底 */
  --text-on-ink: #f7f5f0;      /* --ink 上的文字，成对存在 */
  --accent: #8a5a44;
  --text-on-accent: #ffffff;   /* --accent 上的文字，成对存在 */
}
```

| 规则 | 拦截方式 |
|---|---|
| `background: var(--ink)` 必须配 `color: var(--text-on-ink)` | 同一规则块配对检查 |
| 禁止 `#fff` / `white` / `var(--bg)` 用作 `--ink` 上的文字 | 正则 + 令牌白名单 |
| 新增底色令牌必须同 PR 新增 `--text-on-*` | 令牌对完整性测试 |

### 4.3 层级语义 · Semantic `--z-*`

```css
:root {
  --z-base: 0;
  --z-sticky: 10;
  --z-popover: 20;
  --z-modal: 30;
  --z-modal-nested: 40;
  --z-toast: 50;
}
```

- 禁止任何 `z-index` 字面量（含 `>= 50` 的魔数）；唯一例外 `tokens.css`。
- 禁止组件接收数字 `:z-index` prop；传语义名。
- 嵌套弹层用 `--z-modal-nested`，禁止在子层叠 9000 硬压。

### 4.4 克制动效与留白 · Restrained Motion & Whitespace

| 维度 | 规则 |
|---|---|
| 时长 | 交互 ≤ 200 ms，进出场 ≤ 300 ms；超时必须 justify |
| 缓动 | 语义令牌 `--ease-out` / `--ease-in-out`，禁写 `cubic-bezier(...)` 字面量 |
| 属性 | 只动 `transform` / `opacity`；禁动 `width` / `height` / `top`（触发重排） |
| 降低动效 | 必须响应 `prefers-reduced-motion: reduce` |
| 留白 | 段落间距、卡片内边距一律取自 `--space-*` 刻度，禁手调 |

### 4.5 静默成功 · 详述失败 Ergonomics

| 场景 | 输出 | 理由 |
|---|---|---|
| 全绿 | 一行 `verify: all gates passed` | 不占 Agent 上下文预算 |
| 成功操作（UI） | 无 toast、无日志刷屏 | 减少噪音即减少误判 |
| 失败 | 命令、文件:行、规则 id、Why/What/Where、修复指引 | Agent 一次就能改对 |
| 预警 | 汇总计数 + 明细入文件 | 主输出保持可读 |

判据：**成功的日志是噪音，失败的日志是说明书。** 日志总量与上下文预算直接竞争。

---

## 5. 落地顺序

```text
1. 画边界   → 一个易错原语的唯一封装 + 单向 DAG
2. 设上限   → 每个外部边界的输入/并发/重试/超时表
3. 立预算   → 查询数 / allocs / gzip / p99 写进仓库
4. 双跑证   → 差分等价 fixture 先绿
5. 清魔数   → 令牌化 + 明暗配对 + --z-* 语义层
6. 卡门禁   → 全部并入 scripts/verify.sh 单入口
```
