"""Relational local persistence with owner-scoped runs and append-only evidence."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from backend.contracts import ACTIVE_STATES, State, TERMINAL_STATES, TRANSITIONS


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical(value) -> str:
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


class Conflict(Exception):
    pass


class Store:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript((Path(__file__).parent / "schema.sql").read_text())
            # Idempotent upgrade of the already-running foundation database.
            migrations = {"runs": {"owner_uid": "TEXT NOT NULL DEFAULT 'local-owner'", "reproduction_steps": "TEXT NOT NULL DEFAULT ''", "logs": "TEXT NOT NULL DEFAULT ''"},
                          "workflow_events": {"previous_hash": "TEXT", "event_hash": "TEXT"},
                          "approvals": {"repository_hash": "TEXT"},
                          "model_usage": {"provider": "TEXT", "cost_usd": "REAL"}}
            for table, columns in migrations.items():
                existing = {r["name"] for r in db.execute(f"PRAGMA table_info({table})")}
                for name, definition in columns.items():
                    if name not in existing:
                        db.execute(f"ALTER TABLE {table} ADD COLUMN {name} {definition}")
            # Backfill the historical event chain once, before installing guards.
            for run in db.execute("SELECT DISTINCT run_id FROM workflow_events WHERE event_hash IS NULL").fetchall():
                previous = ""
                for event in db.execute("SELECT * FROM workflow_events WHERE run_id=? ORDER BY id", (run[0],)).fetchall():
                    body = {"run_id": event["run_id"], "state": event["state"], "message": event["message"],
                            "created_at": event["created_at"], "previous_hash": previous}
                    hashed = digest(body)
                    db.execute("UPDATE workflow_events SET previous_hash=?,event_hash=? WHERE id=?", (previous, hashed, event["id"]))
                    previous = hashed
            db.executescript("""
                CREATE INDEX IF NOT EXISTS runs_owner_created ON runs(owner_uid,created_at);
                CREATE TRIGGER IF NOT EXISTS events_no_update BEFORE UPDATE ON workflow_events BEGIN SELECT RAISE(ABORT,'Audit events are append only'); END;
                CREATE TRIGGER IF NOT EXISTS events_no_delete BEFORE DELETE ON workflow_events BEGIN SELECT RAISE(ABORT,'Audit events are append only'); END;
                CREATE TRIGGER IF NOT EXISTS artifacts_no_update BEFORE UPDATE ON artifacts BEGIN SELECT RAISE(ABORT,'Evidence artifacts are immutable'); END;
                CREATE TRIGGER IF NOT EXISTS artifacts_no_delete BEFORE DELETE ON artifacts BEGIN SELECT RAISE(ABORT,'Evidence artifacts are immutable'); END;
            """)

    def _event(self, db, run_id: str, state: str, message: str):
        last = db.execute("SELECT event_hash FROM workflow_events WHERE run_id=? ORDER BY id DESC LIMIT 1", (run_id,)).fetchone()
        previous, timestamp = last[0] if last else "", now()
        body = {"run_id": run_id, "state": str(state), "message": message, "created_at": timestamp, "previous_hash": previous}
        db.execute("INSERT INTO workflow_events(run_id,state,message,created_at,previous_hash,event_hash) VALUES(?,?,?,?,?,?)",
                   (run_id, state, message, timestamp, previous, digest(body)))

    def create(self, request: dict, owner_uid: str = "local-owner") -> str:
        run_id = str(uuid4())
        timestamp = now()
        with self.connect() as db:
            if owner_uid.startswith("demo-") and db.execute("SELECT count(*) FROM runs WHERE owner_uid=?", (owner_uid,)).fetchone()[0] >= 3:
                raise Conflict("This demo session has reached its three-investigation limit.")
            # Bound queue/storage growth in the local development service.
            if db.execute(f"SELECT count(*) FROM runs WHERE owner_uid=? AND state IN ({','.join('?' for _ in ACTIVE_STATES)})",
                          (owner_uid, *tuple(str(s) for s in ACTIVE_STATES))).fetchone()[0] >= 5:
                raise Conflict("Five runs are already queued or active. Wait or cancel a run.")
            db.execute("INSERT INTO runs(id,title,source,repository,branch,description,expected,state,created_at,updated_at,owner_uid,reproduction_steps,logs) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                       (run_id, request["title"], request["source"], request["repository"], request["branch"],
                        request["description"], request["expected"], State.CREATED, timestamp, timestamp, owner_uid, request.get("reproduction_steps", ""), request.get("logs", "")))
            self._event(db, run_id, State.CREATED, "Investigation queued. No code has been executed.")
        return run_id

    def list(self, owner_uid: str | None = None) -> list[dict]:
        with self.connect() as db:
            clause, params = ("WHERE owner_uid=?", (owner_uid,)) if owner_uid is not None else ("", ())
            return [dict(row) for row in db.execute(f"SELECT id,title,source,repository,state,created_at,updated_at,error FROM runs {clause} ORDER BY created_at DESC LIMIT 100", params)]

    def pending(self) -> list[dict]:
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT id,state FROM runs WHERE state IN (?,?,?) ORDER BY created_at LIMIT 5",
                                                (State.CREATED, State.ISSUE_ANALYSIS, State.SANDBOX_INITIALIZATION))]

    def get(self, run_id: str) -> dict | None:
        with self.connect() as db:
            row = db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
            if row is None:
                return None
            run = dict(row)
            run["events"] = [dict(e) for e in db.execute("SELECT id,state,message,created_at,previous_hash,event_hash FROM workflow_events WHERE run_id=? ORDER BY id", (run_id,))]
            run["artifacts"] = {a["kind"]: {"data": json.loads(a["payload"]), "sha256": a["sha256"], "created_at": a["created_at"]}
                                for a in db.execute("SELECT * FROM artifacts WHERE run_id=? ORDER BY id", (run_id,))}
            run["usage"] = [dict(u) for u in db.execute("SELECT stage,model,provider,cost_usd,input_tokens,output_tokens,created_at FROM model_usage WHERE run_id=? ORDER BY id", (run_id,))]
            approval = db.execute("SELECT * FROM approvals WHERE run_id=?", (run_id,)).fetchone()
            run["approval"] = dict(approval) if approval else None
            run["agents"] = [dict(a) for a in db.execute("SELECT * FROM agent_executions WHERE run_id=? ORDER BY started_at", (run_id,))]
            return run

    def version(self, run_id: str, owner_uid: str):
        with self.connect() as db:
            row = db.execute("SELECT updated_at FROM runs WHERE id=? AND owner_uid=?", (run_id, owner_uid)).fetchone()
            return digest({"run_id": run_id, "updated_at": row[0]}) if row else None

    def transition(self, run_id: str, expected: State, target: State, message: str,
                   artifact: tuple[str, dict] | None = None, error: str | None = None):
        allowed = target in TRANSITIONS[expected] or (
            expected not in TERMINAL_STATES and target in {State.CANCELLED, State.FAILED})
        if not allowed:
            raise Conflict(f"Invalid transition: {expected} to {target}")
        with self.connect() as db:
            changed = db.execute("UPDATE runs SET state=?, updated_at=?, error=? WHERE id=? AND state=?",
                                 (target, now(), error, run_id, expected)).rowcount
            if changed != 1:
                raise Conflict("Run changed or was cancelled; stale stage output was discarded.")
            if artifact:
                kind, payload = artifact
                db.execute("INSERT INTO artifacts(run_id,kind,payload,sha256,created_at) VALUES(?,?,?,?,?)",
                           (run_id, kind, canonical(payload), digest(payload), now()))
            self._event(db, run_id, target, message)

    def approve(self, run_id: str, plan_hash: str):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = db.execute("SELECT state FROM runs WHERE id=?", (run_id,)).fetchone()
            plan = db.execute("SELECT sha256 FROM artifacts WHERE run_id=? AND kind='plan'", (run_id,)).fetchone()
            if not run or run["state"] != State.AWAITING_APPROVAL or not plan or plan["sha256"] != plan_hash:
                raise Conflict("Approval requires the current plan and an awaiting-approval run.")
            repository = db.execute("SELECT sha256 FROM artifacts WHERE run_id=? AND kind='repository'", (run_id,)).fetchone()
            db.execute("INSERT INTO approvals(id,run_id,plan_hash,repository_hash,created_at) VALUES(?,?,?,?,?)", (str(uuid4()), run_id, plan_hash, repository[0] if repository else None, now()))
            db.execute("UPDATE runs SET state=?,updated_at=? WHERE id=?", (State.AWAITING_SANDBOX, now(), run_id))
            self._event(db, run_id, State.AWAITING_SANDBOX,
                        "Exact plan and source snapshot approved. Check runner readiness before isolated execution.")

    def usage(self, run_id: str, stage: str, model: str, usage: dict):
        with self.connect() as db:
            db.execute("INSERT INTO model_usage(run_id,stage,model,input_tokens,output_tokens,provider,cost_usd,created_at) VALUES(?,?,?,?,?,?,?,?)",
                       (run_id, stage, usage.get("model", model), usage.get("prompt_tokens"), usage.get("completion_tokens"), usage.get("provider"), usage.get("cost_usd"), now()))

    def note(self, run_id: str, message: str):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = db.execute("SELECT state FROM runs WHERE id=?", (run_id,)).fetchone()
            if run:
                self._event(db, run_id, run[0], message)

    def artifact(self, run_id: str, kind: str, payload: dict):
        with self.connect() as db:
            db.execute("INSERT INTO artifacts(run_id,kind,payload,sha256,created_at) VALUES(?,?,?,?,?)", (run_id, kind, canonical(payload), digest(payload), now()))
            db.execute("UPDATE runs SET updated_at=? WHERE id=?", (now(), run_id))

    def agent_start(self, run_id: str, stage: str) -> str:
        execution_id = str(uuid4())
        with self.connect() as db:
            db.execute("INSERT INTO agent_executions(id,run_id,stage,status,started_at) VALUES(?,?,?,?,?)", (execution_id, run_id, stage, "RUNNING", now()))
        return execution_id

    def agent_finish(self, execution_id: str, status: str, error: str | None = None):
        with self.connect() as db:
            db.execute("UPDATE agent_executions SET status=?,finished_at=?,error=? WHERE id=?", (status, now(), error, execution_id))

    def release_approve(self, run_id: str, proof_hash: str, action: str):
        with self.connect() as db:
            db.execute("BEGIN IMMEDIATE")
            run = db.execute("SELECT state FROM runs WHERE id=?", (run_id,)).fetchone()
            proof = db.execute("SELECT sha256 FROM artifacts WHERE run_id=? AND kind='proof'", (run_id,)).fetchone()
            if not run or run[0] != State.AWAITING_RELEASE_APPROVAL or not proof or proof[0] != proof_hash:
                raise Conflict("Release approval requires the current proof and awaiting-release state.")
            db.execute("INSERT INTO release_approvals(id,run_id,proof_hash,action,created_at) VALUES(?,?,?,?,?)", (str(uuid4()), run_id, proof_hash, action, now()))
            db.execute("UPDATE runs SET state=?,updated_at=? WHERE id=?", (State.RELEASE_PREPARATION, now(), run_id))
            self._event(db, run_id, State.RELEASE_PREPARATION, f"Owner approved release action: {action} for proof {proof_hash}.")

    def preferences(self, owner_uid: str, payload: dict | None = None) -> dict:
        with self.connect() as db:
            if payload is not None:
                existing = db.execute("SELECT payload FROM preferences WHERE owner_uid=?", (owner_uid,)).fetchone()
                payload = {**(json.loads(existing[0]) if existing else {}), **payload}
                db.execute("INSERT INTO preferences(owner_uid,payload,updated_at) VALUES(?,?,?) ON CONFLICT(owner_uid) DO UPDATE SET payload=excluded.payload,updated_at=excluded.updated_at", (owner_uid, canonical(payload), now()))
            row = db.execute("SELECT payload FROM preferences WHERE owner_uid=?", (owner_uid,)).fetchone()
            return json.loads(row[0]) if row else {}

    def connection(self, owner_uid):
        with self.connect() as db:
            row = db.execute("SELECT * FROM integrations WHERE owner_uid=? AND provider='github'", (owner_uid,)).fetchone()
            return dict(row) if row else None

    def save_connection(self, owner_uid, encrypted_token, account_login):
        with self.connect() as db:
            db.execute("INSERT INTO integrations(owner_uid,provider,encrypted_token,account_login,created_at) VALUES(?,'github',?,?,?) ON CONFLICT(owner_uid,provider) DO UPDATE SET encrypted_token=excluded.encrypted_token,account_login=excluded.account_login,created_at=excluded.created_at", (owner_uid, encrypted_token, account_login, now()))

    def delete_connection(self, owner_uid):
        with self.connect() as db:
            db.execute("DELETE FROM integrations WHERE owner_uid=? AND provider='github'", (owner_uid,))

    def owner_usage(self, owner_uid):
        with self.connect() as db:
            return [dict(r) for r in db.execute("SELECT m.stage,m.model,m.provider,m.input_tokens,m.output_tokens,m.cost_usd,m.created_at FROM model_usage m JOIN runs r ON r.id=m.run_id WHERE r.owner_uid=? ORDER BY m.id DESC LIMIT 200", (owner_uid,))]

    def recover(self):
        # CREATED requests are persistent queue entries. Interrupted active stages fail
        # explicitly rather than silently repeating a billable request or side effect.
        with self.connect() as db:
            recoverable = ACTIVE_STATES - {State.CREATED}
            rows = db.execute(f"SELECT id,state FROM runs WHERE state IN ({','.join('?' for _ in recoverable)})", tuple(str(s) for s in recoverable)).fetchall()
        for row in rows:
            self.transition(row["id"], State(row["state"]), State.FAILED,
                            "Backend restarted during an active stage. Start a new investigation; no stage was silently replayed.",
                            error="Interrupted by backend restart")
        with self.connect() as db:
            db.execute("UPDATE agent_executions SET status='INTERRUPTED',finished_at=?,error='Worker restarted during execution' WHERE status='RUNNING'", (now(),))
