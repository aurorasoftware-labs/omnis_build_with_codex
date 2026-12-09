import asyncio
from contextlib import asynccontextmanager, suppress
from dataclasses import asdict
import json
import time
import os

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from pydantic import BaseModel, Field, SecretStr
from starlette.middleware.trustedhost import TrustedHostMiddleware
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
from backend.sandbox import configured_runner
from backend.storage import Conflict, Store
from backend.worker import Worker


class ConnectionInput(BaseModel):
    token: SecretStr = Field(min_length=10, max_length=1000)


class PreferencesInput(BaseModel):
    theme: str = Field(default="dark", pattern="^(dark|system)$")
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
        store = Store(settings.database_path)
    identity, runner = Identity(settings, store), configured_runner(settings)
    github = GitHub(store, settings)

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
        return {"mode": settings.auth_mode, "registration_enabled": settings.auth_mode in {"password", "firebase"}, "firebase_project": settings.firebase_project_id or None,
                "demo_enabled": identity.demo_available, "demo_live_models": settings.demo_allow_models}

    @app.post("/api/auth/demo")
    def demo_login():
        principal, cookie, lifetime = identity.demo_session()
        sample = RunInput(source="fixture", repository="aurora-labs/checkout-fixture", branch="bundled",
                          title="Demo: percentage coupon applies the wrong discount",
                          description="A basket priced 120.00 and 80.00 totals 190.00 after a 10% coupon. An empty basket becomes negative when a coupon is applied.",
                          expected="A 200.00 basket with 10% off totals 180.00; an empty basket remains 0.00.",
                          reproduction_steps="Inspect checkout.py and the preserved test_checkout.py cases. Approve a plan before any isolated execution.")
        store.create(sample.model_dump(), principal.uid)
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
        selected = effective_settings(settings, choice)
        return {"mode": settings.auth_mode, "persistence": "Cloud Firestore" if settings.storage_backend == "firestore" else "SQLite (local development)",
                "repository_indexing": True, "github_ingestion": not principal.is_demo,
                "model_configured": selected.model_ready and (not principal.is_demo or settings.demo_allow_models),
                "demo": principal.is_demo, "demo_live_models": settings.demo_allow_models,
                "model_name": {"gemini": selected.gemini_model, "groq": selected.groq_model, "openrouter": selected.openrouter_model, "compatible": selected.model_name}.get(selected.provider),
                "provider": selected.provider, "sandbox_execution": settings.runner_enabled or bool(settings.remote_runner_url),
                "runner": await runner.availability(), "independent_review": True, "repair_pipeline": True,
                "firebase_auth": settings.auth_mode == "firebase", "supabase_auth": False,
                "github_release_enabled": settings.allow_github_release and not principal.is_demo, "notice": "Capabilities report implementation and configuration separately; run evidence determines verification."}

    @app.get("/api/runs")
    def runs(principal: Principal = Depends(authenticated)):
        return store.list(principal.uid)

    @app.post("/api/runs", status_code=201)
    def create_run(body: RunInput, principal: Principal = Depends(authenticated)):
        if principal.is_demo:
            if body.source != "fixture":
                raise HTTPException(403, "Demo access supports the bundled sample only. Sign in to connect repositories.")
            if len(store.list(principal.uid)) >= 3:
                raise Conflict("This demo session has reached its three-investigation limit. Sign in for your own workspace.")
        data = body.model_dump()
        if data["source"] == "fixture":
            data["repository"], data["branch"] = "aurora-labs/checkout-fixture", "bundled"
        return find(store.create(data, principal.uid), principal)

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
        if run["state"] in TERMINAL_STATES:
            raise Conflict("This run has already ended.")
        store.transition(run_id, State(run["state"]), State.CANCELLED, "Owner cancelled this run. In-flight stage output will be discarded.")
        Worker(store, settings).failure_proof(run_id)
        return find(run_id, principal)

    @app.post("/api/runs/{run_id}/resume")
    async def resume(run_id: str, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if run["state"] == State.AWAITING_CONFIGURATION:
            if principal.is_demo and not settings.demo_allow_models:
                raise Conflict("Live AI is disabled for guest demos. Sign in to use configured providers.")
            choice = run["artifacts"].get("model_routing", {}).get("data") or store.preferences(principal.uid).get("model_routing") or {}
            if not effective_settings(settings, choice).model_ready:
                raise Conflict("Configure a model key/name in .env and restart before resuming.")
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
    async def approve(run_id: str, body: ApprovalInput, principal: Principal = Depends(authenticated)):
        find(run_id, principal)
        store.approve(run_id, body.plan_hash)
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
    async def release(run_id: str, body: ReleaseInput, principal: Principal = Depends(authenticated)):
        run = find(run_id, principal)
        if principal.is_demo and body.action == "github_pr":
            raise HTTPException(403, "Demo sessions cannot publish repository changes")
        if body.action == "github_pr" and not settings.allow_github_release:
            raise Conflict("External release is disabled. Enable it only after reviewing the exact proof and action.")
        store.release_approve(run_id, body.proof_hash, body.action)
        execution = store.agent_start(run_id, "release")
        try:
            result = await github.create_pr(run) if body.action == "github_pr" else {**release_preview(run), "action": "download", "external_changes": False}
            store.transition(run_id, State.RELEASE_PREPARATION, State.COMPLETED, "Owner-approved release preparation complete. No merge or deployment performed.", ("release", result))
            store.agent_finish(execution, "COMPLETED")
        except Exception:
            store.agent_finish(execution, "FAILED", "Release preparation failed")
            store.transition(run_id, State.RELEASE_PREPARATION, State.FAILED, "Release preparation failed. Inspect any recorded release_branch artifact before retrying external work.", error="Release preparation failed")
            raise
        return find(run_id, principal)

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
        return store.preferences(principal.uid)

    @app.get("/api/model-options")
    def model_options(principal: Principal = Depends(authenticated)):
        return model_catalog(settings)

    @app.put("/api/preferences")
    def save_preferences(body: PreferencesInput, principal: Principal = Depends(authenticated)):
        data = body.model_dump(exclude_unset=True)
        if data.get("model_routing") is not None:
            if principal.is_demo:
                raise HTTPException(403, "Sign in to configure model routing")
            data["model_routing"] = validate_choice(settings, data["model_routing"])
        return store.preferences(principal.uid, data)

    @app.get("/api/usage")
    def usage(principal: Principal = Depends(authenticated)):
        return store.owner_usage(principal.uid)

    if settings.serve_frontend:
        if not (settings.frontend_dist / "index.html").is_file():
            raise RuntimeError("Build the frontend before enabling OMNIS_SERVE_FRONTEND")
        app.mount("/", StaticFiles(directory=settings.frontend_dist, html=True), name="frontend")

    return app


app = create_app()
