"""Provider doubles here test policy only; never product/demo execution evidence."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import SecretStr
import pytest

from backend.daytona_runner import DaytonaRunner, START_DOCKER
from backend.daytona_snapshot import BUILD_FILES, snapshot_name, stage_context, trusted_manifest
from backend.sandbox import RunnerUnavailable, validated_snapshot
from backend.storage import Conflict, digest
from backend.tests.test_workflow import settings

FILES = [{"path": "nested/test_sample.py", "content": "assert True"}]


def configured(settings):
    settings.runner_backend = "daytona"
    settings.runner_enabled = True
    settings.daytona_api_key = SecretStr("unit-test-only-do-not-use")
    settings.daytona_snapshot = snapshot_name()
    return settings


class FakeProvider:
    def __init__(self, settings):
        self.settings = settings
        self.v0 = self
        self.deleted, self.params, self.uploaded, self.commands = [], [], [], []
        self.snapshot = SimpleNamespace(get=self.get_snapshot)
        self.report = {"exit_code": 1, "counts": {"tests": 1, "failures": 1, "errors": 0, "skipped": 0},
            "environment": "Docker", "image": settings.runner_image, "network": "none",
            "snapshot_sha256": digest({f["path"]: f["content"] for f in FILES}),
            "resource_limits": {"memory_mb": settings.runner_memory_mb, "cpus": settings.runner_cpus, "pids": 64}}
        self.sandbox = SimpleNamespace(id="unit-test-sandbox", process=SimpleNamespace(exec=self.exec),
                                       fs=SimpleNamespace(upload_file=self.upload))
        self.bad_manifest = False
        self.cleanup_fails = False
        self.cancel = False

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    async def get_snapshot(self, name):
        return SimpleNamespace(name=name, state="active")

    async def create(self, params, timeout):
        self.params.append(params)
        return self.sandbox

    async def get(self, name):
        return self.sandbox

    async def delete(self, sandbox, **kwargs):
        self.deleted.append(sandbox.id)
        if self.cleanup_fails:
            raise RuntimeError("unit test failure")

    async def upload(self, data, path, **kwargs):
        self.uploaded.append((json.loads(data), path))

    async def exec(self, command, **kwargs):
        self.commands.append(command)
        if command.startswith("cat "):
            return SimpleNamespace(exit_code=0, result=json.dumps({} if self.bad_manifest else trusted_manifest()))
        if command == START_DOCKER:
            assert not self.uploaded  # Start only trusted infrastructure before source upload.
            return SimpleNamespace(exit_code=0, result="")
        self.cancel = True
        return SimpleNamespace(exit_code=0, result=json.dumps(self.report))


def test_daytona_success_uses_bounded_private_ephemeral_host_and_no_secret_upload(settings):
    configured(settings)
    provider = FakeProvider(settings)
    with patch("backend.daytona_runner.sdk_client", return_value=provider):
        result = asyncio.run(DaytonaRunner(settings).execute(FILES))
    assert result["exit_code"] == 1  # A failing test stays failing.
    assert provider.deleted == ["unit-test-sandbox"]
    params = provider.params[0]
    assert params.target == "eu" and params.ephemeral and params.network_block_all
    assert not params.public and params.ttl_minutes == 5 and params.auto_stop_interval == 2
    assert params.env_vars == {} and params.secrets == {}
    assert settings.daytona_api_key.get_secret_value() not in json.dumps(provider.uploaded)
    assert provider.uploaded[0][1] == "/opt/omnis/.omnis/request.json"
    assert provider.commands == ["cat /opt/omnis/trusted-manifest.json", START_DOCKER, "python -m scripts.daytona_execute"]
    assert result["hosting"]["cleanup"] == "deletion_confirmed"


@pytest.mark.parametrize("mutation", ["manifest", "hash", "counts", "network", "limits", "cleanup"])
def test_untrusted_cloud_reports_and_cleanup_failures_never_succeed(settings, mutation):
    configured(settings)
    provider = FakeProvider(settings)
    if mutation == "manifest":
        provider.bad_manifest = True
    elif mutation == "hash":
        provider.report["snapshot_sha256"] = "wrong"
    elif mutation == "counts":
        provider.report["counts"]["tests"] = True
    elif mutation == "network":
        provider.report["network"] = "enabled"
    elif mutation == "limits":
        provider.report["resource_limits"] = {}
    else:
        provider.cleanup_fails = True
    with patch("backend.daytona_runner.sdk_client", return_value=provider):
        with pytest.raises(RunnerUnavailable):
            asyncio.run(DaytonaRunner(settings).execute(FILES))
    assert provider.deleted == ["unit-test-sandbox"]
    if mutation == "manifest":
        assert not provider.uploaded


def test_cancelled_cloud_result_is_discarded_and_deleted(settings):
    configured(settings)
    provider = FakeProvider(settings)
    with patch("backend.daytona_runner.sdk_client", return_value=provider):
        with pytest.raises(Conflict):
            asyncio.run(DaytonaRunner(settings).execute(FILES, lambda: provider.cancel))
    assert provider.deleted == ["unit-test-sandbox"]


def test_cloud_failure_names_stage_without_exposing_provider_message(settings):
    configured(settings)
    provider = FakeProvider(settings)
    async def failed_upload(*args, **kwargs):
        raise RuntimeError("unit-test-only credential and private response body")
    provider.sandbox.fs.upload_file = failed_upload
    with patch("backend.daytona_runner.sdk_client", return_value=provider):
        with pytest.raises(RunnerUnavailable, match=r"source upload \(RuntimeError\)") as error:
            asyncio.run(DaytonaRunner(settings).execute(FILES))
    assert "credential" not in str(error.value) and "private response" not in str(error.value)
    assert provider.deleted == ["unit-test-sandbox"]


def test_disabled_runner_and_bad_source_create_no_cloud_resources(settings):
    with patch("backend.daytona_runner.sdk_client") as client:
        assert not asyncio.run(DaytonaRunner(settings).availability())["available"]
        with pytest.raises(RunnerUnavailable):
            asyncio.run(DaytonaRunner(settings).execute(FILES))
        configured(settings)
        for files in ([], FILES * 2, [{"path": "../bad.py", "content": ""}], [None],
                      [{"path": "x.py", "content": "x" * 48001}]):
            with pytest.raises(ValueError):
                asyncio.run(DaytonaRunner(settings).execute(files))
        client.assert_not_called()


def test_stage_context_contains_only_reviewed_files_and_normalized_manifest(tmp_path):
    stage_context(tmp_path)
    files = {str(path.relative_to(tmp_path)).replace("\\", "/") for path in tmp_path.rglob("*") if path.is_file()}
    assert files == set(BUILD_FILES) | {"Dockerfile", "trusted-manifest.json"}
    assert not any(".env" in name or "service-account" in name or name.startswith(".omnis") for name in files)
    assert json.loads((tmp_path / "trusted-manifest.json").read_text()) == trusted_manifest()
    from daytona.v0 import Image
    image = Image.from_dockerfile(tmp_path / "Dockerfile", strict_context=True)
    assert image is not None  # Real SDK parses the exact staged Dockerfile locally.


def test_invalid_limits_are_rejected_before_cloud_creation(settings):
    configured(settings)
    settings.runner_timeout = 999
    with patch("backend.daytona_runner.sdk_client") as client:
        with pytest.raises(ValueError):
            asyncio.run(DaytonaRunner(settings).execute(FILES))
        client.assert_not_called()


def test_availability_does_not_provision_resources(settings):
    configured(settings)
    provider = FakeProvider(settings)
    with patch("backend.daytona_runner.sdk_client", return_value=provider):
        assert asyncio.run(DaytonaRunner(settings).availability())["available"]
    assert not provider.params and not provider.uploaded and not provider.deleted


def test_busy_runner_creates_no_additional_resources(settings):
    configured(settings)
    runner = DaytonaRunner(settings)
    async def check():
        async with runner.capacity:
            with pytest.raises(RunnerUnavailable, match="busy"):
                await runner.execute(FILES)
    with patch("backend.daytona_runner.sdk_client") as client:
        asyncio.run(check())
        client.assert_not_called()


def test_outer_controller_waits_for_cold_docker_without_host_execution(monkeypatch, capsys):
    from pathlib import Path
    from scripts import daytona_execute
    class ColdRunner:
        checks = 0
        async def availability(self):
            self.checks += 1
            return {"available": self.checks >= 2}
        async def execute(self, files):
            assert self.checks >= 2 and files == FILES
            return {"scope": "unit-test-double-only"}
    runner = ColdRunner()
    monkeypatch.setattr(daytona_execute, "DockerRunner", lambda settings: runner)
    monkeypatch.setattr(Path, "read_bytes", lambda path: json.dumps({"files": FILES, "limits": {}}).encode())
    asyncio.run(daytona_execute.main())
    assert json.loads(capsys.readouterr().out) == {"scope": "unit-test-double-only"}
