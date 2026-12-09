"""Orchestration tests use explicit doubles; they are not live Docker/AI evidence."""
import asyncio
from copy import deepcopy
import hashlib
import sqlite3

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.config import Settings
from backend.contracts import Repair, Review, State
from backend.main import create_app
from backend.patching import prepare_patch
from backend.proof import audit_valid, build_proof, evaluate, html_report
from backend.repository import fixture_index
from backend.security import inspect_changes
from backend.storage import Store, digest
from backend.worker import Worker
from backend.tests.test_workflow import REQUEST, TestProvider


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, database_path=tmp_path / "runs.sqlite3", dev_token=SecretStr("x" * 48),
                    model_api_key=SecretStr("unit-test-only"), model_name="unit-test-model")


class PipelineProvider(TestProvider):
    def __init__(self, rejected=False):
        self.rejected = rejected
        self.review_context = None

    async def generate(self, stage, context, schema):
        if stage == "repair":
            file = next(f for f in context["repository"]["files"] if f["path"] == "checkout.py")
            replacement = file["content"].replace("subtotal - discount_percent", "subtotal * (1 - discount_percent / 100)")
            return Repair(summary="Apply percentage discounts to the subtotal.", replacements=[{"path": file["path"], "original_sha256": file["sha256"], "content": replacement}]), {}
        if stage == "review":
            self.review_context = context
            return Review(decision="reject" if self.rejected else "approve", summary="The patch is rejected by this test reviewer." if self.rejected else "The patch matches the issue and the captured tests support its scope.",
                          concerns=[], required_corrections=["Correct the regression"] if self.rejected else [], tests_adequate=True), {}
        return await super().generate(stage, context, schema)


class RunnerDouble:
    """Synthetic execution reports for policy tests, never used by real app."""
    def __init__(self, regression=False):
        self.calls = 0
        self.regression = regression

    async def availability(self):
        return {"available": True, "image": "unit-test-double"}

    async def execute(self, files, is_cancelled=None):
        self.calls += 1
        fails = self.calls == 1 or self.regression
        return {"exit_code": 1 if fails else 0, "counts": {"tests": 4, "failures": 3 if fails else 0, "errors": 0, "skipped": 0},
                "stdout": "SYNTHETIC UNIT TEST DOUBLE", "environment": "Docker", "build": {"passed": True},
                "timed_out": False, "output_truncated": False,
                "snapshot_sha256": digest({f["path"]: f["content"] for f in files})}


def completed_run(settings, regression=False, rejected=False):
    store = Store(settings.database_path)
    store.initialize()
    provider, runner = PipelineProvider(rejected), RunnerDouble(regression)
    worker = Worker(store, settings, provider, runner)
    run_id = store.create(REQUEST)
    asyncio.run(worker.process(run_id))
    before = store.get(run_id)
    store.approve(run_id, before["artifacts"]["plan"]["sha256"])
    store.transition(run_id, State.AWAITING_SANDBOX, State.SANDBOX_INITIALIZATION, "Unit-test execution approved")
    asyncio.run(worker.process(run_id))
    return store, store.get(run_id), provider, runner


def test_full_policy_pipeline_requires_release_approval(settings):
    store, run, provider, runner = completed_run(settings)
    assert run["state"] == State.AWAITING_RELEASE_APPROVAL
    assert run["artifacts"]["proof"]["data"]["verification_status"] == "VERIFIED"
    assert runner.calls == 2
    assert "diagnosis" not in provider.review_context
    assert "approved_plan" not in provider.review_context
    assert "actual_patch" in provider.review_context
    assert audit_valid(run)
    assert len(run["agents"]) == 10
    store.release_approve(run["id"], run["artifacts"]["proof"]["sha256"], "download")
    assert store.get(run["id"])["state"] == State.RELEASE_PREPARATION


