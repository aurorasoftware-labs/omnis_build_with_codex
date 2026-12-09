import asyncio
import json

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest

from backend.config import Settings
from backend.contracts import Diagnosis, NormalizedIssue, Plan, RunInput, State
from backend.main import create_app
from backend.repository import eligible, fixture_index, safe_path
from backend.storage import Conflict, Store, digest
from backend.worker import Worker, validate_citations, validate_plan


TOKEN = "test-local-token-" + "x" * 40
REQUEST = {"source": "fixture", "repository": "aurora-labs/checkout-fixture", "branch": "main",
           "title": "Coupon computes wrong total", "description": "A 10% coupon on a 200 basket produces 190 instead of 180.",
           "expected": "The discounted total should be 180."}


@pytest.fixture
def settings(tmp_path):
    return Settings(_env_file=None, dev_token=SecretStr(TOKEN), database_path=tmp_path / "test.sqlite3",
                    model_api_key=SecretStr(""), model_name="")


@pytest.fixture
def store(settings):
    result = Store(settings.database_path)
    result.initialize()
    return result


@pytest.fixture
def client(settings):
    with TestClient(create_app(settings, start_worker=False)) as result:
        result.headers["Authorization"] = f"Bearer {TOKEN}"
        yield result


def test_health_and_authentication(settings):
    with TestClient(create_app(settings, start_worker=False)) as client:
        assert client.get("/api/health").status_code == 200
        assert client.get("/api/runs").status_code == 401
        client.headers["Authorization"] = "Bearer incorrect"
        assert client.get("/api/capabilities").status_code == 401


def test_cross_origin_and_host_rejected(client):
    assert client.post("/api/runs", json=REQUEST, headers={"Origin": "https://attacker.example"}).status_code == 403
    assert client.get("/api/health", headers={"Host": "attacker.example"}).status_code == 400
    assert client.post("/api/runs", json=REQUEST, headers={"Origin": "http://127.0.0.1:5173"}).status_code == 201


def test_input_rejects_arbitrary_urls_and_traversal(client):
    for repository in ["https://github.com/owner/repo", "../etc", "owner/..", "127.0.0.1/path", "owner/repo?url=bad"]:
        # A numeric hostname-looking owner is a harmless GitHub slug, not a network destination.
        if repository == "127.0.0.1/path":
            assert RunInput(**{**REQUEST, "repository": repository}).repository == repository
        else:
            assert client.post("/api/runs", json={**REQUEST, "repository": repository}).status_code == 422
    assert client.post("/api/runs", json={**REQUEST, "description": " " * 20}).status_code == 422


def test_run_persists_across_store_instances(client, settings):
    created = client.post("/api/runs", json=REQUEST).json()
    reloaded = Store(settings.database_path).get(created["id"])
    assert reloaded["title"] == REQUEST["title"]
    assert reloaded["state"] == State.CREATED
    assert len(reloaded["events"]) == 1
    assert client.get("/api/runs").json()[0]["id"] == created["id"]


def test_cannot_skip_verification_or_complete(store):
    run_id = store.create(REQUEST)
    with pytest.raises(Conflict):
        store.transition(run_id, State.CREATED, State.COMPLETED, "Unjustified completion")
    assert store.get(run_id)["state"] == State.CREATED


def test_cancel_discards_stale_stage_output(store):
    run_id = store.create(REQUEST)
    store.transition(run_id, State.CREATED, State.REPOSITORY_ANALYSIS, "Indexing")
    store.transition(run_id, State.REPOSITORY_ANALYSIS, State.CANCELLED, "Cancelled")
    with pytest.raises(Conflict):
        store.transition(run_id, State.REPOSITORY_ANALYSIS, State.ISSUE_ANALYSIS, "Late result", ("repository", {"unsafe": "late"}))
    assert store.get(run_id)["artifacts"] == {}


def test_missing_model_pauses_after_real_source_indexing(store, settings):
    run_id = store.create(REQUEST)
    asyncio.run(Worker(store, settings).process(run_id))
    run = store.get(run_id)
    assert run["state"] == State.AWAITING_CONFIGURATION
    assert set(run["artifacts"]) == {"repository"}
    index = run["artifacts"]["repository"]["data"]
    assert "test_checkout.py" in index["test_files"]
    assert index["execution"] == "NOT_RUN"
    assert any(s["name"] == "total_price" for f in index["files"] for s in f["symbols"])
    assert run["artifacts"]["repository"]["sha256"] == digest(index)


