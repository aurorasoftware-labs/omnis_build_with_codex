# Maintenance session update — January 2, 2027

- Prepared an open-ended maintenance gate, animated responsive page, WhatsApp support links and session-scoped live updates from the existing central ASL maintenance service.
- Local maintenance tests and compiled middleware checks pass. Source publication and deployment await the owner’s exact-diff approval.

# Central website maintenance — December 19, 2026

- Implemented a Cloudflare Pages middleware gate backed by ASL Website public maintenance schedules. The OMNIS frontend and same-origin API proxy receive HTTP 503 during its configured window. The existing Render backend and Firebase data model are unchanged.
- Normal HTML receives a same-origin status poller; open online pages enter maintenance and automatically recover. The recorded-demo CSP permits that same-origin script and status connection.
- Local gate tests, Cloudflare Functions compilation and compiled-client DOM checks passed. No OMNIS deployment, push or PR creation has been performed. Production acceptance awaits owner approval and release.

# Startup experience - December 13, 2026

- The deployed compact public demo repair succeeded in a run reported by the owner. A local update adds three smaller repair batches as a fallback while preserving one investigation and one combined patch. The batch fallback has not been deployed.

- The local public demo requests exact source edits during patch generation to reduce model request and response size. A mocked fallback completed a combined six-file patch; production activation and an actual provider run remain pending.

- A local update adds Cloudflare Turnstile to public live demo admission. Activation requires a widget and its two runtime settings, plus a matching frontend and backend deployment.

- The local public demo now supports ordered provider fallback and Cloudflare Workers AI. Live activation requires deployment and the owner's Workers AI token and account ID. No live provider calls were made for this change.

- The local build serves a four-slide feature introduction from the initial HTML while sign-in initializes. It opens the app as soon as initialization completes and provides a retry if connecting fails. Production deployment is pending.

# Workbench update - December 12, 2026

- The local public-demo update uses a bundled invoice fixture with six defective production modules and a preserved pytest suite. Its content hash is captured at ingestion. The signed-in owner quota reset is implemented locally. Production activation and an actual multi-file model repair remain unverified.

- The public live demo offers a picker for configured Groq, Gemini and OpenRouter credentials. Commit `1cc5b42e79fe6035c47d5df22c4e73de8d26e9f6` reached live in Render deploy `dep-dcejent9el5s73avbcjg`. The public picker showed all three choices with Groq selected by default. The same five shared slots and WhatsApp request flow apply.

- The public live path uses the existing Groq credential in Render, with five shared live runs, no expiry, and a WhatsApp request link when the quota is exhausted. Release `d6db99050c24a2daea210004840644e26feea164` reached live in Render deploy `dep-dcej8hff3r2c73ctrmcg`. The public launch button was verified without reserving a run. The contact is configured at runtime.
- The recorded repair and source-only Firestore demo first went live on commit `d64db5f3bd07544e9c092975e53690a38fb0d72f` and passed a public browser check.

- Added a before/after verification dashboard, history filters and approval queue, investigation recovery and duplication, source-to-diff navigation, and an owner-only compact HTML proof summary.
- Moved the SQLite publication approval extension into the API adapter. The recomputed trusted snapshot remains `omnis-docker-708f42599edf18e730c9`, matching the existing Render configuration.
- The existing Render service is linked to GitHub `main`. It uses Firebase Auth and Firestore in `omnis-asl`. See the latest entry in TESTING.md for release verification.
- GitHub implementation commit `c6cbcb1d1b3b628eb367f4915d9f839fd7524d6c` was deployed to the existing Render service as `dep-dcehrumgekts73buep40` and reached live. The public website opened a guest investigation in Cloud Firestore and showed the new verification and summary controls.

# Local code audit — December 12, 2026

