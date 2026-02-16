from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

from lightnetdisk_backend.core.request_context import reset_request_id, set_request_id


class RequestIdMiddleware(BaseHTTPMiddleware):
    """为每个请求注入 request_id, 并回写响应头。"""

    def __init__(self, app: ASGIApp, *, header_name: str) -> None:
        super().__init__(app)
        self._header_name = header_name

    async def dispatch(
        self, request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        """在请求生命周期中设置并回收 request_id。"""
        request_id = request.headers.get(self._header_name) or str(uuid.uuid4())
        token = set_request_id(request_id)
        try:
            response: Response = await call_next(request)
        finally:
            # IMPORTANT: 无论是否抛错都要重置上下文, 避免串请求污染。
            reset_request_id(token)

        response.headers[self._header_name] = request_id
        return response
