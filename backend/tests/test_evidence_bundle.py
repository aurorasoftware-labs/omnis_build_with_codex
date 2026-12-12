"""Offline evidence checks use policy-test records, never live repair claims."""
from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile
from fastapi.testclient import TestClient

from backend.evidence_bundle import evidence_record, portable_bundle
from backend.evidence_verifier import verify_record
from backend.main import create_app
from backend.proof_summary import proof_summary_html
from backend.storage import digest
from backend.tests.test_repair import completed_run, settings


def test_portable_verifier_accepts_consistent_policy_record(settings):
    _, run, _, _ = completed_run(settings)
    report = verify_record(evidence_record(run))
    assert report["integrity_valid"], report
    assert report["recomputed_status"] == "VERIFIED"


def test_verifier_rejects_changed_evidence_even_when_export_rehashed(settings):
    _, run, _, _ = completed_run(settings)
    record = evidence_record(run)
    record["run"]["artifacts"]["tests"]["data"]["exit_code"] = 1
    record["manifest_sha256"] = digest({k: v for k, v in record.items() if k != "manifest_sha256"})
    assert not verify_record(record)["integrity_valid"]


def test_verifier_detects_false_claim_and_missing_manifest(settings):
    _, run, _, _ = completed_run(settings, rejected=True)
    record = evidence_record(run)
    record["proof"]["verification_status"] = "VERIFIED"
    record["proof"]["evidence_manifest"] = []
    record["run"]["artifacts"]["proof"]["sha256"] = digest(record["proof"])
    record["verification_status"] = "VERIFIED"
    record["manifest_sha256"] = digest({k: v for k, v in record.items() if k != "manifest_sha256"})
    report = verify_record(record)
    assert not report["integrity_valid"] and report["recomputed_status"] == "REJECTED"


def test_bundle_contains_exact_sources_checksums_and_standalone_verifier(settings, tmp_path):
    _, run, _, _ = completed_run(settings)
    blob = portable_bundle(run)
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        names = archive.namelist()
        assert "original/checkout.py" in names and "patched/checkout.py" in names
        assert "patch.diff" in names and "proof.html" in names and "verify.py" in names
        checksums = json.loads(archive.read("SHA256SUMS.json"))
        assert set(checksums) == set(names) - {"SHA256SUMS.json"}
        for name, checksum in checksums.items():
            assert hashlib.sha256(archive.read(name)).hexdigest() == checksum
        # Only the trusted verifier is run; captured source is never extracted/imported.
        verifier, evidence = tmp_path / "verify.py", tmp_path / "evidence.json"
        verifier.write_bytes(archive.read("verify.py"))
        evidence.write_bytes(archive.read("evidence.json"))
        assert "backend." not in verifier.read_text()
        result = subprocess.run([sys.executable, "-I", "-S", str(verifier), str(evidence)], capture_output=True, timeout=10)
        assert result.returncode == 0, result.stderr.decode()
        assert json.loads(result.stdout)["integrity_valid"]
        evidence.write_text('{"format":1,"format":2}')
        result = subprocess.run([sys.executable, "-I", "-S", str(verifier), str(evidence)], capture_output=True, timeout=10)
        assert result.returncode == 1


def test_verifier_fails_closed_for_malformed_inputs():
    for record in ({}, [], {"format": "omnis-repair-evidence/v1", "run": None}):
        assert not verify_record(record)["integrity_valid"]


def test_compact_summary_is_owner_scoped_and_keeps_source_and_logs_opt_in(settings):
    _, run, _, _ = completed_run(settings)
    app = create_app(settings, start_worker=False)
    path = f"/api/runs/{run['id']}/summary.html"
    repository = run["artifacts"]["repository"]["data"]
    with TestClient(app) as client:
        assert client.get(path).status_code == 401
        client.headers["Authorization"] = "Bearer " + settings.dev_token.get_secret_value()
        ordinary = client.get("/api/runs").json()
        assert "proof_status" not in ordinary[0]
        filtered = client.get("/api/runs?include_proof=true").json()
        assert filtered[0]["id"] == run["id"] and filtered[0]["proof_status"] == "VERIFIED"
        summary = client.get(path)
        assert summary.status_code == 200
        assert "attachment;" in summary.headers["content-disposition"]
        assert "default-src 'none'" in summary.headers["content-security-policy"]
        assert "VERIFIED" in summary.text and repository["revision"] in summary.text
        assert "Before repair" in summary.text and "Approved" in summary.text
        assert "Original captured source" not in summary.text and "Logs included" not in summary.text
        with_source = client.get(path, params={"include_source": "true"}).text
        assert "Original captured source" in with_source and "Unified patch" in with_source
        assert "Logs included" not in with_source
        with_logs = client.get(path, params={"include_logs": "true"}).text
        assert "Logs included" in with_logs and "Original captured source" not in with_logs


def test_summary_escapes_opted_in_logs_and_denies_inconsistent_proof(settings):
    _, run, _, _ = completed_run(settings)
    run["logs"] = "<script>alert('secret')</script>"
    assert "alert(" not in proof_summary_html(run)
    detailed = proof_summary_html(run, include_logs=True)
    assert "<script>" not in detailed and "&lt;script&gt;" in detailed
    run["artifacts"]["tests"]["data"]["counts"]["failures"] = 1
    invalid = proof_summary_html(run)
    assert "INTEGRITY CHECK FAILED" in invalid
