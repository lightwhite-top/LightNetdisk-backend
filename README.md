# lightnetdisk-ai-backend

FastAPI + uv(包管理) 的后端基础框架，包含：配置管理、日志规范、请求 request_id、统一错误响应，以及智谱大模型(HTTP)的最小调用示例。

## 本地开发

1) 创建虚拟环境并安装依赖

```bash
uv venv
uv sync
```

2) 配置环境变量

复制并修改 `.env.example` 为 `.env`：

```bash
cp .env.example .env
```

其中 `ZHIPU_API_KEY` 建议使用控制台提供的 `APIKey.Secret`（包含一个点号），服务端会按官方实现签发短期 JWT 并在内存中做短缓存。

3) 启动

```bash
uv run uvicorn lightnetdisk_backend.main:app --reload --host 0.0.0.0 --port 8000
```

4) 验证

健康检查：

```bash
curl -s http://127.0.0.1:8000/healthz
```

智谱简单对话：

```bash
curl -s http://127.0.0.1:8000/api/v1/ai/chat \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"你好，用一句话介绍你自己"}'
```

## 代码质量

```bash
uv run ruff check .
uv run ruff format .
uv run mypy .
uv run pytest -q
```
