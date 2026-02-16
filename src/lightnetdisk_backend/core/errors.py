from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AppError(Exception):
    """统一业务异常, 供全局异常处理器转换为标准错误响应。"""

    code: str
    message: str
    status_code: int = 400
    details: dict[str, Any] | None = None
