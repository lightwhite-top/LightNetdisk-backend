from __future__ import annotations

from typing import cast

import httpx
from fastapi import APIRouter, Depends, Request

from lightnetdisk_backend.clients.zhipu import ZhipuClient
from lightnetdisk_backend.core.errors import AppError
from lightnetdisk_backend.core.request_context import get_request_id
from lightnetdisk_backend.core.settings import Settings, get_settings
from lightnetdisk_backend.schemas.ai import ChatRequest, ChatResponse

router = APIRouter(prefix="/ai", tags=["ai"])


def get_zhipu_client(request: Request, settings: Settings = Depends(get_settings)) -> ZhipuClient:
    """构造智谱客户端依赖, 并在未配置时快速失败。"""
    # IMPORTANT: 未配置密钥时直接返回 503, 避免进入上游调用分支。
    if not settings.zhipu_api_key:
        raise AppError(
            code="AI_NOT_CONFIGURED",
            message="ZHIPU_API_KEY 未配置",
            status_code=503,
        )

    http_client = cast(httpx.AsyncClient, request.app.state.http_client)
    return ZhipuClient(http_client=http_client, settings=settings)


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    client: ZhipuClient = Depends(get_zhipu_client),
    settings: Settings = Depends(get_settings),
) -> ChatResponse:
    """调用智谱对话模型并返回统一响应。

    Raises:
        AppError: 当配置缺失、上游超时、上游异常或响应解析失败时抛出。
    """
    result = await client.chat(
        prompt=payload.prompt,
        model=settings.zhipu_model,
        temperature=0.7,
        top_p=0.9,
    )

    # IMPORTANT: 按接口约定始终返回上游原始报文 raw。
    return ChatResponse(
        request_id=get_request_id(),
        model=result.model,
        text=result.text,
        raw=result.raw,
    )
