"""Real guest cookies and local HTTP ownership checks; no model execution."""
import asyncio
import base64
import hashlib
import hmac
import json
import time
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.auth import Identity
from backend.main import create_app
from backend.public_demo import LIVE_PREFIX, TWO_FILE_DEMO_REVISION, PublicDemo, live_sample_request
from backend.invoice_demo_fixture import INVOICE_REPOSITORY, invoice_fixture_index
from backend.repository import fixture_index
from backend.router import RouterProvider
from backend.worker import Worker
from backend.tests.test_workflow import REQUEST, TestProvider, settings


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


@pytest.mark.parametrize("selected_provider", ["groq", "gemini", "openrouter"])
def test_live_demo_uses_one_fixed_run_with_durable_shared_quota(settings, monkeypatch, selected_provider):
    for name in ("groq", "gemini", "openrouter"):
        setattr(settings, name + "_api_key", SecretStr(f"unit-test-{name}"))
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_PROVIDER", "groq")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "1")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_WHATSAPP", "15550101234")
    monkeypatch.delenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", raising=False)
    runner = SimpleNamespace(availability=AsyncMock(return_value={"available": True}))
    monkeypatch.setattr("backend.main.configured_runner", lambda _: runner)
    model_calls = []
    paths = {"invoice.py", "line_items.py", "money.py", "promotions.py", "shipping.py", "taxes.py"}
    index = invoice_fixture_index()
    github = AsyncMock(side_effect=AssertionError("The bundled invoice should not fetch GitHub"))
    monkeypatch.setattr("backend.worker.github_index", github)

    async def generate(provider, stage, context, schema):
        name, _, _, key = provider.selection(stage)
        assert name == selected_provider and key == f"unit-test-{selected_provider}"
        assert provider.settings.model_attempts == 1
        assert paths | {"test_invoice_pipeline.py"} <= {file["path"] for file in context["repository"]["files"]}
        model_calls.append(stage)
        result, usage = await TestProvider().generate(stage, context, schema)
        data = result.model_dump()
        if stage == "plan":
            data["changes"] = [{"path": path, "rationale": "Restore the module's invoice contract."} for path in sorted(paths)]
            return schema.model_validate(data), usage
        return schema.model_validate_json(result.model_dump_json().replace("checkout.py", "invoice.py")), usage

    monkeypatch.setattr(RouterProvider, "generate", generate)
    app = create_app(settings, start_worker=False)
    with TestClient(app) as explorer, TestClient(app) as visitor:
        config = explorer.get("/api/auth/config").json()
        assert config["demo_live_models"] and config["demo_live_default"] == "groq"
        assert config["demo_live_providers"] == ["groq", "gemini", "openrouter"]
        assert explorer.post("/api/auth/demo").status_code == 200
        read_only = explorer.get("/api/runs").json()[0]
        asyncio.run(Worker(app.state.store, settings).process(read_only["id"]))
        assert model_calls == []
        visitor.post(f"/api/auth/demo?live=true&provider={selected_provider}").raise_for_status()
        live = visitor.get("/api/runs").json()[0]
        assert live["source"] == "fixture" and live["repository"] == INVOICE_REPOSITORY
        assert visitor.get("/api/auth/me").json()["uid"].startswith(f"demo-live-{selected_provider}-")
        assert visitor.post("/api/auth/demo?live=true").status_code == 409
        assert visitor.post("/api/runs", json=REQUEST).status_code == 403
        assert explorer.get(f"/api/runs/{live['id']}").status_code == 404
        asyncio.run(Worker(app.state.store, settings).process(live["id"]))
        assert model_calls == ["issue", "diagnosis", "plan"]
        run = visitor.get(f"/api/runs/{live['id']}").json()
        assert run["state"] == "AWAITING_APPROVAL"
        indexed = run["artifacts"]["repository"]["data"]
        assert indexed["revision"] == index["revision"]
        assert indexed["test_files"] == ["test_invoice_pipeline.py"]
        assert all(file["syntax_error"] is None for file in indexed["files"])
        assert {change["path"] for change in run["artifacts"]["plan"]["data"]["changes"]} == paths
        github.assert_not_awaited()
        assert "tests" not in run["artifacts"]
        assert visitor.post(f"/api/runs/{live['id']}/release",
                            json={"proof_hash": "a" * 64, "action": "github_pr"}).status_code == 403
        approval = visitor.post(f"/api/runs/{live['id']}/approve",
                                json={"plan_hash": run["artifacts"]["plan"]["sha256"]})
        assert approval.json()["state"] == "SANDBOX_INITIALIZATION"

    with TestClient(create_app(settings, start_worker=False)) as another:
        config = another.get("/api/auth/config").json()
        assert not config["demo_live_models"] and config["demo_limit_reached"]
        assert config["demo_reset_url"].startswith("https://wa.me/15550101234?text=")
        other_provider = "openrouter" if selected_provider == "groq" else "groq"
        exhausted = another.post(f"/api/auth/demo?live=true&provider={other_provider}")
        assert exhausted.status_code == 429 and exhausted.json()["demo_reset_url"] == config["demo_reset_url"]
        assert another.post("/api/auth/demo").status_code == 200


