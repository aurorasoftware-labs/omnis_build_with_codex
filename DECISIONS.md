## January 2, 2027 — Maintenance sessions

Continue using the central ASL public maintenance service for website availability only. Null end means until further notice. Each active session has a fresh feed; only current session entries are served. Public feeds are read through the same-origin edge endpoint, with escaped text and no application credentials. The central database removes feeds on manual shutdown and purges timed expiry within ten seconds. Keep OMNIS application storage and backend operation unchanged.

## December 19 — Central maintenance control

Use the existing Aurora Software Labs admin and Supabase project only for public website maintenance configuration, with admin-only writes. Keep OMNIS application records, authentication and execution on their existing Firebase/Render architecture. Gate all Pages navigation and same-origin API requests at the edge, return no-store 503 plus Retry-After, and poll a same-origin status endpoint for already-open pages. No backend credentials enter the frontend.

# OMNIS decisions

## December 13 - Batch fallback for the public invoice repair

Keep one compact repair request as the first path through the configured provider chain. After the chain is exhausted, allow smaller approved invoice batches for request size or unusable output. Validate each batch against its own approved source paths and combine successful edits before running the normal tests and proof workflow. Rate limiting alone does not trigger the batch fallback.

## December 13 - Public demo patch output

Request exact before/after source excerpts for automatic public demo repairs. Validate unique, non-overlapping edits against the approved original snapshot and fall back if validation fails. Assemble replacements for the existing patch, isolated test and proof workflow. Keep full test evidence in storage and send brief excerpts to the demo models.

## December 13 - Public demo human check

Validate Turnstile on the server for public live demo admission. Bind the result to the live-demo action and an allowed frontend hostname. Store an expiring challenge digest with the same quota transaction so concurrent validations cannot reserve extra slots. Enable the integration through the public site key and server-only secret key.

## December 13 - Automatic public-demo model routing

Try Groq, OpenRouter, Cloudflare Workers AI and Gemini in order for each model stage of the fixed public fixture. Skip missing credentials, use one attempt per provider, validate responses before acceptance and record the actual provider. Keep existing explicit-provider sessions and signed-in account routing compatible. Keep Workers AI credentials in server runtime settings outside trusted runner inputs.

## December 13 - Startup feature slideshow

Render the slideshow from the initial page HTML so it is available while JavaScript and the authentication API load. Use the existing sign-in bootstrap as the handoff condition and respect reduced-motion preferences.

## December 12 - Public demo fixture and capacity

Ship the live invoice fixture with the application so each guest starts from the same six defects, without waiting for a separate repository publication. Capture its content hash for proof and retain exact matching for the older fixed GitHub requests. Configure a single authenticated owner UID for resetting the shared admission count. Apply the reset atomically to the expected count and retain investigation history.

## December 12 — Approval transaction and source exploration

Store optional automatic publication consent in the same transaction as the accepted repair approval. Persist its hash on the approval and require that binding for automatic dispatch, so a failed or competing approval cannot leave usable publication consent. Older approvals without the binding retain manual release.

Search already-captured repair snapshots in the browser, with no new backend query or provider call. Cap the result list at 50 and link automatic findings when the file is available in the captured editor snapshot. Present runner metadata as availability and use individual run evidence for execution claims.

## December 9 — first verified production repair

Record actual production run 5a232125 as VERIFIED within the eight preserved Python tests and scoped checks. Do not erase the earlier failed Gemini/cloud-startup attempts. The source remained at the owner's public test repo commit 889a2e3; only a private repaired snapshot changed. Both job hosts were deleted before their evidence was accepted. Use Groq as the production default because its live issue/diagnosis/plan/repair/fresh-review route actually succeeded. Retain the requested Gemini 3.8 model setting without claiming its failed live request worked. Keep GitHub publication disabled pending separate exact-proof release approval; test execution authorization does not authorize publishing the repair. Preserve the dedicated check account/session only in ignored local runtime state while evidence is reviewed.

## December 9 — owner-approved production activation

Real cloud execution exposed a cold-daemon readiness failure despite an active snapshot. Start Docker through a constant trusted infrastructure command after manifest verification and before any source upload; reuse the existing inner Docker restrictions and readiness loop. Do not run repository code on the API or Dell. Emit only fixed stage and exception-type labels on runner failures, never provider response bodies. Worker now preserves these safe RunnerUnavailable messages instead of replacing them with an unhelpful generic error. Adapter/worker changes do not alter trusted snapshot whitelist inputs; no snapshot rebuild is required. Actual diagnostic baseline is evidence about infrastructure only and must never be written into the failed run as if its stage succeeded.

