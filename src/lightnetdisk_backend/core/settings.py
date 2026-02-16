from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, TypeAdapter
from pydantic_settings import BaseSettings, SettingsConfigDict

_ANY_HTTP_URL = TypeAdapter(AnyHttpUrl)


DEFAULT_ZHIPU_BASE_URL: AnyHttpUrl = _ANY_HTTP_URL.validate_python(
    "https://open.bigmodel.cn/api/paas/v4/chat/completions"
)


class Settings(BaseSettings):
    """应用配置模型 (从环境变量与 .env 加载)。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "lightnetdisk-ai-backend"
    version: str = "0.1.0"
    env: Literal["local", "dev", "prod"] = "local"
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    request_id_header: str = "X-Request-ID"

    zhipu_api_key: str | None = None
    zhipu_base_url: AnyHttpUrl = DEFAULT_ZHIPU_BASE_URL
    zhipu_model: str = "glm-4-flash"
    zhipu_timeout_s: float = 30.0

    ai_system_prompt: str = "You are a helpful assistant."


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """获取缓存后的全局配置对象。"""
    return Settings()
