"""Firestore adapter with separate run/event/artifact/execution documents.

Admin SDK bypasses Security Rules. Every public API must enforce ownership.
"""
from uuid import uuid4
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from firebase_admin import firestore as admin_firestore
from backend.contracts import ACTIVE_STATES, State, TERMINAL_STATES, TRANSITIONS
from backend.firebase_support import initialize_firebase
from backend.storage import Conflict, canonical, digest, now


class FirestoreStore:
    def __init__(self, settings):
        self.settings = settings
        self.app = initialize_firebase(settings)
        self.db = admin_firestore.client(app=self.app, database_id=settings.firestore_database)
        self.runs = self.db.collection("runs")

    def initialize(self):
        pass  # Versioned rules/indexes are provisioned explicitly, never at startup.

    def _event(self, tx, ref, run, state, message):
        previous, number = run.get("audit_head", ""), run.get("event_count", 0) + 1
        body = {"run_id": ref.id, "state": str(state), "message": message, "created_at": now(), "previous_hash": previous}
        hashed = digest(body)
        tx.create(ref.collection("events").document(f"{number:012}"), {**body, "id": number, "event_hash": hashed})
        return {"event_count": number, "audit_head": hashed}

    def _artifact(self, tx, ref, kind, data):
        if len(canonical(data).encode()) > 850000:
            raise ValueError("Artifact exceeds the Firestore document bound.")
        tx.create(ref.collection("artifacts").document(kind), {"data": data, "sha256": digest(data), "created_at": now()})

    def create(self, request, owner_uid="local-owner"):
        ref = self.runs.document(str(uuid4()))
        quota_ref = self.db.collection("owner_queues").document(owner_uid)
        @firestore.transactional
        def commit(tx):
            doc = quota_ref.get(transaction=tx)
            count = doc.get("active") if doc.exists else 0
            total = doc.to_dict().get("total", 0) if doc.exists else 0
            if owner_uid.startswith("demo-") and total >= 3:
                raise Conflict("This demo session has reached its three-investigation limit.")
            if count >= self.settings.max_active_runs:
                raise Conflict("Too many active runs for this owner.")
            run = {**request, "id": ref.id, "owner_uid": owner_uid, "state": str(State.CREATED), "error": None, "created_at": now(), "updated_at": now(), "schema_version": 1}
            chain = self._event(tx, ref, run, State.CREATED, "Investigation queued. No repository code executed.")
            tx.create(ref, {**run, **chain})
            tx.set(quota_ref, {"active": count + 1, "total": total + 1}, merge=True)
        commit(self.db.transaction())
        return ref.id

    def list(self, owner_uid=None):
        query = self.runs.where(filter=FieldFilter("owner_uid", "==", owner_uid)) if owner_uid is not None else self.runs
        fields = {"id", "title", "source", "repository", "state", "created_at", "updated_at", "error"}
        return [{k: v for k, v in doc.to_dict().items() if k in fields} for doc in query.order_by("created_at", direction=firestore.Query.DESCENDING).limit(100).stream()]

    def pending(self):
        query = self.runs.where(filter=FieldFilter("state", "in", [str(State.CREATED), str(State.ISSUE_ANALYSIS), str(State.SANDBOX_INITIALIZATION)]))
        return [{"id": d.id, "state": d.get("state")} for d in query.order_by("created_at").limit(5).stream()]

    def get(self, run_id):
        ref = self.runs.document(run_id)
        doc = ref.get()
        if not doc.exists:
            return None
        run = doc.to_dict()
        run["events"] = [d.to_dict() for d in ref.collection("events").order_by("id").stream()]
        run["artifacts"] = {d.id: d.to_dict() for d in ref.collection("artifacts").stream()}
        run["usage"] = [d.to_dict() for d in ref.collection("usage").order_by("created_at").stream()]
        run["agents"] = [d.to_dict() for d in ref.collection("agents").order_by("started_at").stream()]
        approval = ref.collection("approvals").document("repair").get()
        run["approval"] = approval.to_dict() if approval.exists else None
        return run

    def version(self, run_id, owner_uid):
        doc = self.runs.document(run_id).get()
        if not doc.exists or doc.get("owner_uid") != owner_uid:
            return None
        return digest({"run_id": run_id, "updated_at": doc.get("updated_at")})

    def transition(self, run_id, expected, target, message, artifact=None, error=None):
        if target not in TRANSITIONS[expected] and not (expected not in TERMINAL_STATES and target in {State.CANCELLED, State.FAILED}):
            raise Conflict("Invalid workflow transition")
        ref = self.runs.document(run_id)
        @firestore.transactional
        def commit(tx):
            doc = ref.get(transaction=tx)
            if not doc.exists or doc.get("state") != str(expected):
                raise Conflict("Run changed; stale result discarded.")
            run = doc.to_dict()
            quota_ref = self.db.collection("owner_queues").document(run["owner_uid"])
            quota = quota_ref.get(transaction=tx) if target in TERMINAL_STATES else None
            chain = self._event(tx, ref, run, target, message)
            if artifact:
                self._artifact(tx, ref, artifact[0], artifact[1])
            tx.update(ref, {"state": str(target), "updated_at": now(), "error": error, **chain})
            if quota is not None and quota.exists:
                tx.update(quota_ref, {"active": max(0, quota.get("active") - 1)})
        commit(self.db.transaction())

    def approve(self, run_id, plan_hash, publication_policy=None):
        ref = self.runs.document(run_id)
        @firestore.transactional
        def commit(tx):
            run = ref.get(transaction=tx).to_dict()
            plan = ref.collection("artifacts").document("plan").get(transaction=tx)
            repo = ref.collection("artifacts").document("repository").get(transaction=tx)
            if not run or run["state"] != str(State.AWAITING_APPROVAL) or not plan.exists or plan.get("sha256") != plan_hash:
                raise Conflict("Approval must match the current plan.")
            approval = {"plan_hash": plan_hash, "repository_hash": repo.get("sha256"), "created_at": now()}
            if publication_policy is not None:
                self._artifact(tx, ref, "publication_policy", publication_policy)
                approval["publication_policy_hash"] = digest(publication_policy)
            tx.create(ref.collection("approvals").document("repair"), approval)
            chain = self._event(tx, ref, run, State.AWAITING_SANDBOX, "Owner approved exact plan and source snapshot.")
            tx.update(ref, {"state": str(State.AWAITING_SANDBOX), "updated_at": now(), **chain})
        commit(self.db.transaction())

    def artifact(self, run_id, kind, payload):
        @firestore.transactional
        def commit(tx):
            self._artifact(tx, self.runs.document(run_id), kind, payload)
            tx.update(self.runs.document(run_id), {"updated_at": now()})
        commit(self.db.transaction())

    def note(self, run_id, message):
        ref = self.runs.document(run_id)
        @firestore.transactional
        def commit(tx):
            run = ref.get(transaction=tx).to_dict()
            tx.update(ref, self._event(tx, ref, run, run["state"], message))
        commit(self.db.transaction())

    def usage(self, run_id, stage, model, usage):
        self.runs.document(run_id).collection("usage").document(str(uuid4())).create({"stage": stage, "model": usage.get("model", model), "provider": usage.get("provider"), "input_tokens": usage.get("prompt_tokens"), "output_tokens": usage.get("completion_tokens"), "cost_usd": usage.get("cost_usd"), "created_at": now()})

    def agent_start(self, run_id, stage):
        execution = str(uuid4())
        self.runs.document(run_id).collection("agents").document(execution).create({"id": execution, "run_id": run_id, "stage": stage, "status": "RUNNING", "started_at": now(), "finished_at": None, "prompt_version": "2"})
        return run_id + ":" + execution

    def agent_finish(self, execution_id, status, error=None):
        run_id, execution = execution_id.split(":", 1)
        self.runs.document(run_id).collection("agents").document(execution).update({"status": status, "finished_at": now(), "error": error})

    def release_approve(self, run_id, proof_hash, action):
        ref = self.runs.document(run_id)
        @firestore.transactional
        def commit(tx):
            run = ref.get(transaction=tx).to_dict()
            proof = ref.collection("artifacts").document("proof").get(transaction=tx)
            if not run or run["state"] != str(State.AWAITING_RELEASE_APPROVAL) or not proof.exists or proof.get("sha256") != proof_hash:
                raise Conflict("Release approval must match the current proof.")
            tx.create(ref.collection("approvals").document("release"), {"proof_hash": proof_hash, "action": action, "created_at": now()})
            chain = self._event(tx, ref, run, State.RELEASE_PREPARATION, "Owner approved release: " + action)
            tx.update(ref, {"state": str(State.RELEASE_PREPARATION), "updated_at": now(), **chain})
        commit(self.db.transaction())

    def preferences(self, owner_uid, payload=None):
        ref = self.db.collection("profiles").document(owner_uid)
        if payload is not None:
            ref.set({"preferences": payload, "updated_at": now()}, merge=True)
        doc = ref.get()
        return doc.to_dict().get("preferences", {}) if doc.exists else {}

    def connection(self, owner_uid):
        doc = self.db.collection("profiles").document(owner_uid).collection("credentials").document("github").get()
        return doc.to_dict() if doc.exists else None

    def save_connection(self, owner_uid, encrypted_token, account_login):
        self.db.collection("profiles").document(owner_uid).collection("credentials").document("github").set({"encrypted_token": encrypted_token, "account_login": account_login, "created_at": now()})

    def delete_connection(self, owner_uid):
        self.db.collection("profiles").document(owner_uid).collection("credentials").document("github").delete()

    def owner_usage(self, owner_uid):
        usage = []
        for run in self.list(owner_uid):
            usage.extend(d.to_dict() for d in self.runs.document(run["id"]).collection("usage").stream())
        return sorted(usage, key=lambda d: d["created_at"], reverse=True)[:200]

    def recover(self):
        states = [str(s) for s in ACTIVE_STATES if s != State.CREATED]
        for doc in self.runs.where(filter=FieldFilter("state", "in", states)).stream():
            self.transition(doc.id, State(doc.get("state")), State.FAILED, "Worker restarted; no active request was silently replayed.", error="Interrupted by restart")
            for agent in self.runs.document(doc.id).collection("agents").where(filter=FieldFilter("status", "==", "RUNNING")).stream():
                agent.reference.update({"status": "INTERRUPTED", "finished_at": now(), "error": "Worker restarted during execution"})
