# 仓库代理指南（FastAPI + uv）
面向自动化编码代理/协作开发者的统一约定。目标：可读、可运行、可维护（偏“大厂工程化”）。

## 项目概览
- 语言/版本：Python >= 3.12（见 `pyproject.toml`）
- Web 框架：FastAPI（入口：`src/lightnetdisk_backend/main.py`）
- 包管理/运行：uv（统一用 `uv run ...`）
- 质量门禁：ruff（lint+format）+ mypy（strict）+ pytest
- 代码目录：`src/lightnetdisk_backend/`；测试目录：`tests/`

## 代码结构与分层
- `src/lightnetdisk_backend/api/`：HTTP 层（路由注册、依赖注入、参数/响应 schema 组装）
- `src/lightnetdisk_backend/schemas/`：Pydantic v2 schema（请求/响应 DTO）
- `src/lightnetdisk_backend/core/`：横切能力（settings、日志、异常处理、request_id 上下文等）
- `src/lightnetdisk_backend/clients/`：三方调用封装（HTTP 客户端、鉴权、重试、错误包装）
- `src/lightnetdisk_backend/middlewares/`：中间件（request_id 等）

分层边界：
- `api/**` 负责“把 HTTP 变成业务调用”，不要在这里实现复杂业务逻辑
- `clients/**` 是 `Any` 的主要入口（JSON/上游响应），必须在边界处做收口/校验/截断

## 常用命令（必须可复制执行）
```bash
# 安装/同步
uv venv
uv sync

# 开发启动
uv run uvicorn lightnetdisk_backend.main:app --reload --host 0.0.0.0 --port 8000

# Lint/Format
uv run ruff check .
uv run ruff format .
uv run ruff check src/lightnetdisk_backend/clients/zhipu.py
uv run ruff format src/lightnetdisk_backend/clients/zhipu.py

# 类型检查
uv run mypy .
uv run mypy src/lightnetdisk_backend

# 测试
uv run pytest -q
uv run pytest -q tests/test_healthz.py
uv run pytest -q tests/test_healthz.py::test_healthz_ok
uv run pytest -q -k healthz
```

## 配置与环境变量
- `.env`（示例：`.env.example`）由 `pydantic-settings` 读取：`src/lightnetdisk_backend/core/settings.py`
- `ZHIPU_API_KEY`：推荐 `APIKey.Secret`（含点号）→ 服务端签发短期 JWT 并短缓存；不含点号则按 Bearer token 原样使用
- 安全：禁止提交 `.env`/密钥；日志与错误响应禁止泄漏上游完整响应（必要时用 `_safe_truncate()`）

## 代码风格（ruff + mypy strict）
- 文件头：第一行固定 `from __future__ import annotations`
- 导入：ruff `I` 自动排序（标准库/第三方/本项目）；优先 `collections.abc`
- 格式：ruff formatter（双引号、4 空格、行宽 100）
- 类型：非测试代码必须完整标注；用 `list[str]`、`dict[str, Any]`、`str | None`
- Any 管控：仅在边界层（HTTP/JSON/三方）放行，进入核心逻辑前收口为结构化类型
- `# type: ignore`：尽量不用；必须用时写精确 code 并说明原因

建议：
- 优先返回结构化对象（dataclass / schema），不要在多层之间传递裸 `dict[str, Any]`
- 避免在模块级执行依赖于环境变量的逻辑（例如模块级调用 `get_settings()`）；如确需，确保测试/启动前已设置环境并必要时 `get_settings.cache_clear()`

## 命名规范
- 模块/函数/变量：`snake_case`；类：`CamelCase`；常量：`UPPER_SNAKE_CASE`
- 错误码：全大写 + 下划线（例如 `AI_NOT_CONFIGURED`）
- 私有实现：前缀 `_`（例如 `_safe_truncate`）

## FastAPI 约定
- 路由：`src/lightnetdisk_backend/api/v1/routes/`，用 `APIRouter` 组合注册
- Schema：`src/lightnetdisk_backend/schemas/`（Pydantic v2），统一 `ConfigDict(extra="forbid")`
- 依赖注入：允许在路由层用 `Depends(...)`（已对 `api/**` 忽略 ruff `B008`）
- 全局资源：`lifespan` 初始化并挂到 `app.state`（例如 `httpx.AsyncClient`），禁止每请求创建 client

