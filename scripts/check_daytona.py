"""Operator-only actual Daytona acceptance. No model API calls or paid top-ups."""
import argparse
import asyncio
import json

from backend.config import ROOT, Settings
from backend.sandbox import configured_runner
from scripts.check_runner import main as check_scenarios


async def main():
    settings = Settings().model_copy(update={"runner_backend": "daytona", "runner_enabled": True})
    runner = configured_runner(settings)
    ready = await runner.availability()
    if not ready["available"]:
        raise SystemExit("BLOCKED: " + ready["reason"] + " No sandbox was created.")
    await check_scenarios(settings)
    isolation = await runner.execute([{"path": "nested/test_isolation.py",
        "content": (ROOT / "runner" / "isolation_probe.py").read_text(encoding="utf-8")}])
    if isolation["exit_code"] != 0 or isolation["counts"]["tests"] != 5:
        raise SystemExit("FAILED: actual Daytona container isolation probes did not pass. Do not enable public execution.")
    output = ROOT / ".omnis" / "daytona-smoke.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({"status": "PASS", "provider": "daytona", "isolation": isolation,
        "scope": "Actual provider execution with manually authored fixture patches; not autonomous AI repair or production certification."}, indent=2), encoding="utf-8")
    print("PASS: actual Daytona fixture execution, five Docker isolation probes and confirmed sandbox deletion")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--use-free-credits", action="store_true")
    args = parser.parse_args()
    if not args.use_free_credits:
        parser.error("Explicit --use-free-credits is required; no cloud calls made")
    asyncio.run(main())
