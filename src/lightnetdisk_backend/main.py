from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from lightnetdisk_backend.api.router import api_router
from lightnetdisk_backend.core.exception_handlers import register_exception_handlers
from lightnetdisk_backend.core.logging import configure_logging
from lightnetdisk_backend.core.settings import get_settings
from lightnetdisk_backend.middlewares.request_id import RequestIdMiddleware


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """应用生命周期: 初始化并回收全局资源。"""
    settings = get_settings()
    configure_logging(settings.log_level)

    # NOTE: 复用全局 AsyncClient, 避免每请求建连导致性能抖动。
    timeout = httpx.Timeout(settings.zhipu_timeout_s)
    app.state.http_client = httpx.AsyncClient(timeout=timeout)
    try:
        yield
    finally:
        await app.state.http_client.aclose()


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例。"""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        lifespan=lifespan,
    )

    app.add_middleware(RequestIdMiddleware, header_name=settings.request_id_header)
    register_exception_handlers(app)
    app.include_router(api_router)

    return app


app = create_app()
