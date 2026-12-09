# OMNIS agent and stage contracts

Agents are responsibilities inside one orchestrated backend, not ten independent services. Only the orchestrator changes workflow state. Model output cannot grant approval or mark verification successful.

| Responsibility | Input | Output / execution boundary |
| --- | --- | --- |
| Repository intelligence | Validated GitHub slug/ref or bundled fixture | Commit/content-pinned file inventory, SHA-256 source hashes, AST symbols/import graph, dependencies, entry points and test inventory; read only |
| Issue understanding | Actual/expected behavior, reproduction, logs and selected source | `NormalizedIssue` Pydantic schema; source references validated |
| Diagnosis | Normalized issue and bounded relevant source | `Diagnosis` schema, citations checked against actually selected source lines |
| Engineering planner | Issue, source, diagnosis | `Plan` schema; files must be inspected, risks/checks explicit |
| Code repair | Approved source/plan and baseline evidence | `Repair` schema; original hashes, safe paths, approved scope and patch-size bounds enforced; baseline tests/config protected |
| Testing | Original or patched snapshot | Real Docker report with exact command, stdout, exit code, counts, build/syntax results, snapshot hash, timestamps and resource metadata |
| Security | Actual changed source | Scoped AST/secret-pattern findings, severity, file/line references and explicit limitations; dependency advisory coverage is not implied |
| Independent review | Issue, original selected source, actual diff, baseline/post tests and scoped security evidence | `Review` schema; fresh context without diagnostic conclusions or repair reasoning; optional separate provider/model |
| Repair Proof | Actual persisted artifacts, approval and audit chain | Deterministic policy result, evidence manifest, integrity hashes, missing-evidence concerns, JSON and escaped HTML |
| Release preparation | Eligible proof and explicit owner approval | Proposed branch/commit/draft-PR record, or approved GitHub branch + draft PR; never merge or deploy |

Model calls use prompt version 2, structured output, schema validation, bounded context/output, bounded transient retries and usage records. Unknown provider cost is stored as unknown, never zero. Test doubles exist only under backend/tests.

Every started model or deterministic stage has an agent execution record. Baseline and post-change checks are separate executions of the testing responsibility. Network/model failures and worker restarts preserve an honest failure record instead of replaying side effects.