The owner explicitly requested merging the prepared runner changes into main, configuring Daytona on Render and deploying, then validating login and one real repository repair. Use the confirmed Aurora Software Labs workspace and existing omnis-api service, preserving its free plan, secrets and Firestore credential file. Merge commit d3bbd78 is on both main and codex/omnis-platform. Temporarily pause Blueprint auto-sync and save the four non-secret runner fields without deploying; the owner supplies the runtime key directly. The reviewed Blueprint plan changes only the service source branch to main, and its approval triggers exactly one deploy. Deploy dep-dccord8n74is7388r9s0 reached live. Keep automatic deployment off until a deliberate release decision.

Public password identity and runner metadata checks use no model requests or repository executions. The owner is creating the actual demo repository; do not substitute a fixture or claim a completed repair. Google popup authentication, actual provider quota, production execution and GitHub draft-PR publication remain separate unverified gates. No paid plan, card, top-up or billing activation was made.

## 2026-12-09 — deadline supersedes original roadmap

Build December 9–14; submit December 15. PROJECT_PLAN.md is authoritative. Original 30-day production scope becomes a longer-term vision.

## 2026-12-09 — narrow complete workflow

Initially support small Python/pytest repositories. Keep ten stage responsibilities inside a modular monolith. Avoid ten separate services. Preserve isolation, actual verification, independent review and proof export.

## 2026-12-09 — retain baseline stack

Use the prompt's React/Vite frontend, FastAPI backend and Supabase persistence/auth. No package installation or cloud setup has occurred. Verify versions and compatibility during scaffolding.

Update: frontend/backend dependencies are now installed and locked. Cloud setup has not occurred.

## 2026-12-09 — deterministic tools where possible

Use conventional code for indexing, state transitions, commands, evidence and hashes. Model calls must produce validated outputs. A distinct reviewer context provides logical independence without requiring a second paid provider.

## 2026-12-09 — isolate execution from API hosting

Docker execution belongs behind a runner boundary. Verify local and deployed capabilities before choosing a runner host. No host-subprocess fallback for untrusted repository execution.

## 2026-12-09 — use installed Python after compatibility checks

Current FastAPI/Pydantic packages support the installed Python 3.15 interpreter. Dependency installation and all 20 backend tests passed. Keep this workspace's existing interpreter instead of installing another Python version solely based on the initial assumption. Keep dependency versions pinned and retest runner compatibility separately.

## 2026-12-09 — explicit SQLite development persistence

Use the standard-library SQLite store to deliver a runnable local investigation workflow while Supabase credentials/project access are not configured. Maintain relational runs, events, artifacts, approvals and usage. This is a documented development adapter, not completion of PostgreSQL migrations, Supabase Auth or RLS. Do not expose the local single-operator service as a hosted application. Production persistence/auth remains required.

## 2026-12-09 — current pipeline is read only

Repository analysis reads source via AST and bounded GitHub API ingestion pinned to a commit. It never runs repository imports, installs, tests or commands. Missing model settings pause honestly. Approved plans stop at a runner-unavailable boundary until isolation is implemented.

## 2026-12-09 — patch DOMPurify dependency

Monaco 0.58.0 pins an advisory-affected DOMPurify release. Override to 3.5.1, retain the lockfile, and verify npm audit, production build and the actual source viewer. npm then reported zero known vulnerabilities. This is dependency checking, not a comprehensive security audit.


## 2026-12-09 — owner requested Firebase and full workflow

Firebase replaces the initial Supabase choice. Firestore Standard in asia-south1 and Firebase Auth were provisioned with explicit approval; billing remains disabled. SQLite remains the local adapter. Backend ownership checks apply to both stores; browser Firestore rules deny direct access. No Supabase integration is required for this implementation.

The original foundation-only pipeline and feature deferrals are superseded. All supported stages, repair restrictions, verification, review, proof and approval-gated release preparation are implemented. Live model/container evidence remains a separate acceptance requirement.

## 2026-12-09 — restricted runtime identity

Prepare a dedicated omnis-worker service account with Cloud Datastore User rather than project administration roles. Creating/granting that access and generating a JSON key awaits the specific access approval. Store any approved key only in the ignored .omnis directory or backend deployment secrets. Never reuse CLI refresh tokens, expose secrets in frontend variables or log private key material.

## 2026-12-09 — preserve administrator and restart control

The WSL updater launch was canceled at the administrator prompt. Do not silently retry that canceled action or restart the computer. Docker execution remains blocked until the platform prerequisite is resolved or a dedicated remote runner is provided.


## 2026-12-09 — separate real login and guest exploration

