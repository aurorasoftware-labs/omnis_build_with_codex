# December 10 architecture additions

Account model configuration is scoped before worker/provider construction and reloaded for each model stage. Owner-bound encrypted AI keys are held in private profile preferences and excluded from API/export responses. The fixed live guest checkout route alone can use the selected backend credential. Profile fields remain authenticated-owner data in the existing Mumbai Firestore database.

Recursive source inspection is language-agnostic text ingestion with deterministic Python, JS/TS import and Markdown link checks. It records up to 120 eligible files/1 MB independently of the bounded 24-file repair snapshot. AI context stays at 12 files/90 KB; coverage limits are explicit. This is not a claim to examine every source file in a large repository.

A separate polyglot Docker image adds installed compiler/test tools for the requested languages. Runtime source remains read-only; compilation uses an isolated temporary build mount, no host subprocess fallback. Package resolution is offline. Python-only installations remain valid but do not advertise polyglot execution. A changed trusted manifest requires a new cloud snapshot before activation. Actual image acceptance/activation status is in PROJECT_STATUS.md.

The previous “no automatic merge” statement below is superseded by explicit per-run optional publication policy: after verified proof, create a PR and, when separately opted in, attempt a protected/rule-aware non-force update to the exact verified commit. No hosting deployment API is invoked by repair publication.

# OMNIS architecture

The public recording is a static allowlisted excerpt of the verified December 9 proof. Live demo admission issues a signed, reserved guest identity after a persistent Firestore or SQLite quota reservation. New live runs use the bundled six-module invoice fixture through the existing approval and isolation workflow. The source artifact records its content hash. The previously accepted fixed demos remain recognized for in-flight runs, and dedicated demo model routing is confined to exact demo requests during the configured expiry window.

The verification dashboard, recovery panel and source-to-diff navigation use existing artifacts. History reads recorded proof status on demand through a SQLite projection or a Firestore batch. The owner-only compact HTML export recomputes evidence status and includes captured source and raw logs only when selected. The API-only SQLite publication extension leaves the trusted runner inputs at the deployed manifest.

Current deployment evidence: Cloudflare Pages proxies the free Render service. The December 10 release was confirmed on main at 95164d0. Firebase password identity through that origin passed. Actual run 5a232125 used Groq with fresh review and two disposable Daytona hosts: baseline four failures/eight tests, repaired eight passes, both deletions confirmed, proof VERIFIED and offline integrity valid. Trusted Docker startup is explicitly guarded before source upload because a restored host may lack a ready daemon. Earlier unprovisioned/not-published statements below are historical. Auto-deploy and Blueprint auto-sync are off for controlled releases; no always-on guarantee is established by the free service. Gemini 3.8 is configured but live output failed; use the verified Groq route by default.

The implemented system is a React/TypeScript/Vite frontend and a FastAPI modular backend. PROJECT_PLAN.md defines the six-day schedule; PROJECT_STATUS.md and docs/FEATURE_MATRIX.md distinguish implementation from live verification.

## Identity and persistence

Firebase replaces Supabase by owner request. Firebase Auth provides email/password and Google sign-in. The backend verifies signed ID tokens and authorizes each run against its owner. Browser Firestore access is denied by deployed rules; the backend uses a restricted runtime identity. Firestore Standard is provisioned in Mumbai (asia-south1), with billing disabled.

Two persistence adapters implement the workflow: relational SQLite for local development and Firestore for cloud use. Runs, events, artifacts, approvals, stage executions, usage, preferences and encrypted repository credentials are stored separately. Firestore transitions and approval claims use transactions. SQLite uses relational constraints and append-only triggers. The local development process now uses cloud Firestore with the approved restricted worker credential; the original SQLite history is preserved. Real cloud owner isolation and source exports were checked through the running API.

Local token mode and optional password accounts support development. Public deployment uses Firebase identity. API ownership checks remain mandatory because privileged server credentials bypass browser database rules.

## Workflow

A single persistent worker performs repository analysis, issue normalization, diagnosis, repair planning, exact-plan approval, sandbox initialization, baseline tests, repair generation, repaired tests, scoped security analysis, independent review, proof generation and release preparation. Stages record actual output or failure. Missing model access or runner readiness pauses explicitly. Interrupted active stages fail conservatively on restart rather than replaying external side effects.

