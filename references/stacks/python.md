# Stack · Python

> 锁文件定环境，ruff + strict 定形状，import-linter 定分层，Hypothesis 定不变量。

## 0. 铁律三条

1. **裸 `except` 是 Python 版的 `catch {}`** —— 它把 bug 变成沉默。
2. **可变默认参数是跨请求状态泄漏** —— 解释器只求值一次。
3. **`type: ignore` 未标记原因 = 欠债** —— 必须指名错误码与理由。

---

## 1. 环境 · uv / Lockfile

```sh
uv init --package
uv add fastapi pydantic
uv add --dev ruff pyright pytest hypothesis import-linter
uv sync --frozen        # CI：必须加 --frozen
```

```toml
[project]
requires-python = ">=3.11"

[tool.pyright]
typeCheckingMode = "strict"
reportMissingTypeStubs = false

[tool.ruff]
line-length = 100
target-version = "py311"
```

| 要求 | 判据 |
|---|---|
| 锁文件在库 | `uv.lock` 提交，CI 用 `--frozen`（禁隐式更新） |
| 运行时固定 | `.python-version` 提交 |
| 依赖分组 | `dev` 组不进生产镜像 |
| 一命令引导 | 干净环境 `uv sync --frozen && uv run pytest` 即可 |
| 无隐式环境依赖 | 缺 env/服务显式报错退出，不静默 skip |

---

## 2. 静态基线 · ruff + pyright / mypy

### 2.1 ruff 必需规则组

```toml
[tool.ruff.lint]
# E/W/F 风格与 pyflakes · I isort · B bugbear(可变默认值/循环捕获) · SIM 冗余分支
# RET 返回一致 · TRY 异常反模式 · BLE 禁裸 except · S bandit 安全子集
# ASYNC 阻塞 I/O · C90 复杂度 · PL pylint 子集 · ANN 注解完整 · T20 禁 print · PTH pathlib
select = ["E","W","F","I","B","SIM","RET","TRY","BLE","S","ASYNC","C90","PL","RUF","ANN","T20","PTH"]
ignore = ["ANN101", "ANN102"]   # self / cls 注解

[tool.ruff.lint.mccabe]
max-complexity = 10

[tool.ruff.lint.pylint]
max-args = 6
max-branches = 12
max-statements = 50
```

| 规则 | 拦住什么 |
|---|---|
| `BLE`（`BLE001`） | `except:` / `except Exception: pass` 静默吞错 |
| `B006` / `B008` | 可变默认参数 `def f(x=[])`、调用作默认值 |
| `ASYNC` | async 函数内同步阻塞 I/O、`time.sleep` 阻塞事件循环 |
| `C90` | 单函数复杂度超 10，巨型函数前兆 |
| `T20` | 生产代码 `print` 替代结构化日志 |
| `S` | 硬编码密码、`eval`、不安全临时文件 |

### 2.2 类型严格

| 选项 | 价值 |
|---|---|
| `pyright` `typeCheckingMode = "strict"` | 与 `tsc --strict` 等价的完备性 |
| `mypy --strict` 备选 | 生态插件更全；二选一，禁两套并存 |
| 禁 `# type: ignore` 裸用 | 必写 `# type: ignore[code]  # 原因` |
| 禁 `Any` 泛滥 | `disallow_any_explicit`（mypy strict 已含大部分） |

棘轮：`type: ignore` 计数只降不升，目标 0；豁免必须带错误码与 ≥ 8 字理由。

---

## 3. 分层边界 · import-linter / AST

```toml
[tool.importlinter]
root_package = "app"

[[tool.importlinter.contracts]]           # 分层：只允许向下
name = "Layered architecture"
type = "layers"
layers = ["app.api", "app.services", "app.repositories", "app.domain"]
[[tool.importlinter.contracts]]           # domain 纯净：零框架零 IO
name = "Domain is pure"
type = "forbidden"
source_modules = ["app.domain"]
forbidden_modules = ["app.api", "app.repositories", "sqlalchemy", "fastapi", "requests"]
[[tool.importlinter.contracts]]
name = "No cycles"
type = "independence"
modules = ["app.domain", "app.services", "app.repositories"]
```

| 层 | 允许依赖 | 硬禁 |
|---|---|---|
| `app/domain` | 仅 stdlib / `dataclasses` | SQLAlchemy、FastAPI、HTTP、ORM 模型 |
| `app/repositories` | `domain` + DB 驱动 | `api`、`services` |
| `app/services` | `domain` + `repositories` | `api` |
| `app/api` | `services`、`domain` | 直连 session/engine |

零依赖场景可用 stdlib `ast` 脚本替代 import-linter；`ruff` 的 `TID` 规则禁相对深导入。

