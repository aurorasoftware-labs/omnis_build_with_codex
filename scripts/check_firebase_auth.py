"""Opt-in live sign-in smoke test; creates then deletes its own temporary test user.

No existing users are changed. Passwords and ID/refresh tokens stay in memory and
are never printed or saved. Cloud deployment approval is required before use.
"""
import argparse
import json
from pathlib import Path
import secrets
import tempfile
from uuid import uuid4

from fastapi.testclient import TestClient
import httpx

from backend.config import ROOT, Settings
from backend.main import create_app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cloud-test-approved", action="store_true", required=True)
    args = parser.parse_args()
    config = json.loads((ROOT / "frontend" / "firebase-config.json").read_text())
    if config["projectId"] != "omnis-asl":
        raise SystemExit("Unexpected project; review this test before using another project.")
    base = "https://identitytoolkit.googleapis.com/v1/accounts:"
    public_key = config["apiKey"]
    token = None
    email = "omnis-integration-" + uuid4().hex + "@example.test"
    password = secrets.token_urlsafe(32)
    result = {}
    with httpx.Client(timeout=25, follow_redirects=False) as provider:
        try:
            signup = provider.post(base + "signUp", params={"key": public_key}, json={"email": email, "password": password, "returnSecureToken": True})
            if signup.status_code != 200:
                raise RuntimeError(f"Firebase signup smoke check failed (HTTP {signup.status_code}). No success claimed.")
            created = signup.json()
            token = created["idToken"]
            signin = provider.post(base + "signInWithPassword", params={"key": public_key}, json={"email": email, "password": password, "returnSecureToken": True})
            if signin.status_code != 200:
                raise RuntimeError(f"Firebase sign-in smoke check failed (HTTP {signin.status_code}).")
            token = signin.json()["idToken"]
            with tempfile.TemporaryDirectory(prefix="omnis-cloud-auth-test-") as directory:
                settings = Settings(_env_file=None, database_path=Path(directory) / "test.sqlite3", auth_mode="firebase", firebase_project_id=config["projectId"])
                with TestClient(create_app(settings, start_worker=False)) as client:
                    client.headers["Authorization"] = "Bearer " + token
                    response = client.get("/api/auth/me")
                    if response.status_code != 200 or response.json()["uid"] != created["localId"]:
                        raise RuntimeError(f"Backend did not validate the real Firebase identity (HTTP {response.status_code}).")
                    client.headers["Authorization"] = "Bearer invalid-token"
                    assert client.get("/api/auth/me").status_code == 401
                    result = {"project": config["projectId"], "cloud_signup": "PASS", "cloud_signin": "PASS", "backend_signed_token_validation": "PASS", "invalid_token_rejected": True}
        finally:
            if token:
                cleanup = provider.post(base + "delete", params={"key": public_key}, json={"idToken": token})
                if cleanup.status_code != 200:
                    raise RuntimeError("Temporary smoke-test user cleanup failed; check the project's integration-test account.")
                result["temporary_test_user_deleted"] = True
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
