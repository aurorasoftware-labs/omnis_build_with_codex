"""Exercise the running HTTP API without printing credentials or executing repo code."""
import json
import time

import httpx

from backend.config import Settings


def main():
    settings = Settings()
    headers = {"Authorization": "Bearer " + settings.dev_token.get_secret_value()}
    with httpx.Client(base_url="http://127.0.0.1:8000", headers=headers, timeout=10) as client:
        assert client.get("/api/health").json()["status"] == "ok"
        created = client.post("/api/runs", json={
            "source": "github", "repository": "pallets/itsdangerous", "branch": "main",
            "title": "GitHub HTTP ingestion smoke check",
            "description": "Read the public Python repository source to verify bounded indexing and commit pinning. This is an ingestion check, not a claimed bug or repair.",
            "expected": "Source is indexed at a fixed Git commit without executing repository code.",
        })
        created.raise_for_status()
        run_id = created.json()["id"]
        for _ in range(60):
            response = client.get(f"/api/runs/{run_id}")
            response.raise_for_status()
            run = response.json()
            if run["state"] not in {"CREATED", "REPOSITORY_ANALYSIS"}:
                break
            time.sleep(0.5)
        index = run["artifacts"].get("repository", {}).get("data")
        if not index:
            raise SystemExit(json.dumps({"run_id": run_id, "state": run["state"], "error": run["error"]}))
        assert len(index["revision"]) == 40
        evidence = client.get(f"/api/runs/{run_id}/evidence").json()
        assert evidence["verification_status"] == "NOT_VERIFIED"
        print(json.dumps({"run_id": run_id, "state": run["state"], "indexed_files": len(index["files"]),
                          "commit": index["revision"], "verification": evidence["verification_status"]}, indent=2))


if __name__ == "__main__":
    main()
