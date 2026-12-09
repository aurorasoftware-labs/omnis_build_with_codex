"""Read bounded source data. Never import or execute ingested repository code."""
import ast
import base64
import hashlib
from pathlib import PurePosixPath
import re
import tomllib
from urllib.parse import quote

import httpx

from backend.config import ROOT, Settings
from backend.storage import digest

MAX_FILES = 24
MAX_FILE_BYTES = 48_000
MAX_SOURCE_BYTES = 180_000
ALLOWED_SUFFIXES = {".py", ".toml", ".txt", ".md", ".json", ".yaml", ".yml"}
IGNORED_PARTS = {".git", ".github", "node_modules", ".venv", "venv", "dist", "build", "__pycache__"}


def safe_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    reserved = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    return (bool(parts) and path == str(PurePosixPath(path)) and not path.startswith("/")
            and "\\" not in path and ":" not in path and not any(ord(c) < 32 for c in path)
            and all(p not in {".", ".."} and not p.endswith((".", " ")) and p.split(".")[0].upper() not in reserved for p in parts))


def eligible(path: str) -> bool:
    file = PurePosixPath(path)
    return (safe_path(path) and not any(p in IGNORED_PARTS or p.startswith(".") for p in file.parts)
            and file.suffix.lower() in ALLOWED_SUFFIXES
            and "lock" not in file.name.lower())


def source_record(path: str, content: str) -> dict:
    symbols, imports, syntax_error = [], [], None
    if path.endswith(".py"):
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                    symbols.append({"name": node.name, "line": node.lineno, "kind": type(node).__name__})
                elif isinstance(node, ast.Import):
                    imports.extend(alias.name for alias in node.names)
                elif isinstance(node, ast.ImportFrom):
                    imports.append(node.module or ".")
        except SyntaxError as exc:
            syntax_error = {"line": exc.lineno, "message": exc.msg}
    return {"path": path, "content": content, "sha256": hashlib.sha256(content.encode()).hexdigest(),
            "lines": len(content.splitlines()), "symbols": symbols, "imports": sorted(set(imports)),
            "syntax_error": syntax_error, "is_test": PurePosixPath(path).name.startswith("test_")}


def fixture_index() -> dict:
    root = ROOT / "fixtures" / "checkout"
    files = [source_record(path.name, path.read_text(encoding="utf-8"))
             for path in sorted(root.iterdir()) if path.is_file() and eligible(path.name)]
    return {"source": "fixture", "repository": "aurora-labs/checkout-fixture", "branch": "bundled",
            "revision": "fixture-sha256:" + digest({f["path"]: f["sha256"] for f in files}),
            "revision_kind": "bundled fixture content hash (not a Git commit)",
            "files": files, "total_tree_files": len(files), "truncated": False,
            "languages": ["Python"], "test_files": [f["path"] for f in files if f["is_test"]],
            "execution": "NOT_RUN", "architecture": architecture(files)}


def architecture(files: list[dict]) -> dict:
    paths = {f["path"] for f in files}
    module_names = {f["path"].removesuffix(".py").replace("/", "."): f["path"] for f in files if f["path"].endswith(".py")}
    edges, dependencies, entry_points, frameworks = [], set(), [], set()
    known = {"fastapi": "FastAPI", "flask": "Flask", "django": "Django", "pytest": "pytest", "pydantic": "Pydantic", "sqlalchemy": "SQLAlchemy"}
    for file in files:
        for imported in file["imports"]:
            dependency = imported.split(".")[0]
            dependencies.add(dependency)
            if dependency in known:
                frameworks.add(known[dependency])
            target = module_names.get(imported) or next((path for module, path in module_names.items() if module.endswith("." + imported)), None)
            if target:
                edges.append({"from": file["path"], "to": target, "kind": "python-import"})
        if file["path"].split("/")[-1] in {"main.py", "app.py", "manage.py", "__main__.py"} or '__name__ == "__main__"' in file["content"] or "__name__ == '__main__'" in file["content"]:
            entry_points.append(file["path"])
        if file["path"].endswith("pyproject.toml"):
            try:
                project = tomllib.loads(file["content"]).get("project", {})
                declared = project.get("dependencies", [])
                if isinstance(declared, list):
                    dependencies.update(d for d in declared if isinstance(d, str))
            except tomllib.TOMLDecodeError:
                pass
        if file["path"].endswith("requirements.txt"):
            dependencies.update(line.strip() for line in file["content"].splitlines() if line.strip() and not line.lstrip().startswith(("#", "-")))
    return {"modules": [{"path": f["path"], "symbols": f["symbols"], "is_test": f["is_test"]} for f in files],
            "dependency_edges": edges, "dependencies": sorted(dependencies), "frameworks": sorted(frameworks),
            "entry_points": entry_points, "symbol_count": sum(len(f["symbols"]) for f in files),
            "limitations": ["Static Python import and symbol analysis, not runtime tracing.", "Dependencies are declarations/imports, not verified installations."]}


