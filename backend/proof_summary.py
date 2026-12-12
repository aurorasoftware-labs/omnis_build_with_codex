"""A compact, owner-requested HTML export with explicit sensitive-data options."""
from html import escape

from backend.evidence_bundle import evidence_record
from backend.evidence_verifier import verify_record


def proof_summary_html(run, *, include_source=False, include_logs=False):
    artifacts = run["artifacts"]
    index = artifacts.get("repository", {}).get("data") or {}
    review = artifacts.get("review", {}).get("data") or {}
    baseline = artifacts.get("baseline_tests", {}).get("data")
    repaired = artifacts.get("tests", {}).get("data")
    integrity = verify_record(evidence_record(run))
    status = integrity["recomputed_status"] if integrity["integrity_valid"] else "INTEGRITY CHECK FAILED"

    def cell(value):
        return f"<td>{escape(str(value))}</td>"

    def counts(report):
        if report is None:
            return '<td colspan="8">No execution recorded</td>'
        stats = report["counts"]
        values = (stats["tests"], stats["failures"], stats["errors"], stats["skipped"], report["exit_code"],
                  "Timed out" if report["timed_out"] else "Returned",
                  "Passed" if report["build"]["passed"] else "Failed",
                  "Truncated" if report["output_truncated"] else "Captured")
        return "".join(map(cell, values))

    details = []
    if include_source and index.get("files"):
        details.append("<h2>Original captured source</h2>")
        for file in index["files"]:
            details.append(f"<details><summary>{escape(file['path'])}</summary><pre>{escape(file['content'])}</pre></details>")
        patch = artifacts.get("patch", {}).get("data")
        if patch:
            details.append(f"<details><summary>Unified patch</summary><pre>{escape(patch['diff'])}</pre></details>")
    if include_logs:
        details.append("<h2>Logs included by the exporter</h2>")
        for label, output in (("Issue intake logs", run.get("logs")), ("Baseline output", (baseline or {}).get("stdout")),
                              ("Post-change output", (repaired or {}).get("stdout"))):
            if output:
                details.append(f"<details><summary>{label}</summary><pre>{escape(output)}</pre></details>")
    review_label = {"approve": "Approved", "reject": "Rejected", "needs_changes": "Changes requested"}.get(review.get("decision"), "No decision recorded")
    suffix = " (partial snapshot)" if index.get("truncated") else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>OMNIS Proof Summary</title>
<style>
body{{font:16px/1.45 system-ui;color:#18251d;max-width:58rem;margin:2rem auto;padding:0 1rem}}
h1,h2,p{{margin:.6rem 0}} code,pre{{overflow-wrap:anywhere}} pre{{white-space:pre-wrap}}
.table-wrap{{overflow-x:auto}} table{{width:100%;border-collapse:collapse}}
th,td{{text-align:left;padding:.45rem;border-bottom:1px solid #c5d1c7}} details{{margin:.5rem 0}}
@media print{{body{{margin:0}} th,td{{font-size:11px}}}}
</style></head><body><main>
<p>OMNIS / Aurora Software Labs</p><h1>Repair Proof Summary</h1>
<p><strong>{escape(status)}</strong> · Run <code>{escape(run['id'])}</code></p>
<p>Repository <strong>{escape(run['repository'])}</strong> · Branch <code>{escape(run['branch'])}</code></p>
<p>Pinned revision <code>{escape(index.get('revision') or 'Not yet captured')}</code>{suffix}</p>
<h2>Recorded execution</h2><div class="table-wrap"><table>
<thead><tr><th>Stage</th><th>Tests</th><th>Failures</th><th>Errors</th><th>Skipped</th><th>Exit</th><th>Run</th><th>Build</th><th>Output</th></tr></thead>
<tbody><tr><th scope="row">Before repair</th>{counts(baseline)}</tr><tr><th scope="row">After repair</th>{counts(repaired)}</tr></tbody></table></div>
<h2>Independent review</h2><p>{review_label}</p>
<h2>Scope and integrity</h2>
<p>Evidence covers the captured source and recorded execution, scoped checks and review. A summary cannot rerun tests, verify a signature, or establish correctness beyond the recorded scope. Use the full evidence bundle for an offline integrity check.</p>
{''.join(details)}
</main></body></html>"""
