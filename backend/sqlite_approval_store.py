"""API-only SQLite approval storage, outside the trusted runner package."""
from uuid import uuid4

from backend.contracts import State
from backend.storage import Conflict, Store, canonical, digest, now


class SqliteApprovalStore(Store):
    def initialize(self):
        super().initialize()
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            columns = {column["name"] for column in db.execute("PRAGMA table_info(approvals)")}
            if "publication_policy_hash" not in columns:
                db.execute("ALTER TABLE approvals ADD COLUMN publication_policy_hash TEXT")

    def approve(self, run_id: str, plan_hash: str, publication_policy: dict | None = None):
        if publication_policy is None:
            return super().approve(run_id, plan_hash)

        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = db.execute("SELECT state FROM runs WHERE id=?", (run_id,)).fetchone()
            hashes = dict(db.execute("SELECT kind, sha256 FROM artifacts WHERE run_id=? AND kind IN ('plan', 'repository', 'publication_policy')",
                                     (run_id,)))
            if not run or run["state"] != State.AWAITING_APPROVAL or hashes.get("plan") != plan_hash:
                raise Conflict("Approval requires the current plan and an awaiting-approval run.")
            if "publication_policy" in hashes:
                raise Conflict("An earlier publication policy exists. Approve with manual release.")
            timestamp = now()
            policy_hash = digest(publication_policy)
            db.execute("INSERT INTO artifacts(run_id,kind,payload,sha256,created_at) VALUES(?,?,?,?,?)",
                       (run_id, "publication_policy", canonical(publication_policy), policy_hash, timestamp))
            db.execute("INSERT INTO approvals(id,run_id,plan_hash,repository_hash,created_at,publication_policy_hash) VALUES(?,?,?,?,?,?)",
                       (str(uuid4()), run_id, plan_hash, hashes.get("repository"), timestamp, policy_hash))
            db.execute("UPDATE runs SET state=?,updated_at=? WHERE id=?", (State.AWAITING_SANDBOX, timestamp, run_id))
            self._event(db, run_id, State.AWAITING_SANDBOX, "Exact plan, source snapshot and publication policy approved.")
