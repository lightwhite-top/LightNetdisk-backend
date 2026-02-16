from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from lightnetdisk_backend.core.errors import AppError
from lightnetdisk_backend.core.request_context import get_request_id

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    """注册全局异常处理器, 统一错误响应结构。"""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        """处理业务异常并透出标准错误码。"""
        payload: dict[str, Any] = {
            "error": {
                "code": exc.code,
                "message": exc.message,
                "request_id": get_request_id(),
                "details": exc.details or {},
            }
        }
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """处理请求参数校验失败。"""
        payload = {
            "error": {
                "code": "VALIDATION_ERROR",
                "message": "请求参数校验失败",
                "request_id": get_request_id(),
                "details": {"errors": exc.errors()},
            }
        }
        return JSONResponse(status_code=422, content=payload)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        """处理框架层 HTTP 异常。"""
        payload = {
            "error": {
                "code": "HTTP_ERROR",
                "message": exc.detail if isinstance(exc.detail, str) else "HTTP 错误",
                "request_id": get_request_id(),
                "details": {"status": exc.status_code},
            }
        }
        return JSONResponse(status_code=exc.status_code, content=payload)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        """兜底处理未知异常, 避免内部细节泄漏给调用方。"""
        # SECURITY: 仅记录异常栈, 响应体返回通用错误信息。
        logger.exception("unhandled error")
        payload = {
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "服务内部错误",
                "request_id": get_request_id(),
                "details": {},
            }
        }
        return JSONResponse(status_code=500, content=payload)
