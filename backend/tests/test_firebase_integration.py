"""Real Firebase emulator integration. Opt in with OMNIS_TEST_FIREBASE_EMULATORS=1.

No cloud users/data are accessed. Model and Docker doubles remain confined to
policy tests; authentication and persistence here use the actual local services.
"""
import asyncio
import os
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx
import pytest
from pydantic import SecretStr

from backend.config import Settings
from backend.main import create_app
from backend.proof import audit_valid
from backend.worker import Worker
from backend.tests.test_workflow import REQUEST, TestProvider

pytestmark = pytest.mark.skipif(os.environ.get("OMNIS_TEST_FIREBASE_EMULATORS") != "1", reason="Requires explicit local Firebase emulators")


def emulator_user():
    email = "test-" + uuid4().hex + "@omnis.test"
    response = httpx.post("http://127.0.0.1:9099/identitytoolkit.googleapis.com/v1/accounts:signUp?key=emulator-only",
                          json={"email": email, "password": "Emulator-test-password-123", "returnSecureToken": True})
    response.raise_for_status()
    return response.json()


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("FIREBASE_AUTH_EMULATOR_HOST", "127.0.0.1:9099")
    monkeypatch.setenv("FIRESTORE_EMULATOR_HOST", "127.0.0.1:8080")
    return Settings(_env_file=None, database_path=tmp_path / "unused.sqlite3", auth_mode="firebase", storage_backend="firestore",
                    firebase_project_id="demo-omnis", auth_emulator_host="127.0.0.1:9099", firestore_emulator_host="127.0.0.1:8080",
                    model_api_key=SecretStr("unit-test-double-only"), model_name="unit-test-model", credential_key=SecretStr("x" * 48))


def test_real_auth_and_firestore_ownership(settings):
    owner, stranger = emulator_user(), emulator_user()
    app = create_app(settings, start_worker=False)
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + owner["idToken"]
        assert client.get("/api/auth/me").json()["uid"] == owner["localId"]
        created = client.post("/api/runs", json=REQUEST)
        assert created.status_code == 201, created.text
        run_id = created.json()["id"]
        asyncio.run(Worker(app.state.store, settings, TestProvider()).process(run_id))
        run = client.get("/api/runs/" + run_id).json()
        assert run["state"] == "AWAITING_APPROVAL", run.get("error")
        assert audit_valid(run)
        assert len(run["usage"]) == 3
        client.headers["Authorization"] = "Bearer " + stranger["idToken"]
        assert client.get("/api/runs/" + run_id).status_code == 404
        assert client.get("/api/runs/" + run_id + "/evidence").status_code == 404
        assert client.post("/api/runs/" + run_id + "/cancel").status_code == 404
        assert not any(r["id"] == run_id for r in client.get("/api/runs").json())
        client.headers["Authorization"] = "Bearer " + owner["idToken"]
        result = client.post("/api/runs/" + run_id + "/approve", json={"plan_hash": run["artifacts"]["plan"]["sha256"]})
        assert result.status_code == 200
        assert result.json()["state"] == "AWAITING_SANDBOX"
        client.post("/api/runs/" + run_id + "/cancel")


def test_firestore_preferences_and_credential_scope(settings):
    owner = emulator_user()
    app = create_app(settings, start_worker=False)
    with TestClient(app) as client:
        client.headers["Authorization"] = "Bearer " + owner["idToken"]
        assert client.put("/api/preferences", json={"theme": "dark", "notify_completed": False}).status_code == 200
        assert client.get("/api/preferences").json()["notify_completed"] is False
        app.state.store.save_connection(owner["localId"], "unit-test-encrypted-value", "unit-test-account")
        result = client.get("/api/github/connection")
        assert result.json()["account_login"] == "unit-test-account"
        assert "encrypted" not in result.text
        assert client.delete("/api/github/connection").status_code == 200
        assert client.get("/api/github/connection").json()["connected"] is False


def test_firestore_client_rules_deny_direct_access(settings):
    owner = emulator_user()
    response = httpx.get("http://127.0.0.1:8080/v1/projects/demo-omnis/databases/(default)/documents/runs",
                         headers={"Authorization": "Bearer " + owner["idToken"]})
    assert response.status_code == 403
