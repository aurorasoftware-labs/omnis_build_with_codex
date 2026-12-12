# OMNIS — six-day submission plan

This is the authoritative delivery plan. It replaces every 30-day schedule and phase duration in the supplied master prompt. Product principles and evidence requirements still apply.

- Owner: Aurora Software Labs.
- Build window: December 9–14, 2026, Asia/Kolkata.
- Submission: December 15, 2026. Exact cutoff time has not been supplied.
- Target: implement the complete master-prompt workflow and deliverables. The owner explicitly requested continuing beyond the initial foundation without stopping at an MVP milestone.
- Current state: one actual public-repository Python repair is VERIFIED through the deployed API with real Firebase identity, Groq model stages and restricted Daytona execution. Preserved tests change from four failures/eight tests to eight passes; independent review and downloaded proof integrity pass. Private-repository acceptance, final browser account walkthrough, operations hardening and submission artifacts remain separate gates.

## Product promise

Given a supported repository and reproducible issue, investigate, diagnose, propose a plan, obtain approval, generate a patch in isolation, execute verification, obtain an independent review, and export an evidence-backed Repair Proof. A failed repair must remain failed or rejected.

## Scope for submission

Support small Python repositories with pytest first. Keep repository size, file types, execution duration, and patch size bounded. Use a real GitHub repository with branch and commit identity. A public-repository connection is the initial ingestion path; private repositories and full GitHub App installation are secondary scope. Do not expose token entry unless secure backend storage is implemented.

Keep the ten conceptual agent responsibilities as typed stages in one modular backend. Repository indexing, test execution, hashes, and evidence aggregation should primarily use deterministic code. Model calls handle interpretation, diagnosis, planning, repair, and independent review. A separate reviewer context receives the issue, original source, patch, and execution evidence without inheriting the repair agent's conversational assertions.

Essential UI: sign-in, repository and issue form, live workflow with approval controls, source/diff viewer, verification results, and downloadable proof. Combine these into a few connected views. All activity must come from actual backend events.

The owner's follow-up supersedes the earlier feature deferrals. Implement the full workflow, multiple provider adapters, repository/branch connection, review/diff/verification/proof views, approval-gated draft PR preparation, authentication, persistence, usage records, deployment configuration, documentation and demonstration preparation. Python/pytest is the explicitly supported repair execution profile; broader language execution requires separate runner profiles and must not be implied. Embeddings are optional where useful. JSON and HTML satisfy the master prompt's report-format requirement. No paid service activation without owner approval.

## Owner-approved changes and setup

- Firebase replaces the planned Supabase integration.
- Owner created Firebase project `omnis-asl` and selected Mumbai (`asia-south1`).
- Owner approved deploying Firebase Auth and Firestore configuration; deployment succeeded. The default database is Standard edition in Mumbai; billing remains disabled.
- Owner approved Docker Desktop and required Windows component setup. Docker installed; the engine reports no usable virtualization. Do not execute repository code on the host as a workaround.
- Owner named Gemini, Groq and OpenRouter and subsequently added their keys to Render. The recorded live repair exercised Groq. Gemini and OpenRouter remain unverified live for a full repair. Current account requests use the signed-in owner's configured key.

## Daily delivery gates

| Day | Date | Work | Acceptance gate |
| --- | --- | --- | --- |
| 1 | Dec 9 | Frontend/backend skeleton, environment setup, auth and schema groundwork, orchestrator contracts, demo repo design | Frontend calls backend health; migration applies to development database; owner isolation is tested; reproducible bug fixture exists |
| 2 | Dec 10 | GitHub ingestion pinned to commit, bounded indexing and source retrieval, issue normalization, diagnosis and plan | A real repo produces source-backed diagnosis and plan; workflow persists and pauses for approval |
| 3 | Dec 11 | Docker runner, approved patch application, baseline tests, post-change tests, diff and logs | One actual repair executes in isolation; failing-before/passing-after evidence matches the patch |
| 4 | Dec 12 | Scoped security checks, independent reviewer, proof rules, artifact hashes, export | Successful and rejected runs produce honest statuses and inspectable JSON/HTML evidence |
| 5 | Dec 13 | Connect all UI views, React Flow events, Monaco diff, cancellation, restart handling; deployment validation | Complete workflow works through UI; ownership boundaries and failure paths pass; deployment topology is demonstrated |
| 6 | Dec 14 | Feature freeze, end-to-end checks, critical fixes, docs, presentation and recorded backup | Both demo scenarios repeated from clean state; final artifacts, startup instructions and limitations prepared |
| Submit | Dec 15 | Final smoke check and submission | Working deliverables and evidence submitted before the actual cutoff |

These gates are targets, not completion claims. If a gate slips, reduce secondary scope immediately. Do not remove isolation, actual verification, independent review, or truthful status derivation.

## Demo acceptance

1. Connect the demo repository at a recorded commit and submit a reproducible issue.
2. Display inspected source references, diagnosis, repair plan and an explicit approval pause.
3. Run baseline verification and repair verification in a restricted Docker environment.
4. Show the actual diff, commands, exit codes, captured output and execution timestamps.
5. Run documented, limited security checks and an independent review.
6. Derive final status using deterministic rules, and export proof with artifact hashes.
7. Repeat with a failing repair and demonstrate that it cannot become VERIFIED.
8. Demonstrate that another user cannot access the run or its evidence.

## First concrete tasks

1. Establish a supported Python 3.12 or 3.13 development environment and Docker availability. Verify Docker engine operation, not just CLI presence.
2. Scaffold React/TypeScript/Vite and FastAPI; connect a health endpoint.
3. Define workflow states, transition rules, typed stage contracts and relational migrations.
4. Configure Firebase Auth and Firestore and enforce ownership in every backend data operation.
5. Create a small pytest demo repository with a reproducible failing case and a rejected-repair scenario.
6. Implement the Docker runner boundary before allowing execution of ingested code.

## Major risks and responses

- Six days cannot credibly cover the original production scope: freeze a narrow supported workflow.
- Docker is unavailable in the inspected shell: resolve early; never silently execute repository code on the host.
- Render backend hosting does not by itself establish a safe per-task Docker runner: verify deployment capabilities early and keep execution behind a separate runner interface. A local isolated demo is acceptable only when clearly presented as local, not deployed capability.
- Python 3.15 is the only detected interpreter: prefer 3.12/3.13 for dependency compatibility, subject to actual package validation.
- Model availability, quotas and latency are unknown: configure one available provider, bound attempts and capture failures; no fabricated substitute outputs.
- Authentication, ownership and credential handling need actual integration checks: a privileged database client must never bypass application ownership checks.
- Hashes establish artifact integrity, not authorship, safety or proof of correctness. Audit records are append-only at application level; do not claim administrator-proof immutability without stronger controls.
- A live demonstration can fail: prepare reproducible fixtures and a recording of a real successful run, clearly identified as a recording.
