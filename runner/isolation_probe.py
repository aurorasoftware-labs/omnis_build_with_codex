"""Trusted probe source uploaded to a runner; never run on the application host."""
import os
from pathlib import Path
import socket
import pytest


def test_nonroot_and_no_capabilities():
    assert os.geteuid() == 65534
    status = Path("/proc/self/status").read_text()
    assert int(status.split("CapEff:")[1].splitlines()[0].strip(), 16) == 0


def test_readonly_source():
    with pytest.raises(OSError):
        Path("/workspace/should_not_exist").write_text("blocked")


def test_no_network():
    with pytest.raises(OSError):
        socket.create_connection(("1.1.1.1", 443), timeout=1)


def test_no_host_secrets_or_docker_socket():
    assert not Path("/etc/omnis-api").exists()
    assert not Path("/etc/secrets/firebase-service-account.json").exists()
    assert not Path("/var/run/docker.sock").exists()
    assert not any(name in os.environ for name in (
        "OMNIS_DAYTONA_API_KEY", "DAYTONA_API_KEY", "OMNIS_REMOTE_RUNNER_TOKEN", "GOOGLE_APPLICATION_CREDENTIALS"))


def test_resource_limits():
    cgroup = Path("/sys/fs/cgroup")
    assert 0 < int((cgroup / "memory.max").read_text()) <= 256 * 1024 * 1024
    assert 0 < int((cgroup / "pids.max").read_text()) <= 64
    quota, period = (cgroup / "cpu.max").read_text().split()
    assert 0 < int(quota) / int(period) <= 1
