"""Trusted outer-sandbox controller. Never executes repository code itself."""
import asyncio
import json
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field
from backend.config import Settings
from backend.sandbox import DockerRunner, validated_snapshot


class Limits(BaseModel):
    model_config = ConfigDict(extra="forbid")
    runner_timeout: int = Field(default=75, ge=1, le=240)
    runner_memory_mb: int = Field(default=256, ge=64, le=2048)
    runner_cpus: float = Field(default=1, gt=0, le=1)
    runner_image: str = Field(default="omnis-runner:py313-v1", pattern=r"^omnis-runner:(py313|polyglot)-v1$")


async def main():
    payload = Path("/opt/omnis/.omnis/request.json").read_bytes()
    if len(payload) > 1_000_000:
        raise ValueError("Request exceeded bounds")
    request = json.loads(payload)
    files = validated_snapshot(request["files"])
    limits = Limits.model_validate(request["limits"])
    settings = Settings(_env_file=None, runner_enabled=True, **limits.model_dump())
    runner = DockerRunner(settings)
    deadline = asyncio.get_running_loop().time() + 20
    while not (await runner.availability())["available"]:
        if asyncio.get_running_loop().time() >= deadline:
            raise ValueError("Trusted Docker image did not become ready after sandbox startup")
        await asyncio.sleep(0.5)
    print(json.dumps(await runner.execute(files)))


if __name__ == "__main__":
    asyncio.run(main())
