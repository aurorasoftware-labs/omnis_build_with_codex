"""Portable evidence policy and offline verifier; Python standard library only.

This module is also included unchanged as verify.py in downloadable bundles.
It never imports or executes captured repository source.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import re


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def audit_valid(run: dict) -> bool:
    previous = ""
    for event in run["events"]:
        body = {"run_id": run["id"], "state": event["state"], "message": event["message"],
                "created_at": event["created_at"], "previous_hash": previous}
        if event.get("previous_hash") != previous or event.get("event_hash") != digest(body):
            return False
        previous = event["event_hash"]
    return True


def protected_code_changed(path, before, after):
    """Conservatively preserve recognized inline tests without executing source."""
    if path.endswith('.rs'):
        marker = re.compile(r'#\[\s*cfg\s*\(\s*test\s*\)\s*\]')
        original, replacement = marker.search(before), marker.search(after)
        if original:
            return not replacement or before[original.start():] != after[replacement.start():]
        if re.search(r'#\[\s*test\s*\]', before):
            return before != after
    if path.endswith('.py'):
        try:
            def tests(source):
                return [ast.dump(node, include_attributes=False) for node in ast.walk(ast.parse(source)) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith('test_')]
            return tests(before) != tests(after)
        except SyntaxError:
            return bool(re.search(r'\b(?:async\s+)?def\s+test_', before)) and before != after
    return False


def evaluate(run: dict) -> tuple[str, list[str]]:
    artifacts = run["artifacts"]
    if not audit_valid(run) or any(digest(a["data"]) != a["sha256"] for a in artifacts.values()):
        return "REJECTED", ["Evidence or event-chain integrity validation failed."]
    required = {"repository", "diagnosis", "plan", "patch", "baseline_tests", "tests", "security", "review"}
    missing = sorted(required - artifacts.keys())
    if missing:
        return "NOT_VERIFIED" if "patch" not in artifacts else "PARTIALLY_VERIFIED", ["Missing evidence: " + ", ".join(missing)]
    data = {kind: item["data"] for kind, item in artifacts.items()}
    patch = data["patch"]
    if hashlib.sha256(patch["diff"].encode()).hexdigest() != patch["patch_sha256"]:
        return "REJECTED", ["Patch text hash mismatch."]
    if patch["source_manifest_sha256"] != digest(data["repository"]) or patch["plan_sha256"] != digest(data["plan"]):
        return "REJECTED", ["Patch does not match the inspected source and plan."]
    original = digest({f["path"]: f["content"] for f in data["repository"]["files"]})
    changes = {c["path"]: c["after"] for c in patch["changes"]}
    repaired = digest({f["path"]: changes.get(f["path"], f["content"]) for f in data["repository"]["files"]})
    if data["baseline_tests"].get("snapshot_sha256") != original or data["tests"].get("snapshot_sha256") != repaired:
        return "REJECTED", ["Execution evidence does not match original and patched snapshots."]
    approval = run.get("approval")
    if not approval or approval["plan_hash"] != digest(data["plan"]) or approval.get("repository_hash") != digest(data["repository"]):
        return "REJECTED", ["Matching source and plan approval is missing."]
    tests, baseline, review = data["tests"], data["baseline_tests"], data["review"]
    if tests.get("environment") != "Docker" or baseline.get("environment") != "Docker":
        return "NOT_VERIFIED", ["Required Docker execution evidence is absent."]
    if tests.get("timed_out") or tests.get("output_truncated") or baseline.get("timed_out") or baseline.get("output_truncated"):
        return "PARTIALLY_VERIFIED", ["Execution timed out or output was truncated."]
    counts = tests["counts"]
    if tests["exit_code"] != 0 or counts["failures"] or counts["errors"] or not tests["build"]["passed"]:
        return "REJECTED", ["Post-repair tests or syntax/build verification failed."]
    if counts["tests"] - counts["skipped"] <= 0:
        return "NOT_VERIFIED", ["No passing executed tests were established."]
    if tests.get('profiles'):
        # A passing test in one language must not verify an unrelated changed
        # language that only received compilation/static checks.
        try:
            profile_counts = {entry['profile']: entry['counts'] for entry in json.loads(tests['stdout'])}
            families = {'.py': {'python'}, '.js': {'javascript', 'typescript'}, '.mjs': {'javascript', 'typescript'}, '.cjs': {'javascript', 'typescript'}, '.ts': {'typescript'}, '.tsx': {'typescript'}, '.jsx': {'javascript', 'typescript'}, '.java': {'java', 'kotlin'}, '.kt': {'kotlin'}, '.kts': {'kotlin'}, '.c': {'c-cpp'}, '.cpp': {'c-cpp'}, '.cc': {'c-cpp'}, '.cxx': {'c-cpp'}, '.h': {'c-cpp'}, '.hpp': {'c-cpp'}, '.rs': {'rust'}, '.go': {'go'}, '.r': {'r'}, '.dart': {'flutter', 'dart'}, '.html': {'html-css'}, '.css': {'html-css'}}
            for change in patch['changes']:
                extension = '.' + change['path'].rsplit('.', 1)[-1].lower()
                candidates = families.get(extension, set())
                if not any(profile_counts.get(name, {}).get('tests', 0) - profile_counts.get(name, {}).get('skipped', 0) > 0 for name in candidates):
                    return 'PARTIALLY_VERIFIED', ['No executed tests for the changed language profile: ' + change['path']]
        except (ValueError, KeyError, TypeError, AttributeError):
            return 'NOT_VERIFIED', ['Language-specific execution counts are missing or malformed.']
    if review["decision"] != "approve" or not review["tests_adequate"] or review["required_corrections"]:
        return "REJECTED", ["Independent review did not approve the repair and test evidence."]
    if any(f["severity"] in {"critical", "high"} for f in data["security"]["findings"]):
        return "REJECTED", ["High-severity scoped security findings remain unresolved."]
    if baseline["exit_code"] == 0 or baseline["counts"]["failures"] + baseline["counts"]["errors"] == 0:
        return "PARTIALLY_VERIFIED", ["Baseline verification did not reproduce the defect."]
    if counts["tests"] < baseline["counts"]["tests"] or counts["skipped"] > baseline["counts"]["skipped"]:
        return "REJECTED", ["Post-repair evidence ran fewer tests or skipped additional tests."]
    concerns = list(review["concerns"])
    if data["repository"].get("truncated"):
        concerns.append("Partial repository index: verification covers the captured snapshot only.")
    if counts["skipped"]:
        concerns.append("Some tests were skipped.")
    if data["security"]["findings"]:
        concerns.append("Scoped security findings require attention.")
    return ("VERIFIED_WITH_WARNINGS" if concerns else "VERIFIED"), concerns


def verify_record(record: dict) -> dict:
    """Check integrity and reapply policy, without trusting the displayed status."""
    errors = []
    status = "NOT_VERIFIED"
    try:
        if record["format"] != "omnis-repair-evidence/v1":
            errors.append("Unsupported evidence format.")
        unsigned = {k: v for k, v in record.items() if k != "manifest_sha256"}
        if digest(unsigned) != record.get("manifest_sha256"):
            errors.append("Export checksum does not match its contents.")
        run, proof = record["run"], record["proof"]
        if not audit_valid(run):
            errors.append("Event chain does not match its recorded hashes.")
        artifacts = run["artifacts"]
        for kind, artifact in artifacts.items():
            if digest(artifact["data"]) != artifact["sha256"]:
                errors.append("Artifact checksum mismatch: " + kind)
        if proof.get("format") != "omnis-repair-proof/v1" or proof.get("run_id") != run["id"] or proof.get("proof_id") != "proof-" + run["id"]:
            errors.append("Proof identity or format does not match the run.")
        if "proof" in artifacts and proof != artifacts["proof"]["data"]:
            errors.append("Exported proof differs from the recorded proof artifact.")
        manifest = proof["evidence_manifest"]
        kinds = [item["kind"] for item in manifest]
        if len(kinds) != len(set(kinds)):
            errors.append("Proof manifest has duplicate artifact names.")
        for item in manifest:
            actual = artifacts.get(item["kind"])
            if not actual or any(item[key] != actual[key] for key in ("sha256", "created_at")):
                errors.append("Proof manifest mismatch: " + item["kind"])
        required = set(artifacts) - {"proof", "release", "release_branch", "release_pr"}
        if not required.issubset(set(kinds)):
            errors.append("Proof manifest omits captured engineering evidence.")
        # Proof generation precedes its completion event and optional release events.
        # Its audit head must be a real prefix of the final exported event chain.
        heads = {event["event_hash"] for event in run["events"]}
        if proof.get("audit_head") not in heads and not (not heads and proof.get("audit_head") is None):
            errors.append("Proof audit head is absent from the exported event chain.")
        repository = artifacts.get("repository", {}).get("data")
        if repository:
            seen = set()
            for file in repository["files"]:
                if file["path"] in seen or hashlib.sha256(file["content"].encode()).hexdigest() != file["sha256"]:
                    errors.append("Source checksum mismatch or duplicate path: " + file["path"])
                seen.add(file["path"])
        patch = artifacts.get("patch", {}).get("data")
        if patch and repository:
            original = {file["path"]: file for file in repository["files"]}
            changed = set()
            allowed = {change["path"] for change in artifacts["plan"]["data"]["changes"]}
            for change in patch["changes"]:
                path = change["path"]
                source = original.get(path)
                if path in changed or path not in allowed or not source or source.get("is_test") or path.rsplit("/", 1)[-1] in {"pyproject.toml", "pytest.ini", "conftest.py", "setup.cfg", "package.json", "tsconfig.json", "Cargo.toml", "go.mod", "pubspec.yaml", "build.gradle", "build.gradle.kts", "pom.xml"}:
                    errors.append("Patch changes an unapproved, duplicate or protected path: " + path)
                elif change["before"] != source["content"] or change["before_sha256"] != source["sha256"]:
                    errors.append("Patch original source mismatch: " + path)
                if source and protected_code_changed(path, source['content'], change['after']):
                    errors.append('Patch modified recognized protected inline tests: ' + path)
                if hashlib.sha256(change["after"].encode()).hexdigest() != change["after_sha256"]:
                    errors.append("Patch replacement checksum mismatch: " + path)
                changed.add(path)
            if patch["source_revision"] != repository["revision"]:
                errors.append("Patch commit identity differs from the source snapshot.")
        status, concerns = evaluate(run)
        claimed = proof["verification_status"]
        # An operational failure may retain earlier valid verification evidence;
        # it must remain FAILED rather than gaining release eligibility.
        if claimed == "FAILED" and run["state"] == "FAILED":
            status = "FAILED"
        if claimed != status or record["verification_status"] != claimed:
            errors.append("Claimed verification status differs from deterministic policy.")
        return {"integrity_valid": not errors, "recorded_status": claimed, "recomputed_status": status,
                "errors": errors, "policy_concerns": concerns,
                "scope": "Offline consistency checks only. No tests were rerun; no signatures or trusted authorship are established."}
    except (KeyError, TypeError, ValueError, AttributeError, OverflowError, RecursionError):
        errors.append("Malformed or incomplete evidence structure.")
        return {"integrity_valid": False, "recomputed_status": status, "errors": errors}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Verify OMNIS evidence offline without executing repository code.")
    parser.add_argument("evidence", nargs="?", default="evidence.json", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.evidence.stat().st_size > 20_000_000:
            raise ValueError("Evidence exceeds the 20 MB offline input limit.")
        def unique_pairs(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate JSON object key.")
                result[key] = value
            return result
        record = json.loads(args.evidence.read_text(encoding="utf-8"), object_pairs_hook=unique_pairs,
                            parse_constant=lambda value: (_ for _ in ()).throw(ValueError("Non-finite JSON value.")))
        report = verify_record(record)
    except (OSError, ValueError, RecursionError):
        report = {"integrity_valid": False, "errors": ["Could not read a valid, bounded evidence JSON file."]}
    print(json.dumps(report, indent=2, ensure_ascii=True))
    return 0 if report["integrity_valid"] else 1


if __name__ == "__main__":
    sys.exit(main())


