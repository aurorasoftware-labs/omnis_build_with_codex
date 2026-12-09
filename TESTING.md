# Latest verification — December 9, 2026

- `.venv\Scripts\python.exe -m pytest`: **62 passed, 3 skipped**. The skipped cases require explicit Firebase emulator opt-in; they passed separately in the earlier emulator run.
- `npm run typecheck`: **PASS** after conditional ETag polling/cache changes.
- Test discovery remains restricted to backend tests; ingested fixture tests have not run on the host.
- One Starlette httpx adapter deprecation warning remains; it does not fail the suite.
- WSL installation was canceled at the administrator prompt. No updater output/status file was created; no reboot was performed.

## Historical verification records

Earlier counts and foundation-only limitations below are historical. Current feature readiness is in docs/FEATURE_MATRIX.md.

# OMNIS testing

## Executed December 9, 2026

| Check | Result |
| --- | --- |
| `npm run build` | PASS: TypeScript and Vite production build |
| `.venv\Scripts\python.exe -m pytest` | PASS: 20 backend test cases |
| `npm install` dependency audit after DOMPurify override | Zero known vulnerabilities reported |
| Local frontend HTTP GET `/` | 200 |
| Local API GET `/api/health` | 200 with actual service status |
| Browser fixture investigation | Created, persisted, indexed 3 files and 5 symbols; paused for missing model configuration |
| Monaco source viewer | Actual checkout source and test source displayed; locally bundled editor/worker, no CDN dependency |
| Evidence/configuration browser views | Explicitly show absent verification and unconfigured capabilities |
| Browser console inspection | No error/warning entries observed during source-viewer check |
| Narrow viewport | Inspected form bounds and page width at 390px; no page-level horizontal overflow; pipeline uses its own horizontal scroll |
| `.venv\Scripts\python.exe -m scripts.check_github pallets/itsdangerous --branch main` | PASS: real commit-pinned source ingestion |
| `.venv\Scripts\python.exe -m scripts.smoke_http` | PASS after restarting dev services with outbound network access; running HTTP API indexed actual GitHub source and exported NOT_VERIFIED evidence |

GitHub snapshot: commit `672971d66a2ef9f85151e53283113f33d642dabd`, 18 indexed files from 50 tree files, 5 test files found, partial indexing reported, repository execution `NOT_RUN`.

The earlier HTTP smoke attempt failed under the restricted process network environment. It is preserved as a failed run, not counted as a repair failure or hidden from history.

Backend coverage includes unauthorized access, foreign origins/hosts, invalid input, persistence across store instances, forbidden state skips, stale output after cancellation, configuration pause, exact-plan approval and duplicate approval, invalid citations and paths, interrupted-stage recovery, missing-model resume, evidence hash/export honesty, source filtering and queue bounds. Model stage tests use an explicitly isolated test double; they do not establish live provider compatibility or diagnosis quality.

## Known warnings and untested behavior

- Vite reports a large lazy Monaco bundle and a dependency `use no memo` directive warning; build succeeds. Performance tuning remains open.
- Starlette TestClient reports that its httpx adapter is deprecated in favor of httpx2. The 20 tests pass with the pinned adapter; migration is deferred.
- No live model API request, patch application, fixture test execution, sandbox, security scan, independent reviewer or verified Repair Proof has run.
- Supabase migrations, Auth/RLS and cross-user ownership checks are not implemented or tested.
- No cloud deployment has been attempted.

## Required checks as implementation progresses

- Frontend typecheck/build and API health integration.
- Database migration and ownership/RLS isolation across two users.
- State transition legality, approval binding and restart behavior.
- Rejection of traversal paths, unapproved patch scope and unsafe ingestion URLs.
- Runner timeout, cancellation, resource controls and secret exclusion.
- Real failing-before/passing-after repair and real rejected repair.
- Independent review rejection blocks full verification.
- Missing, mismatched or failed evidence cannot yield VERIFIED.
- Exported manifest hashes match captured artifacts.
- Complete browser workflow and clean-start demo rehearsal.

Record new commands, dates, actual results and untested limitations here when executed. Run pytest with the checked-in configuration so fixture repository code is excluded from host test discovery.

## Expanded implementation checks

