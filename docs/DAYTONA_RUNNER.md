# Daytona operator deployment

The December 10 release uses the non-Flutter polyglot snapshot. An earlier Python snapshot completed a live repair. Trusted fixture execution passed before the current snapshot was captured, and execution after restoring it remains an open acceptance check. See [recorded results](../TESTING.md). The owner supplied screenshots showing **$100 free credits**, $0 paid balance, no card on file and Tier 1 in `eu`. The advertised additional $100 requires connecting a card. Spending remains ₹0; do not add a card, top up or upgrade as part of this setup. Check the wallet's credit expiration and ongoing snapshot-storage charges. No provider credential is stored by this documentation.

Daytona's terms require an adult account operator. That operator must manage the provider account, credentials and any agreements. Never send the key in chat, commit it, put it in browser code or copy it into the sandbox. OMNIS itself still uses Firebase end-user identity.

Runtime access requires sandbox creation/read/command/file/deletion capabilities and trusted-snapshot read access. Provisioning additionally needs snapshot creation. The onboarding sandbox-only credential may not authorize snapshot operations; the adult operator should use the narrow appropriate scopes rather than grant billing access. No OMNIS workflow needs permission to upgrade an account, add a card or modify billing.

## Execution boundary

The API uses the official pinned Daytona SDK to create one disposable outer sandbox from a version-matched trusted snapshot. That snapshot holds a Docker daemon, the reviewed OMNIS controller and a prebuilt runner image with Python/pytest or the configured polyglot profile. Runtime creation requests private access, blocked network, an empty environment/secrets list, a two-minute idle auto-stop, ephemeral deletion and a five-minute hard TTL. Only bounded source JSON and execution limits are uploaded after checking the trusted manifest. Repository code runs in **inner Docker** with the existing nonroot/read-only/no-network/capability/resource restrictions, not directly in the outer shell, API or Dell host.

Check SDK permissions, restored Docker data and nested cgroup enforcement whenever the trusted snapshot changes. Unsupported Docker nesting or missing controls cause failure; there is no unrestricted subprocess fallback. Snapshot metadata is not execution proof. A provider hard TTL is a requested backstop, not evidence that cleanup succeeded; deletion must be confirmed before a report is accepted. An API outage still requires checking the provider dashboard for orphan resources.

## Prepare the trusted snapshot

The December 12 SQLite approval change runs in the API-only adapter. The trusted inputs still resolve to the configured `omnis-docker-708f42599edf18e730c9` snapshot.

Use the reviewed release source and its pinned dependency lock. The provider-account operator supplies their backend-only `OMNIS_DAYTONA_API_KEY` in the ignored local `.env`; region is `OMNIS_DAYTONA_REGION=eu`. Leave product execution disabled during setup. No Windows Docker engine is needed to provision this cloud snapshot.

First inspect the exact upload context without contacting Daytona:

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_daytona_snapshot --stage-only .omnis\daytona-context-review-new
```

This requires an empty destination and copies only an explicit list of trusted source/build files. It does not copy the workspace, `.env`, `.git`, `.omnis`, Firebase credentials, repository tokens, user source or model keys. The real SDK uses strict-context Dockerfile parsing.

After the adult operator reviews the context and agrees to consuming available **free credits**, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.prepare_daytona_snapshot --use-free-credits
```

The helper builds a trusted outer image, provisions a temporary 2-vCPU / 4-GiB / 10-GiB host, waits for Docker with cgroup v2, builds only OMNIS's trusted runner image, captures a clean reusable snapshot and deletes the bootstrap sandbox. Network is enabled only during this trusted setup; no ingested source is supplied then. Bootstrap creation requests a twenty-minute TTL. Existing exact snapshots are not silently replaced. Access failures do not trigger duplicate resource creation. Provisioning failure/cleanup failures must be resolved in the dashboard before continuing.

Record the successful printed snapshot name as `OMNIS_DAYTONA_SNAPSHOT`. Its hash includes normalized reviewed controller/build files, not API keys. A change to these inputs requires a new snapshot; old snapshots are not automatically deleted. An operator must retire unused snapshots after confirming no active jobs depend on them.

## Actual account acceptance before enabling the website

With the operator's key, region and snapshot configured, run:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_daytona --use-free-credits
```

This explicitly creates provider resources. It dispatches manually authored failing-before/good-patch/bad-patch fixture scenarios, then five real container probes (nonroot/capabilities, read-only source, no external network, no host keys/socket, enforced CPU/memory/PID limits). It checks source/report correspondence and requires confirmed deletion. Source runs only inside inner cloud Docker. This is harness acceptance, not autonomous AI repair quality. Save `.omnis/daytona-smoke.json` privately and inspect both its isolation evidence and `.omnis/runner-smoke.json`. No success should be claimed if the helper fails or the provider dashboard shows unexplained running resources.

## Render operator configuration after acceptance

Deploy the reviewed implementation commit containing this adapter. The adult provider-account operator configures backend-only variables:

```text
OMNIS_RUNNER_BACKEND=daytona
OMNIS_RUNNER_ENABLED=true
OMNIS_DAYTONA_REGION=eu
OMNIS_DAYTONA_SNAPSHOT=<exact successful helper output>
OMNIS_DAYTONA_API_KEY=<operator-managed secret>
```

Leave `OMNIS_REMOTE_RUNNER_URL` and `OMNIS_REMOTE_RUNNER_TOKEN` empty; those select a different hosting path. Keep the same default runner image/limits that passed the probes. Do not put any of these provider credentials in Cloudflare. Runtime creates sandboxes only when baseline or post-patch execution is approved; source indexing, model reasoning and approval waits do not need a running sandbox. The SDK's telemetry flag is disabled for this adapter. Provider operations still use the provider's own API and logs.

Use one API replica/worker. Each adapter serializes cloud execution locally; this is not distributed quota control or a promise that credits cannot run out. If credits expire, quota is exhausted, Docker nesting is unsupported, reports differ or cleanup cannot be confirmed, execution fails without a verified result. Do not configure automatic paid top-ups.

The Render Free API remains subject to idle shutdown; Daytona does not fix API uptime. Final-domain account isolation, actual live model repair/rejection, cancellation, restarts and operational monitoring remain required before claiming production readiness.
