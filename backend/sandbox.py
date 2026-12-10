"""Docker-only executor: no subprocess fallback for untrusted repository code."""
import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import tempfile
from uuid import uuid4

from backend.config import ROOT, Settings
from backend.repository import safe_path
from backend.storage import Conflict, digest
import hmac
from urllib.parse import urlparse
import httpx


class RunnerUnavailable(ValueError):
    pass


def validated_snapshot(files):
    if not isinstance(files, list) or not 1 <= len(files) <= 24:
        raise ValueError("Snapshot must contain 1 to 24 files.")
    cleaned = []
    seen = set()
    for file in files:
        if not isinstance(file, dict):
            raise ValueError("Malformed snapshot file.")
        path, content = file.get("path"), file.get("content")
        if not isinstance(path, str) or len(path) > 240 or not safe_path(path) or path in seen:
            raise ValueError("Unsafe or duplicate snapshot path.")
        if not isinstance(content, str) or len(content.encode("utf-8")) > 48000:
            raise ValueError("Snapshot file exceeds bounds.")
        seen.add(path)
        cleaned.append({"path": path, "content": content})
    if sum(len(file["content"].encode("utf-8")) for file in cleaned) > 250000:
        raise ValueError("Snapshot exceeds source byte limit.")
    return cleaned


def validate_execution_report(result, files, settings):
    if not isinstance(result, dict) or result.get("snapshot_sha256") != digest({f["path"]: f["content"] for f in files}):
        raise ValueError("Runner did not return matching snapshot evidence.")
    if result.get("environment") != "Docker" or result.get("network") != "none" or result.get("image") != settings.runner_image:
        raise ValueError("Runner did not return the configured restricted Docker evidence.")
    if type(result.get("exit_code")) is not int or not isinstance(result.get("counts"), dict):
        raise ValueError("Runner returned malformed test evidence.")
    if any(type(result["counts"].get(key)) is not int or result["counts"][key] < 0 for key in ("tests", "failures", "errors", "skipped")):
        raise ValueError("Runner returned malformed test counts.")
    limits = result.get("resource_limits")
    if limits != {"memory_mb": settings.runner_memory_mb, "cpus": settings.runner_cpus, "pids": 256 if settings.runner_image == 'omnis-runner:polyglot-v1' else 64}:
        raise ValueError("Runner resource evidence does not match configuration.")
    return result


