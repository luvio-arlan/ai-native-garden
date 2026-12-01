# Stack · Rust

> crate 边界即架构，`unwrap` 即事故，TigerStyle 上限即安全，criterion 预算即性能。

## 0. 铁律三条

1. **生产代码零 `unwrap` / `expect` / `panic`** —— 测试与基准里随便用。
2. **无界 channel / 无界 spawn = 无界内存** —— 每个队列必须有容量。
3. **`unsafe` 需成对证明** —— 每块 `unsafe` 附 `// SAFETY:` 与覆盖它的测试。

---

## 1. Workspace 与 crate DAG

```toml
[workspace]
resolver = "2"
members = ["crates/domain", "crates/app", "crates/adapters", "crates/api", "crates/cli"]
```

| crate | 允许依赖 | 硬禁 |
|---|---|---|
| `domain` | 仅 std / `serde` | tokio、sqlx、axum、reqwest、任何 IO |
| `app` | `domain` | `adapters`、`api` |
| `adapters` | `domain`、`app`（trait 实现） | `api` |
| `api` | `app`、`domain` | 直连适配器具体类型 |
| `cli` | 全部（装配根） | 业务逻辑 |

| 规则 | 强制方式 |
|---|---|
| 单向 DAG | `cargo-deny` bans + crate 依赖图断言脚本 |
| 禁环 | `cargo` 本身即拒环；跨 crate 特性耦合用 bans 拦 |
| 特性不扩散 | `default-features = false`；禁 `features = ["full"]` 散播 |
| 重复依赖 | `cargo-deny` `multiple-versions = "deny"`（或 `warn` + 棘轮） |

`domain` 保持 `no_std` 可行是最强约束：一旦引入 `tokio`，编译立刻失败。

---

## 2. Lint 基线 · clippy + 属性拒绝

### 2.1 Workspace 级

```toml
# Cargo.toml —— 全 workspace 统一，禁单 crate 各自为政
[workspace.lints.clippy]
pedantic = { level = "warn", priority = -1 }
nursery = { level = "warn", priority = -1 }
unwrap_used = "deny"
expect_used = "deny"
panic = "deny"
indexing_slicing = "warn"
arithmetic_side_effects = "warn"
cast_possible_truncation = "warn"
cast_sign_loss = "warn"
missing_errors_doc = "warn"
module_name_repetitions = "allow"

[workspace.lints.rust]
unsafe_code = "deny"          # 确需时按 crate 局部 allow + SAFETY 注释
missing_docs = "warn"
```

### 2.2 测试代码豁免与阈值

```rust
#![cfg_attr(test, allow(unwrap_used, expect_used, panic, indexing_slicing))]
```

| 环境 | `unwrap` | 理由 |
|---|---|---|
| 生产代码 | **deny** | 运行时 panic 是未定义行为级别的故障 |
| `#[cfg(test)]` | allow | 测试里 panic 就是断言 |
| bench / `build.rs` | allow | 只测性能；构建期失败可接受 |

| 阈值 | 限值 |
|---|---|
| `too_many_lines` / `cognitive_complexity` | ≤ 100 / ≤ 20 |
| `too_many_arguments` | ≤ 6 |
| 注释占比 | ≤ 5%（doc comment 除外） |

CI：`cargo clippy --workspace --all-targets --all-features -- -D warnings`。

---

## 3. cargo-deny

```toml
# deny.toml
[advisories]
yanked = "deny"
ignore = []                     # 每条 ignore 必须带理由与到期日
[licenses]
allow = ["MIT", "Apache-2.0", "Apache-2.0 WITH LLVM-exception", "BSD-2-Clause", "BSD-3-Clause", "ISC", "Unicode-3.0"]
confidence-threshold = 0.9
[bans]
multiple-versions = "deny"
wildcards = "deny"
deny = [{ name = "openssl" }]   # 统一 rustls
[sources]
unknown-registry = "deny"
unknown-git = "deny"
allow-git = []
```

| 检查 | 拦住什么 |
|---|---|
| `advisories` | RUSTSEC 已知漏洞（`yanked` 也拦） |
| `licenses` | 传染性/未声明许可证进入分发 |
| `bans` | 重复版本、通配版本、被禁 crate |
| `sources` | 未审计的 git 依赖、私有 registry 漂移 |

门禁：`cargo deny check all`。豁免必须带理由 + 到期日，过期即红。

---

## 4. TigerStyle 边界 · Explicit Bounds

