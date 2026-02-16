from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from lightnetdisk_backend.clients.zhipu_auth import get_bearer_token
from lightnetdisk_backend.core.errors import AppError
from lightnetdisk_backend.core.request_context import get_request_id
from lightnetdisk_backend.core.settings import Settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatResult:
    model: str
    text: str
    raw: dict[str, Any]


class ZhipuClient:
    def __init__(self, *, http_client: httpx.AsyncClient, settings: Settings) -> None:
        self._http = http_client
        self._settings = settings

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.3, min=0.3, max=2.0),
        retry=retry_if_exception_type(httpx.TransportError),
    )
    async def chat(
        self,
        *,
        prompt: str,
        model: str,
        temperature: float,
        top_p: float,
    ) -> ChatResult:
        """调用智谱 chat/completions 接口并提取文本结果。

        Args:
            prompt: 用户输入。
            model: 模型名。
            temperature: 采样温度。
            top_p: nucleus sampling 参数。

        Raises:
            AppError: 超时、上游错误或响应不可解析时抛出。
        """
        url = str(self._settings.zhipu_base_url)
        # SECURITY: APIKey.Secret 不直接透传, 统一转换为短期 Bearer token。
        bearer = get_bearer_token(self._settings.zhipu_api_key or "")
        headers = {
            "Authorization": f"Bearer {bearer}",
            "Content-Type": "application/json",
        }
        body: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": self._settings.ai_system_prompt},
                {"role": "user", "content": prompt},
            ],
            "request_id": get_request_id(),
            "temperature": temperature,
            "top_p": top_p,
        }

        try:
            resp = await self._http.post(url, headers=headers, json=body)
        except httpx.TimeoutException as e:
            raise AppError(code="AI_TIMEOUT", message="智谱请求超时", status_code=504) from e

        if resp.status_code >= 400:
            # SECURITY: 日志记录上游错误时做截断, 避免泄漏过多敏感信息。
            logger.warning(
                "zhipu http error", extra={"status": resp.status_code, "body": resp.text}
            )
            raise AppError(
                code="AI_UPSTREAM_ERROR",
                message="智谱接口返回错误",
                status_code=502,
                details={"status": resp.status_code, "body": _safe_truncate(resp.text)},
            )

        data = resp.json()
        if isinstance(data, dict) and isinstance(data.get("error"), dict):
            raise AppError(
                code="AI_UPSTREAM_ERROR",
                message="智谱接口返回错误",
                status_code=502,
                details={"error": data.get("error")},
            )

        # IMPORTANT: 仅从 choices[0].message.content 取文本, 保持输出稳定。
        text = _extract_assistant_text(data)
        if not text:
            raise AppError(
                code="AI_BAD_RESPONSE",
                message="智谱响应解析失败",
                status_code=502,
                details={"body": data},
            )

        return ChatResult(model=model, text=text, raw=data)


def _extract_assistant_text(data: dict[str, Any]) -> str:
    """从上游响应中提取 assistant 文本内容。"""
    try:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            return ""
        message = choices[0].get("message")
        if not isinstance(message, dict):
            return ""
        content = message.get("content")
        if isinstance(content, str):
            return content
        return ""
    except Exception:
        return ""


def _safe_truncate(text: str, *, max_len: int = 2000) -> str:
    """截断文本, 避免日志/错误体过大。"""
    if len(text) <= max_len:
        return text
    return text[: max_len - 3] + "..."