- Latest ordinary suite: **37 passed**, with the three emulator tests explicitly skipped unless opted in.
- Explicit real Firebase emulator suite: **3 passed** against Auth on 9099 and Firestore on 8080, using demo-omnis. Actual Firebase token verification, Firestore run/approval/usage persistence, cross-user API denial, preferences, credential-scope metadata and closed client rules were checked.
- Live cloud Firebase Auth smoke: PASS for signup, sign-in, backend signed-token validation and invalid-token rejection on omnis-asl. The temporary integration-test user was deleted; no existing account was changed. Tokens/passwords stayed in process memory and were not printed or saved.
- Cloud provisioning: Auth/Firestore deployment succeeded after removing a rejected raw-localhost OAuth redirect override. Actual database is STANDARD, FIRESTORE_NATIVE, asia-south1; billing disabled.
- Expanded frontend build passes. Browser checked new verification/proof views: missing tests/review are explicitly shown, and the HTML evidence export downloaded successfully.
- Ordinary suite now covers full proof/release gating with explicit runner/model doubles, regression/reviewer rejection, snapshot/hash mismatch, original-test protection, append-only guards, zero/fewer test rejection, model-failure execution records, and two-user local session isolation.
- Docker Desktop installed and Windows prerequisites are enabled. Actual runner smoke is blocked by unavailable engine virtualization; no fixture code ran on the host.

The old foundation warning that the runner/security/review code is absent is superseded by the feature matrix. Their **live** execution remains unverified until actual prerequisites are ready. Provider adapters are not claimed live-tested without keys. Final public deployment and completed live success/rejection demonstrations remain outstanding.


## Final local checks in this session

- Ordinary backend suite repeated after shared PR description preview: 45 passed, 3 optional emulator cases skipped.
- Frontend typecheck and production build passed after that change. Existing bundle-size/directive warnings remain.
- Restarted the owned development processes so the current API implementation is running.
- Real HTTP health and owner-scoped run listing passed; conditional run GET returned 304 for the matching ETag.
- PR title/body now share the server-side description generator with the creation path and can be reviewed before consent. Consent resets when the selected run or proof changes. No PR or branch was published.


## Login, demo, portable proof and production checks

- Complete ordinary suite: **62 passed, 3 optional emulator tests skipped**. Frontend typecheck/build pass. Existing Starlette deprecation and Vite bundle/directive warnings remain.
- Explicit Firebase emulator suite: **3 passed** after the demo quota/storage changes.
- Real cloud Firebase email signup/sign-in, backend signed-token validation and invalid-token rejection: PASS after enabling both access paths; temporary integration account deleted.
- Browser: Firebase sign-in/create/reset/Google controls and Try demo are visible. Try demo queued a fresh real fixture investigation, indexed 3 files/5 symbols, showed absent AI/test evidence, passed consistency as NOT_VERIFIED, downloaded the ZIP and returned to sign-in on exit. No error/warning console entries observed in that session.
- Independently opened the browser-downloaded ZIP and checked every file checksum and its evidence record; status remained NOT_VERIFIED.
- Standalone verifier tested using isolated Python with site packages disabled, with no imports/execution of captured source. Altered, malformed, falsely claimed and manifest-missing evidence is rejected.
- Model settings tests check approved catalog bounds, no key leakage, explicit-provider fallback restrictions, preference merging and frozen per-run routing. No live model call was made.
- Production tests reject unsafe public configuration. Read-only production preflight exits 1 as expected for current local/cloud/runner/evidence prerequisites.
- Read-only Windows diagnostics reconfirm Windows 10 Pro 19045, Latitude 7420, old WSL command interface and inconsistent firmware/hypervisor flags. Docker server check timed out after 12 seconds; no repository code executed. No BIOS setting, updater retry or restart was performed.


## GitHub publication preparation

- Publishable source scan: PASS, 99 files checked before documentation updates; no checked credential patterns or configured secrets found. This does not establish comprehensive secret detection.
- Ordinary suite repeated: 62 passed, 3 explicit emulator cases skipped.
- WSL now reports version 3.0.5.0, kernel 6.18.58.1-1. Docker server still times out; logs identify WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED. No repair code executed.
- Restricted Firebase worker created with owner approval; console confirms one generated key. Local retrieval is still unresolved, so cloud worker persistence is not claimed.
- New GitHub CI defines real Linux Docker baseline/manual-good/manual-bad harness checks. No CI success is claimed before execution results are collected.


## Actual Linux deployment checks

GitHub CI run 48248890620 passed on code commit d90dd75e850e35957cae414c3a8016f09f0d99fc. Actual Docker tests: baseline 4 tests/3 failures/exit 1; manual correct patch 4 tests/0 failures/exit 0; manual bad patch 4 tests/3 failures/exit 1. Frontend build, backend Python 3.13.18 tests and source scan passed. See docs/CI_VERIFICATION.md. The first run failed Python 3.13 imports and was fixed by deferred storage annotations; it is not counted as a pass.

scripts/configure_firebase.py is syntax-checked only until the missing local JSON is supplied. It must not be described as an actual cloud database connectivity pass yet.


## Real cloud runtime integration