---

## 4. 禁止清单 · Forbidden Patterns

| 目标 | 禁止 | 替代 |
|---|---|---|
| 静默吞错 | `except:` / `except Exception: pass` | 捕具体异常 + `logger.exception` + 明确降级 |
| 可变默认 | `def f(x=[], y={})` | `x: list[T] \| None = None` + 内部初始化 |
| 阻塞事件循环 | async 内 `requests`、`time.sleep`、同步 DB 驱动 | `httpx.AsyncClient`、`asyncio.sleep`、async 驱动 |
| 无取消的等待 | `await task` 无超时 | `asyncio.timeout()` / `wait_for` |
| 未约束并发 | `asyncio.gather(*all)` 无信号量 | `asyncio.Semaphore(N)` |
| 无界输入 | 直接信 `limit`/分页参数 | 显式上限校验，超限报错 |
| 裸 `type: ignore` | 无错误码、无理由 | 带码 + 理由，或改类型 |
| 隐式全局状态 | 模块级可变单例 | 依赖注入 / `lru_cache` 于纯函数 |
| 字符串拼 SQL | f-string 拼查询 | 参数化查询 |
| 裸 `print` / 隐式返回 | 生产 `print`；分支有的 `return` 有的 `None` | `logging` / `structlog`；显式统一返回类型 |

```python
try:                                     # ❌ 沉默即事故
    order = repo.get(order_id)
except Exception:
    pass

try:                                     # ✅ 窄捕获 + 上下文 + 可诊断
    order = repo.get(order_id)
except NotFoundError as exc:
    logger.warning("order_not_found", order_id=order_id)
    raise HTTPException(404, detail="order not found") from exc
```

---

## 5. 测试 · pytest + Hypothesis

| 层 | 工具 | 覆盖 |
|---|---|---|
| 单元 | pytest | 纯函数、service 逻辑，零 IO |
| 属性 | Hypothesis | 不变量、序列化往返、边界模糊 |
| 集成 | pytest + 临时 DB | 仓储 SQL、事务、迁移 |
| 契约 | pytest + Golden Fixture | 前后端/跨版本 parity |
| E2E | Playwright / httpx | 关键旅程 |

```python
@given(st.lists(st.integers()))
def test_sort_idempotent(xs: list[int]) -> None:
    once = sorted(xs)
    assert sorted(once) == once          # 幂等

@given(st.text())
def test_roundtrip(s: str) -> None:
    assert decode(encode(s)) == s        # 往返

@given(st.lists(st.integers()))
def test_bounds(xs: list[int]) -> None:
    assert len(top_k(xs, k=3)) <= 3      # 有界
```

| 不变量族 | 形态 |
|---|---|
| 幂等 | `f(f(x)) == f(x)` |
| 往返 | `decode(encode(x)) == x` |
| 有界 | 输出规模 ≤ 输入规模 / ≤ k |
| 顺序无关 | 打乱输入结果不变 |
| 单调 | 输入增大输出不减小 |
| 等价 | 新旧实现同输入同输出（差分等价） |

### 5.1 规则

- `addopts = "-q --strict-markers --strict-config"`；`filterwarnings = ["error"]`（警告即失败，Deprecation 就是下一个事故）。
- 禁无条件 `pytest.skip`；缺依赖必须失败，或显式标记 `requires_db` 并由门禁强制运行。
- 任何 bug 修复先写复现测试，红 → 绿。每条守卫配负样本 fixture，断言按预期规则报错。

---

## 6. 确定性性能预算 & 单一门禁

| 预算 | 度量 | 门禁 |
|---|---|---|
| 查询数 | 单请求 SQL 次数（`before_cursor_execute` 计数） | 测试内计数器断言 ≤ N |
| 复杂度 | 禁循环内查询（N+1）、循环内 `list.index`（O(N²)） | 代码审查 + 计数器 |
| 时延 | p99（固定数据量） | 基准脚本阈值 |
| 内存 | 大响应流式处理，不 `list(all())` | 断言峰值 |

```python
for o in orders:                      # ❌ 查询数 = 1 + N
    user = session.get(User, o.user_id)

users = {u.id: u for u in session.scalars(   # ✅ 查询数 = 2
    select(User).where(User.id.in_({o.user_id for o in orders})))}
```

预算写进仓库（常量或 `budget.json`），超限即红；禁止只写在文档里。

```sh
uv run ruff check . && uv run ruff format --check . && uv run pyright \
  && uv run lint-imports && uv run pytest \
  && uv run python scripts/check_budget.py
```

本地、CI、发版共跑同一脚本。成功静默一行，失败给文件:行 + 规则 + 修复指引。
