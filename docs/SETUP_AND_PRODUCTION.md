# Docker setup and the production path

OMNIS has a public preview using Firebase Auth, Firestore, Render and Daytona. The recorded Python repair passed end to end. Restored polyglot execution, private publication, Google sign-in interaction and operations acceptance are tracked in [project status](../PROJECT_STATUS.md).

## The Google Cloud service-account page

`OMNIS Worker` is a machine identity for the backend. People sign in separately using Firebase Auth. The proposed account is `omnis-worker@omnis-asl.iam.gserviceaccount.com`; it is not created by filling the form.

After the specific access/key approval, create it with **Cloud Datastore User** only. This gives the server database data access, including access across owners; OMNIS's API must enforce per-user ownership. It does not need project Owner, Editor, billing or deployment roles. Do not add other principals or enable a free trial for this step. Firebase's [server setup documentation](https://firebase.google.com/docs/admin/setup) explains server identities and credentials.

For local development or a host without workload identity, an approved JSON key belongs only in `.omnis/firebase-service-account.json`, already ignored by Git. Never paste its contents into chat. Configure:

```text
OMNIS_AUTH_MODE=firebase
OMNIS_STORAGE_BACKEND=firestore
OMNIS_FIREBASE_PROJECT_ID=omnis-asl
OMNIS_FIREBASE_CREDENTIALS=.omnis/firebase-service-account.json
```

On supported production infrastructure, prefer an attached runtime identity over a downloadable key. On Render, use a backend secret file. Validate actual cloud reads/writes and two-user isolation before migrating application data. Existing local SQLite history is preserved; it is not automatically reassigned to a new user.

## Docker on this Dell computer (historical setup notes)

Observed December 9, 2026: Windows 10 Pro build 19045; Dell Latitude 7420; Docker Desktop installed; WSL and VirtualMachinePlatform components enabled. `wsl --version` returns the older help interface. The Docker server-version check timed out. Windows reports an active hypervisor but its processor virtualization flags are false, so these readings alone do not establish whether firmware virtualization is disabled.

Docker's [WSL backend guide](https://docs.docker.com/desktop/features/wsl/) requires a modern WSL runtime, at least 2.1.5. Follow the [Windows requirements](https://docs.docker.com/desktop/setup/install/windows-install/) and [Microsoft installation instructions](https://learn.microsoft.com/en-us/windows/wsl/install).

1. Save open work. Open PowerShell **as Administrator**. The previous updater did not run because the administrator prompt was canceled.
2. Install/update Microsoft's modern WSL package. The prepared `scripts/setup-wsl.ps1` runs the official winget package with `/norestart`, and writes only installer status/logs into `.omnis`. From the project folder in the administrator shell:

   ```powershell
   & .\scripts\setup-wsl.ps1
   ```

3. Inspect `.omnis/wsl-setup.json`. If a restart is required, restart manually after saving work. OMNIS never restarts this computer automatically.
4. In a new PowerShell window, check `wsl --version` and `wsl --status`. With the modern runtime installed, update it using `wsl --update` and use `wsl --set-default-version 2` if needed. Docker manages its own Linux environment; a separate Ubuntu install is optional for development, not a prerequisite for the Docker Desktop engine.
5. Open Docker Desktop and select **Use the WSL 2 based engine**. Wait for its engine to report running. Confirm with `docker version`: it must show both **Client** and **Server**. CLI installation alone is insufficient.
6. If virtualization is still unavailable, inspect the firmware/hypervisor configuration before changing it. A restart and possibly firmware setup require the user's participation. Do not change unrelated security settings or assume that the WMI flags conclusively identify the cause.
7. Once the engine works, build only OMNIS's controlled runner context:

   ```powershell
   docker build -t omnis-runner:py313-v1 runner
   .\.venv\Scripts\python.exe -m scripts.check_runner
   ```

8. Only after the actual smoke check passes, set `OMNIS_RUNNER_ENABLED=true` in the ignored `.env`, restart the development services and resume an approved run.

The smoke check uses explicitly manually authored good/bad patches to test the harness. It does not establish live AI repair quality. Never run the captured repository tests directly on this host.

## Demonstration hosting and production hosting

The prepared topology is Cloudflare Pages for the frontend, a FastAPI API using Firebase Auth and Firestore, and isolated Docker on Daytona. A separate Linux HTTPS runner is also supported. The public API must not expose its Docker socket or execute repository code itself.

The checked-in Render blueprint uses a free web service for preview. [Render's free-tier documentation](https://render.com/docs/free) explicitly advises against production use, describes idle spin-down and an ephemeral filesystem. Firestore avoids losing run data, but free API spin-down can still interrupt an in-process worker. An always-on hosting plan or an appropriately operated server is a separate production decision and may require a budget. No paid resources have been activated.

For continued production acceptance:

1. Configure the backend runtime identity, stable encryption/signing secrets, exact HTTPS frontend origins and API hostnames. Enable secure cookies. Keep emulator configuration out of production.
2. Provide approved provider access and validate real diagnosis, planning, patch generation and independent review. Account model choices select only from the server's approved catalog; API keys stay server-side.
3. Provision the separate runner, confirm its real restrictions and record a passing repair and a rejected repair. For arbitrary hostile public repositories, assess stronger isolation and host lifecycle controls before enabling broad access.
4. Test real deployed-domain account sign-in, Google redirect/popup, logout, guest isolation, private repository access, exports and approval-gated release. Add the final frontend domain to Firebase Auth.
5. Keep a single API worker until distributed leasing exists. Rehearse interruption handling, backups/restoration, retention, secret rotation, monitoring, alerts, rollback and expected concurrency. Verify the deployed configuration with two distinct users.
6. Review the concrete frontend/API/runner deployment and costs with the owner before publishing or activating paid services.

Run the read-only configuration/evidence precheck:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_production
# Later, after real live runs exist:
.\.venv\Scripts\python.exe -m scripts.check_production --successful-evidence path\success.json --rejected-evidence path\rejected.json
```

Exit 1 means some gates remain incomplete. Exit 0 establishes only the reported configuration/evidence checks, not production certification or live provenance. The output also lists the required operator checks. The current configuration is expected to fail production checks while local development continues.

## The two login paths

**Account sign-in:** Firebase email/password registration and sign-in, Google sign-in, reset and logout. Passwords remain with Firebase. Runs are private to the verified owner. Cloud Firestore runtime credentials are separate from end-user sign-in.

**Try demo:** a signed HttpOnly/SameSite guest session for up to two hours, with a fresh real checkout investigation and a limit of three investigations. Guests cannot connect GitHub credentials or publish changes. Guest AI is disabled by default, so the source is genuinely indexed but missing diagnosis/tests remain missing. Enabling live guest AI is an explicit operator setting; approvals and Docker checks still apply.

The evidence bundle contains source, reports, patch when available, file checksums and a standalone standard-library verifier. It verifies recorded consistency without executing source. A consistent bundle can correctly remain NOT_VERIFIED; hashes are not signatures or proof of trusted authorship.
