"""Real guest cookies and local HTTP ownership checks; no model execution."""
import asyncio
import base64
import hashlib
import hmac
import json
import time

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.auth import Identity
from backend.main import create_app
from backend.worker import Worker
from backend.tests.test_workflow import REQUEST, settings


def test_demo_has_private_real_sample_and_no_model_calls(settings):
    settings.auth_mode = "firebase"
    settings.firebase_project_id = "omnis-asl"
    # Deliberately configure a key: guest policy must pause before any request.
    settings.gemini_api_key = SecretStr("unit-test-only-not-a-real-key")
    app = create_app(settings, start_worker=False)
    with TestClient(app) as first, TestClient(app) as second:
        assert first.get("/api/auth/config").json()["demo_enabled"]
        response = first.post("/api/auth/demo")
        assert response.status_code == 200
        assert "HttpOnly" in response.headers["set-cookie"]
        assert "SameSite=strict" in response.headers["set-cookie"]
        user = response.json()
        assert user["is_demo"] and user["uid"].startswith("demo-")
        assert first.get("/api/auth/me").json() == user
        initial = first.get("/api/runs").json()
        assert len(initial) == 1 and initial[0]["source"] == "fixture"
        asyncio.run(Worker(app.state.store, settings).process(initial[0]["id"]))
        run = first.get("/api/runs/" + initial[0]["id"]).json()
        assert run["state"] == "AWAITING_CONFIGURATION"
        assert run["artifacts"]["repository"]["data"]["files"]
        assert "diagnosis" not in run["artifacts"] and not run["usage"]
        assert first.post("/api/runs/" + run["id"] + "/resume").status_code == 409
        caps = first.get("/api/capabilities").json()
        assert caps["demo"] and not caps["model_configured"] and not caps["github_release_enabled"]
        assert second.get("/api/runs").status_code == 401
        assert second.post("/api/auth/demo").status_code == 200
        assert second.get("/api/auth/me").json()["uid"] != user["uid"]
        for path in ("", "/evidence", "/integrity", "/bundle.zip", "/release-preview"):
            assert second.get("/api/runs/" + run["id"] + path).status_code == 404
        assert first.get("/api/runs/" + run["id"] + "/integrity").json()["integrity_valid"]


def test_demo_limits_integrations_and_survives_reload(settings):
    settings.auth_mode = "password"
    app = create_app(settings, start_worker=False)
    with TestClient(app) as client:
        client.post("/api/auth/demo").raise_for_status()
        assert client.post("/api/runs", json={**REQUEST, "source": "github", "repository": "pallets/itsdangerous"}).status_code == 403
        assert client.post("/api/github/connection", json={"token": "test-token-never-sent"}).status_code == 403
        for _ in range(2):
            assert client.post("/api/runs", json=REQUEST).status_code == 201
        assert client.post("/api/runs", json=REQUEST).status_code == 409
        assert client.get("/api/auth/me").json()["is_demo"]
        client.post("/api/auth/logout").raise_for_status()
        assert client.get("/api/auth/me").status_code == 401


def test_demo_cookie_tampering_expiry_and_wrong_identity_fail(settings):
    identity = Identity(settings, None)
    user, token, _ = identity.demo_session()
    assert identity.demo_identity(token).uid == user.uid
    assert identity.demo_identity(token[:-1] + ("a" if token[-1] != "a" else "b")) is None
    assert identity.demo_identity("malformed") is None
    for uid, expiry in (("local-owner", time.time() + 600), (user.uid, time.time() - 1), (user.uid, time.time() + 86400)):
        payload = base64.urlsafe_b64encode(json.dumps({"uid": uid, "exp": int(expiry)}).encode()).decode().rstrip("=")
        signature = hmac.new(identity.demo_key(), payload.encode(), hashlib.sha256).hexdigest()
        assert identity.demo_identity(payload + "." + signature) is None


def test_explicit_invalid_identity_never_falls_back_to_guest(settings):
    with TestClient(create_app(settings, start_worker=False)) as client:
        client.post("/api/auth/demo").raise_for_status()
        assert client.get("/api/auth/me").status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": "Bearer invalid"}).status_code == 401


@pytest.mark.parametrize("enabled,key", [(False, "x" * 48), (True, "")])
def test_demo_disabled_or_missing_signing_key(settings, enabled, key):
    settings.demo_enabled = enabled
    settings.dev_token = SecretStr(key)
    settings.auth_mode = "password"
    with TestClient(create_app(settings, start_worker=False)) as client:
        assert not client.get("/api/auth/config").json()["demo_enabled"]
        assert client.post("/api/auth/demo").status_code == 503
