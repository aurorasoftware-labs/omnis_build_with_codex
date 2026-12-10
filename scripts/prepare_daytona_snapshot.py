"""Operator-only provisioning; stage-only never contacts Daytona or executes source."""
import argparse
import asyncio
import json
from pathlib import Path
import re
import tempfile
import time
from uuid import uuid4

from backend.config import ROOT, Settings
from backend.daytona_snapshot import snapshot_name, stage_context, trusted_manifest, BUILD_FILES
from backend.daytona_runner import sdk_client, START_DOCKER


async def provision(settings, reuse_cache=False):
    from daytona.v0 import CreateSandboxFromImageParams, CreateSandboxFromSnapshotParams, Image, Resources
    if not settings.daytona_api_key.get_secret_value():
        raise SystemExit("BLOCKED: provider-account operator credentials are not configured. No sandbox was created.")
    name = "omnis-bootstrap-" + uuid4().hex
    sandbox = None
    record = {"name": name, "snapshot": snapshot_name(), "stage": "checking_snapshot", "cleanup_confirmed": False}
    journal = ROOT / ".omnis" / "daytona-provisioning.json"
    journal.parent.mkdir(exist_ok=True)
    def progress(stage):
        record["stage"] = stage
        journal.write_text(json.dumps(record, indent=2), encoding="utf-8")
        print("Production runner setup: " + stage, flush=True)
    def record_error(exc):
        message = str(exc).replace(settings.daytona_api_key.get_secret_value(), "[credential omitted]")
        message = re.sub(r"https?://\S+", "[URL omitted]", message)
        message = re.sub(r"(?i)bearer\s+\S+", "[credential omitted]", message)
        record["error_type"] = type(exc).__name__
        record["error_summary"] = message[:1500]
        journal.write_text(json.dumps(record, indent=2), encoding="utf-8")
    progress("checking_snapshot")
    async with sdk_client(settings) as client:
        # A pre-existing exact snapshot is never replaced silently.
        try:
            existing = await client.v0.snapshot.get(snapshot_name())
        except Exception as exc:
            # Only a genuine not-found response permits provisioning. Access or
            # network failures must not trigger duplicate billable resources.
            if getattr(exc, "status_code", None) != 404 and "NotFound" not in type(exc).__name__:
                raise SystemExit("BLOCKED: snapshot access could not be checked; no sandbox was created.") from None
        else:
            raise SystemExit("Snapshot already exists: " + existing.name + ". Validate it rather than rebuilding.")
        try:
            with tempfile.TemporaryDirectory(prefix="omnis-trusted-daytona-") as temporary:
                context = Path(temporary)
                stage_context(context)
                progress("creating_cloud_host")
                cache = json.loads((ROOT / '.omnis' / 'daytona-build-cache.json').read_text()) if reuse_cache else None
                if cache and not re.fullmatch(r'omnis-build-cache-[a-f0-9]{20}', cache['snapshot']):
                    raise ValueError('Invalid local trusted build-cache identity')
                params = CreateSandboxFromSnapshotParams(snapshot=cache['snapshot'],
                    name=name, target=settings.daytona_region, os_user='root', public=False, env_vars={}, secrets={},
                    network_block_all=False, ephemeral=True, auto_stop_interval=3, ttl_minutes=35,
                    labels={'application':'omnis','purpose':'trusted-bootstrap'}) if cache else CreateSandboxFromImageParams(image=Image.from_dockerfile(context / "Dockerfile", strict_context=True),
                    name=name, target=settings.daytona_region, resources=Resources(cpu=2, memory=4, disk=10),
                    os_user="root", public=False, env_vars={}, secrets={}, network_block_all=False,
                    ephemeral=True, auto_stop_interval=3, ttl_minutes=35,
                    labels={"application": "omnis", "purpose": "trusted-bootstrap"})
                sandbox = await client.v0.create(params, timeout=600)
                record["sandbox_id"] = sandbox.id
                if cache:
                    previous = await sandbox.process.exec('cat /opt/omnis/trusted-manifest.json', timeout=10)
                    if previous.exit_code or json.loads(previous.result) != cache['manifest']:
                        raise ValueError('Build cache identity does not match its local journal')
                    for relative in (*BUILD_FILES, 'trusted-manifest.json'):
                        await sandbox.fs.upload_file((context / relative).read_bytes(), '/opt/omnis/' + relative, timeout=20)
                    await sandbox.process.exec(START_DOCKER, timeout=10)
            progress("waiting_for_docker")
            deadline = time.monotonic() + 60
            while True:
                ready = await sandbox.process.exec("docker info --format '{{.CgroupVersion}}'", timeout=15)
                record["docker_status"] = {"exit_code": ready.exit_code, "output": ready.result[:600]}
                if ready.exit_code == 0 and ready.result.strip() == "2":
                    break
                if ready.exit_code == 127:
                    raise RuntimeError("Bootstrap image is missing the Docker CLI; rebuild the trusted image")
                if ready.exit_code == 0:
                    raise RuntimeError("Cloud host does not expose required cgroup v2 controls")
                if time.monotonic() > deadline:
                    raise RuntimeError("Docker with cgroup v2 was not ready")
                await asyncio.sleep(1)
            progress("building_trusted_runner")
            polyglot = settings.runner_image == 'omnis-runner:polyglot-v1'
            build_command = ('docker build -f /opt/omnis/runner/Dockerfile.polyglot -t omnis-runner:polyglot-v1 /opt/omnis/runner' if polyglot
                             else 'docker build -t omnis-runner:py313-v1 /opt/omnis/runner')
            build = await sandbox.process.exec(build_command, timeout=1200 if polyglot else 180)
            if build.exit_code != 0:
                record['build_output_tail'] = build.result[-6000:]
                journal.write_text(json.dumps(record, indent=2), encoding='utf-8')
                raise RuntimeError("Trusted inner runner build failed")
            if polyglot:
                if not reuse_cache:
                    cache_name = 'omnis-build-cache-' + snapshot_name().removeprefix('omnis-docker-')
                    progress('capturing_private_build_cache')
                    await sandbox.create_snapshot(cache_name, timeout=180)
                    (ROOT / '.omnis' / 'daytona-build-cache.json').write_text(json.dumps({'snapshot': cache_name, 'manifest': trusted_manifest()}))
                progress('checking_language_profiles')
                acceptance = await sandbox.process.exec('python -m scripts.check_polyglot', cwd='/opt/omnis', timeout=600)
                record['profile_acceptance'] = {'exit_code': acceptance.exit_code, 'output': acceptance.result[-12000:]}
                journal.write_text(json.dumps(record, indent=2), encoding='utf-8')
                if acceptance.exit_code != 0 or 'POLYGLOT_ACCEPTANCE_PASS' not in acceptance.result:
                    raise RuntimeError('Language profile acceptance failed; no production snapshot captured')
            # No ingested source, model credential or application data has entered
            # this sandbox. Capture only this clean, reviewed controller/image.
            progress("capturing_production_snapshot")
            await sandbox.create_snapshot(snapshot_name(), timeout=180)
            progress("snapshot_ready")
            print(json.dumps({"snapshot": snapshot_name(), "region": settings.daytona_region,
                "status": "provisioned_not_execution_verified", "resources": {"cpu": 2, "memory_gib": 4, "disk_gib": 10}}, indent=2))
        except Exception as exc:
            record_error(exc)
            raise
        finally:
            try:
                if sandbox is None:
                    sandbox = await asyncio.wait_for(client.v0.get(name), timeout=15)
                await asyncio.wait_for(client.v0.delete(sandbox, timeout=30, wait=True), timeout=35)
                record["cleanup_confirmed"] = True
                journal.write_text(json.dumps(record, indent=2), encoding="utf-8")
            except Exception:
                raise SystemExit("Operator must check bootstrap cleanup for " + name + "; twenty-minute TTL was requested.") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage-only", type=Path, help="Write only whitelisted build inputs; no cloud calls")
    parser.add_argument("--use-free-credits", action="store_true", help="Explicitly permit trusted cloud provisioning using available credits")
    parser.add_argument('--reuse-build-cache', action='store_true', help='Restore only the journaled private trusted build cache, verify its manifest and upload the reviewed whitelist')
    args = parser.parse_args()
    if args.stage_only:
        destination = args.stage_only.resolve()
        if destination.exists() and any(destination.iterdir()):
            raise SystemExit("Stage into a new empty directory; existing files will not be uploaded.")
        destination.mkdir(parents=True, exist_ok=True)
        stage_context(destination)
        print("Staged trusted context only. Snapshot: " + snapshot_name())
    elif args.use_free_credits:
        try:
            asyncio.run(provision(Settings(), reuse_cache=args.reuse_build_cache))
        except Exception:
            raise SystemExit("Cloud snapshot provisioning failed. No execution readiness is claimed; inspect the provider dashboard without sharing credentials.") from None
    else:
        parser.error("Choose --stage-only or explicit --use-free-credits; nothing is provisioned by default")


if __name__ == "__main__":
    main()