- Added browser-side search across captured file paths and source lines, editor links for captured automatic findings, and a way back to the investigation list. Failed detail loads can be retried. Switching runs discards stale detail requests, and a cleared session cannot repopulate the browser's detail cache.
- SQLite and Firestore now write automatic publication consent in the same transaction as plan approval. The worker checks that the approval binds the exact policy hash. Legacy unbound policies retain manual release.
- The frontend describes Daytona's reported snapshot availability separately from recorded execution. This audit did not create a cloud run or change the public release. The December 10 live acceptance and remaining gates are recorded below.
- Local validation passed 99 backend tests (3 optional emulator skips), 3 frontend tests, the production build, and a Chromium smoke. Docker server access is blocked locally. The approval change alters a trusted input, so publishing this backend with Daytona requires provisioning and verifying `omnis-docker-1e1e603206bcfa9554af`.

# Confirmed release — December 10, 2026

Implementation is pushed to main at 95164d09ba09d64bee0250758d60604f0ae71b9d. Render deployment dep-dcd1lmuq1p3s7399ej80 is live on that commit; the final read-only deployment check confirmed this status. Cloudflare returned HTTP 200 and served the new profile/account-key UI during release validation. GitHub Actions run 48463226056 completed successfully: 98 backend tests passed, 3 optional emulator tests skipped; frontend/API images, packaged controller inputs and existing actual Docker/HTTPS isolation checks passed.

Final non-Flutter snapshot omnis-docker-708f42599edf18e730c9 is active and configured on Render as omnis-runner:polyglot-v1 (1536 MiB, 180 seconds, bounded 256 PIDs). Actual trusted-container acceptance passed one fixture each for Python, JavaScript, TypeScript, Java, Kotlin, C, C++, Rust, Go and R; HTML/CSS validation passed with zero invented behavior tests. The bootstrap host deletion is confirmed. Temporary build-cache deletion was requested; its final disappearance was not reconfirmed.

Actual public acceptance passed: Firebase test identity, profile save/owner isolation, recursive GitHub source reading, encrypted Firestore key storage, cross-account key isolation, key removal and absence of operator-key fallback. These checks made zero model requests and executed no repository code. Only the two temporary test accounts and their documents were removed.

Remaining gates: a fresh execution through the restored final snapshot, live private-repository publication/merge, Google popup interaction, and sustained-load/operations acceptance. The final restored-runner smoke check did not execute: automatic approval review could not complete because of the usage limit, not a safety finding. Render Free availability and finite Daytona credits prevent an unrestricted always-on production claim. Earlier in-progress entries below are historical.

# Owner scope update — December 10

Flutter/Dart execution is explicitly deferred by the owner. Its active build was stopped and its exact temporary host deletion confirmed. Source text inspection remains available. The release image includes Python, JavaScript/TypeScript, Java/Kotlin, C/C++, Rust, Go, R and HTML/CSS validation. Actual earlier container acceptance passed JavaScript, TypeScript, Java, Kotlin, C, C++, Rust, Go and R with one executed fixture test each, and HTML/CSS static validation with zero invented tests. The final non-Flutter snapshot build/activation is in progress. The owner explicitly requested pushing to main.

# Current update — December 10, 2026

Implemented after the earlier verified Python case: redesigned dashboard, light default/dark/system themes, dedicated My profile and My AI keys pages, required registration name/organisation, owner-scoped profile updates, encrypted per-account Gemini/Groq/OpenRouter credentials, no operator-key fallback, recursive source inspection and opt-in automatic PR/verified fast-forward publication. Static automatic findings are distinguished from AI hypotheses and execution evidence.

GitHub CI backend job 148846417457 passed 97 tests (3 optional emulator tests skipped), both trusted image/controller checks and actual Python Docker/HTTPS isolation. The API-image manifest packaging omission found in the frontend job was corrected in 03457a2; final CI is pending.