The owner requested both account login and demo access. Enable actual Firebase sign-in in local development while retaining SQLite until cloud runtime credentials are approved. Guest sessions use signed, expiring HttpOnly/SameSite cookies and unique demo owners. They queue real fixture indexing, enforce a three-investigation limit, and cannot connect GitHub credentials or publish changes. Guest model calls are disabled by default. Existing account data is never shared or copied into a demo.

## 2026-12-09 — portable evidence and frozen model choices

Add an owner-scoped proof ZIP and portable standard-library verifier that never executes repository source. Share deterministic verification policy between the server and offline tool. Check export/artifact/source/patch hashes, proof manifests, event-chain prefixes, identities and claimed status. Internal consistency is not a signature or live rerun.

Account model/provider selections are constrained to the server catalog, stored without keys and pinned per investigation. Partial preference updates preserve unrelated choices. Explicit named selections do not silently fall back to a legacy provider key.

## 2026-12-09 — public startup gates and hosting distinction

Reject production-mode startup with local identity/storage, insecure cookies, non-HTTPS origins, wildcard hosts, missing backend secrets or emulator configuration. Add a read-only configuration/evidence preflight. Its output is not production certification. Render's free blueprint remains preview-only; an always-on API and dedicated runner require separate deployment and cost approval.


## 2026-12-09 — publish reviewed source while live gates remain explicit

The owner authorized GitHub push and hosting preparation. Use the existing private omnis_build_with_codex repository, preserve its initial history, and publish the implementation on codex/omnis-platform. Do not rewrite main or expose runtime secrets. CI should run the actual controlled Docker harness independently of the unresolved Windows engine. A configured workflow is not a passed test.

The owner explicitly requires live hosted-API acceptance matching the user deployment. A local inference substitute is not part of that acceptance. Provider access must comply with the chosen service's eligibility and usage terms; no restricted-account access or paid activation is assumed.


## 2026-12-09 — activate cloud storage after actual credential validation

The owner supplied the locally saved replacement worker JSON. Keep it ignored and backend-only, preserve original SQLite data, and activate cloud storage only after an actual temporary-document create/read/delete check. The running API's two-user cloud smoke check passes. Existing application/user data is not used as disposable test data, and model or repository execution is excluded from this storage acceptance check.

## 2026-12-09 — Cloudflare + Render hosting preparation

The owner selected Cloudflare + Render. Preserve the Pages same-origin API proxy and document exact branch, origins, backend secret storage and Firebase domain setup. Bundle the frontend in the Render image as an optional fallback; expose only the compiled build, after API routes. Derive a self-origin only from validated Render platform metadata when no explicit origin is configured. Automatic deploys remain disabled and the Free service is preview-only; a separate Docker runner and actual deployed acceptance remain required.

## 2026-12-09 — independent cloud production hosts, zero spending

The owner requires hosting independent of the Dell and keeps spending at ₹0. Prepare separate always-on API and dedicated Docker worker installation units without provisioning or implying free guaranteed cloud capacity. Keep the API free of Docker permissions and the runner free of model/Firebase/GitHub credentials. Test real HTTPS dispatch and actual container restrictions on Linux CI. The Windows engine remains unresponsive. Deployment requires real host capacity and final-domain operational acceptance; no 100% reliability promise is made.

Runner HTTP authorization now requires an exact bearer header. Invalid snapshots are rejected before execution, errors report bounded 503/504/422 responses, and reports cannot be cached. Explicitly set nested snapshot directory permissions because the service's private umask otherwise blocks the nonroot container. Production startup rejects unchanged deployment placeholders.

## 2026-12-09 — disposable Daytona Docker hosts

The owner reached Daytona without a card and supplied wallet/limits screenshots: $100 free balance, $0 paid balance, no card, zero current resource use in eu. The advertised extra $100 requires a card; do not treat $200 as granted. Keep ₹0 spending and no top-ups/upgrades. The provider-account operator must meet Daytona's age/contract requirements and retain control of provider credentials.

Use Daytona as a disposable outer Docker host, preserving the existing inner-container execution policy. Do not substitute direct process execution for Docker restrictions. Bootstrap builds only reviewed inputs from an explicit whitelist before any ingested source exists; it then captures a version-hashed snapshot. Runtime blocks outer network, uploads bounded JSON after a manifest check and requests ephemeral lifecycle/TTL. Accept evidence only after confirmed deletion and matching source/image/limits. Failures are conservative, sanitized and never fall back to host execution. SDK telemetry is explicitly disabled. Missing credentials and actual provider acceptance remain blockers; policy doubles are not cloud execution.

An adult operator must review and explicitly run the free-credit provisioning/acceptance commands. Staging and ordinary unit tests make no provider requests. Existing dedicated HTTPS/Docker paths remain available. Render Free uptime is unchanged by this integration.

## 2026-12-09 — fix production bootstrap packaging, conserve credits

