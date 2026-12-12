"""Index the bundled invoice as source data without importing its modules."""
from backend.config import ROOT
from backend.repository import architecture, eligible, source_record
from backend.storage import digest


INVOICE_REPOSITORY = "aurora-labs/invoice-pipeline"
INVOICE_FIXTURE_BRANCH = "bundled-invoice-v1"


def invoice_fixture_index() -> dict:
    root = ROOT / "fixtures" / "invoice_pipeline"
    files = [source_record(path.name, path.read_text(encoding="utf-8"))
             for path in sorted(root.iterdir()) if path.is_file() and eligible(path.name)]
    return {"source": "fixture", "repository": INVOICE_REPOSITORY, "branch": INVOICE_FIXTURE_BRANCH,
            "revision": "fixture-sha256:" + digest({file["path"]: file["sha256"] for file in files}),
            "revision_kind": "bundled fixture content hash (not a Git commit)",
            "files": files, "total_tree_files": len(files), "truncated": False,
            "languages": ["Python"], "test_files": [file["path"] for file in files if file["is_test"]],
            "execution": "NOT_RUN", "architecture": architecture(files)}