GitHub ingestion pins content to a commit, verifies blob hashes and bounds file count and size. Static Python analysis extracts symbols, imports, tests, framework metadata and a source dependency graph without importing or executing repository code. Targeted context retrieval is bounded. Partial indexing is reported.

Gemini, Groq, OpenRouter and a compatible adapter produce schema-validated outputs with bounded context, retries and usage records. The reviewer receives a fresh context containing the issue, source, patch and execution evidence without repair reasoning. The recorded Groq repair exercised diagnosis, planning, repair and review. Gemini and OpenRouter still need complete live acceptance.

## Isolation and patching

Repository tests execute only in a dedicated Docker runner, locally or through an authenticated HTTPS service. Containers have no network, dropped capabilities, a nonroot identity, read-only source, bounded temporary storage, resource/output limits and timeouts. The API never executes ingested source on its host. No secrets or Docker socket enter repair containers. Python/pytest is the demonstrated full repair profile. The deployed polyglot image contains additional fixture-checked profiles documented in the README.

Changes must match approved paths and source hashes. Full replacements are bounded, original tests and configuration are protected, and the diff is bound to source and patch hashes. Baseline and repaired executions record commands, counts, outputs, exit codes, timestamps and snapshot hashes. Actual container execution and TLS-validated RemoteRunner dispatch pass Linux CI with manually authored good/bad patches. Public execution uses a disposable Daytona host with restricted inner Docker. Local Windows server operation is unconfirmed.

## Evidence and release

Deterministic policy derives status from matching approval, source, patch, execution, security and independent-review evidence. Missing, mismatched, failed or inadequate evidence cannot become VERIFIED. Security checks inspect changed-source patterns; dependency vulnerability scanning and a comprehensive audit are not claimed.

Artifacts and events have SHA-256 integrity metadata and a chained audit history. JSON and escaped HTML exports include evidence and limitations. Hashes establish integrity, not authorship or correctness; application append-only guards are not administrator-proof storage.

Release approval binds to a specific proof. Download preparation and optional owner-approved GitHub branch/commit/draft PR creation are implemented. Optional automatic draft PR and verified fast-forward require consent recorded atomically with approval. At release the worker requires that approval's matching policy hash. Earlier approvals without the hash use manual release.

## Frontend and deployment

The frontend renders actual backend events, source/import graphs, citations, plans, Monaco diffs, test/security/review results, proof exports, usage and preferences. Authenticated downloads keep tokens out of URLs. Conditional run reads reduce repeated artifact transfers. Investigation switches abort stale detail requests and session changes invalidate the browser's detail cache. Source search runs against the captured repair snapshot in the browser.

Prepared deployment uses Cloudflare Pages with a same-origin API proxy, a Render API and a separate Docker runner host. The public release uses Cloudflare Pages, Render and Daytona. Single-worker operation is required until distributed leasing is implemented. Secrets stay in ignored local files or backend deployment secrets.

The API Docker image additionally bundles the compiled frontend for an optional single-Render deployment. Static serving is restricted to the build directory, mounted after API routes; missing API routes remain errors. The Cloudflare + Render topology remains the owner's selected hosting route. Render platform hostname metadata can establish the initial exact self-origin; the final Cloudflare origin must be explicitly configured.

The owner subsequently requires production hosting independent of the Dell at ₹0 spending. Render Free is preview-only. Provider-independent systemd services and Caddy HTTPS configurations are supplied for an always-on API host and a separate isolated runner host; no such cloud machines are currently provisioned. The API never joins the Docker group. The worker holds only its dedicated bearer token, not cloud database/model/GitHub credentials. Remote runner behavior and container controls are checked on actual Linux Docker in CI; production host installation, final-domain acceptance and operations remain separate gates.

An optional Daytona adapter creates a private disposable cloud host from a version-matched trusted snapshot. The snapshot contains Docker and the reviewed controller; submitted source is uploaded only as bounded JSON and runs in inner Docker with the existing restrictions. Provider secrets remain on the API. Each execution requests an outer network block, empty environment/secrets, auto-stop/deletion and a hard TTL; reports are accepted only after confirmed deletion. Bootstrap uploads an explicit trusted-file whitelist, builds the inner image before any user source exists, then captures the reusable snapshot. Provider lifecycle policy tests use isolated doubles. Actual nested Docker and confirmed cleanup are recorded for the earlier Python repair. Fresh execution after restoring the final polyglot snapshot remains open. Daytona credits are finite and do not make Render's API always-on.
