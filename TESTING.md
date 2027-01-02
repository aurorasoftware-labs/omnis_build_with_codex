# Maintenance session verification — January 2, 2027

- `node --test tests/central-maintenance.test.mjs tests/maintenance-session.test.mjs`: six passed.
- Pages middleware bundled with esbuild; compiled no-end gate returned HTTP 503 and its served client parsed successfully.
- The shared client was exercised in local headless Edge at 1440px and 390px: support URLs, refreshed/escaped feed, fresh-session reset, automatic return, reduced motion and animation pause passed without JavaScript errors.
- This is local maintenance integration evidence, not a public deployment check. Broader application check results are in the review package.

# Startup width — January 1, 2027

- Inspected `index.html` and `frontend/dashboard.css`: the dashboard's global `main` selector caps the startup screen at 1680px.
- Fetched `index.html` from `fix/startup-full-width` and confirmed `#omnis-startup` now sets `width: 100%`, `max-width: none`, and `margin: 0`. No browser or deployment check was run.

# Central maintenance — December 19, 2026

- `node --test tests/central-maintenance.test.mjs`: 3 passed; mocked schedule reads exercised exact start/end, disabled/invalid schedules, direct deep links, API 503, HEAD, no-store/Retry-After, escaping, status endpoint and configuration outage.
- From sibling ASL checkout: `npx --yes wrangler@4.176.0 pages functions build ../omnis_build_with_codex/functions --outdir ../function-builds/omnis_build_with_codex --output-routes-path ../function-builds/omnis_build_with_codex-routes.json`: passed. Existing API proxy compiled with the middleware.
- Scratch `node work/client-tests.mjs work/function-builds/omnis_build_with_codex/index.js`: passed with the actual compiled client in an isolated DOM; enters maintenance, updates message safely, turns off, expires offline, and preserves the ASL admin exemption. Mock network/local clock used, no production window activated.
- Independent reviewer confirmed service-worker/CSP fixes and standalone client literal; no remaining blocking finding. Live post-release acceptance is pending.

# Split demo repair fallback - December 13, 2026

- An offline check of the bundled invoice snapshot validated the three scoped batches, rejected cross-batch edits, and assembled one approved six-file patch. Python syntax and `git diff --check` passed. The fixture was read as text.
- Automatic approval review blocked the integration-suite runs because of an unexpected Google connection. New mocked cases for split fallback and rate-limit-only exhaustion remain unverified in that suite.

# Compact public-demo repair - December 13, 2026

- `.\.venv\Scripts\python.exe -m pytest backend/tests -o addopts= -q`: 114 passed, 3 optional emulator skips. The public demo test reached release approval with a combined six-file patch after rejecting a provider's unmatched excerpt. Provider and runner doubles were used. Source secret and whitespace checks passed, and the trusted snapshot hash is unchanged.

# Turnstile admission verification - December 13, 2026

- `.\.venv\Scripts\python.exe -m pytest backend/tests -o addopts= -q`: 114 passed and 3 optional emulator tests skipped. Mocked Siteverify responses exercised missing challenges, wrong action, wrong hostname, valid admission and reuse rejection without charging another SQLite demo slot.
- `npm.cmd test`: 5 passed. `npm.cmd run build`, source secret scan and whitespace checks passed. The trusted runner snapshot remains `omnis-docker-708f42599edf18e730c9`. The actual production widget and Firestore replay protection still need live validation.

# Public demo provider fallback - December 13, 2026

- `.\.venv\Scripts\python.exe -m pytest backend/tests -o addopts= -q`: 113 passed, 3 optional emulator skips. Coverage includes one-slot admission, provider order, Cloudflare-only configuration, HTTP 429 fallback, rejected output, and the Workers AI chat request shape. The tests used doubles and made no provider calls.
- `npm.cmd test`: 5 passed. `npm.cmd run build`: passed. The publishable-source scan and whitespace checks passed. The trusted runner snapshot remains `omnis-docker-708f42599edf18e730c9`.

# Startup slideshow verification - December 13, 2026

- `npm.cmd test` passed all 5 frontend tests and `npm.cmd run build` produced the static startup markup.
- A local Chromium check with delayed authentication and a simulated HTTP 503 verified slideshow rotation, pause, reduced motion, sign-in handoff, and a retry control. No provider calls or live demo runs were made.

# Six-module invoice demo verification - December 12, 2026

