# Persistence and ownership

Registration profile data is stored privately at `profiles/{uid}` under `preferences.profile`: full_name, organization_name, optional role, the authenticated email and updated_at. Theme (`light`, `dark`, `system`), notifications and model choices remain separate preference fields. The API derives UID/email from authentication; submitted profile fields cannot change account identity. Organisation names are profile labels, not shared team membership or cross-user access grants. Browser Firestore CRUD remains denied. No new database, rules deployment or billing change is needed.

Firebase replaces Supabase by owner request. The selected cloud database is Firestore Standard `(default)` in Mumbai. Standard/default was chosen to preserve the unbilled Spark setup and because this implementation needs ordinary documents/transactions rather than Enterprise pipeline queries.

## Firestore collections

- `runs/{uuid}`: owner UID, source identity, issue fields, state, timestamps, schema version, audit head/count.
- `runs/{uuid}/events/{sequence}`: append-only workflow events and hash-chain links.
- `runs/{uuid}/artifacts/{kind}`: separate bounded evidence documents with SHA-256 and timestamps.
- `runs/{uuid}/agents/{uuid}`: stage status, prompt version, start/end and failure information.
- `runs/{uuid}/usage/{uuid}`: provider/model tokens and reported monetary cost where known.
- `runs/{uuid}/approvals/{repair|release}`: exact plan/source or proof/action approval. An automatic publication policy is created with repair approval in the same transaction, and the repair document binds the policy's hash.
- `profiles/{uid}`: account preferences.
- `profiles/{uid}/credentials/github`: encrypted repository credential, backend only.
- `owner_queues/{uid}`: transactionally guarded active-work quota.

Runs, events, approvals, executions and evidence are distinct documents rather than one opaque application-state blob. Artifacts are capped below the Firestore document limit; large evidence fields are excluded from indexes.

All direct client reads/writes are denied by the deployed rules. The trusted backend uses runtime credentials and must enforce owner UID checks, because Admin SDK access bypasses rules. Every run/evidence/export/cancel/approve/release API checks ownership. Never substitute the server's GitHub token for another user's repository connection.

## Local SQLite adapter

`.omnis/workspace.sqlite3` supports local single-operator or password-account development. Tables include runs, workflow_events, artifacts, approvals, release_approvals, agent_executions, model_usage, integrations, preferences, accounts and sessions. Startup performs additive migrations and preserves existing records. The nullable approval publication-policy hash requires no data backfill. Missing hashes preserve manual release. Audit events and artifacts have update/delete guards; a database administrator can still bypass these protections, so no administrator-proof immutability claim is made.

Password accounts use salted scrypt hashes; sessions store only random-token hashes and use HttpOnly/SameSite cookies. Production hosting should use Firebase ID tokens and backend credentials, or a properly configured same-origin secure account deployment.

## Runtime configuration

Set `OMNIS_AUTH_MODE=firebase`, `OMNIS_STORAGE_BACKEND=firestore`, `OMNIS_FIREBASE_PROJECT_ID=omnis-asl`, and a backend-only `OMNIS_FIREBASE_CREDENTIALS` path or application-default credentials. Keep credential files inside `.omnis/` or in deployment secret storage. `OMNIS_CREDENTIAL_KEY` is a separate stable encryption secret for stored GitHub access tokens.

Firebase Auth public-key verification can identify users without an Admin private key; optional revoked-token checking requires Admin credentials. Signature/issuer/audience/expiry/authentication-time checks remain mandatory. Firestore data access requires actual runtime credentials. Local emulators are accepted only through explicit development settings and loopback endpoints.

Per-account AI keys: `profiles/{uid}.preferences._model_credentials` is an encrypted owner-bound envelope (Gemini/Groq/OpenRouter). The browser has no Firestore CRUD access; authenticated backend key routes return configured booleans only. Preference APIs omit underscore-prefixed private fields. No model or runner artifact contains that envelope. The server stable credential secret remains in deployment secrets.
