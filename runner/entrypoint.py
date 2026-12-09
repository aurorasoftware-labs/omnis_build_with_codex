"""Trusted runner harness. Runs inside Docker, never on the application host."""
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


def main():
    started = time.time()
    syntax = []
    for path in Path("/workspace").rglob("*.py"):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except (SyntaxError, UnicodeError) as exc:
            syntax.append({"path": str(path.relative_to("/workspace")), "message": str(exc)[:1000]})
    command = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--junitxml=/tmp/omnis-tests.xml", "-q"]
    output = Path("/tmp/omnis-output.log")
    with output.open("wb") as handle:
        process = subprocess.Popen(command, stdout=handle, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        timed_out = False
        truncated = False
        while process.poll() is None:
            if time.time() - started > 55 or output.stat().st_size > 500_000:
                timed_out = time.time() - started > 55
                truncated = not timed_out
                process.kill()
                break
            time.sleep(0.05)
        process.wait()
    report = Path("/tmp/omnis-tests.xml")
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    if report.exists() and report.stat().st_size < 1_000_000:
        try:
            raw = report.read_text()
            if "<!DOCTYPE" not in raw:
                root = ET.fromstring(raw)
                suites = list(root.iter("testsuite"))
                for suite in suites:
                    for key in counts:
                        counts[key] += int(suite.attrib.get(key, 0))
        except (ET.ParseError, ValueError):
            pass
    print(json.dumps({"command": ["python", "-m", "pytest", "-p", "no:cacheprovider", "--junitxml=/tmp/omnis-tests.xml", "-q"],
                      "exit_code": process.returncode, "duration_seconds": round(time.time() - started, 3),
                      "stdout": output.read_bytes()[:500_000].decode("utf-8", errors="replace"),
                      "counts": counts, "timed_out": timed_out, "output_truncated": truncated,
                      "build": {"passed": not syntax, "checks": "Python syntax compilation without execution", "errors": syntax}}))


if __name__ == "__main__":
    main()
