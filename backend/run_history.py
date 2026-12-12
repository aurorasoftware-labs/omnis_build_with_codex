"""Read owner-scoped proof status for the on-demand history filter."""
from backend.storage import Store


def proof_statuses(store, owner_uid, run_ids):
    if not run_ids:
        return {}
    if isinstance(store, Store):
        placeholders = ",".join("?" for _ in run_ids)
        with store.connect() as db:
            rows = db.execute(
                f"""SELECT runs.id, json_extract(artifacts.payload, '$.verification_status')
                    FROM runs JOIN artifacts ON artifacts.run_id=runs.id
                    WHERE runs.owner_uid=? AND artifacts.kind='proof' AND runs.id IN ({placeholders})""",
                (owner_uid, *run_ids),
            )
            return dict(rows)
    # run_ids already came from store.list(owner_uid). Run ownership is fixed.
    refs = [store.runs.document(run_id).collection("artifacts").document("proof") for run_id in run_ids]
    return {
        doc.reference.parent.parent.id: doc.to_dict().get("data", {}).get("verification_status")
        for doc in store.db.get_all(refs, field_paths=["data.verification_status"])
        if doc is not None and doc.exists
    }
