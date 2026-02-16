from __future__ import annotations

from fastapi.testclient import TestClient
from pytest import MonkeyPatch

from lightnetdisk_backend.core.settings import get_settings
from lightnetdisk_backend.main import create_app


def test_ai_chat_without_api_key_returns_503(monkeypatch: MonkeyPatch) -> None:
    monkeypatch.setenv("ZHIPU_API_KEY", "")
    get_settings.cache_clear()

    app = create_app()
    with TestClient(app) as client:
        resp = client.post("/api/v1/ai/chat", json={"prompt": "hi"})
        assert resp.status_code == 503
        body = resp.json()
        assert body["error"]["code"] == "AI_NOT_CONFIGURED"

    get_settings.cache_clear()