- Approval navigation recognizes both plan and release checkpoints independently of guest stage following. `npm.cmd test` passed all 5 frontend cases after that change, and the production build succeeded.
- `.\.venv\Scripts\python.exe -m pytest backend/tests -o addopts= -q`: 110 passed, 3 optional emulator skips. Public demo integration checks used the actual bundled source snapshot and a model double to exercise all six paths through plan approval. They made no GitHub or provider requests.
- `npm.cmd test`: 4 passed. `npm.cmd run build`: passed with the existing Vite warnings. `git diff --check`: passed.
- `docker version --format '{{.Server.Version}}'` could not reach the local Docker engine. The fixture's 18 pytest cases and a real model-generated six-file repair still need an isolated run.

# Public demo update verification - December 12, 2026

- `.\.venv\Scripts\python.exe -m pytest backend/tests -q` passed with three optional emulator skips after correcting the demo test's signup assertion. The final focused run of `backend/tests/test_demo.py` passed all 15 tests, including granting a fresh live-demo slot after the owner resets the count. The tests used local SQLite and mocked provider and runner availability.
- `npm.cmd test` passed four tests. `npm.cmd run build` passed with existing Vite warnings.
- `git bundle list-heads .omnis/multi-file-demo.bundle` confirmed the pinned fixture revision. The bundle is incremental and a standalone clone requires the previous fixture commit. GitHub resolved the previous commit and returned 422 for the new pin. `docker version --format '{{.Server.Version}}'` could not reach the local engine. No live multi-file model repair was executed.

# Workbench update verification — December 12, 2026

- `npm run build` passed TypeScript and Vite. Existing chunk-size and compiler-directive warnings remain.
- `.\.venv\Scripts\python.exe -m pytest` returned 101 passed and 3 optional Firebase emulator skips. Added compact report integrity, escaping, opt-in data and owner authorization checks.
- `npm test` returned 3 passed.
- `.\.venv\Scripts\python.exe .omnis\audit_workbench_release.py` passed the local Chromium smoke with an isolated SQLite database. It exercised the approval and proof filters, before/after screen, compact export, and creation of an independent duplicate run. It made no model or runner calls.
- `.\.venv\Scripts\python.exe -c "from backend.daytona_snapshot import snapshot_name; print(snapshot_name())"` returned `omnis-docker-708f42599edf18e730c9` after isolating SQLite approval storage from the trusted runner manifest.
- GitHub `main` resolved to implementation commit `c6cbcb1d1b3b628eb367f4915d9f839fd7524d6c` after publication. Render reported deployment `dep-dcehrumgekts73buep40` live on that exact commit.
- Public browser smoke at `https://auroraomnis.pages.dev/` created and read a guest sample via Cloud Firestore. It opened the before/after comparison and the compact summary controls. Production download completion was not captured because the browser session closed. The compact endpoint passed local API and browser checks. No cloud model requests or runner executions were made.

# Local audit — December 12, 2026

| Check | Result |
| --- | --- |
| `npm test` | 3 passed. Tests cover source search matching and truncation, and invalidating the run cache across sessions. |
| `npm run build` | TypeScript and Vite passed. Vite reported large chunks and a bundled React compiler directive warning. An initial Windows build exposed a same-name casing conflict, resolved by naming the search helper `searchCapturedSource.ts`. |
| `.\.venv\Scripts\python.exe -m pytest` | 99 passed, 3 optional Firebase emulator tests skipped, 1 Starlette deprecation warning. The SQLite approval and legacy-consent regressions passed. |
| `.\.venv\Scripts\python.exe -m pytest backend/tests/test_publication.py` | 11 passed on the final schema formatting. |
| `.\.venv\Scripts\python.exe .omnis\audit_browser.py` with project root on `PYTHONPATH` | Real local Chromium with a temporary SQLite API passed guest source search and editor navigation, overview and 390px width, logout, password registration/profile save, and rapid run switching with an intentionally delayed response. ZIP integrity passed and recomputed `NOT_VERIFIED`. The first browser attempt timed out. The isolated headless configuration then passed with no model, Firebase, GitHub or runner calls. |
| `docker version --format "{{.Server.Version}}"` | Exit 1. The Docker engine named pipe was unavailable, and Docker reported denied access to its user config. No local container execution was verified. |
| `.\.venv\Scripts\python.exe -m scripts.prepare_daytona_snapshot --stage-only .omnis/daytona-context-audit-dec12` | Staged trusted inputs and computed `omnis-docker-1e1e603206bcfa9554af` locally. The approved deployed snapshot has a different manifest. Cloud provisioning and execution were not run. |
| `.\.venv\Scripts\python.exe -m scripts.check_source_secrets` and `git diff --check` | Bounded publishable-source scan and whitespace validation passed. Relative Markdown links passed across 14 project and reference documents. |

