from __future__ import annotations

import contextvars

_request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar("request_id", default="-")


def set_request_id(request_id: str) -> contextvars.Token[str]:
    """设置当前上下文的 request_id。"""
    return _request_id_var.set(request_id)


def reset_request_id(token: contextvars.Token[str]) -> None:
    """恢复 request_id 到先前上下文。"""
    _request_id_var.reset(token)


def get_request_id() -> str:
    """获取当前上下文 request_id。"""
    return _request_id_var.get()