Focused local validation: 55 backend boundary/model/profile/publication checks passed; frontend production build passed; source-secret scan passed. Initial new-test expectations exposed routing selection/pinning assumptions; fixed and focused checks passed. Earlier full run had 95 passes/3 optional skips/1 routing-pinning failure, corrected subsequently. No new live model calls were made. Registration/profile browser controls were exercised against local SQLite, not yet a new cloud profile acceptance. GitHub automatic publication is implemented/tested with isolated doubles but has no live PR/merge acceptance yet.

New language image implementation includes Python, Node JavaScript/TypeScript, Java/Kotlin/JUnit, GCC C/C++, Rust, Go, R, Flutter/Dart and HTML/CSS validators. Cloud image build and actual trusted-fixture acceptance are IN PROGRESS. The existing deployed snapshot is the earlier Python image; do not claim polyglot cloud readiness until the version-matched snapshot is captured, activated and recorded below. No universal-language, arbitrary-framework, complete-large-repository or bug-free guarantee is made.

# Current status — December 9, 2026

One actual supported Python repair has now reached **VERIFIED** through the public production API: real Firebase identity, pinned GitHub ingestion, Groq investigation/patch/fresh review, two restricted Daytona Docker executions, scoped security checks and exported proof. Baseline: four failures/eight tests; repaired: eight passes, no skips/errors/timeouts. Offline verification of the downloaded bundle recomputes VERIFIED with valid integrity. This establishes the demonstrated case within its stated scope, not universal correctness or completion of every submission deliverable.

- Successful run **5a232125-e64c-4b2c-9533-f8ed9500a6ea**, source `aurorasoftware-labs/test@889a2e3598713f044d9b51e3c6931d604f14b489`, human-approved plan `809a898475c14fee4d4db0e3c6304f8dd7a482c6eb4778fc92a89df28ae1721a`. Only pricing.py changed; all eight original tests preserved. Reviewer approved with no concerns. Both execution host deletions confirmed. Run correctly remains AWAITING_RELEASE_APPROVAL: no repair branch/PR/merge was published.
- Startup correction commit **3cd4a2f** is on main and deployed live as dep-dccp5nifngtc73f02d90. Both associated GitHub CI runs passed. Default-route deploy **dep-dccp7vm1egvs73e33fj0** also reached live; the public model catalog confirms server/default reviewer both Groq, and health returns 200/status ok. Final metadata lookup found no matching repair hosts remaining. Gemini 3.8 remains configured but its request did not produce accepted output. OpenRouter live execution remains unverified. No provider monetary cost was supplied, so recorded cost is unknown.
- Downloaded `.omnis/live-repair-proof.zip` (28,564 bytes) contains source snapshots, patch, actual execution/review evidence, HTML proof and offline verifier. Verification returned integrity_valid=true, recorded_status=VERIFIED, recomputed_status=VERIFIED, errors=[]; no repository tests were rerun on the Dell. Dedicated live-check session credentials remain only in ignored local setup state; no existing user credentials were used.

- Real production attempts: b8ac048b failed Gemini HTTP 404 on the old default; 66161740 failed before validated Gemini 3.8 output; afda17be completed Groq diagnosis/plan, received exact human approval, then failed during cloud baseline startup. All failed runs remain failed. The owner made only the demonstration test repo public.
- Cloud diagnostic found Docker unavailable in a restored job host. Add a fixed, guarded daemon startup before source upload and stage/type-only errors; no source executes outside inner Docker. A subsequent actual cloud baseline returned eight tests, four failures, no errors/skips, exit 1, network none, nonroot bounded Docker, and confirmed host deletion. Diagnostic results are not injected into application run artifacts. Snapshot hash stays omnis-docker-dec12c170851ff601806. Forty focused adapter/repair checks pass; live full-workflow retry remains required.

