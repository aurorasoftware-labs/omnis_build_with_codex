import asyncio
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
import json
import time
import os
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, SecretStr, field_validator
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.concurrency import run_in_threadpool
from starlette.staticfiles import StaticFiles

from backend.auth import AccountInput, Identity, LoginInput, Principal
from backend.boundaries import BodyLimitMiddleware
from backend.config import Settings
from backend.contracts import ApprovalInput, ReleaseInput, RunInput, State, TERMINAL_STATES
from backend.integrations import GitHub, release_preview
from backend.hosting import hosted_settings
from backend.evidence_bundle import evidence_record, portable_bundle
from backend.evidence_verifier import verify_record
from backend.model_settings import ModelChoice, model_catalog, effective_settings, validate_choice
from backend.readiness import require_safe_production
from backend.proof import html_report
from backend.proof_summary import proof_summary_html
from backend.public_demo import (LIVE_PREFIX, DemoLimitReached, DemoProvider, PublicDemo,
                                 is_demo_sample, live_sample_request, sample_request)
from backend.run_history import proof_statuses
from backend.sandbox import configured_runner
from backend.storage import Conflict
from backend.sqlite_approval_store import SqliteApprovalStore
from backend.turnstile import Turnstile
from backend.worker import Worker
from backend.publication import publication_policy, publish
from backend.account_keys import account_settings, key_status, save_key, public_preferences


class PlanApprovalInput(ApprovalInput):
    publication_mode: Literal["manual", "draft_pr", "merge"] = "manual"


class InvestigationInput(RunInput):
    inspection_mode: Literal["issue", "automatic"] = "issue"


class ModelKeyInput(BaseModel):
    key: SecretStr = Field(min_length=10, max_length=1000)

class DemoQuotaReset(BaseModel):
    expected_used: int = Field(ge=0)


class DemoChallenge(BaseModel):
    turnstile_token: SecretStr = SecretStr("")


class PublicationInput(ReleaseInput):
    action: Literal["download", "github_pr", "github_merge"] = "download"


class ProfileInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=80)
    organization_name: str = Field(min_length=2, max_length=120)
    role: str = Field(default="", max_length=80)

    @field_validator("full_name", "organization_name", "role", mode="before")
    @classmethod
    def clean_text(cls, value):
        return value.strip() if isinstance(value, str) else value


class ConnectionInput(BaseModel):
    token: SecretStr = Field(min_length=10, max_length=1000)


class PreferencesInput(BaseModel):
    theme: str = Field(default="light", pattern="^(light|dark|system)$")
    notify_completed: bool = True
    model_routing: ModelChoice | None = None