Actual provider setup exposed a missing Docker client package that import-only CI did not catch. Correct the explicit Debian package list and require build-time binary checks before another cloud attempt. Record only sanitized provisioning stages and cleanup status, never provider keys. The user requested the actual production runner with no separate acceptance sandboxes; preserve that instruction while continuing required bootstrap readiness checks and labeling skipped live isolation acceptance unverified.

## 2026-12-09 — production snapshot and Render wiring

Use the actual clean captured Daytona snapshot omnis-docker-dec12c170851ff601806. Keep the non-secret backend selection, region, snapshot and existing Cloudflare origin in render.yaml as durable configuration; the provider key stays in Render secrets and is never committed. Existing Blueprint syncs do not prompt for newly introduced sync:false secrets, so configure that key through an authenticated supported path. Preserve unrelated model, Firebase and signing settings. Provider metadata readiness does not imply actual repair execution or production reliability. User requested production-first wiring followed by an actual selected repository, without further separate provider test suites.

The production service branch in the Blueprint is main, matching the owner's explicit branch choice. The implementation must be merged from codex/omnis-platform into main before deploying that branch; current main is behind the runner implementation. Keep this prerequisite explicit instead of enabling environment flags against old application code.

## December 10 — account keys, source discovery and language execution

The owner requested bring-your-own model credentials: encrypt one owner-bound envelope in private profile preferences and filter private fields from API preferences. Clear all operator/legacy keys before selecting account models, including reviewer calls; reload keys at every stage. Fixed Gemini/Groq/OpenRouter destinations prevent a user-supplied credential endpoint. Saving a key does not invoke the provider or prove quota.

Automatic repository inspection accepts bounded UTF-8 source recursively, records concrete static findings with confidence and coverage, and feeds relevant captured source to diagnosis. Unresolved third-party imports and arbitrary semantic correctness are not asserted. Broad source review and executed verification are separate capabilities.

The owner additionally requested common-language execution including Flutter and R. Add a separate trusted polyglot image, larger bounded in-container resources and fixed compiler/test drivers; retain the original lightweight Python image and its historical evidence. No automatic dependency network access, arbitrary build hooks, signing or mobile-device provisioning. Actual toolchain acceptance must precede production activation. HTML/CSS static validation cannot create executed behavior-test counts.

Automatic publication remains per-run opt-in, bound to owner/repository/base/source/plan. A clean verified proof and GitHub branch/check conditions gate a non-force fast-forward. A failed or blocked external write is recorded rather than silently retried.

## Owner deferred Flutter — December 10

After public-package setup and runtime cache issues, the owner asked to leave Flutter out. Remove Flutter/Dart tools and advertised execution profiles from this release, stop and delete its exact active build host, and retain only the requested remaining compiler/test profiles. Keep source text/syntax highlighting available without claiming Flutter execution. Finish and push main rather than continuing Flutter setup.

## Release evidence and remaining acceptance — December 10

Publish only the confirmed scope: main 95164d0, live Render deployment, green CI, actual non-Flutter fixture execution and actual public account/Firestore isolation. Treat compiler fixture acceptance separately from autonomous repair and final restored-snapshot execution. Automatic approval review reached its usage limit before the restored-runner check could execute; do not bypass that check or turn the absence of evidence into a production-readiness claim. The owner requested a copy-ready evidence pack in chat. These local documentation updates record final evidence; they do not alter the deployed application source.

## December 12 — Workbench and runner compatibility

Use recorded artifacts for user-facing summaries and keep sensitive source and logs opt-in. Use an API-only SQLite adapter for publication approvals to preserve the configured trusted runner manifest and avoid new cloud runner provisioning.

## December 12 — Public submission demo

Allow public access without an account or invitation. The recorded walkthrough publishes a limited excerpt of the verified Python run. Live access uses one fixed guest investigation and a shared persistent quota. A reserved slot counts even if a later stage fails. The owner selected five slots with no expiry, reuse of the existing Render credentials, and a WhatsApp request link after exhaustion. Plan approval still gates test execution.

Offer Groq, Gemini and OpenRouter when their existing Render credentials are configured. Bind the selection to the signed guest identity and the recorded model routing. All three draws use the same five-slot quota. Use Groq as the default.

Use the existing public defective invoice repository at its verified commit for new live demos. Existing bundled demo sessions can still finish. Follow meaningful workflow stages automatically for live guests, preserving explicit plan approval and manual navigation. The guest release exports evidence and the patch without pushing repository changes.

Use a separate branch for the multi-file invoice fixture. Keep the previous pinned revision available for existing sessions. Quota resets require the configured signed-in owner UID and compare the displayed counter within the storage transaction.