- Production activation: prepared changes merged and pushed to `main` at `d3bbd78c9a2310da43fe8e0c0e86ca0e7e94a754`. Render deploy `dep-dccord8n74is7388r9s0` reached **live**, following a reviewed Blueprint branch change from `codex/omnis-platform` to `main`. Existing service remains free, one instance, Oregon. Blueprint auto-sync was paused to avoid duplicate deployments; service auto-deploy remains off.
- Existing AI/Firebase secrets were preserved. Four non-secret Daytona variables were added without replacing the environment; owner added `OMNIS_DAYTONA_API_KEY` directly. The public API reports Daytona available in eu, trusted image `omnis-runner:py313-v1`, **execution_verified=false**. No execution was started for this metadata check.
- Actual temporary Firebase signup/password sign-in and `/api/auth/me` through `https://auroraomnis.pages.dev` passed; invalid token returned 401. Exact temporary Auth account deleted. Public browser demo opened its own source investigation and showed the connected runner; demo sign-out returned to sign-in. Google popup sign-in and password form interaction with an existing account remain unverified.
- Owner authorized adding faulty code and testing the newly created `aurorasoftware-labs/test` repository, initially private and subsequently made public by the owner. Added pricing.py, eight preserved test_pricing.py cases and README, pinned at 889a2e3. Real public ingestion and repair now verified. Private ingestion still requires each signed-in user's owner-scoped GitHub connection; Codex connector access is separate. The live private-repository acceptance case and GitHub draft-PR publication remain unverified; draft-PR release stays disabled.

Older entries below describe earlier stages; these activation results supersede earlier statements that nothing is publicly deployed or the runner is unprovisioned. Render Free still does not provide always-on availability.

- Latest ordinary backend suite: **81 passed, 3 optional emulator tests skipped** on Linux/Python 3.13 CI run 48302866748 (source 5451a4b). Frontend build, full API image, trusted Daytona host image and packaged SDK/controller checks pass. Existing actual Docker/HTTPS isolation checks still pass.
- Cloudflare frontend is at https://auroraomnis.pages.dev; Render API is at https://omnis-api-ydl4.onrender.com. Both direct API health and proxied health independently returned HTTP 200/status ok. The actual website Origin is accepted by the Firebase auth configuration endpoint. Real final-domain account interaction and full repair acceptance remain unverified.
- Production Daytona snapshot **omnis-docker-dec12c170851ff601806** was created successfully in eu after correcting the missing Docker CLI/buildx packages. The cloud host reported cgroup v2 and built the trusted inner image; temporary bootstrap deletion is confirmed. A metadata-only check reports the snapshot active. Actual repository execution on the resulting production snapshot remains unverified; the optional separate suite is deferred by owner request. The operator credential stays in ignored setup configuration.
- Owner reports AI keys added to Render and deployed. Their actual model access/quota is unverified. Owner requested conserving Daytona credits and proceeding directly with the production runner; the optional four-sandbox provider acceptance suite is deferred, not passed.
- Cloudflare Pages + Render instructions identify the implementation branch, proxy origin, Firebase authorized domain and backend secret-file placement. Optional bundled frontend hosting is prepared too. The full application image build passed Linux CI run 48253738131. No public deployment is claimed.
- Owner requires cloud production hosting independent of the Dell, with spending held at ₹0. Separate API/runner systemd units, HTTPS proxy configurations and backend environment templates are prepared. No always-on cloud host is provisioned. Real authenticated HTTPS dispatch, baseline/good/bad fixture execution and five actual isolation/resource probes passed Linux CI run 48254930390 on source commit 0c75a6d. This does not provision the website's worker or validate a full AI repair.
- Three real Firebase emulator integration tests and the real cloud Firebase Auth smoke passed separately.
- Firebase Auth and Mumbai Firestore configuration are deployed to omnis-asl; billing remains disabled.
- The approved omnis-worker credential is stored only in ignored backend configuration. Actual Firestore create/read/delete passed, and the running API now uses cloud Firestore. Two real cloud users passed source-indexing, preferences, export integrity and cross-owner access checks; only those temporary test users/documents were removed. Billing remains disabled.
- Docker Desktop is installed and WSL is now 3.0.5. The engine check still times out; current Docker logs report WSL_E_WSL_OPTIONAL_COMPONENT_REQUIRED. A usable engine is not yet established. No automatic restart was performed.
- No live model repair, public application deployment or final evidence-based recording has been completed. The private GitHub implementation branch is pushed and Linux CI verified actual Docker harness execution; this does not provision the web-app runner.
- Current architecture and checklist: ARCHITECTURE.md, TASKS.md and docs/FEATURE_MATRIX.md.

