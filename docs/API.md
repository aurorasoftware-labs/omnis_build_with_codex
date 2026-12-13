# OMNIS API

Interactive OpenAPI documentation: `/docs`. Authentication mode is explicit: local development token, local password session, or Firebase signed ID token. Private routes enforce owner UID.

| Route | Behavior |
| --- | --- |
| GET /api/health | Service liveness, no secrets |
| GET /api/auth/config | Configured sign-in mode |
| POST /api/auth/register, /login, /logout | Local account lifecycle; Firebase accounts use the Firebase SDK |
| GET /api/auth/me | Verified current identity |
| GET /api/capabilities | Implementation/configuration and runner readiness |
| GET, POST /api/runs | Owner history and structured issue intake. GET optionally accepts `include_proof=true` to include stored proof status or null. |
| GET /api/runs/{id} | Owner run, artifacts, events, executions and usage |
| POST /api/runs/{id}/approve | Exact plan/source approval; optional publication_mode manual, draft_pr or merge |
| POST /api/runs/{id}/resume | Resume configuration/sandbox pause |
| POST /api/runs/{id}/cancel | Cancel and discard stale stage output |
| GET /api/runs/{id}/evidence | JSON proof/evidence export |
| GET /api/runs/{id}/proof.html | Escaped HTML report with restrictive CSP |
| GET /api/runs/{id}/summary.html | Owner download with pinned revision, execution counts, independent review decision and recomputed proof status. Optional `include_source` and `include_logs` flags default to false. |
| GET /api/runs/{id}/patch.diff | Actual validated unified diff |
| GET /api/runs/{id}/release-preview | Concrete proposed release metadata |
| POST /api/runs/{id}/release | Exact proof-hash approval for download, draft PR or verified fast-forward publication |
| GET, POST, DELETE /api/github/connection | Owner-scoped encrypted connection lifecycle |
| GET /api/github/repositories, /branches | Accessible repository/branch discovery |
| GET, PUT /api/preferences | Owner preferences |
| GET, PUT /api/profile | Private full_name, organization_name, optional role; email comes from authenticated identity |
| GET /api/usage | Recorded provider usage; unknown cost remains unknown |

Input sizes, state transitions, path scope, response bounds, request rate and approval hashes are checked by conventional code. Model output has no authority to execute a command or transition a workflow. Repository tests run only through the configured isolated runner.

Release requires recomputed verified evidence, an awaiting-release state and the current proof hash. A user can explicitly pre-authorise publication at plan approval, tied to that owner/repository/base/source/plan. The backend commits the approval and policy in one transaction and records the policy hash in the approval. Legacy approvals without this binding use manual release. GitHub publication also requires the operator switch and the user's own GitHub connection. Automatic merging accepts only VERIFIED without warnings, checks branch freshness and GitHub readiness, refuses protected/ruleset branches and uses a non-force fast-forward of the exact tested child commit. Failures preserve branch/PR artifacts; side effects are not blindly replayed. No hosting-deployment API is called. Repository workflows may react to an updated branch. Cancellation is blocked once release preparation starts.


## Additional access and evidence endpoints

- `POST /api/auth/demo`: create a signed guest session and queue its real bundled sample. No account credential is required; the auth rate limit applies. Guest AI is disabled by default.
- `POST /api/auth/demo?live=true`: reserve one shared slot for the bundled invoice demo. Each model stage tries the configured providers in the order returned by `GET /api/auth/config` in `demo_live_fallback_order`. A legacy explicit `provider` query still creates a single-provider session. Guests can approve isolated execution and prepare a downloadable release.
- If Turnstile is configured, `GET /api/auth/config` includes `demo_turnstile_site_key` and live guest admission requires a JSON body with `turnstile_token`. The API validates the action and hostname before admitting the guest and consumes the challenge with the quota reservation.
- `GET /api/demo/quota` and `POST /api/demo/quota/reset`: signed-in owner-only controls, configured by `OMNIS_PUBLIC_DEMO_ADMIN_UID`. Reset requires the previously read `expected_used` value and returns 409 if the counter changed. Guests and other signed-in accounts cannot operate these routes.
- `POST /api/auth/logout-demo`: clear only the guest cookie after normal sign-in. Normal logout clears both cookie types.
- `GET /api/model-options`: authenticated, non-secret provider/model catalog. Keys are never returned.
- `PUT /api/preferences`: merges supplied known fields, including validated model_routing choices; changing notification preferences preserves model choices. Guests cannot save model routing.
- `GET /api/runs/{id}/integrity`: owner-scoped evidence consistency and deterministic status recheck; no repository execution.
- `GET /api/runs/{id}/bundle.zip`: owner-scoped portable export with captured source, evidence, patch if available, checksums and offline verifier. Treat private source exports as private.

Saved account model choices are captured as non-secret model_routing evidence for the investigation. Later preference edits cannot change an existing snapshot. The guest cookie never substitutes for an explicitly invalid Authorization identity.

Account AI credentials: authenticated `GET /api/model-keys` returns provider presence only; `PUT /api/model-keys/{gemini|groq|openrouter}` accepts `{key}` and returns presence; `DELETE` removes the account provider key. Guests cannot save keys. No key or ciphertext is returned by preferences. `POST /api/runs` accepts `inspection_mode: automatic|issue` (default issue); the UI supplies a generic discovery brief for automatic mode. `automatic_inspection` records recursive static findings/coverage separately from executed tests. `/api/capabilities.execution_profiles` reflects the configured image, not proof that a particular repository has executed.