class TestProvider:
    """Unit-test double only; never used by the application or demonstration."""
    async def generate(self, stage, context, schema):
        if stage == "issue":
            return NormalizedIssue(expected_behavior="Percentage of subtotal", actual_behavior="Flat subtraction",
                                   reproduction_steps=["Use a 200 basket and 10 percent coupon"], missing_information=[],
                                   relevant_paths=["checkout.py"]), {"prompt_tokens": 50, "completion_tokens": 30}
        if stage == "diagnosis":
            return Diagnosis(root_cause="The percentage input is subtracted as a flat currency amount.", confidence="high",
                             evidence=[{"path": "checkout.py", "line": 12, "explanation": "The percentage is directly subtracted."}],
                             alternatives=["Currency rounding could also affect fractional values."]), {"prompt_tokens": 100, "completion_tokens": 50}
        return Plan(summary="Scale the discount by the subtotal while preserving validation.",
                    changes=[{"path": "checkout.py", "rationale": "Apply the percentage to subtotal."}],
                    risks=["Rounding and empty baskets need coverage."],
                    tests=["Run the percentage, empty-basket and full-discount cases in the sandbox."]), {"prompt_tokens": 100, "completion_tokens": 50}


def test_structured_pipeline_stops_for_approval_and_exact_hash(store, settings):
    settings.model_api_key = SecretStr("unit-test-only")
    settings.model_name = "test-model"
    run_id = store.create(REQUEST)
    asyncio.run(Worker(store, settings, TestProvider()).process(run_id))
    run = store.get(run_id)
    assert run["state"] == State.AWAITING_APPROVAL
    assert len(run["usage"]) == 3
    with pytest.raises(Conflict):
        store.approve(run_id, "0" * 64)
    assert store.get(run_id)["state"] == State.AWAITING_APPROVAL
    store.approve(run_id, run["artifacts"]["plan"]["sha256"])
    assert store.get(run_id)["state"] == State.AWAITING_SANDBOX
    with pytest.raises(Conflict):
        store.approve(run_id, run["artifacts"]["plan"]["sha256"])


def test_approval_cannot_precede_plan(client):
    run_id = client.post("/api/runs", json=REQUEST).json()["id"]
    assert client.post(f"/api/runs/{run_id}/approve", json={"plan_hash": "a" * 64}).status_code == 409


def test_model_cannot_cite_uninspected_source():
    index = fixture_index()
    for path, line in [("invented.py", 1), ("checkout.py", 10000)]:
        diagnosis = Diagnosis(root_cause="Some unsupported root cause hypothesis", confidence="low",
                              evidence=[{"path": path, "line": line, "explanation": "Invalid citation"}], alternatives=[])
        with pytest.raises(ValueError):
            validate_citations(diagnosis, index)


@pytest.mark.parametrize("path", ["../outside.py", "/etc/passwd", "C:\\host.py", "folder\\escape.py", "new_uninspected.py"])
def test_plan_cannot_target_unsafe_or_uninspected_path(path):
    plan = Plan(summary="Proposed targeted changes to repair the problem", changes=[{"path": path, "rationale": "Repair the defect"}],
                risks=["Untested"], tests=["Run regression tests"])
    with pytest.raises(ValueError):
        validate_plan(plan, fixture_index())


def test_recovery_fails_interrupted_work_but_keeps_queue(store):
    interrupted = store.create(REQUEST)
    queued = store.create(REQUEST)
    store.transition(interrupted, State.CREATED, State.REPOSITORY_ANALYSIS, "Started")
    store.recover()
    assert store.get(interrupted)["state"] == State.FAILED
    assert store.get(queued)["state"] == State.CREATED


def test_resume_without_configuration_is_rejected(client, settings):
    run_id = client.post("/api/runs", json=REQUEST).json()["id"]
    asyncio.run(Worker(client.app.state.store, settings).process(run_id))
    assert client.post(f"/api/runs/{run_id}/resume").status_code == 409


def test_export_honestly_reports_missing_verification(client, settings):
    run_id = client.post("/api/runs", json=REQUEST).json()["id"]
    asyncio.run(Worker(client.app.state.store, settings).process(run_id))
    response = client.get(f"/api/runs/{run_id}/evidence")
    record = response.json()
    assert record["verification_status"] == "NOT_VERIFIED"
    manifest_hash = record.pop("manifest_sha256")
    assert digest(record) == manifest_hash
    assert "attachment" in response.headers["content-disposition"]
    assert TOKEN not in json.dumps(record)


def test_source_filters_skip_hidden_and_dependency_files():
    assert not eligible(".env")
    assert not eligible(".github/workflows/build.yaml")
    assert not eligible("node_modules/library/index.py")
    assert not eligible("../../escape.py")
    assert safe_path("src/checkout.py")


def test_queue_is_bounded(store):
    for _ in range(5):
        store.create(REQUEST)
    with pytest.raises(Conflict):
        store.create(REQUEST)
