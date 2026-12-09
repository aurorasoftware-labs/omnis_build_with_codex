"""Owner-requested portable evidence exports, never automatic execution."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

from backend.evidence_verifier import verify_record
from backend.patching import repaired_files
from backend.proof import build_proof, html_report
from backend.repository import safe_path
from backend.storage import digest, now


def evidence_record(run):
    proof = run["artifacts"].get("proof", {}).get("data") or build_proof(run)
    record = {"format": "omnis-repair-evidence/v1", "run": run, "proof": proof, "exported_at": now(),
              "verification_status": proof["verification_status"], "limitations": proof["concerns"] + [proof["integrity_note"]]}
    record["manifest_sha256"] = digest(record)
    return record


def portable_bundle(run):
    record = evidence_record(run)
    root = Path(__file__).resolve().parent.parent
    files = {}

    def add(name, content):
        if not safe_path(name) or name in files:
            raise ValueError("Evidence bundle contains an unsafe or duplicate path.")
        files[name] = content.encode("utf-8") if isinstance(content, str) else content

    def add_json(name, value):
        add(name, json.dumps(value, indent=2, ensure_ascii=False))

    add_json("evidence.json", record)
    add("proof.html", html_report(record))
    add_json("integrity.json", verify_record(record))
    add("verify.py", (root / "backend" / "evidence_verifier.py").read_bytes())
    index = run["artifacts"].get("repository", {}).get("data")
    patch = run["artifacts"].get("patch", {}).get("data")
    if index:
        for file in index["files"]:
            add("original/" + file["path"], file["content"])
        if patch:
            add("patch.diff", patch["diff"])
            for file in repaired_files(index, patch):
                add("patched/" + file["path"], file["content"])
    # This is OMNIS's controlled runner, never a Dockerfile supplied by the repo.
    for name in ("Dockerfile", "entrypoint.py"):
        add("trusted-runner/" + name, (root / "runner" / name).read_bytes())
    add_json("reproduction.json", {
        "format": "omnis-reproduction/v1", "run_id": run["id"], "repository": run["repository"],
        "source_revision": index.get("revision") if index else None,
        "source_is_partial": bool(index and index.get("truncated")),
        "baseline": run["artifacts"].get("baseline_tests", {}).get("data"),
        "post_change": run["artifacts"].get("tests", {}).get("data"),
        "automatic_execution": False,
        "environment_note": "Runner source is included for inspection. Rebuilding downloads dependencies and may differ from the original image; compare recorded environment metadata. Never run captured repository code on the host."})
    add("README.txt", """OMNIS / AURORA SOFTWARE LABS — PORTABLE EVIDENCE

This package contains captured source and operational evidence. Keep it private
when the repository or issue is private. Missing artifacts remain missing.

OFFLINE CHECK (Python standard library only; no model or cloud access):
  python verify.py evidence.json

Exit 0 means recorded checksums, audit history and policy are consistent.
It does NOT mean the repair is VERIFIED: inspect recomputed_status and concerns.
It does not rerun tests or establish signatures, authorship or administrator-proof
storage. Someone who changes all contents and hashes can create another internally
consistent package. Compare the export checksum through a separately trusted channel.

proof.html is an escaped human-readable report. integrity.json records the check
at export time. SHA256SUMS.json covers every file except itself. Verify a checksum
with your own SHA-256 tool when transporting these files.

REPRODUCTION:
original/ is the captured source snapshot, not necessarily a complete repository.
patched/ exists only when an actual patch artifact exists. patch.diff records it.
reproduction.json contains the original captured commands, results and boundaries.
trusted-runner/ contains the controlled OMNIS runner source. Inspect it before use.
Use only a dedicated Docker engine with no secrets and the documented restrictions
in the project deployment guide. Never import, install or run snapshot code on
your host. No script in this archive automatically executes a repair or its tests.

No repair, execution, independent review or success is fabricated by this export.
""")
    add_json("SHA256SUMS.json", {name: hashlib.sha256(value).hexdigest() for name, value in sorted(files.items())})
    if sum(len(value) for value in files.values()) > 20_000_000:
        raise ValueError("Evidence bundle exceeds its 20 MB export limit.")
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, value in sorted(files.items()):
            archive.writestr(name, value)
    return output.getvalue()