@pytest.mark.parametrize("regression,rejected", [(True, False), (False, True)])
def test_real_fail_signals_override_model_approval(settings, regression, rejected):
    _, run, _, _ = completed_run(settings, regression, rejected)
    assert run["state"] == State.COMPLETED
    assert run["artifacts"]["proof"]["data"]["verification_status"] == "REJECTED"


def test_evidence_tampering_is_rejected(settings):
    _, run, _, _ = completed_run(settings)
    run["artifacts"]["tests"]["data"]["exit_code"] = 17
    assert evaluate(run)[0] == "REJECTED"


def test_snapshot_mismatch_is_rejected_even_if_rehashed(settings):
    _, run, _, _ = completed_run(settings)
    run["artifacts"]["tests"]["data"]["snapshot_sha256"] = "a" * 64
    run["artifacts"]["tests"]["sha256"] = digest(run["artifacts"]["tests"]["data"])
    assert evaluate(run)[0] == "REJECTED"


def test_original_tests_cannot_be_replaced():
    index = fixture_index()
    file = next(f for f in index["files"] if f["is_test"])
    repair = Repair(summary="Attempt to bypass test coverage", replacements=[{"path": file["path"], "original_sha256": file["sha256"], "content": ""}])
    with pytest.raises(ValueError):
        prepare_patch(index, {"changes": [{"path": file["path"]}]}, repair)


def test_patch_must_match_original_hash():
    index = fixture_index()
    repair = Repair(summary="A hash-mismatched replacement", replacements=[{"path": "checkout.py", "original_sha256": "a" * 64, "content": "pass\n"}])
    with pytest.raises(ValueError):
        prepare_patch(index, {"changes": [{"path": "checkout.py"}]}, repair)


def test_event_and_artifact_database_records_are_append_only(settings):
    store, run, _, _ = completed_run(settings)
    with pytest.raises(sqlite3.IntegrityError):
        with store.connect() as db:
            db.execute("UPDATE workflow_events SET message='tampered' WHERE run_id=?", (run["id"],))
    with pytest.raises(sqlite3.IntegrityError):
        with store.connect() as db:
            db.execute("DELETE FROM artifacts WHERE run_id=?", (run["id"],))


def test_audit_chain_tampering_is_detected(settings):
    _, run, _, _ = completed_run(settings)
    run["events"][0]["message"] = "tampered"
    assert not audit_valid(run)
    assert evaluate(run)[0] == "REJECTED"


def test_report_escapes_repository_content(settings):
    _, run, _, _ = completed_run(settings)
    run["title"] = '<script>alert("unsafe")</script>'
    html = html_report({"run": run, "proof": build_proof(run)})
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_scoped_security_checks_detect_shell_execution():
    scan = inspect_changes({"changes": [{"path": "unsafe.py", "after": "import subprocess\nsubprocess.run(user_input, shell=True)\n"}]})
    assert any(f["rule"] == "shell-true" and f["severity"] == "high" for f in scan["findings"])


def test_fewer_post_tests_cannot_verify(settings):
    _, run, _, _ = completed_run(settings)
    tests = run["artifacts"]["tests"]
    tests["data"]["counts"]["tests"] = 1
    tests["sha256"] = digest(tests["data"])
    assert evaluate(run)[0] == "REJECTED"


def test_zero_tests_cannot_verify(settings):
    _, run, _, _ = completed_run(settings)
    tests = run["artifacts"]["tests"]
    tests["data"]["counts"]["tests"] = 0
    tests["sha256"] = digest(tests["data"])
    assert evaluate(run)[0] == "NOT_VERIFIED"


