"""Scan Git's publishable file set; never print secret values or source lines."""
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    ("private key material", re.compile(rb"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    ("GitHub credential", re.compile(rb"(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("provider credential", re.compile(rb"(?:gsk_[A-Za-z0-9]{25,}|sk-(?:or-v1-)?[A-Za-z0-9_-]{25,})")),
    ("service account private key", re.compile(rb'"private_key"\s*:\s*"[^"\r\n]{30,}')),
]


def candidate_paths():
    result = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT, check=True, capture_output=True)
    return sorted(set(name for name in result.stdout.decode("utf-8").split("\x00") if name))


def scan():
    failures, checked = [], 0
    # Include actual configured secrets in the local check, without reporting them.
    known = []
    try:
        from backend.config import Settings
        from pydantic import SecretStr
        settings = Settings()
        known = [getattr(settings, field).get_secret_value().encode() for field in type(settings).model_fields
                 if isinstance(getattr(settings, field), SecretStr) and len(getattr(settings, field).get_secret_value()) >= 20]
    except ImportError:
        pass  # The portable pattern/path checks also work without dependencies.
    for name in candidate_paths():
        path = ROOT / name
        if not path.exists():
            continue
        lower = name.lower()
        if path.is_symlink() or not path.resolve().is_relative_to(ROOT):
            failures.append((name, "symlink or path outside project")); continue
        if (path.name.startswith(".env") and path.name != ".env.example") or any(part in {".omnis", ".venv", "node_modules", ".firebase"} for part in path.parts):
            failures.append((name, "private runtime/configuration file")); continue
        content = path.read_bytes()
        checked += 1
        for reason, pattern in PATTERNS:
            if pattern.search(content):
                failures.append((name, reason))
        if any(secret in content for secret in known):
            failures.append((name, "a configured backend secret"))
    print(f"Checked {checked} publishable source files.")
    for name, reason in failures:
        print(f"BLOCKED: {name}: {reason}")
    if not failures:
        print("PASS: no configured secrets or checked credential patterns detected. This is a bounded scan, not a guarantee.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(scan())
