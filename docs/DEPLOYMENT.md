# Deployment and environment

The December 10 release runs on Cloudflare Pages, Render, Firebase and Daytona. See [release evidence](../PROJECT_STATUS.md) for the deployed revision, checks and open acceptance gates. Local changes require a separately approved release.

## Topology

Cloudflare Pages serves the React build. A same-origin Pages Function proxies `/api/*` to the Render FastAPI origin. The API uses Firebase ID tokens and Firestore runtime credentials. A separate authenticated runner host executes repository code inside restricted Docker containers. The public API host never needs a Docker socket.

## Cloudflare Pages

- Connect GitHub repository `aurorasoftware-labs/omnis_build_with_codex`, review the Pages production branch before releasing. The recorded Render release uses `main`.
- Root directory: repository root; Node version: 24.
- Build command: `npm ci && npm run build`.
- Output directory: `dist`.
- Pages Functions directory: `functions`.
- Server-side variable: `OMNIS_API_ORIGIN=https://<actual-api-host>`.
- Firebase browser configuration is in frontend/firebase-config.json; it contains public app identifiers, not a service-account private key or model key.
- Set the actual frontend origin in the backend's `OMNIS_ALLOWED_ORIGINS`.
- Authorize the actual frontend domain for Firebase Google sign-in. Email/password sign-in and backend token verification are separately testable.

Do not put model keys, GitHub tokens or service-account JSON in `VITE_` variables or frontend files.

## Render API

Dockerfile and render.yaml define one web process. Keep one worker instance until distributed leasing/recovery is implemented. Configure:

```text
OMNIS_AUTH_MODE=firebase
OMNIS_STORAGE_BACKEND=firestore
OMNIS_FIREBASE_PROJECT_ID=omnis-asl
OMNIS_FIREBASE_CREDENTIALS=/etc/secrets/firebase-service-account.json
OMNIS_CREDENTIAL_KEY=<stable-random-secret>
OMNIS_ALLOWED_ORIGINS=https://<actual-frontend-domain>
OMNIS_REMOTE_RUNNER_URL=https://<dedicated-runner-origin>
OMNIS_REMOTE_RUNNER_TOKEN=<dedicated-random-secret>
```

Supply service-account JSON as a backend secret file. Prefer a dedicated worker account with Firestore data access rather than broad project Owner access. Application-default workload identity can replace a file on hosts that support it. No CLI refresh token is copied into the product.

In Render, choose New > Blueprint and connect the private GitHub repository with access granted only as needed. Review `render.yaml` on `main`; it selects the Free preview instance and disables automatic deployment. Under the created service's Environment settings, add secret file `firebase-service-account.json` using the approved local credential. Its runtime path is `/etc/secrets/firebase-service-account.json`. Account provider credentials are entered in My AI keys and encrypted by the backend. Frontend build variables hold only public client configuration. Do not upload the entire local `.env`, which includes development settings and local paths.

The Docker image also includes the compiled website as an optional fallback on the API origin. The blueprint derives its initial exact HTTPS origin from Render's platform hostname. For the selected Cloudflare + Render setup, replace `OMNIS_ALLOWED_ORIGINS` with the actual Cloudflare HTTPS origin before testing browser writes. Multiple explicitly authorized origins can be comma-separated. Add the Cloudflare hostname to Firebase Authentication > Settings > Authorized domains. In Cloudflare set `OMNIS_API_ORIGIN` to the actual Render HTTPS URL, then redeploy Pages. Test `/api/health` through the Cloudflare domain as well as the Render domain. This checks proxy routing, not repair readiness.

The image can run without frontend serving using `OMNIS_SERVE_FRONTEND=false`. The alternative single-Render deployment remains available without requiring a Cloudflare account.

The health route is `/api/health`. It indicates the API is serving, not that models or the runner passed verification. `/api/capabilities` reports configured readiness; completed runs carry the actual evidence.

## Dedicated runner

For always-on cloud hosting independent of this computer, see [cloud API and runner installation](CLOUD_RUNNER.md). This includes separate systemd units, HTTPS proxy configurations, backend-only environment templates and actual network/container acceptance checks. Host provisioning remains constrained to ₹0 spending; no free always-on capacity is assumed.

The optional [Daytona integration](DAYTONA_RUNNER.md) provisions disposable cloud hosts around the same restricted Docker executor instead of a dedicated VM. A previous Python snapshot completed an actual public repair and the current polyglot image passed fixture checks before capture. A fresh execution from that restored polyglot snapshot remains open. The supplied wallet screenshot shows $100 in free credits and no payment card. Only the adult account operator should configure provider access. Keep product execution disabled until snapshot provisioning and actual provider isolation acceptance pass.

Use a separate Linux machine/VM with a working Docker engine. No production secrets, cloud credential files or Docker socket are passed into repair containers.

```text
docker build -t omnis-runner:py313-v1 runner
OMNIS_RUNNER_ENABLED=true
OMNIS_REMOTE_RUNNER_TOKEN=<same-dedicated-secret-as-api>
python -m uvicorn backend.runner_service:app --host 127.0.0.1 --port 8100
```

Put the runner behind an authenticated HTTPS reverse proxy with a request-body limit and access restrictions. The runner service itself also authenticates every request and limits snapshot paths, file count, source size, concurrent execution and runtime. The API accepts only HTTPS remote runner URLs. The internal service should not be directly exposed over plaintext HTTP.

Local Docker can be used when available by leaving OMNIS_REMOTE_RUNNER_URL empty. Windows Docker Desktop installed successfully here, but reports unavailable virtualization. A BIOS/hypervisor/WSL diagnosis is still needed; no computer restart is performed automatically.

## Final publication gate

Before publication: supply working keys and server credentials, establish a usable runner, perform actual successful and rejected repairs, check ownership/export/release flows, then obtain owner approval for the concrete frontend/API deployment. Do not enable billing or paid plans without a separate explicit approval.


## Production configuration guards

Production-mode API startup now requires Firebase identity, Firestore persistence, exact HTTPS frontend origins, explicit hosts, secure cookies, stable encryption and (if guest access is enabled) a separate demo signing secret. The Render blueprint supplies secure-cookie and signing-secret settings; final domains and runtime credentials still need configuration. Its free plan is a demonstration preview and must not be represented as an always-on production service.

See [Setup and production](SETUP_AND_PRODUCTION.md) for the Windows Docker runbook, server-identity explanation and operational acceptance gates. The read-only `scripts.check_production` command reports configuration and evidence checks separately from the required operator rehearsals.