def test_live_demo_fails_closed_after_expiry(settings, monkeypatch):
    settings.groq_api_key = SecretStr("unit-test-demo-key")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "1")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", "2000-01-01T00:00:00+00:00")
    with TestClient(create_app(settings, start_worker=False)) as client:
        assert not client.get("/api/auth/config").json()["demo_live_models"]
        assert client.post("/api/auth/demo?live=true").status_code == 409
        assert client.post("/api/auth/demo").status_code == 200


@pytest.mark.parametrize("provider", ["groq", "gemini", "openrouter"])
def test_live_fixture_reuses_only_the_selected_render_provider(settings, provider):
    keys = {name + "_api_key": SecretStr(f"unit-test-{name}") for name in ("groq", "gemini", "openrouter")}
    base = settings.model_copy(update=keys)
    demo = PublicDemo(provider=provider, total_runs=1, expires_at=None)
    scoped = demo.model_settings(None, base, LIVE_PREFIX + "test", fixed_fixture=True)
    assert scoped.provider == scoped.reviewer_provider == provider
    assert getattr(scoped, provider + "_api_key") == keys[provider + "_api_key"]
    assert all(not getattr(scoped, name).get_secret_value() for name in keys if name != provider + "_api_key")
    assert not demo.model_settings(None, base, "demo-read-only", fixed_fixture=True).model_ready
    assert not demo.model_settings(None, base, LIVE_PREFIX + "test", fixed_fixture=False).model_ready
    assert not PublicDemo(provider=provider, total_runs=0).enabled(base)


def test_live_demo_rejects_a_mismatched_github_snapshot(settings, monkeypatch):
    def different_revision(repository, revision, runtime_settings):
        return {**fixture_index(), "revision": "a" * 40}

    monkeypatch.setattr("backend.worker.github_index", AsyncMock(side_effect=different_revision))
    run = {**live_sample_request(TWO_FILE_DEMO_REVISION), "owner_uid": LIVE_PREFIX + "groq-" + "0" * 32}
    with pytest.raises(ValueError, match="pinned live-demo snapshot"):
        asyncio.run(Worker(None, settings).load_repository(run))


def test_quota_reset_is_owner_only_and_preserves_existing_demo_runs(settings, monkeypatch):
    settings.auth_mode = "password"
    settings.groq_api_key = SecretStr("unit-test-demo-key")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "1")
    monkeypatch.delenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", raising=False)
    runner = SimpleNamespace(availability=AsyncMock(return_value={"available": True}))
    monkeypatch.setattr("backend.main.configured_runner", lambda _: runner)
    app = create_app(settings, start_worker=False)
    with TestClient(app) as owner:
        auth = {"email": "owner@example.test", "password": "test-password-for-local-ci"}
        registered = owner.post("/api/auth/register", json=auth)
        registered.raise_for_status()
        monkeypatch.setenv("OMNIS_PUBLIC_DEMO_ADMIN_UID", registered.json()["uid"])
        assert owner.post("/api/demo/quota/reset", json={"expected_used": 0}).status_code == 403

    configured = create_app(settings, start_worker=False)
    with TestClient(configured) as owner, TestClient(configured) as other, TestClient(configured) as guest:
        assert guest.get("/api/demo/quota").status_code == 401
        owner.post("/api/auth/login", json=auth).raise_for_status()
        other.post("/api/auth/register", json={**auth, "email": "other@example.test"}).raise_for_status()
        guest.post("/api/auth/demo?live=true").raise_for_status()
        run_id = guest.get("/api/runs").json()[0]["id"]
        assert owner.get("/api/profile").json()["can_manage_demo_quota"]
        assert owner.get("/api/demo/quota").json() == {"used": 1, "limit": 1}
        for visitor in (guest, other):
            assert visitor.post("/api/demo/quota/reset", json={"expected_used": 1}).status_code == 403
        assert owner.post("/api/demo/quota/reset", json={"expected_used": 0}).status_code == 409
        assert owner.post("/api/demo/quota/reset", json={"expected_used": 1}).json() == {"used": 0, "limit": 1}
        assert guest.get(f"/api/runs/{run_id}").status_code == 200
        assert not guest.get("/api/auth/config").json()["demo_limit_reached"]
        with TestClient(configured) as next_guest:
            next_guest.post("/api/auth/demo?live=true").raise_for_status()
            assert next_guest.get("/api/runs").json()[0]["id"] != run_id
        assert owner.get("/api/demo/quota").json() == {"used": 1, "limit": 1}
