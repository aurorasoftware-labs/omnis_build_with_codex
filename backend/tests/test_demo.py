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
import httpx
from pydantic import SecretStr
import pytest

from backend.auth import Identity
from backend.cloudflare_ai import CloudflareAI
from backend.contracts import NormalizedIssue
from backend.demo_repair import DemoRepairEdits
from backend.main import create_app
from backend.public_demo import LIVE_PREFIX, TWO_FILE_DEMO_REVISION, PublicDemo, live_sample_request
from backend.invoice_demo_fixture import INVOICE_REPOSITORY, invoice_fixture_index
from backend.repository import fixture_index
from backend.router import ProviderResponseError, RouterProvider
from backend.turnstile import ACTION, VERIFY_URL
from backend.worker import Worker
from backend.tests.test_repair import RunnerDouble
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


@pytest.mark.parametrize(("selected_provider", "repair_mode"), [
    ("groq", None), ("gemini", None), ("openrouter", None),
    ("auto", None), ("auto", "split"), ("auto", "rate-limit"),
])
def test_live_demo_uses_one_fixed_run_with_durable_shared_quota(settings, monkeypatch, selected_provider, repair_mode):
    for name in ("groq", "gemini", "openrouter"):
        setattr(settings, name + "_api_key", SecretStr(f"unit-test-{name}"))
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_PROVIDER", "groq")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "1")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_WHATSAPP", "15550101234")
    monkeypatch.delenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", raising=False)
    monkeypatch.setenv("OMNIS_CLOUDFLARE_ACCOUNT_ID", "1" * 32)
    monkeypatch.setenv("OMNIS_CLOUDFLARE_API_TOKEN", "unit-test-cloudflare")
    runner = RunnerDouble()
    monkeypatch.setattr("backend.main.configured_runner", lambda _: runner)
    model_calls = []
    repair_scopes = []
    paths = {"invoice.py", "line_items.py", "money.py", "promotions.py", "shipping.py", "taxes.py"}
    index = invoice_fixture_index()
    github = AsyncMock(side_effect=AssertionError("The bundled invoice should not fetch GitHub"))
    monkeypatch.setattr("backend.worker.github_index", github)

    async def generate(provider, stage, context, schema):
        name, _, _, key = provider.selection(stage)
        assert key == f"unit-test-{name}"
        assert provider.settings.model_attempts == 1
        batch = context.get("repair_batch")
        included = {file["path"] for file in context["repository"]["files"]}
        if batch:
            batch_targets = {change["path"] for change in context["approved_plan"]["changes"]}
            assert included & paths == batch_targets
            assert "test_invoice_pipeline.py" in included
            assert len(batch["prior_validated_edits"]) == (0, 2, 5)[batch["number"] - 1]
        else:
            assert paths | {"test_invoice_pipeline.py"} <= included
        model_calls.append((stage, name))
        if selected_provider == "auto":
            if stage == "repair" and repair_mode and not batch:
                raise ProviderResponseError(name, 413 if repair_mode == "split" else 429)
            if name in {"groq", "openrouter"}:
                raise ProviderResponseError(name, 429)
            if name == "cloudflare" and stage == "diagnosis":
                raise ValueError("test-only invalid output")
        else:
            assert name == selected_provider
        if stage == "repair":
            repair_scopes.append(included & paths)
            assert schema is DemoRepairEdits
            assert "diagnosis" not in context
            assert len(context["baseline_tests"]["stdout_tail"]) <= 1800
            fixes = {
                "invoice.py": ("- self.discount_cents + self.delivery_cents", "- self.discount_cents + self.delivery_cents + self.tax_cents"),
                "line_items.py": ("extended = item.unit_cents", "extended = item.unit_cents * item.quantity"),
                "money.py": ("rounding=ROUND_DOWN", "rounding='ROUND_HALF_UP'"),
                "promotions.py": ("percentage(cart.gross_cents,", "percentage(cart.eligible_cents,"),
                "shipping.py": ("if cart.gross_cents >=", "if cart.gross_cents - discount.total_cents >="),
                "taxes.py": ("base = cart.taxable_cents", "base = cart.taxable_cents - discount.taxable_share_cents"),
            }
            edits = [{"path": file["path"], "original_sha256": file["sha256"],
                      "old": fixes[file["path"]][0], "new": fixes[file["path"]][1]}
                     for file in context["repository"]["files"] if file["path"] in fixes]
            if name == "cloudflare":
                edits[0]["old"] = "excerpt missing from the snapshot"
            return schema(summary="Restore invoice calculation rules.", edits=edits), {"provider": name}
        if stage == "review":
            assert context["actual_patch"]["changed_files"]
            return schema(decision="approve", summary="The recorded evidence supports the repair scope.", concerns=[],
                          required_corrections=[], tests_adequate=True), {"provider": name}
        result, usage = await TestProvider().generate(stage, context, schema)
        usage["provider"] = name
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
        assert config["demo_live_providers"] == ["groq", "openrouter", "gemini"]
        assert config["demo_live_fallback_order"] == ["groq", "openrouter", "cloudflare", "gemini"]
        assert explorer.post("/api/auth/demo").status_code == 200
        read_only = explorer.get("/api/runs").json()[0]
        asyncio.run(Worker(app.state.store, settings).process(read_only["id"]))
        assert model_calls == []
        provider_query = "" if selected_provider == "auto" else f"&provider={selected_provider}"
        visitor.post("/api/auth/demo?live=true" + provider_query).raise_for_status()
        live = visitor.get("/api/runs").json()[0]
        assert live["source"] == "fixture" and live["repository"] == INVOICE_REPOSITORY
        assert visitor.get("/api/auth/me").json()["uid"].startswith(f"demo-live-{selected_provider}-")
        assert visitor.post("/api/auth/demo?live=true").status_code == 409
        assert visitor.post("/api/runs", json=REQUEST).status_code == 403
        assert explorer.get(f"/api/runs/{live['id']}").status_code == 404
        asyncio.run(Worker(app.state.store, settings).process(live["id"]))
        run = visitor.get(f"/api/runs/{live['id']}").json()
        if selected_provider == "auto":
            stages = ("issue", "diagnosis", "plan")
            assert model_calls == [(stage, name) for stage in stages for name in
                                   (config["demo_live_fallback_order"] if stage == "diagnosis" else config["demo_live_fallback_order"][:3])]
            assert [entry["provider"] for entry in run["usage"]] == ["cloudflare", "gemini", "cloudflare"]
            assert any("groq (HTTP 429)" in event["message"] for event in run["events"])
            assert "test-only invalid output" not in json.dumps(run)
        else:
            assert model_calls == [(stage, selected_provider) for stage in ("issue", "diagnosis", "plan")]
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
        if selected_provider == "auto":
            asyncio.run(Worker(app.state.store, settings, runner=runner).process(live["id"]))
            finished = visitor.get(f"/api/runs/{live['id']}").json()
            split_recorded = any("smaller batches" in event["message"] for event in finished["events"])
            assert split_recorded == (repair_mode == "split")
            if repair_mode == "rate-limit":
                assert finished["state"] == "FAILED"
                assert "HTTP 429" in finished["error"]
                assert "patch" not in finished["artifacts"]
                assert runner.calls == 1
            else:
                assert finished["state"] == "AWAITING_RELEASE_APPROVAL", finished["error"]
                assert {change["path"] for change in finished["artifacts"]["patch"]["data"]["changes"]} == paths
                expected_scopes = [{"line_items.py", "money.py"}, {"promotions.py", "shipping.py", "taxes.py"}, {"invoice.py"}]
                if repair_mode != "split":
                    expected_scopes = [paths]
                assert repair_scopes == [scope for scope in expected_scopes for _ in range(2)]
                expected_usage = [("repair", "gemini")] * len(expected_scopes) + [("review", "cloudflare")]
                assert [(item["stage"], item["provider"]) for item in finished["usage"]][-len(expected_usage):] == expected_usage
                assert runner.calls == 2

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


