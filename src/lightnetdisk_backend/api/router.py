from __future__ import annotations

from fastapi import APIRouter

from lightnetdisk_backend.api.v1.router import router as v1_router

api_router = APIRouter()


@api_router.get("/healthz", tags=["system"])
async def healthz() -> dict[str, str]:
    """基础健康检查接口。"""
    return {"status": "ok"}


api_router.include_router(v1_router)
