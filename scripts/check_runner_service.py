"""Real loopback HTTPS + Docker acceptance check, intended for Linux CI.

No provider calls, cloud keys, external hosts or mocked execution. The temporary
certificate is trusted only by this process and deleted after shutdown.
"""
import asyncio
from datetime import datetime, timedelta, timezone
import ipaddress
import json
import os
from pathlib import Path
import secrets
import socket
import tempfile

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
import httpx
from pydantic import SecretStr
import uvicorn

from backend.config import ROOT, Settings
from backend.runner_service import create_runner_app
from backend.sandbox import DockerRunner, RemoteRunner
from scripts.check_runner import main as check_scenarios


def certificate(directory):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "OMNIS loopback CI only")])
    now = datetime.now(timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now - timedelta(minutes=1)).not_valid_after(now + timedelta(hours=1))
            .add_extension(x509.BasicConstraints(ca=True, path_length=0), critical=True)
            .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))]), critical=False)
            .sign(key, hashes.SHA256()))
    cert_path, key_path = directory / "cert.pem", directory / "key.pem"
    cert_path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                         serialization.NoEncryption()))
    return cert_path, key_path


async def main():
    token = secrets.token_urlsafe(48)
    settings = Settings(_env_file=None, runner_enabled=True, remote_runner_token=SecretStr(token))
    ready = await DockerRunner(settings).availability()
    if not ready["available"]:
        raise SystemExit("BLOCKED: " + ready["reason"])
    previous_ca = os.environ.get("SSL_CERT_FILE")
    previous_umask = os.umask(0o077)
    try:
        with tempfile.TemporaryDirectory(prefix="omnis-runner-tls-") as directory:
            cert_path, key_path = certificate(Path(directory))
            os.environ["SSL_CERT_FILE"] = str(cert_path)
            listener = socket.socket()
            listener.bind(("127.0.0.1", 0))
            port = listener.getsockname()[1]
            server = uvicorn.Server(uvicorn.Config(create_runner_app(settings), host="127.0.0.1", port=port,
                ssl_certfile=str(cert_path), ssl_keyfile=str(key_path), access_log=False, log_level="warning"))
            task = asyncio.create_task(server.serve(sockets=[listener]))
            try:
                for _ in range(200):
                    if server.started:
                        break
                    if task.done():
                        await task
                        raise RuntimeError("HTTPS runner exited during startup")
                    await asyncio.sleep(0.05)
                if not server.started:
                    raise RuntimeError("HTTPS runner startup timed out")
                url = f"https://127.0.0.1:{port}"
                headers = {"Authorization": "Bearer " + token}
                async with httpx.AsyncClient(timeout=15) as client:
                    assert (await client.get(url + "/health")).status_code == 401
                    assert (await client.post(url + "/execute", json={"files": []})).status_code == 401
                    assert (await client.post(url + "/execute", headers=headers, json={"files": [
                        {"path": "../escape.py", "content": ""}]})).status_code == 400
                remote_settings = settings.model_copy(update={"remote_runner_url": url})
                remote = RemoteRunner(remote_settings)
                assert (await remote.availability())["available"]
                await check_scenarios(remote_settings)
                isolation = await remote.execute([{"path": "nested/test_isolation.py", "content": '''
import os
from pathlib import Path
import socket
import pytest

def test_nonroot_and_dropped_capabilities():
    assert os.geteuid() == 65534
    status = Path('/proc/self/status').read_text()
    assert int(status.split('CapEff:')[1].splitlines()[0].strip(), 16) == 0

def test_readonly_source():
    with pytest.raises(OSError):
        Path('/workspace/should_not_exist').write_text('blocked')

def test_no_network():
    with pytest.raises(OSError):
        socket.create_connection(('1.1.1.1', 443), timeout=1)

def test_no_host_credentials():
    assert not Path('/etc/omnis-api').exists()
    assert not Path('/var/run/docker.sock').exists()
    assert not any(name in os.environ for name in ('OMNIS_REMOTE_RUNNER_TOKEN', 'GOOGLE_APPLICATION_CREDENTIALS'))

def test_resource_limits_are_enforced():
    cgroup = Path('/sys/fs/cgroup')
    assert 0 < int((cgroup / 'memory.max').read_text()) <= 256 * 1024 * 1024
    assert 0 < int((cgroup / 'pids.max').read_text()) <= 64
    quota, period = (cgroup / 'cpu.max').read_text().split()
    assert 0 < int(quota) / int(period) <= 1
'''}])
                assert isolation["exit_code"] == 0 and isolation["counts"]["tests"] == 5
                output = ROOT / ".omnis" / "runner-service-smoke.json"
                output.write_text(json.dumps({"status": "PASS", "transport": "Actual loopback HTTPS with certificate validation",
                    "scope": "Actual Docker fixture and isolation checks; not a cloud deployment or autonomous AI repair",
                    "isolation": isolation}, indent=2))
                print("PASS: real authenticated HTTPS runner, fixture scenarios and 5 container isolation checks")
            finally:
                server.should_exit = True
                try:
                    await asyncio.wait_for(task, timeout=10)
                finally:
                    listener.close()
    finally:
        os.umask(previous_umask)
        if previous_ca is None:
            os.environ.pop("SSL_CERT_FILE", None)
        else:
            os.environ["SSL_CERT_FILE"] = previous_ca


if __name__ == "__main__":
    asyncio.run(main())
