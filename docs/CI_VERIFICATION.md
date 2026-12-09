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