def create_app(settings: Settings | None = None, start_worker: bool = True) -> FastAPI:
    settings = hosted_settings(settings or Settings())
    require_safe_production(settings)
    if settings.storage_backend == "firestore":
        if settings.auth_mode != "firebase" or not settings.firebase_project_id:
            raise RuntimeError("Firestore storage requires configured Firebase authentication.")
        from backend.firestore_store import FirestoreStore
        store = FirestoreStore(settings)
    else:
        store = SqliteApprovalStore(settings.database_path)
    identity, runner = Identity(settings, store), configured_runner(settings)
    github = GitHub(store, settings)
    public_demo = PublicDemo()
    turnstile = Turnstile()

    @asynccontextmanager
    async def lifespan(app):
        if settings.auth_mode not in {"local", "password", "firebase"}:
            raise RuntimeError("OMNIS_AUTH_MODE must be local, password or firebase")
        if settings.auth_mode == "local" and len(settings.dev_token.get_secret_value()) < 32:
            raise RuntimeError("Configure a random local token or use scripts/dev.py.")
        store.initialize()
        store.recover()
        for summary in store.list():
            if summary["state"] == State.FAILED:
                Worker(store, settings).failure_proof(summary["id"])
        task = asyncio.create_task(Worker(store, settings).loop()) if start_worker else None
        yield
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(title="OMNIS Engineering API", version="0.2.0", lifespan=lifespan)
    allowed_hosts = [host.strip() for host in settings.allowed_hosts.split(",")]
    if os.environ.get("RENDER_EXTERNAL_HOSTNAME"):
        allowed_hosts.append(os.environ["RENDER_EXTERNAL_HOSTNAME"])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed_hosts)
    app.add_middleware(BodyLimitMiddleware)
    app.state.store, app.state.identity = store, identity
    recent_requests = {}

    @app.middleware("http")
    async def boundaries(request: Request, call_next):
        origin = request.headers.get("origin")
        if origin and origin not in settings.allowed_origins.split(","):
            return JSONResponse({"detail": "Cross-origin access is disabled."}, status_code=403)
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            try:
                length = int(request.headers.get("content-length", "0"))
            except ValueError:
                return JSONResponse({"detail": "Invalid content length"}, status_code=400)
            if length > 1_000_000 or "chunked" in request.headers.get("transfer-encoding", ""):
                return JSONResponse({"detail": "Request exceeds bounded API input policy"}, status_code=413)
            key = (request.client.host if request.client else "unknown", "auth" if request.url.path.startswith("/api/auth/") else "api")
            current = time.monotonic()
            stamps = [stamp for stamp in recent_requests.get(key, []) if current - stamp < 60]
            limit = 12 if key[1] == "auth" else 60
            if len(stamps) >= limit:
                return JSONResponse({"detail": "Too many requests; wait a minute."}, status_code=429)
            recent_requests[key] = stamps + [current]
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    def authenticated(request: Request):
        return identity.authenticate(request)

    def find(run_id: str, principal: Principal | None = None):
        run = store.get(run_id)
        if run is None or (principal is not None and run["owner_uid"] != principal.uid):
            raise HTTPException(404, "Investigation not found")
        return run

    @app.exception_handler(Conflict)
    async def conflict_handler(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=409)

    @app.exception_handler(ValueError)
    async def validation_handler(request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=400)

    @app.get("/api/health")
    def health():
        return {"status": "ok", "service": "omnis", "version": "0.2.0"}

    @app.get("/api/auth/config")
    def auth_config():
        providers = public_demo.providers(settings) if identity.demo_available else []
        exhausted = bool(providers) and public_demo.exhausted(store)
        manual_providers = [name for name in providers if name != "cloudflare"]
        default = public_demo.provider if public_demo.provider in manual_providers else next(iter(manual_providers), None)
        return {"mode": settings.auth_mode, "registration_enabled": settings.auth_mode in {"password", "firebase"}, "firebase_project": settings.firebase_project_id or None,
                "demo_enabled": identity.demo_available, "demo_live_models": bool(providers) and not exhausted,
                "demo_live_providers": manual_providers if not exhausted else [], "demo_live_default": default,
                "demo_live_fallback_order": providers if not exhausted else [],
                "demo_limit_reached": exhausted, "demo_reset_url": public_demo.reset_url if exhausted else None,
                "demo_turnstile_site_key": turnstile.site_key if turnstile.ready else None}

    @app.post("/api/auth/demo")
    async def demo_login(request: Request, live: bool = False, provider: DemoProvider | None = None,
                         challenge: DemoChallenge | None = None):
        selected = provider or "auto"
        principal, cookie, lifetime = identity.demo_session(live_provider=selected if live else None)
        if live:
            current = identity.demo_identity(request.cookies.get("omnis_demo", ""))
            if current and current.uid.startswith(LIVE_PREFIX):
                raise Conflict("This guest session already has a live demo.")
            if not public_demo.enabled(settings, selected):
                raise Conflict("The requested live demo routing is unavailable. View the recorded repair or explore the source.")
            try:
                if await run_in_threadpool(public_demo.exhausted, store):
                    raise DemoLimitReached("The public demo has reached its run limit. View the recorded repair or explore the source.")
                token = challenge.turnstile_token.get_secret_value() if challenge else ""
                challenge_digest = await turnstile.verify(token, settings.allowed_origins)
                if not (await runner.availability())["available"]:
                    raise Conflict("The live demo is unavailable. The recorded repair and source explorer are available.")
                await run_in_threadpool(public_demo.reserve, store, settings, selected, challenge_digest=challenge_digest)
            except DemoLimitReached as exc:
                return JSONResponse({"detail": str(exc), "demo_limit_reached": True, "demo_reset_url": public_demo.reset_url}, status_code=429)
        await run_in_threadpool(store.create, live_sample_request() if live else sample_request(), principal.uid)
        response = JSONResponse(asdict(principal))
        response.set_cookie("omnis_demo", cookie, max_age=lifetime, httponly=True,
                            samesite="strict", secure=settings.secure_cookies, path="/")
        response.delete_cookie("omnis_session", path="/")
        return response

    def account_mode():
        if settings.auth_mode != "password":
            raise HTTPException(409, "Local accounts are disabled in this authentication mode")

    def signed_in(principal):
        response = JSONResponse(asdict(principal))
        response.set_cookie("omnis_session", identity.session(principal), max_age=settings.session_hours * 3600,
                            httponly=True, samesite="strict", secure=settings.secure_cookies, path="/")
        return response

    @app.post("/api/auth/register", status_code=201)
    def register(body: AccountInput):
        account_mode()
        return signed_in(identity.register(body))

    @app.post("/api/auth/login")
    def login(body: LoginInput):
        account_mode()
        return signed_in(identity.login(body))

    @app.post("/api/auth/logout")
    def logout(request: Request):
        identity.logout(request.cookies.get("omnis_session", ""))
        response = JSONResponse({"signed_out": True})
        response.delete_cookie("omnis_session", path="/")
        response.delete_cookie("omnis_demo", path="/")
        return response

    @app.post("/api/auth/logout-demo")
    def logout_demo():
        response = JSONResponse({"demo_signed_out": True})
        response.delete_cookie("omnis_demo", path="/")
        return response

    @app.get("/api/auth/me")
    def me(principal: Principal = Depends(authenticated)):
        return asdict(principal)

    @app.get("/api/capabilities")
    async def capabilities(principal: Principal = Depends(authenticated)):
        choice = store.preferences(principal.uid).get("model_routing") or {}
        demo_live = principal.is_demo and public_demo.permits(settings, principal.uid)
        selected = effective_settings(public_demo.model_settings(store, settings, principal.uid, fixed_fixture=demo_live), choice)
        return {"mode": settings.auth_mode, "persistence": "Cloud Firestore" if settings.storage_backend == "firestore" else "SQLite (local development)",
                "account_model_keys_required": True,
                "repository_indexing": True, "github_ingestion": not principal.is_demo,
                "model_configured": demo_live or selected.model_ready,
                "demo": principal.is_demo, "demo_live_models": demo_live,
                "model_name": {"gemini": selected.gemini_model, "groq": selected.groq_model, "openrouter": selected.openrouter_model, "compatible": selected.model_name}.get(selected.provider),
                "provider": selected.provider, "sandbox_execution": settings.runner_enabled or bool(settings.remote_runner_url),
                "runner": await runner.availability(), "independent_review": True, "repair_pipeline": True,
                "execution_profiles": ['Python', 'JavaScript', 'TypeScript', 'Java', 'Kotlin', 'C', 'C++', 'Rust', 'Go', 'R', 'HTML/CSS validation'] if settings.runner_image == 'omnis-runner:polyglot-v1' else ['Python/pytest'],
                "firebase_auth": settings.auth_mode == "firebase", "supabase_auth": False,
                "github_release_enabled": settings.allow_github_release and not principal.is_demo,
                "github_connected": github.status(principal.uid)["connected"] if not principal.is_demo else False,
                "notice": "Capabilities report implementation and configuration separately; run evidence determines verification."}

    @app.get("/api/runs")
    def runs(include_proof: bool = False, principal: Principal = Depends(authenticated)):
        summaries = store.list(principal.uid)
        if include_proof:
            statuses = proof_statuses(store, principal.uid, [run["id"] for run in summaries])
            for run in summaries:
                run["proof_status"] = statuses.get(run["id"])
        return summaries

    @app.post("/api/runs", status_code=201)
    def create_run(body: InvestigationInput, principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            if principal.uid.startswith(LIVE_PREFIX):
                raise HTTPException(403, "Live guest sessions have one fixed invoice investigation.")
            if body.source != "fixture":
                raise HTTPException(403, "Demo access supports the bundled sample only. Sign in to connect repositories.")
            if len(store.list(principal.uid)) >= 3:
                raise Conflict("This demo session has reached its three-investigation limit. Sign in for your own workspace.")
        data = body.model_dump()
        if data["source"] == "fixture":
            data["repository"], data["branch"] = "aurora-labs/checkout-fixture", "bundled"
        run_id = store.create(data, principal.uid)
        if body.inspection_mode == "automatic":
            store.artifact(run_id, "inspection_request", {"mode": "automatic", "scope": "Bounded recursive static inspection; tests require approval."})
        return find(run_id, principal)

    @app.get("/api/runs/{run_id}")
    def get_run(run_id: str, request: Request, principal: Principal = Depends(authenticated)):
        version = store.version(run_id, principal.uid)
        if version is None:
            raise HTTPException(404, "Investigation not found")
        tag = '"' + version + '"'
        if request.headers.get("if-none-match") == tag:
            return Response(status_code=304, headers={"ETag": tag})
        return JSONResponse(find(run_id, principal), headers={"ETag": tag})

    @app.post("/api/runs/{run_id}/cancel")
    def cancel(run_id: str, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if run["state"] == State.RELEASE_PREPARATION:
            raise Conflict("Publication has already started. Inspect its recorded GitHub branch and pull request.")
        if run["state"] in TERMINAL_STATES:
            raise Conflict("This run has already ended.")
        store.transition(run_id, State(run["state"]), State.CANCELLED, "Owner cancelled this run. In-flight stage output will be discarded.")
        Worker(store, settings).failure_proof(run_id)
        return find(run_id, principal)

    @app.post("/api/runs/{run_id}/resume")
    async def resume(run_id: str, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if principal.is_demo and not (public_demo.permits(settings, principal.uid) and is_demo_sample(run)):
            raise Conflict("This guest investigation can only explore recorded source.")
        if run["state"] == State.AWAITING_CONFIGURATION:
            choice = run["artifacts"].get("model_routing", {}).get("data") or store.preferences(principal.uid).get("model_routing") or {}
            if not principal.is_demo and not effective_settings(public_demo.model_settings(store, settings, principal.uid, fixed_fixture=is_demo_sample(run)), choice).model_ready:
                raise Conflict("Add your own provider key in My AI keys and select that provider in Configuration.")
            store.transition(run_id, State.AWAITING_CONFIGURATION, State.ISSUE_ANALYSIS, "Model configuration available; investigation queued.")
        elif run["state"] == State.AWAITING_SANDBOX:
            ready = await runner.availability()
            if not ready["available"]:
                raise Conflict(ready["reason"])
            store.transition(run_id, State.AWAITING_SANDBOX, State.SANDBOX_INITIALIZATION, "Owner requested execution of the approved plan in Docker.")
        else:
            raise Conflict("Only a configuration or sandbox pause can be resumed.")
        return find(run_id, principal)

    @app.post("/api/runs/{run_id}/approve")
    async def approve(run_id: str, body: PlanApprovalInput, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if principal.is_demo and not (public_demo.permits(settings, principal.uid) and is_demo_sample(run)):
            raise Conflict("Only the available fixed live demo can execute a guest repair.")
        if run["state"] != State.AWAITING_APPROVAL or run["artifacts"].get("plan", {}).get("sha256") != body.plan_hash:
            raise Conflict("Approval must match the current plan and approval checkpoint.")
        policy = None
        if body.publication_mode != "manual":
            if principal.is_demo or run["source"] != "github" or not settings.allow_github_release:
                raise Conflict("Automatic publication requires an account, a GitHub repository and operator-enabled publication.")
            if not github.token(principal.uid):
                raise Conflict("Connect your GitHub account in Configuration before authorizing publication.")
            policy = publication_policy(run, principal.uid, body.publication_mode)
        store.approve(run_id, body.plan_hash, policy)
        if (await runner.availability())["available"]:
            store.transition(run_id, State.AWAITING_SANDBOX, State.SANDBOX_INITIALIZATION, "Approved plan queued for isolated execution.")
        return find(run_id, principal)

    @app.get("/api/runs/{run_id}/evidence")
    def evidence(run_id: str, principal: Principal = Depends(authenticated)):
        return JSONResponse(evidence_record(find(run_id, principal)), headers={"Content-Disposition": f'attachment; filename="omnis-{run_id}.json"'})

    @app.get("/api/runs/{run_id}/integrity")
    def integrity(run_id: str, principal: Principal = Depends(authenticated)):
        return verify_record(evidence_record(find(run_id, principal)))

    @app.get("/api/runs/{run_id}/bundle.zip")
    def bundle(run_id: str, principal: Principal = Depends(authenticated)):
        return Response(portable_bundle(find(run_id, principal)), media_type="application/zip",
                        headers={"Content-Disposition": f'attachment; filename="omnis-{run_id}-evidence.zip"'})

    @app.get("/api/runs/{run_id}/proof.html", response_class=HTMLResponse)
    def report(run_id: str, principal: Principal = Depends(authenticated)):
        return HTMLResponse(html_report(evidence_record(find(run_id, principal))),
                            headers={"Content-Disposition": f'attachment; filename="omnis-{run_id}.html"',
                                     "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"})

    @app.get("/api/runs/{run_id}/summary.html", response_class=HTMLResponse)
    def summary(run_id: str, include_source: bool = False, include_logs: bool = False,
                principal: Principal = Depends(authenticated)):
        html = proof_summary_html(find(run_id, principal), include_source=include_source, include_logs=include_logs)
        return HTMLResponse(html, headers={"Content-Disposition": f'attachment; filename="omnis-{run_id}-summary.html"',
                                          "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"})

    @app.get("/api/runs/{run_id}/patch.diff")
    def patch(run_id: str, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if "patch" not in run["artifacts"]:
            raise HTTPException(404, "No validated patch exists for this run")
        return Response(run["artifacts"]["patch"]["data"]["diff"], media_type="text/plain",
                        headers={"Content-Disposition": f'attachment; filename="omnis-{run_id}.diff"'})

    @app.get("/api/runs/{run_id}/release-preview")
    def preview(run_id: str, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if "proof" not in run["artifacts"]:
            raise Conflict("A completed Repair Proof is required before release preparation")
        return release_preview(run)

    @app.post("/api/runs/{run_id}/release")
    async def release(run_id: str, body: PublicationInput, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if principal.is_demo and body.action != "download":
            raise HTTPException(403, "Demo sessions cannot publish repository changes")
        return await publish(store, settings, run, body.proof_hash, body.action)

    @app.get("/api/profile")
    def profile(principal: Principal = Depends(authenticated)):
        saved = store.preferences(principal.uid).get("profile", {})
        return {"full_name": principal.display_name, "organization_name": "", "role": "", **saved,
                "email": principal.email, "uid": principal.uid, "can_manage_demo_quota": public_demo.can_manage(principal)}

    @app.get("/api/demo/quota")
    def get_demo_quota(principal: Principal = Depends(authenticated)):
        if not public_demo.can_manage(principal):
            raise HTTPException(403, "Only the configured demo owner can manage the quota.")
        return {"used": public_demo.used(store), "limit": public_demo.total_runs}

    @app.post("/api/demo/quota/reset")
    def reset_demo_quota(body: DemoQuotaReset, principal: Principal = Depends(authenticated)):
        if not public_demo.can_manage(principal):
            raise HTTPException(403, "Only the configured demo owner can manage the quota.")
        public_demo.reset(store, body.expected_used)
        return {"used": public_demo.used(store), "limit": public_demo.total_runs}

    @app.put("/api/profile")
    def save_profile(body: ProfileInput, principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            raise HTTPException(403, "Sign in to save a profile. Guest sessions do not store organisation details.")
        data = {**body.model_dump(), "email": principal.email, "updated_at": time.time()}
        store.preferences(principal.uid, {"profile": data})
        return {**data, "uid": principal.uid, "can_manage_demo_quota": public_demo.can_manage(principal)}

    @app.get("/api/github/connection")
    def connection(principal: Principal = Depends(authenticated)):
        return github.status(principal.uid)

    @app.post("/api/github/connection")
    async def connect(body: ConnectionInput, principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            raise HTTPException(403, "Sign in to connect a GitHub account. Guest demos never store repository credentials.")
        return await github.connect(principal.uid, body.token.get_secret_value())

    @app.delete("/api/github/connection")
    def disconnect(principal: Principal = Depends(authenticated)):
        github.disconnect(principal.uid)
        return {"connected": False}

    @app.get("/api/github/repositories")
    async def repositories(principal: Principal = Depends(authenticated)):
        return await github.repositories(principal.uid)

    @app.get("/api/github/branches")
    async def branches(repository: str, principal: Principal = Depends(authenticated)):
        repository = RunInput.repository_slug(repository)
        return await github.branches(principal.uid, repository)

    @app.get("/api/preferences")
    def preferences(principal: Principal = Depends(authenticated)):
        return public_preferences(store.preferences(principal.uid))

    @app.get("/api/model-keys")
    def model_keys(principal: Principal = Depends(authenticated)):
        return key_status(store, settings, principal.uid)

    @app.put("/api/model-keys/{provider}")
    def put_model_key(provider: Literal["gemini", "groq", "openrouter"], body: ModelKeyInput, principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            raise HTTPException(403, "Sign in to save your own AI keys.")
        key = body.key.get_secret_value().strip()
        if len(key) < 10 or any(char.isspace() for char in key):
            raise ValueError("Enter a valid key without whitespace.")
        return save_key(store, settings, principal.uid, provider, key)

    @app.delete("/api/model-keys/{provider}")
    def delete_model_key(provider: Literal["gemini", "groq", "openrouter"], principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            raise HTTPException(403, "Sign in to manage AI keys.")
        return save_key(store, settings, principal.uid, provider, "")

    @app.get("/api/model-options")
    def model_options(principal: Principal = Depends(authenticated)):
        catalog = model_catalog(account_settings(store, settings, principal.uid))
        catalog["options"] = [item for item in catalog["options"] if item["provider"] != "compatible"]
        catalog["notice"] = "Only your account's keys are used. Saving a key does not test its quota. Model choices apply to new investigations."
        return catalog

    @app.put("/api/preferences")
    def save_preferences(body: PreferencesInput, principal: Principal = Depends(authenticated)):
        data = body.model_dump(exclude_unset=True)
        if data.get("model_routing") is not None:
            if principal.is_demo:
                raise HTTPException(403, "Sign in to configure model routing")
            data["model_routing"] = validate_choice(settings, data["model_routing"])
        return public_preferences(store.preferences(principal.uid, data))

    @app.get("/api/usage")
    def usage(principal: Principal = Depends(authenticated)):
        return store.owner_usage(principal.uid)

    if settings.serve_frontend:
        if not (settings.frontend_dist / "index.html").is_file():
            raise RuntimeError("Build the frontend before enabling OMNIS_SERVE_FRONTEND")
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="frontend")

    return app


app = create_app()
