# OMNIS — evidence-driven software repair

OMNIS reads a GitHub repository recursively, discovers supported source issues or investigates a supplied bug, proposes a source-backed plan, obtains approval, generates a patch, executes preserved tests in isolation, requests a fresh-context review and exports an inspectable Repair Proof.

Source investigation accepts bounded UTF-8 text across languages. The original production-verified execution profile is Python/pytest. A separate polyglot image adds JavaScript/TypeScript, Java, Kotlin, C/C++, Rust, Go, R compiler/test profiles, plus HTML/CSS validation. Flutter/Dart execution is deferred at the owner's request; source text can still be inspected. Its actual cloud activation and acceptance are recorded in PROJECT_STATUS.md; implemented profiles do not establish compatibility with every framework or dependency.

## Live application and demonstrated result

- Website: https://auroraomnis.pages.dev
- API: https://omnis-api-ydl4.onrender.com
- Identity: Firebase Authentication, project `omnis-asl`.
- Persistence: Firestore Standard, `(default)` database, Mumbai `asia-south1`.
- Execution: disposable Daytona hosts around a restricted inner Docker runner.
- Verified live model route: Groq `openai/gpt-oss-120b`, including a separate fresh-context review request.

Actual production run `5a232125-e64c-4b2c-9533-f8ed9500a6ea` repaired the deliberately faulty `aurorasoftware-labs/test` repository at `889a2e3598713f044d9b51e3c6931d604f14b489`: **4 failed / 4 passed before; 8 passed after**, tests unchanged, both execution hosts deleted, independent review approved, proof `VERIFIED`. The downloaded bundle's offline verifier recomputed that status and valid integrity. This establishes that case within the stated checks, not correctness for arbitrary repositories.

The December 10 public release includes the redesigned dashboard, profile registration and optional automatic publication. Its account and source-inspection checks passed. Re-execution from the restored polyglot snapshot and live private-repository publication remain open. See [TESTING.md](TESTING.md) and [PROJECT_STATUS.md](PROJECT_STATUS.md) for their actual deployment and acceptance status. Do not treat implemented code or unit-test doubles as a live GitHub publication result.

## Using the application

1. Create an account with your full name, organisation name, email and password. Role/title is optional. Google sign-in is also available; its organisation profile can be completed in My profile.
2. Choose Light, Dark or System appearance. Light is the default for a new user; explicit choices are remembered locally and saved to the signed-in account.
3. Open **My AI keys** and save your own Gemini, Groq or OpenRouter key. It is encrypted and linked to your authenticated account. Select the provider/model in Configuration. Missing account keys never fall back to operator keys.
4. Connect GitHub in Configuration for private repositories, repository browsing or publication. Public repositories can be inspected without a connection, subject to GitHub rate limits.
5. Choose **New investigation → GitHub repository**, enter `owner/repository` and select the branch. **Find issues automatically** is enabled by default: no bug description is required. Disable it to supply a known issue. Automatic findings list real file/line references, confidence and coverage; the AI then investigates a bounded repair context. Discovery may return no supported repair target: the repair attempt stops without generating a plan, rather than inventing a defect. This does not establish that the repository is bug-free.
6. In Source explorer, search captured file paths or source text and select a match to jump to its file or line. Automatic findings link to the editor when their file is in the captured repair snapshot. Workbench returns to the investigation list. Then inspect the diagnosis and plan. Approve that exact plan. Choose manual release, an automatic draft PR, or an automatic publish-and-merge policy for this investigation.
7. Read baseline/repaired test output, scoped security checks and independent review. A missing, failed, rejected or mismatched result cannot become fully verified.
8. Open **Verification** to compare baseline and post-change reports, review changed files and see the independent review. Open the diff or proof bundle from that screen.
9. In **Repair Proof**, download JSON, the full HTML report or the source/patch/proof ZIP. **Download HTML summary** includes the repository and pinned revision. Captured source, patch and raw logs are opt-in.
10. If an investigation stops, its recovery panel shows the recorded reason and available actions. Duplicating a stopped run prefills a new investigation that captures its own source and requires fresh approval.

