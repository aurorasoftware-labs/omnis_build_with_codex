"""Deterministic verification policy and escaped human-readable reports."""
from html import escape
import json

from backend.storage import now
from backend.evidence_verifier import audit_valid, evaluate


def build_proof(run: dict) -> dict:
    status, concerns = evaluate(run)
    return {"format": "omnis-repair-proof/v1", "proof_id": "proof-" + run["id"], "run_id": run["id"],
            "created_at": now(), "verification_status": status,
            "issue": {"title": run["title"], "description": run["description"], "expected": run["expected"]},
            "repository": run["repository"], "branch": run["branch"],
            "source_revision": run["artifacts"].get("repository", {}).get("data", {}).get("revision"),
            "evidence_manifest": [{"kind": k, "sha256": a["sha256"], "created_at": a["created_at"]}
                                  for k, a in sorted(run["artifacts"].items()) if k not in {"proof", "release"}],
            "audit_head": run["events"][-1].get("event_hash") if run["events"] else None,
            "concerns": concerns, "scope": "Captured source snapshot, preserved baseline tests, recorded Docker commands, scoped static checks, separate-context model review.",
            "integrity_note": "SHA-256 hashes are not digital signatures. The append-only application audit is not administrator-proof storage."}


def html_report(record: dict) -> str:
    run, proof = record["run"], record["proof"]
    sections = []
    for kind, artifact in run["artifacts"].items():
        sections.append(f'<section><h2>{escape(kind.replace("_", " ").title())}</h2><p class="hash">SHA-256: {escape(artifact["sha256"])}</p><pre>{escape(json.dumps(artifact["data"], indent=2, ensure_ascii=False))}</pre></section>')
    return '<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>OMNIS Repair Proof</title><style>body{font:16px/1.6 system-ui;margin:40px auto;max-width:1080px;padding:0 24px;color:#18201c}h1{font-size:36px}section{border-top:1px solid #ced4ce;margin-top:30px;padding-top:15px}pre{background:#f2f5f1;padding:20px;white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.6 monospace}.hash{font:12px monospace;overflow-wrap:anywhere}.status{font-weight:bold;color:#345b20}</style><header><p>AURORA SOFTWARE LABS / OMNIS</p><h1>Repair Proof</h1><p class="status">' + escape(proof["verification_status"]) + '</p><h2>' + escape(run["title"]) + '</h2><p>' + escape(run["repository"]) + ' · ' + escape(run["branch"]) + '</p><p>' + escape(proof["integrity_note"]) + '</p></header>' + ''.join(sections) + '</html>'
