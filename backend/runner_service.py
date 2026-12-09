"""Deploy ONLY on a dedicated isolated Docker worker, never the public API host."""
import asyncio
import hmac

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from backend.config import Settings
from backend.boundaries import BodyLimitMiddleware
from backend.repository import safe_path
from backend.sandbox import DockerRunner, RunnerUnavailable


class Source(BaseModel):
    path: str = Field(min_length=1, max_length=240)
    content: str = Field(max_length=48000)


class Snapshot(BaseModel):
    files: list[Source] = Field(min_length=1, max_length=24)


def create_runner_app(settings=None):
    settings = settings or Settings()
    runner = DockerRunner(settings)
    capacity = asyncio.Semaphore(1)
    app = FastAPI(title="OMNIS dedicated runner", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(BodyLimitMiddleware)

    def authorized(request: Request):
        expected = settings.remote_runner_token.get_secret_value()
        supplied = request.headers.get("Authorization", "")
        if len(expected) < 32 or not hmac.compare_digest("Bearer " + expected, supplied):
            raise HTTPException(401, "Runner authentication required")

    @app.middleware("http")
    async def no_cache(request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.get("/health", dependencies=[Depends(authorized)])
    async def health():
        return await runner.availability()

    @app.post("/execute", dependencies=[Depends(authorized)])
    async def execute(body: Snapshot):
        if len({f.path for f in body.files}) != len(body.files) or any(not safe_path(f.path) for f in body.files):
            raise HTTPException(400, "Unsafe or duplicate snapshot path")
        if sum(len(f.content.encode()) for f in body.files) > 250000:
            raise HTTPException(413, "Snapshot exceeds source byte limit")
        if capacity.locked():
            raise HTTPException(429, "Runner is busy")
        async with capacity:
            try:
                return await runner.execute([f.model_dump() for f in body.files])
            except RunnerUnavailable:
                raise HTTPException(503, "Docker runner is unavailable; check worker readiness")
            except TimeoutError:
                raise HTTPException(504, "Isolated execution exceeded its deadline")
            except ValueError:
                raise HTTPException(422, "Isolated execution did not produce valid bounded evidence")

    return app


app = create_runner_app()
