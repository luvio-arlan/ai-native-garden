<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="./assets/hero-dark.jpg" />
    <source media="(prefers-color-scheme: light)" srcset="./assets/hero-light.jpg" />
    <img src="./assets/hero-dark.jpg" alt="ai-native-garden — 从混沌乱码穿过汝窑天青门禁，化为有序深模块与留白园林" width="100%" />
  </picture>
</p>

<h1 align="center">ai-native-garden</h1>

<p align="center">
  <strong>少写一行，多一道门。你的代码库就是提示词。</strong><br/>
  <sub>同一把剪刀，剪两种材料：日常编码复用优先、写最少够用的代码；二犯缺陷直接编译成会红的 L1–L3 机械门禁与只降不升的棘轮账本。</sub>
</p>

<p align="center">
  <a href="./README.md">English</a> ·
  <strong>简体中文</strong> ·
  <a href="./SKILL.md">SKILL.md</a> ·
  <a href="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml"><img src="https://github.com/luvio-arlan/ai-native-garden/actions/workflows/ci.yml/badge.svg" alt="CI" valign="middle" /></a> ·
  <code>v4.1.0</code> · <code>双引擎：Rust + Python</code> · <code>MIT</code>
</p>

---

## 为什么只靠 Prompt 叮嘱在规模化后必然失效？

单回合提醒 AI “少写点代码”确实管用——但只要上下文变长、换个 Agent、或者下周迭代，**同一个 Bug 会原样回来**：

- **纯 Prompt 是开环的**：靠文字叮嘱没有机械防回退，下一次提交照样把旧坑重新挖一遍。
- **开局盲搜浪费大量 Token**：Agent 每次对话都不知道仓库里已有哪些安全封装和公共组件，动辄重写 300 行造轮子。
- **纸面门禁在撒谎**：`.eslintrc` / `.golangci.yml` 摆在仓库里，CI 却从未真正调用，或被 `continue-on-error` / `|| true` 静默吞错。
- **临时捷径悄悄腐烂**：散落在注释里的 `TODO` / `shortcut:` 没有升级触发器，也没有 CI 兜底，“以后再改”变成“永远不改”。

---

## `ai-native-garden v4.1` 的降维打击

**`剪 (Trim) → 证 (Prove) → 闸 (Gate) → 冻 (Freeze)`** 闭环工程底座：零主观强度开关（无 `lite/full/ultra`）、零前端看板冗余、全仓确定性机械证明。

