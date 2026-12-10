"""Disposable Daytona host around the existing restricted Docker executor.

Provider credentials stay in the API process. Only reviewed controller code and
bounded source JSON enter the outer sandbox; repository code runs in inner Docker.
"""
import asyncio
import json
from uuid import uuid4

from backend.daytona_snapshot import snapshot_name, trusted_manifest
from backend.sandbox import RunnerUnavailable, validated_snapshot, validate_execution_report
from backend.storage import Conflict

# A captured filesystem does not preserve the bootstrap daemon process. This
# fixed command runs only trusted infrastructure before submitted source exists.
START_DOCKER = ("if ! docker info >/dev/null 2>&1; then "
                "nohup dockerd --pidfile=/tmp/omnis-dockerd.pid "
                ">/tmp/omnis-dockerd.log 2>&1 </dev/null & fi")


def sdk_client(settings):
    from daytona import AsyncDaytona, DaytonaConfig
    return AsyncDaytona(DaytonaConfig(api_key=settings.daytona_api_key.get_secret_value(), otel_enabled=False))


async def bounded_operation(operation, cancelled=None, timeout=120):
    task = asyncio.ensure_future(operation)
    deadline = asyncio.get_running_loop().time() + timeout
    try:
        while not task.done():
            if cancelled and cancelled():
                raise Conflict("Run cancelled during cloud execution.")
            if asyncio.get_running_loop().time() >= deadline:
                raise TimeoutError("Cloud execution deadline exceeded.")
            await asyncio.wait({task}, timeout=0.2)
        return await task
    finally:
        if not task.done():
            task.cancel()
            try:
                await task
            except (asyncio.CancelledError, Exception):
                pass


class DaytonaRunner:
    def __init__(self, settings):
        self.settings = settings
        self.capacity = asyncio.Semaphore(1)

    def configuration_error(self):
        if not self.settings.runner_enabled:
            return "Cloud runner is disabled. Complete operator setup and acceptance first."
        if not self.settings.daytona_api_key.get_secret_value():
            return "The backend operator has not configured Daytona access."
        if self.settings.daytona_snapshot != snapshot_name():
            return "Provision the version-matched trusted Daytona snapshot before enabling execution."
        return None

    async def availability(self):
        reason = self.configuration_error()
        if reason:
            return {"available": False, "reason": reason, "provider": "daytona"}
        try:
            async with sdk_client(self.settings) as client:
                snapshot = await asyncio.wait_for(client.v0.snapshot.get(self.settings.daytona_snapshot), timeout=15)
                state = str(getattr(snapshot.state, "value", snapshot.state)).lower()
                available = state == "active"
                return {"available": available, "reason": None if available else "Trusted cloud snapshot is not active.",
                        "provider": "daytona", "region": self.settings.daytona_region,
                        "image": self.settings.runner_image, "execution_verified": False}
        except Exception:
            return {"available": False, "reason": "Daytona access or the trusted snapshot is unavailable.", "provider": "daytona"}

    async def execute(self, files, is_cancelled=None):
        files = validated_snapshot(files)
        from scripts.daytona_execute import Limits
        limits = Limits.model_validate({"runner_timeout": self.settings.runner_timeout,
            "runner_memory_mb": self.settings.runner_memory_mb, "runner_cpus": self.settings.runner_cpus,
            "runner_image": self.settings.runner_image})
        payload = json.dumps({"files": files, "limits": limits.model_dump()}).encode("utf-8")
        if len(payload) > 1_000_000:
            raise ValueError("Encoded snapshot request exceeds upload bounds.")
        if self.configuration_error():
            raise RunnerUnavailable(self.configuration_error())
        if is_cancelled and is_cancelled():
            raise Conflict("Run cancelled before cloud dispatch.")
        if self.capacity.locked():
            raise RunnerUnavailable("Cloud runner is busy; no additional sandbox was created.")
        from daytona.v0 import CreateSandboxFromSnapshotParams
        name = "omnis-job-" + uuid4().hex
        sandbox = None
        result = None
        stage = "host creation"
        async with self.capacity, sdk_client(self.settings) as client:
            try:
                # A hard provider TTL bounds orphan lifetime even if the API dies.
                params = CreateSandboxFromSnapshotParams(snapshot=self.settings.daytona_snapshot, name=name,
                    target=self.settings.daytona_region, os_user="root", public=False,
                    env_vars={}, secrets={}, ephemeral=True, auto_stop_interval=2, ttl_minutes=8 if self.settings.runner_image == 'omnis-runner:polyglot-v1' else 5,
                    network_block_all=True, labels={"application": "omnis", "purpose": "isolated-repair"})
                sandbox = await bounded_operation(client.v0.create(params, timeout=120), is_cancelled, 130)
                stage = "snapshot verification"
                manifest_response = await bounded_operation(sandbox.process.exec(
                    "cat /opt/omnis/trusted-manifest.json", timeout=10), is_cancelled, 15)
                if manifest_response.exit_code != 0 or json.loads(manifest_response.result) != trusted_manifest():
                    raise ValueError("Cloud snapshot does not match the reviewed controller build.")
                stage = "Docker startup"
                startup = await bounded_operation(sandbox.process.exec(START_DOCKER, timeout=10), is_cancelled, 15)
                if startup.exit_code != 0:
                    raise RunnerUnavailable("Trusted Docker startup command failed.")
                stage = "source upload"
                await bounded_operation(sandbox.fs.upload_file(payload, "/opt/omnis/.omnis/request.json", timeout=20), is_cancelled, 25)
                stage = "Docker controller execution"
                response = await bounded_operation(sandbox.process.exec(
                    "python -m scripts.daytona_execute", cwd="/opt/omnis", timeout=self.settings.runner_timeout + 45),
                    is_cancelled, self.settings.runner_timeout + 50)
                if response.exit_code != 0 or len(response.result.encode("utf-8")) > 1_000_000:
                    raise RunnerUnavailable("Cloud Docker execution failed or exceeded report bounds.")
                stage = "execution report validation"
                result = validate_execution_report(json.loads(response.result), files, self.settings)
                if is_cancelled and is_cancelled():
                    raise Conflict("Run cancelled; cloud result discarded.")
            except (Conflict, asyncio.CancelledError):
                raise
            except Exception as exc:
                # Provider errors can contain request details; never relay them.
                raise RunnerUnavailable(f"Daytona execution failed during {stage} ({type(exc).__name__}); no verified result was accepted.") from None
            finally:
                try:
                    # Recover only our exact randomly named sandbox if create
                    # timed out after the provider accepted it. Never list/delete
                    # unrelated account resources.
                    if sandbox is None:
                        sandbox = await asyncio.wait_for(client.v0.get(name), timeout=15)
                    await asyncio.wait_for(client.v0.delete(sandbox, timeout=30, wait=True), timeout=35)
                except Exception:
                    raise RunnerUnavailable("Cloud sandbox deletion could not be confirmed. Operator must check " + name + "; a five-minute TTL was requested.") from None
        result["hosting"] = {"provider": "daytona", "region": self.settings.daytona_region,
                             "sandbox_id": sandbox.id, "cleanup": "deletion_confirmed"}
        return result
