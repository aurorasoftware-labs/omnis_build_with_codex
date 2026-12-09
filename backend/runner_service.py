"""Deploy ONLY on a dedicated isolated Docker worker, never the public API host."""
import asyncio
import hmac

from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

from backend.config import Settings
from backend.boundaries import BodyLimitMiddleware
from backend.repository import safe_path
from backend.sandbox import DockerRunner

settings = Settings()
runner = DockerRunner(settings)
capacity = asyncio.Semaphore(1)
app = FastAPI(title="OMNIS dedicated runner", docs_url=None, redoc_url=None, openapi_url=None)
app.add_middleware(BodyLimitMiddleware)


def authorized(request: Request):
    expected = settings.remote_runner_token.get_secret_value()
    supplied = request.headers.get("Authorization", "").removeprefix("Bearer ")
    if len(expected) < 32 or not hmac.compare_digest(expected, supplied):
        raise HTTPException(401, "Runner authentication required")


class Source(BaseModel):
    path: str = Field(min_length=1, max_length=240)
    content: str = Field(max_length=48000)


class Snapshot(BaseModel):
    files: list[Source] = Field(min_length=1, max_length=24)


@app.get("/health", dependencies=[Depends(authorized)])
async def health():
    return await runner.availability()


@app.post("/execute", dependencies=[Depends(authorized)])
async def execute(body: Snapshot, request: Request):
    if len({f.path for f in body.files}) != len(body.files) or any(not safe_path(f.path) for f in body.files):
        raise HTTPException(400, "Unsafe or duplicate snapshot path")
    if sum(len(f.content.encode()) for f in body.files) > 250000:
        raise HTTPException(413, "Snapshot exceeds source byte limit")
    if capacity.locked():
        raise HTTPException(429, "Runner is busy")
    async with capacity:
        try:
            return await runner.execute([f.model_dump() for f in body.files])
        except ValueError as exc:
            raise HTTPException(422, str(exc))
