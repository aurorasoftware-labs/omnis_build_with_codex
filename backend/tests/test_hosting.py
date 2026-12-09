from fastapi.testclient import TestClient
import pytest

from backend.hosting import hosted_settings
from backend.main import create_app
from backend.tests.test_workflow import settings


def test_built_frontend_preserves_api_and_cannot_expose_host_files(settings, tmp_path):
    dist = tmp_path / "dist"
    dist.mkdir()
    (dist / "index.html").write_text("<html>OMNIS built frontend</html>")
    (dist / "app.js").write_text("/* built asset */")
    (tmp_path / "private.txt").write_text("must remain private")
    settings.serve_frontend = True
    settings.frontend_dist = dist
    with TestClient(create_app(settings, start_worker=False)) as client:
        assert "OMNIS built frontend" in client.get("/").text
        assert client.get("/app.js").status_code == 200
        assert client.get("/api/health").json()["service"] == "omnis"
        assert client.get("/api/runs").status_code == 401
        for path in ("/api/missing", "/.env", "/backend/config.py", "/%2e%2e/private.txt"):
            response = client.get(path)
            assert response.status_code == 404
            assert "must remain private" not in response.text


def test_frontend_missing_build_fails_explicitly(settings, tmp_path):
    settings.serve_frontend = True
    settings.frontend_dist = tmp_path / "missing"
    with pytest.raises(RuntimeError, match="Build the frontend"):
        create_app(settings, start_worker=False)


def test_render_origin_uses_only_valid_platform_metadata(settings, monkeypatch):
    settings.environment = "production"
    settings.serve_frontend = True
    settings.allowed_origins = ""
    for invalid in ("", "*.onrender.com", "x.onrender.com/evil", "x.onrender.com.attacker.test"):
        monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", invalid)
        with pytest.raises(RuntimeError, match="valid Render"):
            hosted_settings(settings)
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "omnis-api-123.onrender.com")
    resolved = hosted_settings(settings)
    assert resolved.allowed_origins == "https://omnis-api-123.onrender.com"
    assert resolved.allowed_hosts == "omnis-api-123.onrender.com"
    settings.allowed_origins = "https://custom.example.test"
    assert hosted_settings(settings).allowed_origins == settings.allowed_origins