HTTP 层约束：
- 路由处理器只做：参数校验、权限/鉴权（未来）、调用 service/client、组装响应
- 统一响应错误格式，不要在路由里自行拼 JSON 错误

## 错误处理与返回格式
- 预期业务错误：抛 `AppError`（`src/lightnetdisk_backend/core/errors.py`）
- 统一异常响应：`src/lightnetdisk_backend/core/exception_handlers.py`
```json
{ "error": { "code": "...", "message": "...", "request_id": "...", "details": {} } }
```
- 状态码约定：上游失败 502；超时 504；未配置 503；参数校验 422
- 不吞异常：不可恢复异常必须 `logger.exception(...)`

错误码规范：
- `*_NOT_CONFIGURED`：配置缺失/未启用（通常 503）
- `*_TIMEOUT`：上游或内部超时（通常 504）
- `*_UPSTREAM_ERROR`：上游返回错误/不可用（通常 502）
- `*_BAD_RESPONSE`：上游响应结构异常/无法解析（通常 502）

## 日志与可观测性
- 日志统一配置：`src/lightnetdisk_backend/core/logging.py`（注入 `request_id`）
- `request_id`：中间件 `src/lightnetdisk_backend/middlewares/request_id.py`；避免记录敏感字段

日志约束：
- 默认不打印上游完整响应/请求体（可能含敏感信息）；如为排障必须输出，务必截断并移除敏感字段
- 对于未知异常必须使用 `logger.exception(...)` 保留堆栈

## 三方调用（智谱）
- 客户端：`src/lightnetdisk_backend/clients/zhipu.py`（统一超时/重试/错误包装）
- 鉴权：`src/lightnetdisk_backend/clients/zhipu_auth.py`（APIKey.Secret → HS256 JWT，header 含 `sign_type=SIGN`）
- 透传追踪：请求体带 `request_id`，便于链路定位

上游调用约束：
- 必须配置合理 timeout（当前由 `Settings.zhipu_timeout_s` 控制）
- 重试只对网络传输类错误做（当前仅 `httpx.TransportError`）；不要对所有 4xx 盲目重试
- 错误响应需要截断（当前 `_safe_truncate()`）并避免泄漏密钥

## 测试规范
- `pytest` + `fastapi.testclient.TestClient`
- `TestClient` 必须用上下文管理器触发生命周期：
```python
with TestClient(app) as client:
    ...
```
- 测试改环境变量：在首次调用 `get_settings()` 前完成；必要时 `get_settings.cache_clear()`

测试约束：
- 单元测试默认不做真实外网请求；如需覆盖 client 行为，优先用 httpx mock/桩（后续引入再补）
- 测试只断言“对外可见行为”（状态码/响应体/错误码），避免过度耦合内部实现

## 注释规范（方法与关键步骤）
- 总原则：写“为什么/约束/边界条件”，不写“代码复述”；能用类型/命名表达的，不写注释
- 方法 docstring（必写场景）：路由处理器、client 方法、核心 service 方法
- docstring 内容（按需取用）：一句话目的；入参约束；返回含义；异常/错误码；幂等性/副作用
- 关键步骤注释（必须）：
  - `# SECURITY:` 鉴权/签名/权限/脱敏
  - `# IMPORTANT:` 不可违反的协议/兼容/幂等/重试边界
  - `# NOTE:` 非直观的性能/资源决策（连接池复用、缓存 TTL）
- 禁止：过期注释；无跟踪号的长期 TODO；任何密钥/真实 token/用户隐私

## 开发纪律（给代理）
- 改动策略：Bugfix 最小化；未明确要求不要顺手重构
- 依赖策略：新增依赖必须先在 `pyproject.toml` 明确，并用 `uv sync` 验证可安装
- 质量门禁：提交前至少跑 `uv run ruff check .`、`uv run mypy .`、`uv run pytest -q`（或相关子集）
- 安全：不要把 `Authorization`、密钥、用户隐私写进日志/异常 details
- API 设计：新增接口优先补齐 schema + 错误码 + 测试（至少覆盖 1 个失败路径）
- 资源使用：避免每请求创建 `httpx.AsyncClient`；优先复用 `lifespan` 资源

## Cursor/Copilot 规则
- 未发现 `.cursor/rules/`、`.cursorrules`、`.github/copilot-instructions.md`（后续加入需同步更新本文件）
