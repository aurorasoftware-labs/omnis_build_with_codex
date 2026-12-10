"""Validate a proposed replacement against approved immutable source evidence."""
import difflib
import hashlib

from backend.contracts import Repair
from backend.repository import safe_path
from backend.storage import digest


def prepare_patch(index: dict, plan: dict, repair: Repair) -> dict:
    files = {f["path"]: f for f in index["files"]}
    allowed = {c["path"] for c in plan["changes"]}
    changed, seen, diff_parts = [], set(), []
    for replacement in repair.replacements:
        path = replacement.path
        if not safe_path(path) or path not in allowed or path not in files or path in seen:
            raise ValueError("Repair targeted an unsafe, duplicate, unapproved or uninspected path.")
        original = files[path]
        if original["is_test"] or path.split("/")[-1] in {"pyproject.toml", "pytest.ini", "conftest.py", "setup.cfg", "package.json", "tsconfig.json", "Cargo.toml", "go.mod", "pubspec.yaml", "build.gradle", "build.gradle.kts", "pom.xml"}:
            raise ValueError("Automated repair may not modify baseline tests or test configuration.")
        if path.endswith('.rs') and '#[cfg(test)]' in original['content'] and original['content'].partition('#[cfg(test)]')[2] != replacement.content.partition('#[cfg(test)]')[2]:
            raise ValueError('Automated repair may not modify the Rust inline test module.')
        if replacement.original_sha256 != original["sha256"]:
            raise ValueError("Repair did not match the approved original source hash.")
        if len(replacement.content.encode("utf-8")) > 48000 or "\x00" in replacement.content:
            raise ValueError("Replacement exceeds source safety bounds.")
        if replacement.content == original["content"]:
            continue
        seen.add(path)
        changed.append({"path": path, "before": original["content"], "after": replacement.content,
                        "before_sha256": original["sha256"],
                        "after_sha256": hashlib.sha256(replacement.content.encode()).hexdigest()})
        # Ensure every line has a terminator so the downloadable unified diff is valid.
        before = original["content"].splitlines(keepends=True)
        after = replacement.content.splitlines(keepends=True)
        diff_parts.append("".join(line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
                                  for line in difflib.unified_diff(before, after, fromfile="a/" + path, tofile="b/" + path)))
    if not changed:
        raise ValueError("Repair proposed no actual source change.")
    patch_text = "\n".join(diff_parts)
    if len(patch_text.encode()) > 100_000:
        raise ValueError("Patch exceeds the 100 KB review scope limit. Split this issue into smaller repairs.")
    return {"summary": repair.summary, "changes": changed, "diff": patch_text,
            "patch_sha256": hashlib.sha256(patch_text.encode()).hexdigest(),
            "source_revision": index["revision"], "source_manifest_sha256": digest(index),
            "plan_sha256": digest(plan), "applied_to_shared_branch": False}


def repaired_files(index: dict, patch: dict) -> list[dict]:
    changes = {c["path"]: c for c in patch["changes"]}
    return [{**f, "content": changes[f["path"]]["after"]} if f["path"] in changes else dict(f) for f in index["files"]]
