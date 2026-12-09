"""Opt-in real Auth/Firestore check through the running localhost API.

Creates only its own temporary integration users and documents; never calls an
AI provider or executes repository code. Credentials and passwords stay in memory.
"""
import argparse
import io
import json
import secrets
import time
from uuid import uuid4
import zipfile

import httpx

from backend.config import ROOT, Settings
from backend.evidence_verifier import verify_record
from backend.firestore_store import FirestoreStore


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cloud-test-approved", action="store_true", required=True)
    parser.parse_args()
    settings = Settings()
    if settings.firebase_project_id != "omnis-asl" or settings.storage_backend != "firestore" or settings.model_ready:
        raise SystemExit("Requires omnis-asl cloud storage with model execution disabled for this check.")
    config = json.loads((ROOT / "frontend/firebase-config.json").read_text())
    if config["projectId"] != "omnis-asl":
        raise SystemExit("Unexpected browser project configuration.")
    store = FirestoreStore(settings)
    accounts, runs, clients = [], [], []
    provider = httpx.Client(timeout=20, follow_redirects=False)
    base = "https://identitytoolkit.googleapis.com/v1/accounts:"
    params = {"key": config["apiKey"]}
    result = {"project": "omnis-asl"}
    try:
        for _ in range(2):
            email = "omnis-integration-" + uuid4().hex + "@example.test"
            password = secrets.token_urlsafe(32)
            response = provider.post(base + "signUp", params=params, json={"email": email, "password": password, "returnSecureToken": True})
            response.raise_for_status()
            account = response.json()
            accounts.append(account)
            response = provider.post(base + "signInWithPassword", params=params, json={"email": email, "password": password, "returnSecureToken": True})
            response.raise_for_status()
            account["idToken"] = response.json()["idToken"]
            client = httpx.Client(base_url="http://127.0.0.1:8000", timeout=20,
                                  headers={"Authorization": "Bearer " + account["idToken"]})
            clients.append(client)
            identity = client.get("/api/auth/me")
            identity.raise_for_status()
            assert identity.json()["uid"] == account["localId"] and not identity.json()["is_demo"]
            capabilities = client.get("/api/capabilities")
            capabilities.raise_for_status()
            assert capabilities.json()["persistence"] == "Cloud Firestore" and not capabilities.json()["model_configured"]
            response = client.put("/api/preferences", json={"notify_completed": False})
            response.raise_for_status()
            response = client.post("/api/runs", json={"source": "fixture", "title": "Cloud integration check: source indexing",
                "description": "Temporary integration check of real source indexing and cloud persistence. No AI or test execution is requested.",
                "expected": "Index the bundled source, pause without a model and preserve owner-only evidence."})
            response.raise_for_status()
            runs.append((response.json()["id"], account["localId"], client))
        for run_id, uid, client in runs:
            deadline = time.monotonic() + 25
            while True:
                response = client.get("/api/runs/" + run_id)
                response.raise_for_status()
                run = response.json()
                if run["state"] not in {"CREATED", "REPOSITORY_ANALYSIS"} or time.monotonic() > deadline:
                    break
                time.sleep(0.5)
            assert run["state"] == "AWAITING_CONFIGURATION", run["state"]
            assert run["owner_uid"] == uid and len(run["artifacts"]["repository"]["data"]["files"]) == 3
            assert not run["usage"] and "tests" not in run["artifacts"]
            stranger = clients[1] if client is clients[0] else clients[0]
            for suffix in ("", "/evidence", "/bundle.zip", "/integrity"):
                assert stranger.get("/api/runs/" + run_id + suffix).status_code == 404
            assert stranger.post("/api/runs/" + run_id + "/cancel").status_code == 404
            assert client.post("/api/runs/" + run_id + "/cancel").status_code == 200
            response = client.get("/api/runs/" + run_id + "/bundle.zip")
            response.raise_for_status()
            with zipfile.ZipFile(io.BytesIO(response.content)) as bundle:
                report = verify_record(json.loads(bundle.read("evidence.json")))
                assert report["integrity_valid"] and report["recomputed_status"] == "NOT_VERIFIED"
        result.update({"actual_signed_in_users": 2, "cloud_source_indexing": "PASS", "cross_owner_run_export_cancel_denial": "PASS",
                       "cloud_preferences": "PASS", "actual_bundle_integrity": "PASS", "ai_and_repository_execution": "NOT_RUN"})
    finally:
        # Cleanup is confined to exact IDs returned for this check's own users.
        for run_id, uid, client in runs:
            ref = store.runs.document(run_id)
            document = ref.get(timeout=15)
            if document.exists and document.get("owner_uid") == uid:
                for collection in ref.collections():
                    for item in collection.stream():
                        item.reference.delete(timeout=15)
                ref.delete(timeout=15)
        for account in accounts:
            uid = account["localId"]
            store.db.collection("profiles").document(uid).delete(timeout=15)
            store.db.collection("owner_queues").document(uid).delete(timeout=15)
            cleanup = provider.post(base + "delete", params=params, json={"idToken": account["idToken"]})
            cleanup.raise_for_status()
        for client in clients:
            client.close()
        provider.close()
    result["own_temporary_accounts_and_documents_removed"] = True
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
