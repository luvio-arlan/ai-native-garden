# Stack · TypeScript / React / Next.js / Vite / Node

> 严格类型是地基，极速 linter 是闸门，单向 DAG 是形状，Playwright 是终审。

## 0. 铁律三条

1. **`strict` 不开，其余免谈** —— 类型逃生舱是 Agent 最快抵达的出口。
2. **门禁必须极速** —— 超过 10 秒的 lint，Agent 会绕过它（加 disable 注释）。
3. **导入图单向** —— 循环依赖是巨型文件和隐性耦合的温床。

---

## 1. `tsconfig.json` · 严格基线

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "module": "ESNext",
    "moduleResolution": "bundler",
    "strict": true,
    "noUncheckedIndexedAccess": true,
    "noImplicitReturns": true,
    "noFallthroughCasesInSwitch": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "exactOptionalPropertyTypes": true,
    "verbatimModuleSyntax": true,
    "isolatedModules": true,
    "noUncheckedSideEffectImports": true,
    "skipLibCheck": false,
    "paths": { "@/*": ["./src/*"] }
  }
}
```

| 选项 | 拦住什么 |
|---|---|
| `strict` | 隐式 `any`、严格空值、函数参数双变 |
| `noUncheckedIndexedAccess` | `arr[i]` 假装非空 —— 最高频运行时崩溃源 |
| `noImplicitReturns` | 分支漏 `return`（返回 `undefined` 被当合法值） |
| `exactOptionalPropertyTypes` | `{ a?: string }` 与 `{ a: undefined }` 混用 |
| `verbatimModuleSyntax` | 类型导入被当运行时代码打包 |
| `skipLibCheck: false` | 依赖类型冲突被静默放过 |

禁止：项目级 `// @ts-nocheck`；单文件 `@ts-ignore` 计数必须为 0。

---

## 2. 极速阻塞门禁 · oxlint / Biome

| 选项 | 定位 | 何时用 |
|---|---|---|
| **oxlint** | Rust 实现，百毫秒级，规则覆盖 TS/React/unicorn | 默认首选：pre-commit + CI 阻塞 |
| **Biome** | 格式化 + lint 一体化，规则可配 | 需要替代 Prettier + ESLint 时 |
| ESLint | 生态最全，最慢 | 仅当需要 oxlint/Biome 无法覆盖的插件 |

| 硬要求 | 判据 |
|---|---|
| 真跑 | 配置被 `package.json` script 或 CI 实际调用（Paper Linter = 0） |
| 零静默降级 | 无 `--max-warnings=-1`、无 `\|\| true` |
| 零 disable 增长 | `eslint-disable` / `biome-ignore` 计数棘轮只降不升，目标 `{}` |
| 报错含修复路径 | 每条自定义规则写明"改用何处" |

### 必开规则组

```jsonc
// .oxlintrc.json（要点节选）
{
  "categories": { "correctness": "error", "suspicious": "error", "perf": "warn" },
  "rules": {
    "no-explicit-any": "error",
    "no-non-null-assertion": "error",
    "eqeqeq": "error",
    "no-floating-promises": "error",
    "react-hooks/exhaustive-deps": "error",
    "no-await-in-loop": "warn",
    "import/no-cycle": "error"
  }
}
```

---

## 3. 禁止清单 · Forbidden Patterns

| 目标 | 禁止 | 替代 |
|---|---|---|
| 类型逃生舱 | `as any`、`as never`、`as unknown as T`、`@ts-ignore`、`@ts-expect-error` | 泛型约束 / 类型守卫 / 判别联合 |
| 空断言 | `value!` | 显式判空或抛错 |
| 易错副作用 | 用 `useEffect` 同步派生状态 | 渲染期计算、`useMemo`、事件回调、`key` 重置 |
| 易错副作用 | `useEffect` 做数据获取 | 框架 loader / 数据层（TanStack Query、RSC、`use()`） |
| 裸网络调用 | 随意 `fetch(` | 统一 client 包装（鉴权、超时、取消、401、错误归一） |
| 无取消请求 | `fetch(url)` 无 `AbortSignal` | 传 `signal`，卸载/切换即取消 |
| 深相对导入 | `../../../`（≥ 2 层） | `@/` 别名 |
| 全局可变单例 | 模块级 `let` 缓存 | 显式容器 / context |
| 静默吞错 | `catch {}`、`.catch(() => {})` | 归一化错误 + 上报 + 明确降级 |
| 魔数样式 | 颜色/间距/层级字面量 | 语义令牌 `var(--*)` |
| 巨型组件 | 单文件 > 300 行（React）/ > 800 行（SFC） | 拆子组件 + hook |