class DockerRunner:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.executable = shutil.which("docker")
        if not self.executable:
            windows_cli = Path("C:/Program Files/Docker/Docker/resources/bin/docker.exe")
            if windows_cli.is_file():
                self.executable = str(windows_cli)

    async def availability(self) -> dict:
        if not self.settings.runner_enabled:
            return {"available": False, "reason": "Enable OMNIS_RUNNER_ENABLED only after Docker and the trusted runner image are ready."}
        if not self.executable:
            return {"available": False, "reason": "Docker CLI is not installed or is not on PATH."}
        try:
            process = await asyncio.create_subprocess_exec(self.executable, "image", "inspect", self.settings.runner_image,
                                                         stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
            await asyncio.wait_for(process.wait(), timeout=10)
            if process.returncode != 0:
                return {"available": False, "reason": "Docker engine or trusted runner image is unavailable. Build runner/Dockerfile first."}
        except (OSError, asyncio.TimeoutError):
            if 'process' in locals() and process.returncode is None:
                process.kill()
                await process.wait()
            return {"available": False, "reason": "Docker readiness check failed or timed out."}
        return {"available": True, "image": self.settings.runner_image}

    def command(self, directory: Path, name: str) -> list[str]:
        if not self.executable:
            raise RunnerUnavailable("Docker CLI is unavailable.")
        polyglot = self.settings.runner_image == 'omnis-runner:polyglot-v1'
        return [self.executable, "run", "--rm", "--name", name,
                "--network", "none", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--pids-limit", "256" if polyglot else "64",
                "--memory", f"{self.settings.runner_memory_mb}m", "--cpus", str(self.settings.runner_cpus),
                "--user", "65534:65534", "--tmpfs", "/tmp:rw,nosuid,nodev,noexec,size=64m",
                "--mount", f"type=bind,source={directory},target=/workspace,readonly",
                *(["--tmpfs", "/build:rw,nosuid,nodev,exec,size=768m"] if polyglot else []),
                self.settings.runner_image]

    async def execute(self, files: list[dict], is_cancelled=None) -> dict:
        files = validated_snapshot(files)
        ready = await self.availability()
        if not ready["available"]:
            raise RunnerUnavailable(ready["reason"])
        sandbox_root = (ROOT / ".omnis" / "sandboxes").resolve()
        sandbox_root.mkdir(parents=True, exist_ok=True)
        name = "omnis-" + uuid4().hex
        started = datetime.now(timezone.utc).isoformat()
        with tempfile.TemporaryDirectory(prefix="snapshot-", dir=sandbox_root) as temporary:
            directory = Path(temporary).resolve()
            if not directory.is_relative_to(sandbox_root):
                raise ValueError("Sandbox snapshot escaped its controlled root.")
            directory.chmod(0o755)
            for file in files:
                if not safe_path(file["path"]):
                    raise ValueError("Unsafe snapshot path.")
                path = (directory / file["path"]).resolve()
                if not path.is_relative_to(directory):
                    raise ValueError("Snapshot path escaped its workspace.")
                path.parent.mkdir(parents=True, exist_ok=True)
                # systemd uses a private umask; nested source directories must
                # still be traversable by the container's unprivileged UID.
                parent = path.parent
                while parent != directory:
                    parent.chmod(0o755)
                    parent = parent.parent
                path.write_text(file["content"], encoding="utf-8", newline="")
                path.chmod(0o644)
            process = None
            try:
                process = await asyncio.create_subprocess_exec(*self.command(directory, name),
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
                async def bounded_read(stream, limit):
                    chunks, size = [], 0
                    while True:
                        chunk = await stream.read(16384)
                        if not chunk:
                            return b"".join(chunks)
                        size += len(chunk)
                        if size > limit:
                            raise ValueError("Sandbox output exceeded capture limits.")
                        chunks.append(chunk)
                communicate = asyncio.gather(bounded_read(process.stdout, 1_000_000),
                                             bounded_read(process.stderr, 100_000), process.wait())
                deadline = asyncio.get_running_loop().time() + self.settings.runner_timeout
                while not communicate.done():
                    if is_cancelled and is_cancelled():
                        raise Conflict("Run was cancelled during isolated execution.")
                    if asyncio.get_running_loop().time() > deadline:
                        raise TimeoutError("Sandbox exceeded its execution deadline.")
                    await asyncio.sleep(0.1)
                stdout, stderr, _ = await communicate
                if len(stdout) > 1_000_000 or len(stderr) > 100_000:
                    raise ValueError("Sandbox output exceeded capture limits.")
                if process.returncode != 0:
                    # Operator-only bounded diagnostic; never returned to API callers.
                    # The cloud host is disposable and this directory is ignored.
                    (ROOT / '.omnis' / 'runner-controller-error.json').write_text(json.dumps({
                        'stderr': stderr[:12000].decode('utf-8', errors='replace'),
                        'stdout': stdout[:12000].decode('utf-8', errors='replace')}))
                    raise RunnerUnavailable("Docker did not return a valid completed execution. Check engine, image and resource limits.")
                result = json.loads(stdout)
                # Docker output is untrusted too; reject malformed reports instead of
                # treating missing counts or exit codes as successful verification.
                if type(result.get("exit_code")) is not int or not isinstance(result.get("counts"), dict):
                    raise ValueError("Runner returned malformed test evidence.")
                for key in ("tests", "failures", "errors", "skipped"):
                    if type(result["counts"].get(key)) is not int or result["counts"][key] < 0:
                        raise ValueError("Runner returned malformed test counts.")
                result.update({"started_at": started, "finished_at": datetime.now(timezone.utc).isoformat(),
                               "environment": "Docker", "image": self.settings.runner_image,
                               "snapshot_sha256": digest({f["path"]: f["content"] for f in files}),
                               "container": name, "network": "none", "resource_limits": {"memory_mb": self.settings.runner_memory_mb,
                               "cpus": self.settings.runner_cpus, "pids": 256 if self.settings.runner_image == 'omnis-runner:polyglot-v1' else 64}})
                return result
            finally:
                if 'communicate' in locals() and not communicate.done():
                    communicate.cancel()
                    try:
                        await communicate
                    except (asyncio.CancelledError, Exception):
                        pass
                if process and process.returncode is None:
                    process.kill()
                    await process.wait()
                if self.executable:
                    cleanup = await asyncio.create_subprocess_exec(self.executable, "rm", "--force", name,
                        stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
                    try:
                        await asyncio.wait_for(cleanup.wait(), timeout=10)
                    except asyncio.TimeoutError:
                        cleanup.kill()
                        await cleanup.wait()


class RemoteRunner:
    """Authenticated interface to a dedicated Docker runner host."""
    def __init__(self, settings):
        self.settings = settings
        parsed = urlparse(settings.remote_runner_url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
            raise ValueError("Remote runner URL must be HTTPS without URL credentials/query/fragment.")
        if len(settings.remote_runner_token.get_secret_value()) < 32:
            raise ValueError("Remote runner requires a dedicated token of at least 32 characters.")
        self.base = settings.remote_runner_url.rstrip("/")

    @property
    def headers(self):
        return {"Authorization": "Bearer " + self.settings.remote_runner_token.get_secret_value()}

    async def availability(self):
        try:
            async with httpx.AsyncClient(timeout=10, follow_redirects=False) as client:
                response = await client.get(self.base + "/health", headers=self.headers)
                response.raise_for_status()
                data = response.json()
                return {"available": data.get("available") is True, "reason": data.get("reason"), "image": data.get("image"), "remote": True}
        except (httpx.HTTPError, ValueError):
            return {"available": False, "reason": "Dedicated remote runner is unreachable or not authorized.", "remote": True}

    async def execute(self, files, is_cancelled=None):
        if is_cancelled and is_cancelled():
            raise Conflict("Run cancelled before dispatch.")
        async with httpx.AsyncClient(timeout=self.settings.runner_timeout + 15, follow_redirects=False) as client:
            async with client.stream("POST", self.base + "/execute", headers=self.headers, json={"files": [{"path": f["path"], "content": f["content"]} for f in files]}) as response:
                if response.status_code != 200:
                    raise RunnerUnavailable(f"Remote runner execution failed (HTTP {response.status_code}).")
                payload = bytearray()
                async for chunk in response.aiter_bytes():
                    payload.extend(chunk)
                    if len(payload) > 1_000_000:
                        raise ValueError("Remote execution report exceeded capture bounds.")
                result = json.loads(payload)
        if is_cancelled and is_cancelled():
            raise Conflict("Run cancelled; remote result discarded.")
        expected = digest({f["path"]: f["content"] for f in files})
        if result.get("snapshot_sha256") != expected or result.get("environment") != "Docker":
            raise ValueError("Remote runner did not return matching Docker snapshot evidence.")
        return result


def configured_runner(settings):
    if settings.runner_backend == "daytona":
        if settings.remote_runner_url:
            raise ValueError("Choose Daytona or the dedicated HTTPS runner, not both.")
        from backend.daytona_runner import DaytonaRunner
        return DaytonaRunner(settings)
    return RemoteRunner(settings) if settings.remote_runner_url else DockerRunner(settings)
