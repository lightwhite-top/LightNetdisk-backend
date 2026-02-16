from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    """AI 对话请求参数。"""

    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(min_length=1, max_length=8000)


class ChatResponse(BaseModel):
    """AI 对话响应体。"""

    model_config = ConfigDict(extra="forbid")

    request_id: str
    model: str
    text: str
    raw: dict[str, Any]