# Final release verification — December 10, 2026

Source 95164d09ba09d64bee0250758d60604f0ae71b9d is on main. Render get_deploy reconfirmed dep-dcd1lmuq1p3s7399ej80 status=live on that source. GitHub run 48463226056 succeeded; backend job 148868598738 reports 98 passed, 3 optional skipped, 1 deprecation warning. Frontend build/API image/manifest checks and actual existing Python Docker/HTTPS isolation passed. The release-time public HTTP check returned 200 and found the new account-key/profile UI.

`scripts.prepare_daytona_snapshot --use-free-credits` completed the final non-Flutter image and 11 profile checks: Python, JavaScript, TypeScript, Java, Kotlin, C, C++, Rust, Go and R each returned exit 0 / 1 executed fixture test / 0 failures, errors and skips; HTML/CSS returned exit 0 / passing validation / 0 behavior tests. Captured raw summary and exit 0 are in ignored .omnis/daytona-provisioning.json. Snapshot omnis-docker-708f42599edf18e730c9 is active; bootstrap deletion confirmed. These are trusted fixture checks before snapshot capture, not autonomous AI repairs across all languages. Reading full reports during snapshot capture timed out; no full-report download is claimed.

Ignored `.omnis/check_public_account_controls.py` completed actual public Firebase/Firestore checks with two temporary identities. Profile save/read, cross-owner isolation, encrypted model-key storage/private-field filtering, key removal, no operator fallback, and a real 3-file GitHub inspection passed. No model calls or repository execution were made. Only those temporary identities/documents were removed. Results are saved in .omnis/public-account-controls-result.json.

The final restored-snapshot execution and build-cache disappearance check were NOT EXECUTED: exec approval review failed because the usage limit was reached. This was not a determination that the action was unsafe, and no alternate execution path was used to bypass it. Private-repository/automatic GitHub publication and sustained-load acceptance remain unverified. Temporary private-cache deletion was requested earlier; final disappearance was not reconfirmed.

# Flutter deferral and retained language evidence

Owner explicitly deferred Flutter/Dart. The active build process was stopped; host a05c23d2-6eb6-41af-b223-1e6689338bbc deletion was confirmed by the exact-name check and provider delete completion. Earlier snapshot build 3224ec1bb59c1d47b8cb reached actual language acceptance: JavaScript, TypeScript, Java, Kotlin, C, C++, Rust, Go and R each passed one executed fixture test; HTML/CSS validation passed with zero behavior-test counts. Flutter returned no completed valid report, so no Flutter acceptance is claimed. Final non-Flutter build is in progress.

Automatic discovery now accepts a null candidate; its focused unit check passed and confirms no plan, patch or tests are fabricated when no supported defect is found. Recognized Python inline test AST and Rust cfg(test) preservation checks passed without executing captured repository code.

# Flutter offline package-resolution correction

The documented mirror attempt also reached its bounded setup deadline (exit 124); its temporary host deletion was confirmed. Research found Flutter issue 193422 describing the exact missing flutter_tools package_config.json problem in SDK archives. The build now preloads the SDK-bundled package archives, checks/loads any missing hosted dependencies against the vendor lockfile hashes, and generates the tool package config with `dart pub get --offline --enforce-lockfile`. No repository source or model key enters this bootstrap. Actual acceptance remains pending.

# Flutter package connectivity

The corrected archive extraction passed and Flutter config ran, but the third build failed with exit 69 / socket error accessing pub.dev for Flutter's own test dependency. Temporary host deletion is confirmed. Both pub.dev and Flutter's documented pub.flutter-io.cn mirror returned HTTP 200 from the operator network. Configured the documented mirror for public image-build dependencies, retaining offline execution and the official archive checksum. No language runtime acceptance is claimed from these build failures.

# Prebuilt SDK packaging correction

The second cloud attempt downloaded Flutter 3.50.1 successfully and passed its official archive SHA-256 check. It then failed the Git revision check because the archive retained vendor file ownership and safe.directory was configured afterward. Corrected extraction to --no-same-owner and configured the single vendor SDK path before checking its pinned revision. No language/profile acceptance was claimed from this failed build.

# Polyglot bootstrap attempt — December 10