Filter up to 100 recent runs by repository, creation date, workflow state or recorded proof status. **Awaiting my approval** groups plan and release checkpoints. From a changed file in Source explorer, **View file changes** opens the closest diff hunk to the selected source line. The diff links back to original source and verification evidence.

GitHub publication needs your own connection with suitable permissions and operator-enabled publication.

Guest demo sessions expire, are isolated from signed-in accounts, and use the real bundled sample. They cannot connect GitHub or publish repairs. Guest AI uses no account or operator keys; source exploration and honest incomplete evidence remain available.

## How code is fetched from GitHub

The application uses the GitHub REST API. It does **not** run `git clone`, install the repository's dependencies, import its Python modules or execute its scripts on the API host.

1. The browser sends a validated repository slug and branch to `POST /api/runs`, along with the issue. The backend verifies the user's Firebase ID token and creates an owner-scoped run in Firestore.
2. The worker retrieves only that owner's encrypted GitHub connection, if present. The backend decrypts the token using its stable credential secret. A different user's token is never substituted. Public ingestion can omit the token.
3. `GET /repos/{owner}/{repo}/commits/{branch}` resolves the selected branch to an exact 40-character commit SHA and tree SHA. A later branch update cannot silently alter the captured investigation.
4. `GET /repos/{owner}/{repo}/git/trees/{tree_sha}?recursive=1` obtains the file inventory. Symlinks, unsafe paths, hidden folders, generated directories, lock files and unsupported/binary files are excluded. Common source formats are prioritised. The recursive inventory includes nested folders; binary, credential and generated paths are excluded.
5. Eligible blobs are fetched with `GET /repos/{owner}/{repo}/git/blobs/{blob_sha}`. Base64 is decoded and its Git blob hash is recomputed before accepting the bytes. UTF-8 source is then assigned a SHA-256 content hash.
6. Connected recursive inspection is bounded to **120 files / 1,000,000 source bytes** (anonymous GitHub access: at most 24 files to conserve API allowance), **48,000 bytes per file**, and **2 MB per GitHub response**. Python syntax/local-import, JS/TS relative-import and Markdown file-link checks operate on this captured source. Findings are static evidence or hypotheses, not executed test results. Unknown external modules, dynamic loaders, generated files and business logic require further investigation. Inspection coverage and truncation are recorded. The repair snapshot remains at most **24 files / 180,000 bytes**, prioritising findings and preserved tests. Large repositories need smaller scoped investigations; OMNIS does not claim to inspect every file or prove the absence of all bugs.
7. Python's `ast.parse` extracts functions, classes, import relationships, syntax errors and test-file inventory without importing or executing the source. The UI displays the captured files and architecture map.
8. Model context is selected from the captured source, bounded to 12 files/90,000 source bytes and the overall request limit. Repository text and model output are treated as untrusted data. Model JSON, file paths and citation line bounds are validated; these checks do not independently prove semantic correctness.
9. The plan/source hashes are bound to human approval. The original snapshot is uploaded as bounded data to a trusted disposable cloud host, then executed only in restricted inner Docker. Provider keys and GitHub/database credentials do not enter that test container.
10. Patch paths and original hashes must match the approved source. Original tests and test configuration are protected. Baseline and repaired execution reports are bound to their respective snapshot hashes, and fresh-context review receives objective source/diff/test evidence.

Primary implementation: [backend/repository.py](backend/repository.py), [backend/integrations.py](backend/integrations.py), [backend/worker.py](backend/worker.py), [backend/daytona_runner.py](backend/daytona_runner.py).

## Publication and automatic merging

Publication is disabled unless `OMNIS_ALLOW_GITHUB_RELEASE=true` on the backend. Enabling it makes the feature available; it does not authorise changes to every connected repository.

Each investigation defaults to **manual release**. When approving its plan, the owner can explicitly authorise an automatic draft PR or automatic publication and merge. The accepted approval and immutable consent are saved in one transaction. The approval carries the policy hash and the policy records the owner, repository, base branch, source hash and plan hash. A guest cannot grant consent. Older approvals that lack the policy hash use manual release.

Before publication, the backend recomputes proof eligibility and atomically claims the exact proof once. It uses GitHub's Git Data API to create replacement blobs, a tree based on the pinned original commit, one child commit and a dedicated `codex/omnis-…` branch. It then creates a PR against the selected base. A partially completed external action is recorded and is not replayed blindly after restart.

