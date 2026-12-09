"""Read-only preflight. Never deploys, executes repo code, or calls a model."""
import argparse
import json
from pathlib import Path
import sys

from backend.config import Settings
from backend.evidence_verifier import verify_record
from backend.readiness import configuration_checks


def evidence_gate(path, allowed_statuses, name):
    if path is None:
        return {"id": name, "passed": False, "detail": "Provide an export from an actual live scenario."}
    try:
        if path.stat().st_size > 20_000_000:
            raise ValueError("Export too large")
        report = verify_record(json.loads(path.read_text(encoding="utf-8")))
        valid = report["integrity_valid"] and report["recomputed_status"] in allowed_statuses
        return {"id": name, "passed": valid, "detail": "Offline consistency and status check only; operator must confirm live provenance."}
    except (OSError, ValueError):
        return {"id": name, "passed": False, "detail": "Could not read a bounded valid evidence export."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--successful-evidence", type=Path)
    parser.add_argument("--rejected-evidence", type=Path)
    args = parser.parse_args()
    checks = configuration_checks(Settings())
    checks.extend((evidence_gate(args.successful_evidence, {"VERIFIED", "VERIFIED_WITH_WARNINGS"}, "successful_repair_evidence"),
                   evidence_gate(args.rejected_evidence, {"REJECTED"}, "rejected_repair_evidence")))
    passed = all(check["passed"] for check in checks)
    print(json.dumps({"format": "omnis-production-preflight/v1", "configuration_and_evidence_precheck_passed": passed,
                      "checks": checks,
                      "remaining_operator_checks": ["Actual signed-in and guest browser flows on the deployed domain", "Runner isolation, timeout and cancellation on the deployed worker", "Cloud two-user data isolation and credential rotation", "Backup/restore rehearsal and documented retention", "Monitoring, failure alerts and rollback rehearsal", "Capacity and quota limits under expected concurrency", "Approval of concrete deployment and any hosting costs"],
                      "scope": "A configuration precheck is not production certification, a security audit, or live infrastructure validation."}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
