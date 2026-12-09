"""Owner-scoped encrypted GitHub credentials and explicit release preparation."""
import base64
import hashlib
import json
from urllib.parse import quote

from cryptography.fernet import Fernet, InvalidToken
import httpx

from backend.config import Settings
from backend.storage import canonical, now


class GitHub:
    def __init__(self, store, settings: Settings):
        self.store, self.settings = store, settings

    def cipher(self):
        key = self.settings.credential_key.get_secret_value()
        if not key and self.settings.auth_mode in {"local", "password"}:
            key = self.settings.dev_token.get_secret_value()
        if len(key) < 32:
            raise ValueError("Configure a stable OMNIS_CREDENTIAL_KEY before storing repository credentials.")
        return Fernet(base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest()))

    def token(self, owner_uid):
        row = self.store.connection(owner_uid)
        if row:
            try:
                return self.cipher().decrypt(row["encrypted_token"].encode()).decode()
            except InvalidToken:
                raise ValueError("Saved GitHub credential cannot be decrypted; reconnect it.")
        return self.settings.github_token.get_secret_value() if owner_uid == "local-owner" else ""

    def status(self, owner_uid):
        row = self.store.connection(owner_uid)
        return {"connected": bool(row), "account_login": row["account_login"] if row else None, "connected_at": row["created_at"] if row else None}

    async def request(self, token, method, path, payload=None):
        headers = {"Accept": "application/vnd.github+json", "User-Agent": "OMNIS"}
        if token:
            headers["Authorization"] = "Bearer " + token
        async with httpx.AsyncClient(timeout=25, follow_redirects=False) as client:
            async with client.stream(method, "https://api.github.com" + path, headers=headers, json=payload) as response:
                data = bytearray()
                async for part in response.aiter_bytes():
                    data.extend(part)
                    if len(data) > 2_000_000:
                        raise ValueError("GitHub response exceeded bounds.")
                if response.status_code not in {200, 201, 204}:
                    raise ValueError(f"GitHub request failed (HTTP {response.status_code}). Check access, repository permissions and rate limits.")
                return json.loads(data) if data else {}

    async def connect(self, owner_uid, token):
        profile = await self.request(token, "GET", "/user")
        encrypted = self.cipher().encrypt(token.encode()).decode()
        self.store.save_connection(owner_uid, encrypted, profile["login"])
        return self.status(owner_uid)

    def disconnect(self, owner_uid):
        self.store.delete_connection(owner_uid)

    async def repositories(self, owner_uid):
        token = self.token(owner_uid)
        if not token:
            return []
        data = await self.request(token, "GET", "/user/repos?per_page=100&sort=updated")
        return [{"repository": repo["full_name"], "private": repo["private"], "default_branch": repo["default_branch"],
                 "description": repo.get("description"), "can_push": repo.get("permissions", {}).get("push", False)} for repo in data]

    async def branches(self, owner_uid, repository):
        data = await self.request(self.token(owner_uid), "GET", f"/repos/{repository}/branches?per_page=100")
        return [{"name": branch["name"], "commit": branch["commit"]["sha"]} for branch in data]

    async def create_pr(self, run):
        token = self.token(run["owner_uid"])
        if not token or run["source"] != "github":
            raise ValueError("GitHub release requires an owner connection and a real GitHub repository.")
        patch = run["artifacts"]["patch"]["data"]
        repository = run["repository"]
        root = f"/repos/{repository}"
        revision = patch["source_revision"]
        commit = await self.request(token, "GET", root + "/git/commits/" + revision)
        base_tree = commit["tree"]["sha"]
        tree_items = []
        originals = {f["path"]: f for f in run["artifacts"]["repository"]["data"]["files"]}
        for change in patch["changes"]:
            blob = await self.request(token, "POST", root + "/git/blobs", {"content": base64.b64encode(change["after"].encode()).decode(), "encoding": "base64"})
            tree_items.append({"path": change["path"], "mode": originals[change["path"]].get("mode", "100644"), "type": "blob", "sha": blob["sha"]})
        tree = await self.request(token, "POST", root + "/git/trees", {"base_tree": base_tree, "tree": tree_items})
        result = await self.request(token, "POST", root + "/git/commits", {"message": "fix: " + run["title"], "tree": tree["sha"], "parents": [revision]})
        branch = "codex/omnis-" + run["id"][:12]
        ref = await self.request(token, "POST", root + "/git/refs", {"ref": "refs/heads/" + branch, "sha": result["sha"]})
        self.store.artifact(run["id"], "release_branch", {"branch": branch, "commit": result["sha"], "repository": repository})
        self.store.note(run["id"], "Owner-approved branch created: " + branch + ". No shared branch was changed.")
        body = release_description(run)
        pr = await self.request(token, "POST", root + "/pulls", {"title": "fix: " + run["title"], "head": branch, "base": run["branch"], "body": body, "draft": True})
        return {"action": "github_pr", "branch": branch, "commit": result["sha"], "pull_request_url": pr["html_url"], "draft": True,
                "merged": False, "deployed": False}


def release_description(run):
    patch = run["artifacts"]["patch"]["data"]
    proof = run["artifacts"]["proof"]["data"]
    tests = run["artifacts"]["tests"]["data"]
    body = ("## Repair\n\n" + patch["summary"] + "\n\n## Verification\n\n"
            + f"Status: {proof['verification_status']}\n\nTests: {tests['counts']}; exit code: {tests['exit_code']}.\n\n"
            + "Security checks cover changed-source patterns only, not a comprehensive audit.\n\n"
            + "Independent review: " + run["artifacts"]["review"]["data"]["summary"] + "\n\n"
            + "Patch SHA-256: `" + patch["patch_sha256"] + "`\n\n"
            + "Outstanding concerns: " + ("; ".join(proof["concerns"]) or "None recorded within the stated scope.")
            + "\n\nGenerated by OMNIS. No merge or deployment has been performed.")
    return body


def release_preview(run):
    return {"branch": "codex/omnis-" + run["id"][:12], "commit_message": "fix: " + run["title"],
            "repository": run["repository"], "base_branch": run["branch"], "draft": True,
            "pull_request_title": "fix: " + run["title"],
            "pull_request_body": release_description(run) if all(k in run["artifacts"] for k in ("patch", "tests", "review")) else None,
            "actions": ["download"] + (["github_pr"] if run["source"] == "github" else []),
            "verification_status": run["artifacts"]["proof"]["data"]["verification_status"],
            "external_action_requires_approval": True, "merged": False, "deployed": False}