Automatic merging requires `VERIFIED` without warnings. It checks that the base is still the tested revision, refuses protected branches or applicable branch rules, and waits a bounded period for reported GitHub statuses/check runs. It uses a **non-force fast-forward** of the exact tested child commit; concurrent unrelated branch advancement is rejected instead of introducing untested base changes. No settings are changed to bypass GitHub rules. If checks remain pending or GitHub refuses the update, the PR stays available for normal review with a recorded reason.

Use a repository-scoped fine-grained token. Reading source needs Contents read; creating commits/PRs needs Contents and Pull requests write; automated merge readiness also reads Checks and Commit statuses. Required permissions and repository rules are ultimately enforced by GitHub. The organisation profile label does not grant shared repository access.

OMNIS does not call a repaired repository's hosting/deployment API. Your own workflows may run after a branch changes, according to that repository's configuration.

## Accounts, organisation profiles and Firestore

Firebase Authentication stores account credentials. Passwords are never saved in Firestore profiles. The browser obtains a Firebase ID token; the API verifies it and derives the owner UID and account email.

Registration collects required full name and organisation name plus optional role/title. The API validates and trims them, then stores the private profile in `profiles/{uid}` under `preferences.profile`, including the authenticated email and update time. Theme, notifications and model choices are other owner preference fields. Editing one preference preserves the others.

Profile reads/writes require the authenticated owner. Browser Firestore CRUD remains denied by the deployed rules; the server uses its restricted runtime service account and applies ownership checks. The Mumbai database and billing configuration are unchanged by this feature. SQLite is the explicit local-development adapter.

GitHub credentials are encrypted separately at `profiles/{uid}/credentials/github`. AI credentials are one encrypted, owner-bound envelope at `profiles/{uid}.preferences._model_credentials`; the private field is excluded from preferences responses and exports. The server encryption secret stays in deployment secrets. Each model stage reloads only its run owner’s keys, including fresh-context review. Account deletion/revocation at the provider is separate from removing the saved key. An already-sent request may finish after removal. No compatible endpoint, legacy operator key or another user’s key is substituted. Service-account JSON and keys never belong in frontend `VITE_` variables, public source, proof exports or chat.

## Architecture and limits

React/TypeScript/Vite frontend, FastAPI modular monolith, one persistent worker, Firebase identity/Firestore persistence and a separate execution boundary. The API never joins a Docker group. The inner runner uses no network, a nonroot user, read-only source/root filesystem, dropped capabilities, no-new-privileges and bounded CPU/memory/PIDs/output/time.

The reviewer gets a fresh request without repair reasoning or diagnostic conclusions. Security checks cover changed-source AST and selected dangerous/secret patterns; a dependency vulnerability audit or full security assessment is not claimed. Evidence hashes establish consistency, not signatures, trusted authorship or universal correctness.

Render Free can sleep when idle. Daytona free credits are finite. No always-on reliability or permanent free compute guarantee is implied. Gemini 3.8 is configured but its live request failed; OpenRouter live execution remains unverified. Unknown provider cost is reported as unknown.

## Local development

### Public submission walkthrough

`/recorded-demo.html` shows an allowlisted excerpt of the recorded, offline-verified Python repair. It is public and requires no credentials. The landing page also offers source exploration in an isolated guest workspace.

The public live demo reads the bundled invoice calculator with six defective modules. The demo follows the current stage and pauses at plan approval. Patches run against isolated snapshots, so every judge starts from the same defective source.

To manage the shared quota, set `OMNIS_PUBLIC_DEMO_ADMIN_UID` in Render to the owner account identifier displayed under **My profile → Account identifier**. After deployment that owner can open **My profile → Public demo quota → Reset demo limit**. A reset restores the configured allocation and keeps existing investigations and proof available.

Each public demo model stage tries Groq, OpenRouter, Cloudflare Workers AI and Gemini in that order, skipping providers without a usable configuration. Add `OMNIS_CLOUDFLARE_ACCOUNT_ID` and `OMNIS_CLOUDFLARE_API_TOKEN` in Render to enable Workers AI. Its default model is `@cf/openai/gpt-oss-20b`. OpenRouter uses a free model. The optional `OMNIS_PUBLIC_DEMO_EXPIRES_AT` accepts a timezone-aware timestamp. `OMNIS_PUBLIC_DEMO_TOTAL_RUNS` is a shared limit per admitted investigation and persists through restarts.