async def github_json(client: httpx.AsyncClient, path: str) -> dict:
    # Every destination is assembled from a constant API origin, not a supplied URL.
    async with client.stream("GET", "https://api.github.com" + path) as response:
        if response.status_code == 404:
            raise ValueError("Repository or branch was not found. Use a public GitHub repository.")
        if response.status_code in {401, 403, 429}:
            raise ValueError("GitHub access or rate limit blocked ingestion. Check backend GitHub configuration.")
        response.raise_for_status()
        data = bytearray()
        async for chunk in response.aiter_bytes():
            data.extend(chunk)
            if len(data) > 2_000_000:
                raise ValueError("GitHub API response exceeded the 2 MB ingestion limit.")
        import json
        return json.loads(data)


async def github_index(repository: str, branch: str, settings: Settings) -> dict:
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "OMNIS-local-development"}
    if settings.github_token.get_secret_value():
        headers["Authorization"] = "Bearer " + settings.github_token.get_secret_value()
    async with httpx.AsyncClient(headers=headers, timeout=25, follow_redirects=False) as client:
        root = f"/repos/{repository}"
        commit = await github_json(client, root + "/commits/" + quote(branch, safe=""))
        revision = commit.get("sha", "")
        if not re.fullmatch(r"[a-f0-9]{40}", revision):
            raise ValueError("GitHub returned an invalid commit identity.")
        tree_sha = commit["commit"]["tree"]["sha"]
        if not re.fullmatch(r"[a-f0-9]{40}", tree_sha):
            raise ValueError("GitHub returned an invalid tree identity.")
        tree = await github_json(client, root + "/git/trees/" + tree_sha + "?recursive=1")
        all_blobs = [entry for entry in tree.get("tree", []) if entry.get("type") == "blob"]
        candidates = [entry for entry in all_blobs
                      if eligible(entry["path"]) and entry.get("mode") != "120000"
                      and 0 <= entry.get("size", MAX_FILE_BYTES + 1) <= MAX_FILE_BYTES]
        # Prioritize Python source, then tests, then context metadata.
        candidates.sort(key=lambda e: (not e["path"].endswith(".py"), len(e["path"]), e["path"]))
        files, total_bytes = [], 0
        for entry in candidates[:MAX_FILES]:
            if total_bytes + entry["size"] > MAX_SOURCE_BYTES:
                break
            sha = entry["sha"]
            if not re.fullmatch(r"[a-f0-9]{40}", sha):
                raise ValueError("Invalid blob identity.")
            blob = await github_json(client, root + "/git/blobs/" + sha)
            if blob.get("encoding") != "base64":
                raise ValueError("Unsupported GitHub blob encoding.")
            raw = base64.b64decode(blob["content"])
            if len(raw) > MAX_FILE_BYTES:
                raise ValueError("Source file exceeded its size limit.")
            actual_sha = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            if actual_sha != sha:
                raise ValueError("GitHub blob integrity mismatch.")
            try:
                content = raw.decode("utf-8")
            except UnicodeDecodeError:
                continue
            total_bytes += len(raw)
            files.append({**source_record(entry["path"], content), "mode": entry.get("mode", "100644")})
        if not any(f["path"].endswith(".py") for f in files):
            raise ValueError("No supported Python source was indexed. This MVP currently supports small Python repositories.")
        return {"source": "github", "repository": repository, "branch": branch,
                "revision": revision, "revision_kind": "GitHub commit SHA",
                "files": files, "total_tree_files": len(all_blobs),
                "truncated": bool(tree.get("truncated")) or len(files) < len(all_blobs),
                "languages": ["Python"], "test_files": [f["path"] for f in files if f["is_test"]],
                "execution": "NOT_RUN", "architecture": architecture(files)}