The first actual cloud image build reached Flutter source bootstrap and stalled in `dart pub upgrade --suppress-analytics`; it ended with DaytonaProcessExecutionTimeoutError after the bounded build deadline. Host 12e7f491-0287-4a59-9b16-532e741ea005 deletion is confirmed. No language acceptance or production snapshot was claimed. Changed to Flutter's official prebuilt 3.50.1 archive, SHA-256 verified against its official releases_linux.json, and an explicit bounded executable temporary build mount inside the nonroot/no-network container. The corrected attempt is in progress.

# Corrected CI packaging result

GitHub Actions run 48457043309 at 03457a2216d4bf1602e61cf9d317ff8acae2759a completed SUCCESS after the explicit API-image COPY correction. This covers the frontend/API image, packaged trusted-manifest import and existing backend/Python runner checks. It does not build or validate the separate polyglot toolchain image.

# Packaging correction — December 10

GitHub run 48456678530: backend tests, trusted Python/Daytona image builds and actual Docker/HTTPS isolation passed. Frontend build and API image build passed, but the packaged-manifest import check failed because the API Dockerfile omitted the newly whitelisted `scripts/check_polyglot.py`. Added that explicit COPY; runner snapshot inputs are unchanged by this packaging correction. Final CI result pending.

# Additional December 10 checks

- `python -m pytest -o addopts='' -q backend/tests/test_repair.py backend/tests/test_evidence_bundle.py`: 30 passed after protected polyglot test/config paths and language-specific proof gating.
- `python -m pytest -o addopts='' -q backend/tests/test_account_inspection.py::test_another_language_passing_cannot_verify_an_untested_changed_profile`: 1 passed. A passing unrelated-language test cannot verify an untested changed profile.
- Local browser: dedicated My profile loads saved fields; My AI keys shows only provider presence and masked input; GitHub automatic intake hides required bug-description fields. No real provider key entered and no model request made.

# December 10 — UI, account isolation and automatic inspection

- `npm run build`: PASS after dashboard/profile/key/inspection/editor changes. Existing Monaco bundle-size and compiler-directive warnings remain.
- `python -m scripts.check_source_secrets`: PASS, 139 publishable files checked at that point; no credentials printed.
- `python -m pytest -o addopts='' -q backend/tests/test_daytona_runner.py backend/tests/test_runner_service.py backend/tests/test_account_inspection.py backend/tests/test_publication.py backend/tests/test_model_settings.py backend/tests/test_workflow.py`: **55 passed**, one Starlette deprecation warning. These are isolated unit/boundary checks, not live model or GitHub write evidence.
- An earlier full suite reported 95 passed/3 optional emulator skipped/1 failed because default routing was pinned before a user added keys. The worker now leaves unconfigured implicit defaults unpinned; the focused workflow suite passes. The first account-key test also needed to apply the saved provider routing before asserting selection; corrected test passed.
- Browser checks on local SQLite: registration/profile save, notification/model choice saves, organisation/account links, help, dialog source controls, light/dark themes, header page changes and 390px layout. Synthetic preview account only. These do not establish production Firestore profile persistence.
- Trusted polyglot Dockerfile, driver and fixture acceptance helper implemented. Actual build/profile results are pending and must be recorded before claiming cloud language support. No new AI-provider request or repair run was made for these checks.

# Latest verification — December 9, 2026

**Current actual production result:** run 5a232125-e64c-4b2c-9533-f8ed9500a6ea, pinned public GitHub source 889a2e3, human-approved plan 809a8984. Groq generated the approved pricing.py correction. Baseline Docker execution: exit 1, eight tests/four failures; repaired Docker execution: exit 0, eight tests/zero failures/errors/skips, no timeout. Baseline host 80125044-3fb8-4cbb-866b-79af4ef306f5 and repaired host 99abc064-39a7-42b8-9a3f-15173281274b both deletion_confirmed. Restricted inner Docker retained network none, 256 MiB/1 CPU/64 PIDs and nonroot/read-only controls. Source tests were not run on the Dell.

Fresh-context Groq review: approve, tests_adequate true, no concerns/corrections. Changed-source AST/dangerous-call/secret-pattern checks: no findings; dependency audit NOT_RUN. Deterministic proof: VERIFIED; run pauses for separate release approval. `.venv\\Scripts\\python.exe .omnis/live_repository_repair.py export` downloaded the real 28,564-byte bundle. Calling backend.evidence_verifier.verify_record on evidence.json from that ZIP returned integrity_valid true, recorded/recomputed VERIFIED, errors=[] and policy_concerns=[]. This offline check establishes consistency, not new execution or trusted authorship. No patch was pushed to the demo repository.

