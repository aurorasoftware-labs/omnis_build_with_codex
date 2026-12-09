"""Real Docker runner smoke check; manual known patches, not an AI demo.

Never executes fixture code on the host. If Docker is unavailable, exits blocked.
"""
import asyncio
import json

from backend.config import ROOT, Settings
from backend.repository import fixture_index
from backend.sandbox import configured_runner


async def main(settings=None):
    settings = (settings or Settings()).model_copy(update={"runner_enabled": True})
    runner = configured_runner(settings)
    ready = await runner.availability()
    if not ready["available"]:
        raise SystemExit("BLOCKED: " + ready["reason"] + " No fixture code was executed.")
    files = fixture_index()["files"]
    original = next(file["content"] for file in files if file["path"] == "checkout.py")
    target = "return round(subtotal - discount_percent, 2)"
    if target not in original:
        raise SystemExit("Fixture changed; review this smoke check before execution.")
    corrected = original.replace(target, "return round(subtotal * (1 - discount_percent / 100), 2)")
    rejected = original.replace(target, "return 180.0")
    scenarios = {"baseline": original, "manual_correct_patch": corrected, "manual_bad_patch": rejected}
    reports = {}
    for name, source in scenarios.items():
        snapshot = [{**file, "content": source} if file["path"] == "checkout.py" else dict(file) for file in files]
        reports[name] = await runner.execute(snapshot)
    assert reports["baseline"]["exit_code"] != 0
    assert reports["manual_correct_patch"]["exit_code"] == 0 and reports["manual_correct_patch"]["counts"]["tests"] >= 4
    assert reports["manual_bad_patch"]["exit_code"] != 0
    output = ROOT / ".omnis" / "runner-smoke.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({"scope": "Actual Docker harness check using manually authored patches; no autonomous AI repair claimed.", "reports": reports}, indent=2))
    print(json.dumps({"runner_smoke": "PASS", "evidence_path": str(output), "scenarios": {name: {"exit_code": report["exit_code"], "counts": report["counts"]} for name, report in reports.items()}}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