The December 12 workbench update adds source search, investigation filters and recovery, before/after verification, and a compact proof summary. Automatic publication consent binds to the accepted approval. See [TESTING.md](TESTING.md) for verification results.

Use Node/npm and the pinned Python environment. Repository code must still execute only through the configured isolated runner.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.lock.txt
npm ci
.\.venv\Scripts\python.exe scripts\dev.py
```

Open http://127.0.0.1:5173. API docs: http://127.0.0.1:8000/docs. Keep development services on loopback, and stop the launcher before starting another copy. Existing ignored configuration is preserved.

```powershell
npm test
npm run build
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m scripts.check_source_secrets
```

The portable proof bundle includes a standalone verifier: `python verify.py evidence.json`. It checks consistency without executing repository source. A consistent incomplete export can still be `NOT_VERIFIED`.

## Configuration and project records

Use [.env.example](.env.example) as the variable reference; deploy secrets through backend secret storage only. Hosted frontend API calls use the Cloudflare same-origin proxy. Firebase project: `omnis-asl`; Firestore database: `(default)`, Standard, `asia-south1`. Single-worker operation is required until distributed leasing is implemented.

- [Authoritative six-day schedule](PROJECT_PLAN.md)
- [Current implementation and deployment status](PROJECT_STATUS.md)
- [Actual commands and verification](TESTING.md)
- [Architecture](ARCHITECTURE.md)
- [Feature and verification matrix](docs/FEATURE_MATRIX.md)
- [API](docs/API.md)
- [Database and ownership](docs/DATABASE.md)
- [Deployment](docs/DEPLOYMENT.md)
- [Daytona runner](docs/DAYTONA_RUNNER.md)
- [Demo guide](docs/DEMO_GUIDE.md)

Build December 9–14, 2026; submit December 15. The six-day plan overrides the original longer phase durations.

## Language execution profiles

The polyglot image installs fixed tools before any user source enters it. Runtime dependencies are offline: missing packages fail explicitly. The runner never runs a repository-provided shell command on the API host.

| Source | Isolated profile | Scope |
|---|---|---|
| Python | pytest + syntax compilation | Existing preserved pytest tests |
| JavaScript | Node syntax checks + node:test/TAP | Standard Node tests; framework dependencies must already exist |
| TypeScript | tsc + emitted Node tests | NodeNext/ES2022; no arbitrary build hooks |
| Java / Kotlin | javac / kotlinc + JUnit Platform | Existing JUnit tests, installed standard toolchains |
| C / C++ | GCC / G++ + test executables | Test source programs; no arbitrary Make/CMake hooks |
| Rust | cargo test --offline / rustc --test | Available offline crates or standard library |
| Go | go test -json | Available offline modules or standard library |
| R | Rscript parsing + existing test scripts | Base R; test counts describe scripts, not assertion counts |
| HTML / CSS | HTML validation + CSS parsing | Build/static evidence only, zero invented browser behavior tests |

The Python image retains 256 MiB / 64 PIDs. The polyglot image uses an explicitly bounded larger profile (1,536 MiB / 256 PIDs, 180-second outer execution limit) and an in-container writable build area. Both keep nonroot execution, no network, no secrets/socket, read-only captured source, dropped capabilities and no-new-privileges. Compilation output executes only inside that same restricted container. Zero executed tests cannot produce VERIFIED.

Flutter/Dart was explicitly deferred for this release. Earlier Flutter SDK build investigations are retained as historical evidence in TESTING.md; the production image does not install or advertise Flutter/Dart execution.

## Contributing and license

OMNIS is available under the [MIT License](LICENSE). Contributions are welcome; start with [CONTRIBUTING.md](CONTRIBUTING.md) and the [change approval workflow](CHANGES.md). The repository owner reviews each proposed change before commit, push, or PR creation, and approves merge and deployment separately. See [SECURITY.md](SECURITY.md) for private vulnerability reporting. The software license does not replace the licenses or terms of third-party dependencies and services.