- Actual Firebase login and a separate signed guest demo are enabled in the local preview. The browser demo indexed real sample source, passed its consistency check as NOT_VERIFIED, downloaded a valid ZIP and returned to sign-in on logout.
- Added portable evidence verification, frozen account model choices, production startup guards and a read-only preflight. Production preflight correctly remains blocked; see docs/SETUP_AND_PRODUCTION.md.

## Historical progress notes

The earlier milestone entries below describe previous stages; the current status above supersedes their outdated scope and counts.

# OMNIS status

Updated December 9, 2026, Asia/Kolkata.

## Current phase

Day 1: full workflow implementation and integration validation in progress.

## Completed

- Read the supplied master prompt and replaced its timing with PROJECT_PLAN.md.
- Inspected workspace: existing Git repository, no commits and no application files.
- Established proposed architecture, MVP scope, delivery gates and risks.
- Built React/TypeScript/Vite/Tailwind workspace with React Flow and a locally bundled Monaco viewer.
- Built token-protected local FastAPI API, relational SQLite persistence and a single persistent-queue worker.
- Added issue intake, bounded source indexing, pinned public GitHub ingestion, cancellation, event history and evidence JSON export.
- Added typed model adapter, diagnosis/plan validation and exact-plan approval binding. These are tested using a unit-test provider double; no live model execution was performed.
- Created inspectable checkout bug fixture and test source. Fixture tests have not executed on the host.
- Added startup instructions, pinned dependency inputs/lockfiles and environment documentation.

## Observed environment

- Node: v24.19.0; npm: 11.17.0.
- Python: 3.15.0; py launcher lists only Python 3.15.
- Git available.
- Docker CLI not found on PATH; engine availability has not been verified.
- Current FastAPI 0.166.0/Pydantic 2.14.4 dependencies installed and tests passed on the existing Python 3.15 interpreter. An additional interpreter was not needed for this milestone.
- Local preview: http://127.0.0.1:5173/. Backend: http://127.0.0.1:8000/.

## Outstanding setup and work

- Functioning Docker engine and restricted runner implementation.
- Supabase development project/auth configuration.
- Model provider key/name and permitted quota for a real AI integration check.
- Patch execution, baseline/post-change test evidence, security checks, independent review and full Repair Proof engine.
- Hosting feasibility, deployment, presentation and submission assets.

## Verified features

- Frontend production build and TypeScript check passed.
- 20 backend tests passed, covering persistence, access/origin controls, state restrictions, cancellation, recovery, bounded queue, validated source citations, exact-plan approval and honest export status.
- Browser: created a real fixture investigation, indexed 3 files/5 symbols, opened actual source/test files in Monaco, checked evidence and configuration screens; no console errors observed in that session.
- Narrow-screen layout/form bounds inspected at 390px, then restored desktop viewport.
- Real GitHub ingestion and running HTTP API smoke check passed for pallets/itsdangerous, pinned to commit 672971d66a2ef9f85151e53283113f33d642dabd: 18 files indexed, 5 test files found, partial indexing explicitly reported.
- npm dependency audit reported zero known vulnerabilities after a patched DOMPurify override.

## Handoff and limitations