<table>
  <thead>
    <tr>
      <th align="left" width="27%">核心能力</th>
      <th align="left" width="73%">工程实现</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>自动推导 5 态引擎</strong><br/><sub>零主观开关</sub></td>
      <td>按仓库事实自动进入 <code>drive / review / audit / transform / quiet</code>。日常默认先复用再写 + <code>T0–T2</code> 分档测试 + 1 行诚实页脚；同类缺陷二次出现直接升格 L1–L3 门禁。</td>
    </tr>
    <tr>
      <td><strong>2.65ms 会话双地图</strong><br/><sub><code>--brief</code> &amp; <code>--snapshot</code></sub></td>
      <td><code>SessionStart</code> Fail-Open 注入 <code>≤ 2 KB</code> 字节稳定简报：<strong>可复用公共原语 + 真实阻塞门禁入口 + 活跃债务</strong>（热快照 p95 <code>2.65 ms</code>，实扫 <code>24.8 ms</code>）。</td>
    </tr>
    <tr>
      <td><strong>机器事实驱动 Review</strong><br/><sub><code>--diff</code> &amp; 稳定 <code>#NNN</code> 编号</sub></td>
      <td>先由双引擎输出 <code>变更符号 → 调用方 → 关联测试 → 阻断门禁</code> 事实图，配跨会话稳定的 <code>#NNN</code> 编号四段卡与显式 <code>not_checked</code> 诚实声明。</td>
    </tr>
    <tr>
      <td><strong>统一债务账本</strong><br/><sub><code>--debt</code> · 棘轮 + 捷径合一</sub></td>
      <td>同屏管理符号级棘轮（兼容 <code>2.0</code>/<code>2.1</code>）与结构化 <code>garden:shortcut: ceiling=..., trigger=...</code>（不计 5% 散文注释配额），缺 <code>trigger</code> 或到期直接红灯阻断。</td>
    </tr>
    <tr>
      <td><strong>规则清零与盲法消融</strong><br/><sub><code>--prose</code> · L4 淘汰闭环</sub></td>
      <td>毫秒级盘点全仓规则、Skill 与规范文档的精确 UTF-8 字节税（支持 CI <code>--prose-budget-bytes</code> 预算门禁）；三类分诊（复述删、可机检入码删、主观判断须过预注册盲法消融）+ 历史 Bug 升格属性测试。</td>
    </tr>
    <tr>
      <td><strong>30× 双引擎 + SARIF</strong><br/><sub>100% 原始字节一致</sub></td>
      <td>原生 Rust（禁 <code>unsafe</code>、生产零 <code>unwrap/panic</code>、<code>rayon</code> 并行、纯 Rust 真 Python AST）+ 零依赖 Python 3.8+ 兜底，覆盖 JSON / MD / Brief / Diff / Debt / Snapshot / SARIF 2.1.0。</td>
    </tr>
    <tr>
      <td><strong>真实 CI 调用图</strong><br/><sub>专抓纸面门禁</sub></td>
      <td>沿 <code>.github/workflows</code> → <code>Makefile</code> → <code>scripts/*.sh</code> → <code>package.json</code> → 工具二进制做字面调用图追踪，精准揪出未接线门禁与静默吞错。</td>
    </tr>
  </tbody>
</table>

---

## 30 秒一键安装

**方式一 · 原生插件市场（Claude Code / Codex / OpenCode）**

```text
# Claude Code Marketplace
/plugin marketplace add luvio-arlan/ai-native-garden
/plugin install ai-native-garden@ai-native-garden
```

**方式二 · 通用 Agent Skills CLI**

```sh
npx skills add luvio-arlan/ai-native-garden -g
```

**方式三 · 零依赖 POSIX 安装脚本（自动识别 11 种 Agent + SHA-256 校验 Rust 二进制）**

```sh
# 轻量零依赖版（安装 1 核心 + 3 卫星技能，Python 3.8+ 开箱即用）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh

# 满血双引擎版（加装锁版本 SHA-256 校验的原生 Rust 二进制 garden-audit）
curl -fsSL https://raw.githubusercontent.com/luvio-arlan/ai-native-garden/main/install.sh | sh -s -- --with-rust
```

自动支持 **Antigravity · Claude Code · Codex · Cursor · Gemini CLI · OpenCode · Windsurf · Cline · Roo · Kiro · `~/.agents`**（可选 `--all`、`--agent claude,gemini,cursor`、`--project`、`--uninstall`）。

### 1 核心 + 3 极薄卫星技能

- **`ai-native-garden`**（[`SKILL.md`](./SKILL.md)）— 常驻日常极简纪律（`drive`）+ 六大工程律 + `T0/T1/T2` 分级证明 + 一行诚实页脚
- **`garden-review`**（[`skills/garden-review/SKILL.md`](./skills/garden-review/SKILL.md)）— 基于 `--diff` 调用面事实的 PR 审查与稳定 `#NNN` 四段卡
- **`garden-audit`**（[`skills/garden-audit/SKILL.md`](./skills/garden-audit/SKILL.md)）— 全仓就绪度体检与因果链报告（最短板能力 → 断开的 CI 边）
- **`garden-transform`**（[`skills/garden-transform/SKILL.md`](./skills/garden-transform/SKILL.md)）— 大小仓自适应 6 阶段硬化改造与负样本红灯验收

### 终端运行态速查

```sh
garden-audit . --brief                                   # <=2 KB 会话复用+门禁双地图 (~24 ms)
garden-audit . --snapshot > .garden-hot.json             # 生成 <=16 KiB 超大仓热快照
garden-audit --brief --from .garden-hot.json             # 零遍历快路径 (2.65 ms p95)
garden-audit . --diff --base main --head HEAD            # 变更符号 -> 调用方 -> 关联测试 + #NNN 编号
garden-audit . --debt --as-of 2026-12-01 --check         # 统一 Ratchet + 捷径账本门禁
garden-audit . --prose --prose-budget-bytes 16384 --check # Agent 文本字节盘点 + 上下文预算门禁
garden-audit . --format sarif                            # SARIF 2.1.0（直通 GitHub Code Scanning）
garden-audit . --capture-evidence --receipt run.json     # 可信步骤收据转 --evidence JSON
```

---

## 闭环改造与倒置信任金字塔

<p align="center">
  <img src="./assets/garden-loop-zh.svg" alt="一键六步改造闭环与改造前后量化对比" width="100%" />
</p>

<p align="center">
  <img src="./assets/trust-pyramid-zh.svg" alt="倒置信任金字塔：L1 写不出 → L2 编不过 → L3 测不过 → L4 仅兜底" width="100%" />
</p>

---

## 双引擎实测与技术栈矩阵

Apple Silicon 真实冷进程实测（CI 强制验证 Rust 与 Python 100% 原始字节一致）：

| 实测场景 | 零依赖 Python | 原生 Rust（`garden-audit`） | 说明 |
| :--- | ---: | ---: | :--- |
| `--brief --from SNAP`（`n=200`） | `39.9 ms` p95 | **`2.65 ms` p95**（p50 `2.24 ms`） | 零目录遍历，`2.1 KB` 热快照 |
| `--brief` 全仓实时扫描（`n=100`） | `~115 ms` | **`24.8 ms` p95**（p50 `23.7 ms`） | 完整盘点 + CI 调用图 + 复用地图 |
| 400 文件（~10 万行）Monorepo | `1,036.3 ms` | **`34.2 ms`**（**30.3×**） | 100% 原始字节等价 |

> **42 会话三臂配对盲测 Pilot**（`company/gemini-4-neon`，14 题含 14–18 文件多包历史仓 — [原始数据与诚实分析](./bench/results/pilot-2026-12-02.md)）：`garden-v4` 达成 **14/14 (100%)** 一次通过（裸模型 12/14 = 86%）、总新增代码 **-54%**（`32.8` vs. `71.9` 行）、生产代码 **-31%**、耗时 **-11%**（`76.3s` vs. `85.8s`），在日常精简与速度上追平 Ponytail v5.3.3 的同时自带确定性 L1–L3 静态门禁。完整协议见 [`bench/protocol.md`](./bench/protocol.md)。

<table>
  <thead>
    <tr>
      <th align="left" width="22%">技术栈 / 模块</th>
      <th align="left" width="56%">开箱即用护栏与深度手册</th>
      <th align="left" width="22%">入口</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>日常驾驶与方法论</strong></td>
      <td>复用优先阶梯、<code>T0–T2</code> 分档证明、纠错决策树、深模块、TigerStyle 边界</td>
      <td><a href="./references/daily-driver.md">daily-driver</a> · <a href="./references/playbook.md">playbook</a></td>
    </tr>
    <tr>
      <td><strong>规则清零与盲法消融</strong></td>
      <td><code>--prose</code> 三类分诊、预注册裁剪盲法消融、属性测试升格、隐式不变量与破局探针</td>
      <td><a href="./references/prose-ablation.md">prose-ablation</a></td>
    </tr>
    <tr>
      <td><strong>大仓与 Monorepo 协议</strong></td>
      <td>强制先冻基线、单切片多 PR 推进、同入口 <code>--affected</code>/<code>--full</code> 分层门禁、热快照</td>
      <td><a href="./references/large-repos.md">large-repos</a></td>
    </tr>
    <tr>
      <td><strong>评分与运行态契约</strong></td>
      <td>五维 5×20 细则、L1–L5 累积证明门槛、<code>--brief</code>/<code>--diff</code>/<code>--debt</code>/SARIF 规范</td>
      <td><a href="./references/readiness-rubric.md">rubric</a> · <a href="./spec/runtime-v1.json">runtime-v1</a></td>
    </tr>
    <tr>
      <td><strong>Go + Vue 3 / TS</strong></td>
      <td>Go 原生 <code>archguard</code> AST、零依赖 <code>lint-arch.mjs</code>、Golden Parity、DTO 漂移、隔离 E2E</td>
      <td><a href="./references/stacks/go-vue.md">go-vue</a></td>
    </tr>
    <tr>
      <td><strong>TypeScript / React</strong></td>
      <td>严格 <code>tsconfig</code>、<code>oxlint</code>/<code>Biome</code>、禁危险 <code>useEffect</code>、特征切片 DAG、分包 gzip 预算</td>
      <td><a href="./references/stacks/typescript-react.md">typescript-react</a></td>
    </tr>
    <tr>
      <td><strong>Python</strong></td>
      <td><code>uv --frozen</code>、<code>ruff</code> + <code>pyright</code> strict、<code>import-linter</code>、禁 async 阻塞、<code>Hypothesis</code></td>
      <td><a href="./references/stacks/python.md">python</a></td>
    </tr>
    <tr>
      <td><strong>Rust</strong></td>
      <td>Workspace crate DAG、<code>clippy</code> 生产禁 <code>unwrap</code>/<code>panic</code>、<code>cargo-deny</code>、<code>proptest</code>/<code>miri</code></td>
      <td><a href="./references/stacks/rust.md">rust</a></td>
    </tr>
  </tbody>
</table>

---

## 思想源流 · Lineage

- **核心启发**：Lauren Tan（[@poteto](https://github.com/poteto)）《All Code Is Slop (Except Mine)》&amp; `/no-prose` · OpenAI / Anthropic / Hashimoto / Stripe *Harness Engineering* · TigerBeetle *TigerStyle* · John Ousterhout *Deep Modules* · Kent Beck *Tidy First?*
- **三模型异构共创**：由 **Gemini 4 Neon × GPT-6.2 Astra × Claude Opus 5.5** 协同架构、实现与交叉验证

## License

[MIT](./LICENSE)