Startup-fix deployment dep-dccp5nifngtc73f02d90 reached live at source 3cd4a2f. GitHub workflow runs 48364753343 and 48364747707 both completed success. Verified Groq account routing completed all five model stages; no monetary costs were supplied by the provider. Server defaults now use Groq and retain Gemini 3.8 as an explicitly configured, currently unverified option. Environment-update deploy dep-dccp7vm1egvs73e33fj0 reached live. Public authenticated `/api/model-options` confirmed default_provider=groq and reviewer_provider=groq; `/api/health` returned status ok. Final metadata query returned matching_repair_hosts=[]. These final checks made no model/execution requests. Previous failed runs and diagnostics remain recorded below. Earlier unit counts are historical.

- `.venv\Scripts\python.exe -m pytest`: **62 passed, 3 skipped**. The skipped cases require explicit Firebase emulator opt-in; they passed separately in the earlier emulator run.
- `npm run typecheck`: **PASS** after conditional ETag polling/cache changes.
- Test discovery remains restricted to backend tests; ingested fixture tests have not run on the host.
- One Starlette httpx adapter deprecation warning remains; it does not fail the suite.
- WSL installation was canceled at the administrator prompt. No updater output/status file was created; no reboot was performed.

## Historical verification records

Earlier counts and foundation-only limitations below are historical. Current feature readiness is in docs/FEATURE_MATRIX.md.

# OMNIS testing

## December 9 — private real-repository demo preparation

### Live model and runner diagnosis

Gemini 3.8 override deploy dep-dccovk2fngtc73evcppg reached live. Retry 66161740 failed during issue analysis with no accepted model output. Account-level production routing then selected Groq openai/gpt-oss-120b: run afda17be returned real issue, diagnosis and plan artifacts, with recorded token usage and unknown monetary cost. The owner explicitly approved plan 064f948509ad9bdd44d9cf72262a44f1ecec5bb2d0c0dad87e6de1864b97d4ed. Production baseline startup failed, so the run remains FAILED.

Metadata query found no matching leftover repair hosts. Two bounded diagnostic hosts confirmed trusted-manifest/upload success but controller failure: Docker did not become ready. Hosts 0d75e743-1353-407f-976a-66de3bcfc4d5 and 83f88f74-ad3f-444e-915a-a33aa15fef6c were deleted with confirmation. The latter reported no reachable Docker daemon. Add guarded, fixed trusted daemon startup before uploading source; do not weaken inner Docker controls. Later diagnostic host aa539858-ee6d-4542-8296-64d774b3e78e ran the actual preserved baseline: **8 tests, 4 failures, 4 passes, exit 1**, network none, 256 MiB/1 CPU/64 PIDs, no timeout, syntax check passed. That host's daemon was already ready by metadata inspection, so this proves actual baseline execution but does not independently establish the guard recovered that host. Deletion confirmed. Results remain diagnostic evidence, not substituted into production run artifacts.

`.venv\\Scripts\\python.exe -m pytest backend/tests/test_daytona_runner.py backend/tests/test_repair.py -q`: **40 passed**, one existing Starlette deprecation warning. Added policy check ensures stage-only provider failure output does not leak exception messages and cleanup still occurs. `.venv\\Scripts\\python.exe -m scripts.check_source_secrets`: 123 files, PASS. Snapshot-name calculation unchanged; git diff --check exit 0. CLI Blueprint validation could not authenticate/select its CLI workspace; MCP connection is separate. No CLI validation success claimed.

GitHub repository discovery confirmed `aurorasoftware-labs/test` was empty, private and owned by the connected account. `git ls-remote https://github.com/aurorasoftware-labs/test.git` returned exit 0 with no refs before editing. Owner explicitly requested faulty code and a live test. GitHub create_file added `pricing.py` (7113eee), eight behavioral tests (5469ed7) and README (889a2e3) to main. Readback confirmed preserved tests. No public visibility change was made and no test code was executed locally. Full run awaits the signed-in production user's private-repository authorization; this chat's GitHub connector does not automatically authorize OMNIS.

