"""Turn small source edits for the fixed public fixture into a normal patch."""
from pydantic import Field

from backend.contracts import Repair, Replacement, StrictOutput
from backend.patching import prepare_patch


INVOICE_BATCHES = (
    frozenset({"money.py", "line_items.py"}),
    frozenset({"promotions.py", "shipping.py", "taxes.py"}),
    frozenset({"invoice.py"}),
)


class SourceEdit(StrictOutput):
    path: str = Field(min_length=1, max_length=240)
    original_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    old: str = Field(min_length=1, max_length=1200)
    new: str = Field(max_length=1800)


class DemoRepairEdits(StrictOutput):
    summary: str = Field(min_length=10, max_length=1200)
    edits: list[SourceEdit] = Field(min_length=1, max_length=24)


def patch_from_demo_edits(index: dict, plan: dict, proposal: DemoRepairEdits) -> dict:
    files = {file["path"]: file for file in index["files"]}
    approved = {change["path"] for change in plan["changes"]}
    positions: dict[str, list[tuple[int, int, str]]] = {}
    for edit in proposal.edits:
        original = files.get(edit.path)
        if edit.path not in approved or not original or original["sha256"] != edit.original_sha256:
            raise ValueError("Source edit does not match an approved original file.")
        start = original["content"].find(edit.old)
        if start < 0 or original["content"].find(edit.old, start + 1) >= 0 or edit.old == edit.new:
            raise ValueError("Source edit must replace one uniquely matching original excerpt.")
        positions.setdefault(edit.path, []).append((start, start + len(edit.old), edit.new))

    replacements = []
    for path, edits in positions.items():
        content = files[path]["content"]
        boundary = len(content)
        for start, end, value in sorted(edits, reverse=True):
            if end > boundary:
                raise ValueError("Source edits overlap.")
            content = content[:start] + value + content[end:]
            boundary = start
        replacements.append(Replacement(path=path, original_sha256=files[path]["sha256"], content=content))
    return prepare_patch(index, plan, Repair(summary=proposal.summary, replacements=replacements))


def concise_demo_context(context: dict) -> dict:
    """Keep the captured source and hashes while dropping repeated index metadata."""
    repository = context["repository"]
    return {**context, "repository": {**repository, "files": [
        {key: file[key] for key in ("path", "content", "sha256", "is_test")}
        for file in repository["files"]
    ]}}


def demo_test_excerpt(report: dict) -> dict:
    details = {key: report[key] for key in ("exit_code", "counts", "timed_out") if key in report}
    details["stdout_tail"] = report["stdout"][-1800:]
    return details


def demo_repair_batches(plan: dict) -> list[dict]:
    approved = {change["path"] for change in plan["changes"]}
    if not approved.issubset(frozenset.union(*INVOICE_BATCHES)):
        return []
    return [{**plan, "changes": [change for change in plan["changes"] if change["path"] in paths]}
            for paths in INVOICE_BATCHES if paths & approved]


def demo_batch_context(context: dict, plan: dict, batch_number: int, total: int, previous: list[SourceEdit]) -> dict:
    targets = {change["path"] for change in plan["changes"]}
    repository = context["repository"]
    return {**context, "approved_plan": plan,
            "repository": {**repository, "files": [file for file in repository["files"]
                                                    if file["path"] in targets or file["is_test"] or file["path"] == "README.md"]},
            "repair_batch": {"number": batch_number, "total": total,
                             "prior_validated_edits": [{"path": edit.path, "new_excerpt": edit.new[:320]}
                                                       for edit in previous]}}
