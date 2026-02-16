from __future__ import annotations

from fastapi.testclient import TestClient

from lightnetdisk_backend.main import create_app


def test_healthz_ok() -> None:
    app = create_app()
    with TestClient(app) as client:
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}
