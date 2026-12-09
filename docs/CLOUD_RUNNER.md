# Always-on cloud API and isolated repair runner

Prepared for deployment; not a claim of a provisioned server. Owner constraint: spend ₹0. No paid server, billing account or subscription is created by these files. A suitable externally hosted Linux machine is still required for each role. The Dell computer is not the production host.

## Selected layout

Cloudflare Pages serves the UI and proxies `/api/*` to the FastAPI API. Firebase provides verified identities and durable Firestore storage. Run the API continuously on an always-on Linux host or an approved always-on managed service. Run the repair worker on a **different, disposable dedicated Linux host**, with Docker and no Firebase/model/GitHub credentials. Render Free remains a preview option, not the production service. The supplied systemd units provide a provider-independent alternative to Render for the API.

Both hosts need maintained Linux, supported Python 3.13, public HTTPS hostnames and Caddy. The runner additionally needs a current Docker Engine with functional memory/CPU/PID enforcement. A practical starting allocation is 2 vCPU / 2 GB RAM on the runner, with concurrency one; measure actual workload before calling capacity sufficient. Restrict SSH to administrators. Only HTTPS is public; ports 8000/8100 bind loopback. Do not publish Docker's daemon socket or TCP API. Docker-group membership grants powerful host access: use it only on the dedicated disposable worker. Containers alone are not a guarantee against arbitrary hostile code; keep public access controlled and assess a stronger sandbox before broad anonymous execution.

## Install reviewed source on each host

Check out the reviewed commit from private repository `aurorasoftware-labs/omnis_build_with_codex`, branch `codex/omnis-platform`, at `/opt/omnis`. Provision Python 3.13, create `/opt/omnis/.venv`, and install the pinned `backend/requirements.lock.txt`. Use a narrowly scoped checkout credential, then remove it from the runner after deployment. Do not copy the development `.env` or `.omnis` history. Inspect files before running administrator commands.

### API host

1. Create a system account/group `omnis-api` with no interactive login. Keep application code root-owned and readable by that account; create `/opt/omnis/.omnis` owned by `omnis-api`.
2. Create `/etc/omnis-api`, root-owned with group `omnis-api`, mode 0750. Copy `deploy/linux/api.env.example` to `api.env` there and replace every placeholder. The origin is the exact Cloudflare HTTPS origin, without a trailing slash; allowed hosts are hostnames. Generate independent encryption/demo secrets; the runner token must match its isolated service. Restrict `api.env` to root ownership, mode 0600 (systemd reads it before dropping privileges).
3. Place the approved Firebase worker JSON at `/etc/omnis-api/firebase-service-account.json`, owned by root, group `omnis-api`, mode 0640. Runtime model secrets belong only on this API host. The runner must not receive them.
4. Copy `deploy/linux/omnis-api.service` to `/etc/systemd/system/`. Run `systemd-analyze verify` on that installed unit, `systemctl daemon-reload`, then `systemctl enable --now omnis-api`. Inspect status and journal errors. Keep **one process/replica**; distributed leasing is not implemented.
5. Install `deploy/linux/Caddyfile.api` as the host's Caddy configuration. Replace `{$OMNIS_API_DOMAIN}` with the actual API hostname (or configure that environment variable in Caddy's systemd service). Point DNS at this host, permit ports 80/443, validate Caddy configuration, then reload it. Never send secrets over plaintext HTTP.

### Dedicated runner host

1. Install current Docker Engine from its official supported distribution instructions. Create system account/group `omnis-runner`; add it to Docker's group only on this dedicated machine. Keep code root-owned; make `/opt/omnis/.omnis` owned by `omnis-runner`. Do not put Firebase/model/GitHub credentials or user login files here.
2. Build the controlled runner image only: `docker build -t omnis-runner:py313-v1 /opt/omnis/runner`. Do not build submitted repositories' Dockerfiles or install their dependencies on the host.
3. Create `/etc/omnis-runner/runner.env` from `deploy/linux/runner.env.example`, owned by root, mode 0600. Set a random token of at least 32 characters shared with the API. Keep the fixed image name in sync with the unit's image precheck. Other execution limits may be reduced to fit the host; increasing limits needs capacity validation.
4. Copy `deploy/linux/omnis-runner.service` to `/etc/systemd/system/`. Verify the installed unit, reload systemd and enable/start it. The process binds only `127.0.0.1:8100`, restarts after a crash and serializes execution. A busy worker returns 429; unavailable Docker returns 503; an execution deadline returns 504. No automatic retry reruns repository code.
5. Install/validate `deploy/linux/Caddyfile.runner`, replacing its domain placeholder or configuring Caddy's domain environment variable. Point its DNS at this runner host. HTTPS terminates here; every runner endpoint still requires the backend-only bearer token. Configure a firewall/IP allowlist for the API host where fixed egress is available.

## Required actual acceptance

- Check Docker reports the trusted image ready. Run `python -m scripts.check_runner_service` on the dedicated Linux worker. It uses a temporary local TLS certificate with validation enabled, checks authentication/path rejection, runs the three manually authored baseline/good/bad scenarios through the real `RemoteRunner` client, and executes five container probes: nonroot/dropped capabilities, read-only source, blocked external network, absence of host credentials/Docker socket, and enforced cgroup v2 CPU/memory/PID limits. It runs with a private umask, including nested source paths. The temporary TLS key is deleted. This is **not** cloud-domain acceptance or autonomous AI repair evidence.
- From the API host, configure the actual HTTPS runner URL/token and run `python -m scripts.check_runner`. This dispatches the actual fixture scenarios across the deployed network. Save `.omnis/runner-smoke.json` privately; check image identity, timestamps, hashes and results.
- Configure Cloudflare's `OMNIS_API_ORIGIN`, the API's exact allowed origin/hostnames and Firebase's authorized frontend domain. Test two distinct real accounts, Google sign-in, guest restrictions, cancellation and exports on the final domain.
- Complete actual model diagnosis, plan approval, isolated failing-before/passing-after execution, independent review and proof export through the deployed UI. Repeat a rejected repair. Do not claim completion until these pass.
- Rehearse API restart during work, runner outage, capacity/busy responses, rollback to a recorded commit, credential rotation, Firestore backups/restoration, retention and monitoring. A restarted in-progress job fails conservatively instead of silently replaying external work. Configure independent uptime alerts; do not use requests to defeat a free host's sleep policy.

No plan guarantees 100% uptime or repair accuracy. Prepared units and CI results establish limited tested behavior; production readiness also requires an actual cloud deployment and the acceptance/operational checks above.

References: [Render Free limitations](https://render.com/docs/free), [Docker daemon security](https://docs.docker.com/engine/security/), [Caddy request bounds](https://caddyserver.com/docs/caddyfile/directives/request_body).