The earlier foundation-only description above is historical. The expanded code now implements issue normalization, diagnosis, planning, exact source/plan approval, Docker baseline execution, bounded patch generation, post-change tests, static security checks, independent fresh-context review, deterministic proof generation, HTML/JSON export, release approval, draft PR preparation, encrypted owner-scoped GitHub connections, repository/branch selection, authentication and account preferences.

No live verified repairs exist yet. Model and Docker policy tests use explicit test doubles in temporary test databases. They do not establish live AI repair quality or a working Docker engine. Working provider keys and usable hardware/container virtualization are still required.

The first running-server GitHub smoke check failed because its process lacked outbound network access. The development services were restarted with authorized network access; the same HTTP ingestion check then passed. The failed run remains in history as an honest operational record.

## Current cloud and machine setup

- Firebase project omnis-asl: web app registered; Auth and Firestore configuration deployed with owner approval.
- Actual database verified: (default), STANDARD, FIRESTORE_NATIVE, asia-south1. Firebase reports billing disabled.
- Firebase Admin/Firestore adapter and browser auth flow are implemented. No application-default/service-account credentials are configured for cloud data access yet. Local SQLite remains the running development store until runtime credentials are supplied.
- Firebase Auth and Firestore emulators are running using the existing IntelliJ JBR 21 runtime. Three real emulator integration tests passed, including cross-user denial and closed browser rules.
- Docker Desktop 4.102.0 and Docker CLI 29.10.1 are installed. Required Windows components are enabled. The engine reports no virtualization available; processor virtualization flags are unavailable while Windows reports an active hypervisor. No automatic restart performed.
- A dedicated authenticated remote Docker runner adapter/service is implemented for deployments with an isolated worker host.
- Latest checks: frontend build passed; 36 ordinary backend tests passed; 3 optional real Firebase emulator tests passed separately. New UI/browser checks and final documentation are still in progress.


## GitHub and hosting preparation

Connected the existing private aurorasoftware-labs/omnis_build_with_codex repository and based codex/omnis-platform on its initial main history, preserving working files. Added bounded source-secret scanning and CI for the frontend, backend and actual controlled Docker harness. Local source scan and 62 ordinary tests pass. Push/CI/hosting results must be recorded after the corresponding external actions, not inferred from configuration.

Owner requires acceptance against live hosted APIs and the same deployed workflow users receive. No local substitute or test double will count toward that gate. No eligible live provider access is configured. An optional Ollama installer attempt was canceled after the owner clarified this requirement; no local-model route was enabled and no model weights were downloaded.


## External verification completed

Implementation pushed to private aurorasoftware-labs/omnis_build_with_codex, branch codex/omnis-platform. Source commit d90dd75e850e35957cae414c3a8016f09f0d99fc passed GitHub CI run 48248890620: frontend build, backend Python 3.13.18 suite, source secret-pattern scan and actual Docker runner image/harness checks. Baseline and deliberately bad manual patch each failed 3 of 4 tests; manual correct patch passed 4 of 4. This is actual runner evidence, not a live AI repair or a provisioned web-app runner. See docs/CI_VERIFICATION.md.

The user confirmed no saved Firebase JSON file is available. The generated cloud key is not configured in the app. scripts/configure_firebase.py is prepared to import the approved worker JSON, verify real Firestore access with an isolated temporary document and activate cloud storage only after that check succeeds. Render has been suggested but is not yet confirmed connected. No public app deployment or paid resource activation occurred.


## Cloud runtime activated

Replacement worker JSON was supplied from the owner's Downloads directory, validated for project omnis-asl and the restricted worker account, copied into ignored .omnis storage and activated only after a real Firestore connectivity check. The API was restarted successfully. scripts/check_cloud_workspace.py then exercised two actual Firebase email/password users through the running HTTP API against Firestore. Source indexing, preferences, evidence bundle consistency and foreign-owner run/export/cancellation denial passed. Cleanup removed only its own temporary users, runs, profiles and queue records. AI and repository execution were NOT_RUN in this check. Original SQLite history remains preserved.