### 危险 `useEffect` 判据（一道就够）

```text
effect 里 setState 且依赖只含渲染期可得的值  → 派生状态，删 effect 改计算
effect 里发请求但无 AbortController          → 竞态脏写，加取消
effect 依赖数组被注释掉“让它只跑一次”        → 逻辑错误，改用初始化路径
```

---

## 4. 特征切片 · Feature-Sliced Unidirectional DAG

```text
src/
├─ app/        # 装配：路由、providers、全局样式入口
├─ pages/      # 路由级页面（Next.js app/ 或 Vite routes）
├─ widgets/    # 跨页复合块（Header、Shell）
├─ features/   # 用户动作（下单、登录、导出）
├─ entities/   # 业务实体（user、order：model + ui + api）
├─ shared/     # 无业务语义：ui / lib / api / config
```

依赖方向**只能向下**：`app → pages → widgets → features → entities → shared`。

| 规则 | 拦截方式 |
|---|---|
| 禁反向导入（`shared` 导 `entities`） | `import-linter` 等价规则 / AST 脚本 |
| 禁同层横向导入（`features/A → features/B`） | 同上；共享逻辑下沉 |
| 禁 `entities` 之间互导 | 下沉共享部分到 `shared` |
| 禁循环依赖 | `import/no-cycle` + 图检测 |
| 禁深相对路径 | 别名 + 正则 |

判据：**目录结构就是权限系统。** 违反方向 = 构建失败，而非 review 意见。

---

## 5. 语义设计令牌 & 体积预算

### 5.1 令牌

```css
:root {
  --ink: #1c1c1c;
  --text-on-ink: #f7f5f0;
  --bg: #faf8f4;
  --muted: #6b665e;
  --accent: #8a5a44;
  --text-on-accent: #ffffff;
  --space-1: 4px;  --space-2: 8px;  --space-3: 12px;  --space-4: 16px;
  --z-sticky: 10;  --z-popover: 20; --z-modal: 30;   --z-toast: 50;
}
```

| 规则 | 判据 |
|---|---|
| 颜色/间距/圆角/字号零字面量 | 字面量只允许出现在 `tokens.css` |
| 前景与底色成对 | 每个 `--x` 底必配 `--text-on-x` |
| `z-index` 只走 `--z-*` | 禁 `z-index` 数字，禁数字 prop |
| 动效只动 `transform`/`opacity` | ≤ 200 ms 交互，响应 `prefers-reduced-motion` |
| 深色模式覆盖 | 每个令牌在 `[data-theme="dark"]` 有对应值 |

### 5.2 体积预算

| 指标 | 典型上限 | 门禁 |
|---|---|---|
| 首屏 JS gzip（入口 + 首路由） | ≤ 180 KB | 构建后脚本比对 |
| 单异步 chunk gzip | ≤ 60 KB | 同上 |
| 路由级拆分 | 每路由独立 chunk | 打包分析断言 |
| 新增大依赖 | 需 PR 说明 + 体积差 | 体积 diff 报告 |

---

## 6. 验证闭环 · Vitest + Playwright

### 6.1 分层

| 层 | 工具 | 覆盖 | 时限 |
|---|---|---|---|
| 单元 | Vitest | 纯函数、hook、reducer | 秒级 |
| 组件 | Vitest + Testing Library | 交互、a11y 基本断言 | 秒级 |
| 契约 | Vitest + Golden Fixture | DTO / 算法 parity | 秒级 |
| E2E | Playwright（或 CDP 直驱） | 关键用户旅程 | ≤ 2 min |
| 视觉 | Playwright 截图 | 令牌/主题回归 | 按需 |

### 6.2 规则

- 禁 `describe.skip` / `.only` 提交（门禁正则拦截）。
- E2E 自动分配端口 + 独立数据，`trap` 回收，失败输出 trace。
- 断言用户可见行为，不断言实现细节（class 名、内部 state）。
- 任何 bug 修复必附一条先红后绿的回归测试。

### 6.3 单一门禁

```jsonc
{
  "scripts": {
    "verify": "tsc --noEmit && oxlint && vitest run && node scripts/check-bundle-budget.mjs && playwright test",
    "garden": "node scripts/lint-arch.mjs"
  }
}
```

本地、CI、发版共跑 `npm run verify`。成功静默，失败给文件:行与修复指引。
