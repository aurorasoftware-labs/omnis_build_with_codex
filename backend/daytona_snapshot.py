"""Exact whitelist of trusted snapshot inputs; no workspace-wide uploads."""
import hashlib
import json
from pathlib import Path

from backend.config import ROOT

BUILD_FILES = (
    "backend/config.py", "backend/contracts.py", "backend/repository.py", "backend/sandbox.py", "backend/storage.py",
    "backend/requirements.lock.txt", "runner/Dockerfile", "runner/entrypoint.py",
    "runner/Dockerfile.polyglot", "runner/polyglot_entrypoint.py", "runner/webcheck.cjs",
    "scripts/daytona_execute.py", "scripts/check_polyglot.py", "deploy/daytona/requirements.txt", "deploy/daytona/Dockerfile",
)


def build_text(relative):
    return (ROOT / relative).read_text(encoding="utf-8").replace("\r\n", "\n")


def trusted_manifest():
    return {relative: hashlib.sha256(build_text(relative).encode("utf-8")).hexdigest() for relative in BUILD_FILES}


def snapshot_name():
    digest = hashlib.sha256(json.dumps(trusted_manifest(), sort_keys=True).encode()).hexdigest()
    return "omnis-docker-" + digest[:20]


def stage_context(directory: Path):
    for relative in BUILD_FILES:
        target = directory / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(build_text(relative), encoding="utf-8", newline="\n")
    (directory / "Dockerfile").write_text(build_text("deploy/daytona/Dockerfile"), encoding="utf-8", newline="\n")
    (directory / "trusted-manifest.json").write_text(json.dumps(trusted_manifest(), sort_keys=True), encoding="utf-8")
