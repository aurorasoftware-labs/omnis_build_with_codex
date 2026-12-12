# Recorded release CI

[CI run 48463226056](https://github.com/aurorasoftware-labs/omnis_build_with_codex/actions/runs/48463226056) passed for main at `95164d0`. It recorded 98 backend passes, 3 optional emulator skips, a frontend build, API packaging, and actual Python Docker and HTTPS isolation checks. The entries below are earlier milestones. See [TESTING.md](../TESTING.md) for current local checks.

# Actual GitHub verification

Verified December 9, 2026 on source commit `d90dd75e850e35957cae414c3a8016f09f0d99fc`.

Source branch: [codex/omnis-platform](https://github.com/aurorasoftware-labs/omnis_build_with_codex/tree/codex/omnis-platform).

Run: [OMNIS checks, run 2](https://github.com/aurorasoftware-labs/omnis_build_with_codex/actions/runs/48248890620).

- Frontend dependency installation and production build: passed on Node 24/Linux.
- Backend dependency installation and test suite: passed on Python 3.13.18/Linux.
- Publishable source credential-pattern check: passed.
- Controlled Docker runner image build: passed.
- Actual Docker harness checks:

| Captured scenario | Test count | Failures | Exit code |
| --- | --- | --- | --- |
| Original defective checkout | 4 | 3 | 1 |
| Manually authored correct patch | 4 | 0 | 0 |
| Manually authored incorrect patch | 4 | 3 | 1 |

These results establish actual isolated harness execution on GitHub's Linux runner. They do not establish AI repair quality, a provisioned remote runner for the web app, or a complete production deployment. Manually authored patches are explicitly identified; no synthetic app run was created from these checks.

The first CI attempt found a Python 3.13 annotation evaluation error in the SQLite store: the method named list shadowed the builtin in later annotations. Deferring annotations fixed the import, and run 2 completed successfully. Local Python 3.15 had deferred annotation behavior and did not expose the issue.

The local Windows engine remains a separate prerequisite: WSL is updated, but Docker reported WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED and its server check timed out. No Windows restart was performed automatically.

## Actual HTTPS runner verification — December 9

Source commit `0c75a6d3dc074933cf02e1c61a8ef0da1c0fc424`, [CI run 48254930390](https://github.com/aurorasoftware-labs/omnis_build_with_codex/actions/runs/48254930390), backend job 148134184161:

- Python 3.13 Linux: **67 passed, 3 skipped**.
- Trusted image build and direct Docker baseline/good/bad scenarios: passed.
- Actual `RemoteRunner` to a loopback HTTPS service with certificate validation: passed authentication rejection, unsafe path rejection and real Docker execution.
- Through HTTPS: baseline four tests/three failures/exit 1; correct manual patch four tests/no failures/exit 0; bad manual patch four tests/three failures/exit 1.
- Five actual container probes passed: nonroot/dropped capabilities, read-only source, unavailable external network, no host credential/socket mounts, and enforced cgroup v2 memory/CPU/PID limits. Nested source paths were readable under the service's private umask.

This verifies the transport and execution harness on GitHub's Linux machine. It is not a hosted worker for the website, a final cloud-domain smoke test, a live AI repair or a production reliability guarantee. Systemd/Caddy installation still requires provisioned cloud hosts. No server or paid plan was activated.

## Daytona integration build verification — December 9

[CI run 48302866748](https://github.com/aurorasoftware-labs/omnis_build_with_codex/actions/runs/48302866748), source `5451a4b8a1844d8745f5948ea3089aa5dc6d6def`: both jobs passed. Backend job 148299497272 ran 81 tests/3 skipped, built the whitelisted trusted Daytona host image and checked packaged controller imports without cloud access. Frontend job 148299496912 built the complete API/frontend image and checked its versioned controller inputs/SDK imports. Actual existing Docker baseline/good/bad and HTTPS isolation checks passed too.

Daytona lifecycle tests use provider doubles only. The provider account has not been called; nested Docker, lifecycle and isolation on the actual Daytona service remain unverified until the account operator provisions a trusted snapshot and runs the explicit free-credit acceptance helper.