def test_cloudflare_chat_adapter_requests_json_schema(settings, monkeypatch):
    settings.model_attempts = 1
    account = "a" * 32
    cloudflare = CloudflareAI(account_id=account, api_token="unit-test-cloudflare")

    def request_handler(request):
        assert str(request.url) == f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer unit-test-cloudflare"
        body = json.loads(request.content)
        assert body["model"] == "@cf/openai/gpt-oss-20b"
        assert body["response_format"]["json_schema"]["schema"] == NormalizedIssue.model_json_schema()
        output = {"actual_behavior": "Wrong total", "expected_behavior": "Correct total",
                  "reproduction_steps": ["Build an invoice"], "missing_information": [], "relevant_paths": []}
        return httpx.Response(200, json={"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(output)}}]})

    original_client = httpx.AsyncClient
    monkeypatch.setattr("backend.router.httpx.AsyncClient", lambda **kwargs:
                        original_client(transport=httpx.MockTransport(request_handler), **kwargs))
    output, usage = asyncio.run(RouterProvider(settings, cloudflare=cloudflare).generate("issue", {}, NormalizedIssue))
    assert output.actual_behavior == "Wrong total"
    assert usage["provider"] == "cloudflare"


def test_automatic_demo_uses_cloudflare_alone_and_reports_exhaustion(settings, monkeypatch):
    monkeypatch.setenv("OMNIS_CLOUDFLARE_ACCOUNT_ID", "1" * 32)
    monkeypatch.setenv("OMNIS_CLOUDFLARE_API_TOKEN", "unit-test-cloudflare")
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "1")
    monkeypatch.delenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", raising=False)
    runner = SimpleNamespace(availability=AsyncMock(return_value={"available": True}))
    monkeypatch.setattr("backend.main.configured_runner", lambda _: runner)

    async def fail(provider, stage, context, schema):
        assert provider.selection(stage)[0] == "cloudflare"
        raise ProviderResponseError("cloudflare", 503)

    monkeypatch.setattr(RouterProvider, "generate", fail)
    app = create_app(settings, start_worker=False)
    with TestClient(app) as guest:
        assert guest.get("/api/auth/config").json()["demo_live_fallback_order"] == ["cloudflare"]
        guest.post("/api/auth/demo?live=true").raise_for_status()
        assert guest.get("/api/capabilities").json()["model_configured"]
        run_id = guest.get("/api/runs").json()[0]["id"]
        asyncio.run(Worker(app.state.store, settings).process(run_id))
        run = guest.get(f"/api/runs/{run_id}").json()
        assert run["state"] == "FAILED"
        assert run["error"] == "No demo provider completed the issue stage: cloudflare (HTTP 503)."
        assert not run["usage"]
        assert "tests" not in run["artifacts"]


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


def test_live_demo_requires_a_verified_single_use_turnstile_challenge(settings, monkeypatch):
    settings.groq_api_key = SecretStr("unit-test-groq")
    settings.allowed_origins = "https://omnis.example.test"
    monkeypatch.setenv("OMNIS_PUBLIC_DEMO_TOTAL_RUNS", "2")
    monkeypatch.delenv("OMNIS_PUBLIC_DEMO_EXPIRES_AT", raising=False)
    monkeypatch.setenv("OMNIS_TURNSTILE_SITE_KEY", "unit-test-site-key")
    monkeypatch.setenv("OMNIS_TURNSTILE_SECRET_KEY", "unit-test-secret-key")
    runner = SimpleNamespace(availability=AsyncMock(return_value={"available": True}))
    monkeypatch.setattr("backend.main.configured_runner", lambda _: runner)
    calls = []
    response = {"success": True, "action": "wrong-action", "hostname": "omnis.example.test"}

    def siteverify(request):
        assert str(request.url) == VERIFY_URL
        assert b"secret=unit-test-secret-key" in request.content
        calls.append(request)
        return httpx.Response(200, json=response)

    original_client = httpx.AsyncClient
    monkeypatch.setattr("backend.turnstile.httpx.AsyncClient", lambda **kwargs:
                        original_client(transport=httpx.MockTransport(siteverify), **kwargs))
    app = create_app(settings, start_worker=False)
    admission = "/api/auth/demo?live=true"
    body = {"turnstile_token": "unit-test-challenge"}
    with TestClient(app) as guest, TestClient(app) as other:
        config = guest.get("/api/auth/config")
        assert config.json()["demo_turnstile_site_key"] == "unit-test-site-key"
        assert "unit-test-secret-key" not in config.text
        assert guest.post("/api/auth/demo").status_code == 200
        assert guest.post(admission).status_code == 403
        assert calls == []
        assert guest.post(admission, json=body).status_code == 403
        response.update(action=ACTION, hostname="untrusted.example.test")
        assert guest.post(admission, json=body).status_code == 403
        runner.availability.assert_not_awaited()
        assert PublicDemo().used(app.state.store) == 0
        response.update(hostname="omnis.example.test")
        guest.post(admission, json=body).raise_for_status()
        assert other.post(admission + "&provider=groq", json=body).status_code == 409
        assert PublicDemo().used(app.state.store) == 1
