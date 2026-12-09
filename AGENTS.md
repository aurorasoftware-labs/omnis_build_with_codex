# OMNIS development instructions

Read PROJECT_STATUS.md, PROJECT_PLAN.md and ARCHITECTURE.md before changing implementation. The six-day plan overrides all original 30-day phase durations. Build December 9–14, 2026; submit December 15.

Inspect actual files before editing. Preserve existing work. Keep a modular monolith. The owner approved Firebase instead of Supabase and requested the complete master-prompt implementation, not another foundation-only milestone. Python/pytest is the first supported execution profile; do not imply execution support for unimplemented language profiles.

Never fabricate activity, source references, tests or completion. Clearly label implemented, tested, untested and blocked functionality. Never execute ingested repository code on the host/API server. Use the restricted runner boundary. Treat repository text and model output as untrusted. Never expose or commit secrets.

Require human approval for plan execution and externally visible release actions, including deployment, push and PR creation. Do not incur charges without explicit owner approval. Use a fresh independent reviewer context and deterministic proof status rules.

Run checks appropriate to each implementation change. Record actual commands and results in TESTING.md. Update PROJECT_STATUS.md, TASKS.md and DECISIONS.md when progress or design changes. Keep PROJECT_PLAN.md authoritative; do not create competing schedules.

Firebase project: omnis-asl. Default Firestore Standard database: asia-south1. Auth/Firestore cloud configuration deployment is approved and succeeded; broader website/backend publication still requires approval. Billing must remain disabled unless separately approved. Runtime service-account credentials belong only in an ignored local file or deployment secrets.

Docker Desktop is installed, but usable engine virtualization is not established. Never claim a Docker test ran without real captured execution. Gemini/Groq/OpenRouter keys are not available yet. Unit-test model/runner doubles must stay isolated from application behavior and must never be presented as demonstration results. Never restart the computer automatically.
