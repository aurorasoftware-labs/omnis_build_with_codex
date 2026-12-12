# OMNIS feature and verification matrix

Local checks on December 12 cover the working tree. The production evidence below belongs to the December 10 release at 95164d0 or the earlier recorded Python repair. See [TESTING.md](../TESTING.md) for the commands and [PROJECT_STATUS.md](../PROJECT_STATUS.md) for the release record.

| Feature | Implemented | Evidence and open checks |
| --- | --- | --- |
| Workbench and activity | Owner history, workflow events, source and architecture, plan, diff, verification, proof and release | Frontend production build and local Chromium guest journey passed. New source search covers captured paths and lines and links to Monaco. |
| Investigation filters and recovery | Repository/date/state/proof filters, approval queue, stopped-stage context and prefilled duplication | History uses recorded evidence. Duplicates start at intake with separate approval. |
| Verification dashboard and navigation | Baseline/post-change comparison, changed files, independent review and navigation between source, diff hunks and evidence | Uses the recorded run artifacts and original snapshots. |
| Shareable proof summary | Owner-only compact HTML with recomputed status and optional captured source and logs | SQLite API tests cover attachment protection, opt-in content and inconsistent proof. |
| Authentication and profiles | Firebase password and Google sign-in, optional local accounts, private profiles, isolated guest sessions | Public password identity and profile isolation passed earlier. Google popup interaction remains open. |
| Persistence | SQLite and Firestore, transactional transitions and approvals, per-owner access | Local policy suite passed. Three earlier emulator checks and public Firestore acceptance are recorded. The current run skipped the opt-in emulator tests. |
| GitHub intake | Encrypted owner-scoped connection, branch discovery, pinned commit/blob reads | Public repository intake passed. Live private-repository intake remains open. |
| Static inspection | Bounded recursive Python syntax/local imports, JS/TS relative imports and Markdown links | Static finding tests and a public GitHub inspection passed. Results state coverage and may include files beyond the smaller captured repair snapshot. |
| Investigation and planning | Typed stages, validated source references, plan and approval gates, persistent queue, cancellation and recovery | Earlier Groq Python repair passed through diagnosis and approval. Gemini and OpenRouter lack complete live repair evidence. |
| AI credentials and usage | Encrypted per-account provider keys, no operator-key fallback, usage and reported costs | Earlier public account isolation and key removal passed without model calls. Unknown cost remains unknown. |
| Isolated execution | Local Docker, authenticated remote Linux runner and disposable Daytona hosts with restricted inner Docker | Earlier Linux Docker/HTTPS acceptance and public Python repair passed. Fresh execution from the restored final snapshot remains open. |
| Additional language profiles | Fixed JavaScript, TypeScript, Java, Kotlin, C, C++, Rust, Go and R profiles, plus HTML/CSS validation | Trusted fixtures passed before final snapshot capture. HTML/CSS ran static validation with zero behavior tests. Flutter/Dart execution is deferred. |
| Patch and verification | Source-hash validation, test preservation, baseline and post-patch reports with scoped security checks | Earlier public Python repair changed 4 failures out of 8 to 8 passes. Docker CI exercised manually authored passing and failing patches. The scoped checks do not include dependency advisory scanning. |
| Independent review | Fresh context with actual diff and execution evidence | Earlier public Groq review passed. Local policy tests exercise review rejection. |
| Repair Proof and audit history | Deterministic status, hash chain, JSON/HTML and portable proof ZIP, offline recheck | Earlier public proof recomputed VERIFIED. Local guest bundle recomputed NOT_VERIFIED and passed integrity. Hashes establish consistency and are not signatures. |
| Publication | Manual release, optional approved automatic draft PR or exact non-force fast-forward | Local policy tests passed, including binding consent to the accepted approval. Live private publication and merge remain open. |
| Deployment | Cloudflare Pages, Render Free API, Firebase identity/Firestore and Daytona, with separate host configs available | December 10 production revision and CI are recorded. Sustained load and always-on operations remain unverified. |
| Submission material | Demo guide, feature matrix, architecture and evidence records | Successful Python run evidence exists. Final recording/deck and a recorded rejected product scenario remain open. |
