"""Owner-scoped, explicitly pre-authorized publication of verified snapshots."""
from backend.contracts import State
from backend.evidence_verifier import evaluate
from backend.integrations import GitHub, release_preview
from backend.storage import Conflict, digest, now


def publication_policy(run, owner_uid, mode):
    return {"mode": mode, "owner_uid": owner_uid, "repository": run["repository"],
            "base_branch": run["branch"], "plan_hash": run["artifacts"]["plan"]["sha256"],
            "repository_hash": run["artifacts"]["repository"]["sha256"], "approved_at": now()}


async def publish(store, settings, run, proof_hash, action):
    if run["artifacts"].get("proof", {}).get("sha256") != proof_hash:
        raise Conflict("Publication must match the current Repair Proof.")
    status, _ = evaluate(run)
    if status not in {"VERIFIED", "VERIFIED_WITH_WARNINGS"}:
        raise Conflict("Publication requires a verified, internally consistent repair.")
    if action == "github_merge" and status != "VERIFIED":
        raise Conflict("Automatic merging requires VERIFIED without warnings.")
    if action != "download":
        if not settings.allow_github_release:
            raise Conflict("GitHub publication is disabled by the operator.")
        if run["source"] != "github" or run["owner_uid"].startswith("demo-"):
            raise Conflict("Sign in and use a GitHub repository before publishing.")
        if not GitHub(store, settings).token(run["owner_uid"]):
            raise Conflict("Connect your GitHub account in Configuration before publishing.")
    # Existing transaction is the one-time claim; concurrent requests cannot
    # publish twice. Interrupted external writes are never replayed on restart.
    store.release_approve(run["id"], proof_hash, action)
    execution = store.agent_start(run["id"], "release")
    try:
        github = GitHub(store, settings)
        if action == "download":
            result = {**release_preview(run), "action": "download", "external_changes": False}
        else:
            result = await github.create_pr(run, draft=action != "github_merge")
            if action == "github_merge":
                result = await github.merge_verified(run, result)
        message = ("Verified repair published to the selected base branch." if result.get("merged") else
                   "Pull request created; merge needs attention: " + result["merge_blocked"] if result.get("merge_blocked") else
                   "Owner-approved publication preparation complete.")
        store.transition(run["id"], State.RELEASE_PREPARATION, State.COMPLETED, message, ("release", result))
        store.agent_finish(execution, "COMPLETED")
    except Exception:
        store.agent_finish(execution, "FAILED", "Publication failed; inspect recorded branch/PR before retrying.")
        store.transition(run["id"], State.RELEASE_PREPARATION, State.FAILED,
                         "Publication failed. Any created branch or PR remains recorded; no automatic replay.", error="Publication failed")
        raise ValueError("Publication failed. Inspect the recorded branch/PR and GitHub permissions.") from None
    return store.get(run["id"])


async def publish_if_authorized(store, settings, run_id):
    run = store.get(run_id)
    policy = run["artifacts"].get("publication_policy", {}).get("data")
    if not policy or policy.get("mode") == "manual" or run["state"] != State.AWAITING_RELEASE_APPROVAL:
        return
    if (run.get("approval") or {}).get("publication_policy_hash") != digest(policy):
        store.note(run_id, "Automatic publication blocked: the policy was not bound to the accepted approval. Use manual release.")
        return
    expected = publication_policy(run, run["owner_uid"], policy.get("mode"))
    if any(policy.get(key) != expected[key] for key in ("owner_uid", "repository", "base_branch", "plan_hash", "repository_hash")):
        store.note(run_id, "Automatic publication blocked: authorization does not match this source and plan.")
        return
    action = {"draft_pr": "github_pr", "merge": "github_merge"}.get(policy["mode"])
    if not action:
        return
    try:
        await publish(store, settings, run, run["artifacts"]["proof"]["sha256"], action)
    except Conflict as exc:
        store.note(run_id, str(exc))