- `python -m scripts.configure_firebase --credential-file <owner-supplied-local-path>`: PASS, actual Firestore create/read/delete, temporary connectivity document removed. No private key printed. Billing verified disabled beforehand.
- Restarted the owned development API/frontend processes with cloud storage enabled.
- `python -m scripts.check_cloud_workspace --cloud-test-approved`: PASS with two real cloud Firebase email/password users through the running localhost API and actual Firestore. Checked real source indexing, saved preferences, authenticated ZIP exports and independently recomputed NOT_VERIFIED evidence. Foreign-owner run, evidence, bundle, integrity and cancellation routes denied access.
- Only this check's temporary accounts and Firestore documents were deleted. No model requests or repository execution occurred. Both .env and the backend credential file are confirmed Git-ignored.
- Local Docker engine still times out. GitHub Linux harness success does not establish Windows engine readiness or a production runner service.

## December 9 — hosting preparation checks

- `python -m pytest -q`: PASS, 65 passed and 3 optional Firebase emulator tests skipped. Existing Starlette/httpx deprecation warning remains.
- Three new hosting tests check root/assets, preserved API authentication, missing API errors, blocked traversal/backend paths, missing build startup failure and validated Render hostname derivation.
- `npm run build`: PASS including TypeScript; existing large Monaco chunk and compiler directive warnings remain.
- `python -m scripts.check_source_secrets`: PASS over 104 publishable files; bounded scan only.
- Added the full website/API Docker image build to CI. This image has not been built locally because the local engine is unavailable. No public deployment or live repair success is claimed.

## December 9 — cloud runner preparation

- Existing full website/API image build and ordinary Docker harness passed actual Linux CI run 48253738131 on commit 78ef3d4.
- `python -m pytest -q`: PASS, 67 passed and 3 optional emulator tests skipped after the runner service changes.
- After adding template rejection, `python -m pytest backend/tests/test_readiness.py backend/tests/test_runner_service.py -q`: PASS, 4 tests. No repository code executes in these boundary tests.
- The Windows Docker server check remained unresponsive and was stopped; it is not used as production infrastructure.
- Added `python -m scripts.check_runner_service` to Linux CI: actual TLS-validated loopback transport through RemoteRunner, authentication/path checks, baseline/good/bad fixtures, nested source under umask 0077, and five actual container isolation/resource probes. Await actual CI result; no execution success is claimed yet.
- Prepared systemd/Caddy/environment templates for separate cloud API and runner hosts. Those units are not installed or verified on a provisioned host yet. No cloud server, payment or billing activation occurred.

### Actual Linux HTTPS runner result

CI run 48254930390, source 0c75a6d, backend job 148134184161: PASS, 67 tests/3 skipped; direct runner scenarios; actual TLS-validated HTTPS RemoteRunner baseline/good/bad scenarios; all five container isolation/resource probes. Captured log confirms actual execution. See docs/CI_VERIFICATION.md for counts and limits. Cloud host provisioning and autonomous live repair remain outstanding.

## December 9 — Daytona integration implementation (no provider access)

- Installed official `daytona[v0-sdk]==2.10.0` in the project virtual environment and pinned its resolved dependencies. `python -m pip check`: PASS, no broken requirements. Real SDK v0 snapshot parameters and strict-context Image parsing validate locally without API calls.
- `python -m pytest -q`: PASS, 77 passed and 3 optional emulator tests skipped after initial 10 Daytona policy tests.
- After adding pre-dispatch limit validation and 3 further policy cases, `python -m pytest backend/tests/test_daytona_runner.py -q`: PASS, 13 tests. Cases cover exact private/network/TTL options, no credential upload, manifest/report/source mismatch, boolean counts rejection, limits mismatch, cleanup failure, cancellation, rejected source, disabled/busy runners and no-provision readiness checks. These use isolated provider doubles only.
- `python -m scripts.prepare_daytona_snapshot --stage-only .omnis/daytona-context-review`: PASS before later bootstrap TTL change; only whitelisted trusted build files staged. No cloud requests, secrets, app data or ingested repository files uploaded.
- Bounded source-credential-pattern scan: PASS over 123 publishable files. `git diff --check`: PASS (line-ending normalization notices only).
- Added Linux CI builds of the trusted outer Docker-host context and the complete API image, with packaged controller/SDK import checks. Await actual CI results.
- No Daytona API credential was requested, read, configured or used. No sandbox, snapshot or other provider resource was created by this work; no free credits or paid funds were consumed. Actual provider snapshot/nested-Docker/isolation/deletion acceptance and live AI repair remain blocked.

### Follow-up: bounded cold start

Before accepting a provider execution, the trusted outer controller now waits at most approximately 20 seconds for its cached Docker image/daemon to become ready; the transport deadline includes this setup allowance. A unit-only cold-start double verifies ordering without executing source on this host. `python -m pytest backend/tests/test_daytona_runner.py -q`: PASS, 14 tests.