Owner subsequently made the demonstration repository public. The first real production run, b8ac048b-b469-4161-8d12-9cb69c073a5b, ingested all three files without truncation at 889a2e3598713f044d9b51e3c6931d604f14b489. The actual Gemini request failed HTTP 404 for the prior default gemini-2.5-flash. Run recorded FAILED, with no model usage response or runner execution. Current official Google documentation confirms the owner's requested gemini-3.8-flash model code. Save that explicit model override on Render and in the Blueprint; environment-update deploy dep-dccovk2fngtc73evcppg started. Do not count a requested deployment or model configuration as success.

## December 9 — actual public deployment and login

- `git fetch origin main codex/omnis-platform`; `git merge-tree --write-tree origin/main HEAD`: exit 0, clean merge tree. `git merge --no-edit origin/main`, `git push origin HEAD:main`, `git push origin HEAD:codex/omnis-platform`: exit 0, merge d3bbd78 on both remote branches.
- Render read-only workspace/service/key-name discovery confirmed the exact existing free service. Four runner environment fields saved in merge mode without deploying; user added the runtime key. Blueprint sync exe-dccoqq3l550s739l29mg reviewed: only UpdateBranch codex/omnis-platform -> main. Approved under owner's explicit deployment instruction. Actual deploy dep-dccord8n74is7388r9s0 reached live at source d3bbd78; free plan and one instance reconfirmed.
- `.venv\\Scripts\\python.exe .omnis/check_public_login.py`: exit 0. Real temporary Firebase signup/password sign-in; signed token accepted by `/api/auth/me` through https://auroraomnis.pages.dev; invalid token rejected 401. Exact temporary Auth account removed. No existing users changed. Nonsecret result saved in ignored `.omnis/public-login-result.json`; passwords/tokens stayed in memory.
- Same public authenticated capabilities response: Firebase, Cloud Firestore, model configured true, provider gemini/model gemini-2.5-flash; Daytona available true, region eu, image omnis-runner:py313-v1, execution_verified false. This is metadata availability, not repository execution or a successful model request.
- Actual browser public sign-in page loaded. Try demo workspace entered its own sample investigation; Configuration displayed API connected and ready runner. Exit demo returned to the password sign-in page. Guest AI remained disabled. No plan was approved, no model request or repository execution performed. Google popup and existing-account password UI interaction were not exercised.
- Owner is preparing the real faulty repository; no live repair evidence yet. Optional multi-host acceptance remains deferred. No paid resources were activated. No application implementation changed in this activation sequence, so broad unit suites were not rerun.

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
# Public submission demo checks — December 12, 2026

- Provider-picker verification returned 108 backend passes, 3 optional emulator skips and 3 frontend passes. The production build succeeded. HTTP policy tests exercised each provider selection, preserved plan approval and verified that switching providers cannot add quota. These checks used doubles and made no external model requests.
- After deploy `dep-dcejent9el5s73avbcjg` reached live, the public page showed Groq, Gemini and OpenRouter in the picker, with Groq selected by default. Browser verification did not reserve a live run.

- The follow-up local suite returned 106 backend passes, 3 optional emulator skips and 3 frontend passes. Coverage includes Groq, Gemini and OpenRouter credential scoping; the persisted quota; optional expiry; and the exhausted response with a WhatsApp request link. Policy tests made no model or runner calls.
- An initial release transfer truncated the backend entry file, so Render kept the previous deployment active. The corrected GitHub tree matched the intact local Git tree. Render deploy `dep-dcej8hff3r2c73ctrmcg` reached live, and the public sign-in-free **Run live demo** button appeared. This check preserved all public run slots.

- `.\.venv\Scripts\python.exe -m pytest` returned 103 passed, 3 optional Firebase emulator skips and one existing deprecation warning. The public demo tests covered expiry, a persisted shared SQLite limit, separate guest sessions, fixed input, dedicated model routing and the plan approval checkpoint. They used a model double and did not execute the runner.
- `npm test` returned 3 passed and `npm run build` passed. The build retained its existing bundling warnings.
- The local Chromium smoke opened the recorded walkthrough without authentication, checked the verified status and patch, and opened the source-only guest workspace. The recorded walkthrough was extracted from the offline-verified December 9 bundle.
- The trusted Daytona input hash still resolves to `omnis-docker-708f42599edf18e730c9`. No live provider calls or live-demo quota reservations were made for this update.
- Render deploy `dep-dcei3q8n74is738gaksg` reached live on GitHub commit `d64db5f3bd07544e9c092975e53690a38fb0d72f`. The public recording opened without sign-in and showed the test comparison and patch. A new public guest session opened captured checkout source using Cloud Firestore. The live execution button was absent, as configured.