| 边界 | 必设 | 反例 |
|---|---|---|
| 输入 | `MAX_BODY_BYTES`、字段长度、`Vec` 元素数、分页硬顶 | `body.len()` 无校验 |
| 并发 | `Semaphore::new(N)`、连接池 `max_connections` | `for x in xs { tokio::spawn(...) }` |
| 队列 | `mpsc::channel(256)`（**必有容量**） | `mpsc::unbounded_channel()` |
| 重试 | 次数 + 退避 + jitter + 总时长 | `loop { retry().await? }` |
| 超时 | `tokio::time::timeout(dur, fut)` 贯穿子调用 | 只设连接超时 |
| 数值 | `checked_add` / `saturating_*`；禁裸 `+` 于外部输入 | `a + b` 溢出 panic |

```rust
let sem = Arc::new(Semaphore::new(MAX_CONCURRENCY));   // ✅ 有界并发 + 超时 + 可取消
for url in urls {
    let permit = sem.clone().acquire_owned().await?;
    tokio::spawn(async move {
        let _permit = permit;                          // 持有到结束
        match timeout(TIMEOUT, client.get(&url).send()).await {
            Ok(Ok(resp)) => handle(resp).await,
            Ok(Err(e)) => log_error(&url, e),
            Err(_) => log_timeout(&url),
        }
    });
}

for url in urls { tokio::spawn(async move { get(&url).await.unwrap() }); }  // ❌ 无界 + 无超时
```

| 纪律 | 形态 |
|---|---|
| Validate untrusted input | 边界一次性校验，进内部视为可信（newtype 承载不变量） |
| Assert internal invariants | `debug_assert!` 用于热路径，`assert!` 用于必守不变量 |
| Fail fast | `Result` + `?`；禁静默截断、禁 `let _ =` 吞 `Result` |

Newtype 收窄是最强 L1：`struct OrderId(Uuid)` 一旦私有化字段，错误 ID 就写不出来。

---

## 5. 测试与工具链

| 层 | 工具 | 覆盖 |
|---|---|---|
| 单元 | `cargo test`（`#[cfg(test)]`） | 纯函数、模块内不变量 |
| 属性 | `proptest` / `quickcheck` | 往返、幂等、有界、等价 |
| 集成 | `tests/*.rs` | 仓储、迁移、协议 |
| UB / 并发 | `cargo +nightly miri test` / `loom` | `unsafe` 别名规则、内存序、竞态 |
| 基准 | `criterion` | 热路径预算 |

```rust
proptest! {
    #[test]
    fn roundtrip(s in "\\PC*") { prop_assert_eq!(decode(&encode(&s))?, s); }

    #[test]
    fn bounded(v in prop::collection::vec(any::<u8>(), 0..10_000)) {
        prop_assert!(top_k(&v, 3).len() <= 3);
    }
}
```

| 不变量族 | 形态 |
|---|---|
| 往返 | `decode(encode(x)) == x` |
| 幂等 | `f(f(x)) == f(x)` |
| 有界 | 输出规模 ≤ k |
| 等价 | 新实现 vs 旧实现逐字段一致（差分等价） |
| 顺序无关 | 打乱输入结果不变 |

```rust
fn bench_parse(c: &mut Criterion) {
    c.bench_function("parse_1k", |b| b.iter(|| parse(black_box(&DATA))));
}
```

| 预算 | 断言方式 |
|---|---|
| 单次耗时 | 与仓库提交的阈值比对（超限即红） |
| 分配次数 | 计数分配器 + `allocs/op` 阈值 |
| 复杂度 | 1k vs 10k 输入耗时比 ≤ 常数系数 |

任何重写/优化先建 `tests/parity/<feature>.json`（含 `null`/空/极值/异常态），旧实现产 golden，新实现逐字段比对；不等即阻断。

---

## 6. 单一门禁

```sh
cargo fmt --all --check
cargo clippy --workspace --all-targets --all-features -- -D warnings
cargo deny check all
cargo test --workspace --all-features
cargo test --workspace --release          # 优化态差异
cargo +nightly miri test                  # 含 unsafe 的 crate
cargo bench -- --quick                    # 预算校验脚本读取结果
```

本地、CI、发版共用同一脚本。成功静默一行，失败给 crate:文件:行 + 规则 + 修复指引。

| 反模式 | 后果 |
|---|---|
| 从不被调用的 clippy 配置 | Paper Linter，删除或接入 CI |
| `#![allow(clippy::all)]` 整 crate 关闭 | 等于没有 lint |
| `unwrap` 靠 `Cargo.toml` 全局 allow 洗白 | 用测试级 `cfg_attr` 精确豁免 |
| `miri` 只在本地手跑 | 含 `unsafe` 的 crate 必须进门禁 |