Actual Linux CI run 48301976521 on df28f67 completed successfully before this follow-up: 80 passed/3 skipped, both deployment image builds, packaged SDK/controller imports, actual restricted Docker baseline/good/bad runs and authenticated HTTPS plus five isolation probes. This remains CI execution, not a Daytona-account live test.

## Live Render API health — December 9

Actual read-only request to `https://omnis-api-ydl4.onrender.com/api/health`: HTTP 200, JSON status ok/service omnis/version 0.2.0. No authenticated operation or model call performed.

## Live Cloudflare API proxy — December 9

Actual read-only request to `https://auroraomnis.pages.dev/api/health`: HTTP 200 with the same API health JSON. This establishes public proxy routing, not repair readiness.

## Live website-origin auth configuration — December 9

Actual request to the Cloudflare `/api/auth/config` endpoint with Origin `https://auroraomnis.pages.dev`: HTTP 200, Firebase mode/project omnis-asl, registration enabled, guest demo enabled, guest live models disabled. Actual Google/email account interaction was not performed in this check.

## Live activation configuration — December 9

Presence-only local settings check (no secret values printed): Firebase/cloud Firestore configured; model access not configured; no Daytona credential, snapshot or remote runner configured; runner disabled. The owner confirmed provider credentials are not yet added to Render. Do not flip execution flags or present missing provider access as readiness. Current blockers are operator-managed credentials, actual trusted snapshot provisioning and actual Daytona acceptance. The owner authorized live testing within the existing zero-paid-spending limit; no provider requests or paid top-ups were made.

### Cold-start fix Linux CI result

Source 5451a4b, run 48302866748: both jobs PASS, 81 backend tests/3 optional skipped, both deployment image builds and packaged SDK/controller checks, actual existing restricted Docker and HTTPS isolation scenarios. No live Daytona resources or model calls used.

## December 9 — live production provisioning discovery

The owner saved a Daytona credential locally, confirmed only through a presence check. Restricted API access permitted metadata reads and production bootstrap creation. Two production bootstrap attempts failed before any repository/test execution. The second attempt's ignored metadata journal records Docker exit 127 (docker command not found) and confirmed deletion of sandbox 1cbaf6b5-4562-4721-b568-a64fda18780f. A labeled-resource read found no matching bootstrap running after the earlier attempt. The exact free-credit debit has not been measured; no paid top-up or billing changes occurred.

Diagnosis: Debian trixie's docker.io package recommends its separate docker-cli package, which our no-install-recommends image omitted. Previous CI tested packaged Python imports but not the Docker binary. Install docker-cli and docker-buildx explicitly, pin the outer image's Debian codename, and make the Dockerfile fail immediately unless Docker CLI, daemon and buildx report versions. Bootstrap now logs sanitized stages to an ignored journal and fails immediately for a missing CLI or non-v2 cgroup environment. The owner explicitly requested conserving credits and proceeding with production provisioning; skip the optional four-sandbox acceptance suite for now, and do not claim those checks passed.

## Production snapshot provisioning — December 9

After the explicit CLI/buildx fix passed CI run 48308545095 (81 passed/3 skipped, image binary/version checks and both deployment builds), actual provider provisioning succeeded. Snapshot omnis-docker-dec12c170851ff601806, region eu, 2 vCPU / 4 GiB / 10 GiB. Cloud Docker reported cgroup v2 and built omnis-runner:py313-v1. The ignored journal confirms bootstrap 749065be-df08-4da7-ad26-7a7351c624f7 deleted after snapshot capture. A subsequent metadata-only snapshot lookup returned available=true/execution_verified=false. No repository test was executed on Daytona in this setup sequence; optional separate provider acceptance remains deferred by owner instruction.

Saved only the non-secret snapshot name into ignored local setup configuration; local execution flags unchanged. Runtime provider keys remain private. Direct Render control is pending account authorization: the installed plugin did not expose service tools to this chat, native browser targeting failed, and the documented WinGet package was absent. Downloaded Render CLI v2.42.0 from its official GitHub release into ignored tools and verified the official SHA-256 before executing it. Browser CLI authorization was started; no environment values, billing settings or deploys have been changed yet.

## Render connection status — December 9

Prepared non-secret production runner fields in render.yaml and ignored .omnis/render-runner-settings.txt, matching the actual captured snapshot. Local app configuration validation passed without cloud execution. Render plugin was installed but did not expose service-control tools to this chat. The official verified Windows CLI authorization attempt returned slow_down; no authenticated environment mutation or Render deployment has occurred in this connection attempt. The owner's actual-repository selection is also pending. Existing keys must be preserved and only the runner-specific fields changed through an authenticated supported path.