def test_password_sessions_enforce_cross_user_isolation(settings):
    settings.auth_mode = "password"
    app = create_app(settings, start_worker=False)
    with TestClient(app) as owner, TestClient(app) as stranger:
        register = owner.post("/api/auth/register", json={"email": "owner@example.test", "password": "Test-only-password-123", "display_name": "Owner"})
        assert register.status_code == 200
        assert "HttpOnly" in register.headers["set-cookie"]
        run = owner.post("/api/runs", json=REQUEST).json()
        assert stranger.post("/api/auth/register", json={"email": "stranger@example.test", "password": "Another-test-password-123"}).status_code == 200
        assert stranger.get("/api/runs").json() == []
        for path in ["", "/evidence", "/proof.html", "/patch.diff", "/release-preview"]:
            assert stranger.get("/api/runs/" + run["id"] + path).status_code == 404
        assert stranger.post("/api/runs/" + run["id"] + "/cancel").status_code == 404
        assert owner.get("/api/runs/" + run["id"]).status_code == 200
        assert owner.post("/api/auth/logout").status_code == 200
        assert owner.get("/api/runs").status_code == 401
        assert owner.post("/api/auth/login", json={"email": "owner@example.test", "password": "wrong"}).status_code == 401
        assert owner.post("/api/auth/login", json={"email": "owner@example.test", "password": "Test-only-password-123"}).status_code == 200
        assert owner.get("/api/runs/" + run["id"]).status_code == 200


def test_runner_command_is_restricted(settings, tmp_path):
    from backend.sandbox import DockerRunner
    runner = DockerRunner(settings)
    runner.executable = "docker"
    command = runner.command(tmp_path, "omnis-test")
    assert command[command.index("--network") + 1] == "none"
    assert "--read-only" in command and "--cap-drop" in command
    assert "readonly" in command[command.index("--mount") + 1]
    assert not any("docker.sock" in item for item in command)


def test_missing_docker_never_falls_back_to_host_execution(settings):
    from backend.sandbox import DockerRunner, RunnerUnavailable
    runner = DockerRunner(settings)
    with pytest.raises(RunnerUnavailable):
        asyncio.run(runner.execute(fixture_index()["files"]))


def test_model_failure_closes_agent_record_and_produces_failed_proof(settings):
    class UnavailableModel:
        async def generate(self, *args):
            raise ValueError("Provider unavailable in this isolated test")
    store = Store(settings.database_path)
    store.initialize()
    run_id = store.create(REQUEST)
    asyncio.run(Worker(store, settings, UnavailableModel()).process(run_id))
    run = store.get(run_id)
    assert run["state"] == State.FAILED
    assert run["agents"][-1]["status"] == "FAILED"
    assert run["artifacts"]["proof"]["data"]["verification_status"] == "FAILED"


def test_request_body_limit_does_not_trust_content_length(settings):
    with TestClient(create_app(settings, start_worker=False)) as client:
        response = client.post('/api/runs', content=b'{' + b'x' * 1_000_001,
                               headers={"Authorization": "Bearer " + settings.dev_token.get_secret_value(), "Content-Length": "1", "Content-Type": "application/json"})
        assert response.status_code == 413


def test_conditional_run_read_preserves_ownership_and_refreshes_on_change(settings):
    with TestClient(create_app(settings, start_worker=False)) as client:
        client.headers['Authorization'] = 'Bearer ' + settings.dev_token.get_secret_value()
        run_id = client.post('/api/runs', json=REQUEST).json()['id']
        first = client.get('/api/runs/' + run_id)
        assert first.status_code == 200
        assert client.get('/api/runs/' + run_id, headers={'If-None-Match': first.headers['etag']}).status_code == 304
        client.post('/api/runs/' + run_id + '/cancel')
        changed = client.get('/api/runs/' + run_id, headers={'If-None-Match': first.headers['etag']})
        assert changed.status_code == 200 and changed.json()['state'] == State.CANCELLED


@pytest.mark.parametrize('path', ['NUL.py', 'folder/CON.txt', 'src/../escape.py', 'src/./file.py', 'file.py ', 'src/\x00x.py'])
def test_windows_unsafe_snapshot_paths_rejected(path):
    from backend.repository import safe_path
    assert not safe_path(path)
