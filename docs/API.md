# OMNIS API

Interactive OpenAPI documentation: `/docs`. Authentication mode is explicit: local development token, local password session, or Firebase signed ID token. Private routes enforce owner UID.

| Route | Behavior |
| --- | --- |
| GET /api/health | Service liveness, no secrets |
| GET /api/auth/config | Configured sign-in mode |
| POST /api/auth/register, /login, /logout | Local account lifecycle; Firebase accounts use the Firebase SDK |
| GET /api/auth/me | Verified current identity |
| GET /api/capabilities | Implementation/configuration and runner readiness |
| GET, POST /api/runs | Owner history and structured issue intake |
| GET /api/runs/{id} | Owner run, artifacts, events, executions and usage |
| POST /api/runs/{id}/approve | Exact plan/source approval |
| POST /api/runs/{id}/resume | Resume configuration/sandbox pause |
| POST /api/runs/{id}/cancel | Cancel and discard stale stage output |
| GET /api/runs/{id}/evidence | JSON proof/evidence export |
| GET /api/runs/{id}/proof.html | Escaped HTML report with restrictive CSP |
| GET /api/runs/{id}/patch.diff | Actual validated unified diff |
| GET /api/runs/{id}/release-preview | Concrete proposed release metadata |
| POST /api/runs/{id}/release | Exact proof-hash approval for download preparation or draft GitHub PR |
| GET, POST, DELETE /api/github/connection | Owner-scoped encrypted connection lifecycle |
| GET /api/github/repositories, /branches | Accessible repository/branch discovery |
| GET, PUT /api/preferences | Owner preferences |
| GET /api/usage | Recorded provider usage; unknown cost remains unknown |

Input sizes, state transitions, path scope, response bounds, request rate and approval hashes are checked by conventional code. Model output has no authority to execute a command or transition a workflow. Repository tests run only through the configured isolated runner.

Release requires VERIFIED or VERIFIED_WITH_WARNINGS evidence, an awaiting-release state, the current proof hash and a distinct owner action. GitHub external release also has a backend configuration switch. A failure after branch creation records the branch artifact for inspection; side effects are not silently retried. No merge or deployment route exists.


## Additional access and evidence endpoints

- `POST /api/auth/demo`: create a signed guest session and queue its real bundled sample. No account credential is required; the auth rate limit applies. Guest AI is disabled by default.
- `POST /api/auth/logout-demo`: clear only the guest cookie after normal sign-in. Normal logout clears both cookie types.
- `GET /api/model-options`: authenticated, non-secret provider/model catalog. Keys are never returned.
- `PUT /api/preferences`: merges supplied known fields, including validated model_routing choices; changing notification preferences preserves model choices. Guests cannot save model routing.
- `GET /api/runs/{id}/integrity`: owner-scoped evidence consistency and deterministic status recheck; no repository execution.
- `GET /api/runs/{id}/bundle.zip`: owner-scoped portable export with captured source, evidence, patch if available, checksums and offline verifier. Treat private source exports as private.

Saved account model choices are captured as non-secret model_routing evidence for the investigation. Later preference edits cannot change an existing snapshot. The guest cookie never substitutes for an explicitly invalid Authorization identity.
