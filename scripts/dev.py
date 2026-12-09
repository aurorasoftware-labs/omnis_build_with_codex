r"""Start both local services; never run ingested repository code.

Run from the project root with .venv\Scripts\python.exe scripts\dev.py.
"""
from pathlib import Path
import json
import secrets
import shutil
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]


def main():
    for port in (8000, 5173):
        try:
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", port))
        except OSError:
            raise SystemExit(f"Port {port} is already in use. Stop the existing service before starting OMNIS again.")
    env_file = ROOT / ".env"
    if not env_file.exists():
        config = json.loads((ROOT / "frontend" / "firebase-config.json").read_text())
        env_file.write_text("OMNIS_DEV_TOKEN=" + secrets.token_urlsafe(48) + "\n"
                            "OMNIS_AUTH_MODE=firebase\nOMNIS_STORAGE_BACKEND=sqlite\n"
                            "OMNIS_FIREBASE_PROJECT_ID=" + config["projectId"] + "\n"
                            "OMNIS_CREDENTIAL_KEY=" + secrets.token_urlsafe(48) + "\n"
                            "OMNIS_DEMO_ENABLED=true\nOMNIS_DEMO_ALLOW_MODELS=false\n"
                            "OMNIS_DEMO_SIGNING_KEY=" + secrets.token_urlsafe(48) + "\n"
                            "OMNIS_MODEL_API_KEY=\nOMNIS_MODEL_NAME=\n"
                            "OMNIS_MODEL_BASE_URL=https://api.openai.com/v1\n", encoding="utf-8")
        print("Created ignored .env for Firebase sign-in and isolated guest demos, with random backend secrets.", flush=True)
    npm = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm or not (ROOT / "node_modules").exists():
        raise SystemExit("Install Node dependencies with npm install first.")
    children = []
    try:
        children.append(subprocess.Popen([sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8000", "--no-access-log"], cwd=ROOT))
        children.append(subprocess.Popen([npm, "run", "dev"], cwd=ROOT))
        print("OMNIS: http://127.0.0.1:5173 | API docs: http://127.0.0.1:8000/docs", flush=True)
        while all(child.poll() is None for child in children):
            time.sleep(0.5)
        raise SystemExit("A development service stopped. Check the logs above.")
    except KeyboardInterrupt:
        print("Stopping OMNIS development services.", flush=True)
    finally:
        for child in children:
            if child.poll() is None:
                if sys.platform == "win32":
                    # npm.cmd starts a process tree. Only terminate a tree whose
                    # root is a still-running child created by this launcher.
                    subprocess.run(["taskkill", "/PID", str(child.pid), "/T", "/F"],
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                else:
                    child.terminate()
        for child in children:
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()


if __name__ == "__main__":
    main()
