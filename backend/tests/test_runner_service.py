from fastapi.testclient import TestClient
from pydantic import SecretStr

from backend.runner_service import create_runner_app
from backend.tests.test_workflow import settings


def test_runner_authentication_is_exact_and_fails_closed(settings):
    token = "unit-test-only-" + "r" * 40
    settings.remote_runner_token = SecretStr(token)
    with TestClient(create_runner_app(settings)) as client:
        for authorization in ("", token, "Bearer wrong", "Basic " + token):
            assert client.get("/health", headers={"Authorization": authorization}).status_code == 401
            assert client.post("/execute", json={"files": []}, headers={"Authorization": authorization}).status_code == 401
        response = client.get("/health", headers={"Authorization": "Bearer " + token})
        assert response.status_code == 200 and not response.json()["available"]
        assert response.headers["Cache-Control"] == "no-store"
    settings.remote_runner_token = SecretStr("short")
    with TestClient(create_runner_app(settings)) as client:
        assert client.get("/health", headers={"Authorization": "Bearer short"}).status_code == 401


def test_runner_rejects_snapshots_before_execution(settings):
    settings.remote_runner_token = SecretStr("unit-test-only-" + "s" * 40)
    headers = {"Authorization": "Bearer " + settings.remote_runner_token.get_secret_value()}
    with TestClient(create_runner_app(settings), headers=headers) as client:
        for files in ([{"path": "../escape.py", "content": ""}], [{"path": "x.py", "content": ""}] * 2):
            assert client.post("/execute", json={"files": files}).status_code == 400
        assert client.post("/execute", json={"files": [{"path": f"x{i}.py", "content": "x" * 47000} for i in range(6)]}).status_code == 413
        assert client.post("/execute", content=b"x" * 1_000_001).status_code == 413
        assert client.post("/execute", json={"files": [{"path": "x.py", "content": ""}]}).status_code == 503
