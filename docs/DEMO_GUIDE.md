# Demonstration and submission

Submit the landing-page link. **View completed repair** opens the real recorded run summary immediately. **Explore demo workspace** opens the bundled checkout source. **Run live demo** appears while the backend demo window is configured. It can decline admission if the shared quota or runner is unavailable.

The recorded walkthrough is a curated excerpt from the offline-verified bundle. It shows the public source revision, captured patch, execution counts and review decision while omitting account details and raw operational logs. Live guests use the selected provider credential already in Render, receive one fixed investigation and approve the plan before tests run. When the cap is reached, the landing page offers a WhatsApp request link if `OMNIS_PUBLIC_DEMO_WHATSAPP` is set server-side to international digits.

Do not present policy-unit-test doubles as live AI or Docker results. Use the recorded Python repair `5a232125-e64c-4b2c-9533-f8ed9500a6ea` as historical proof. It changed four failing tests out of eight to eight passing with independent review and verified export integrity.

## Preflight

1. Confirm working model keys/quota and provider names; keep keys in .env or deployment secrets.
2. Confirm `docker version` includes an actual server, or configure the dedicated remote runner.
3. Build the trusted runner image and run `python -m scripts.check_runner` inside the project virtual environment. This checks manually authored good/bad patches; it does not demonstrate autonomous reasoning.
4. Confirm Firebase runtime credentials and owner isolation, or clearly label local/emulator mode.
5. Run the ordinary test suite, the explicit Firebase emulator tests and frontend build. Record actual outcomes in TESTING.md.

## Successful repair

1. Sign in and choose the bundled checkout fixture or its real GitHub equivalent.
2. Submit the percentage-discount issue with actual/expected behavior.
3. Search captured source by path or text, open the matching line, then inspect architecture, issue normalization and diagnosis.
4. Review risks, test plan and the exact source-bound repair plan. Approve it.
5. Open Verification to compare the baseline and post-change results. Select a changed file, navigate its diff hunks, and open the original source or return to verification.
6. Inspect scoped security findings and the independent review.
7. Open Repair Proof: demonstrate its status, artifact hashes, audit history and remaining concerns.
8. Download the compact HTML summary, full evidence or actual diff. The compact summary defaults to omitting source and raw logs. Prepare release after approval.

## Rejected repair

Use the checkout regression cases: a patch that returns a constant basket total may fix the reported example while breaking zero-discount, empty-basket and full-discount behavior. A real bad patch must fail checks and remain REJECTED. The dedicated runner smoke script contains a clearly labeled manually authored bad patch for harness verification; the final product demo should capture an actual failed/rejected workflow, not fabricate an AI response.

## Presentation outline

- Problem: code generation can make unsupported correctness claims.
- OMNIS: understand, investigate, plan, repair, verify, review and prove.
- Architecture: React/FastAPI, Firebase Auth/Firestore, persistent stages, separate Docker runner.
- Live repair: source-backed diagnosis, owner approval, actual diff and test comparison.
- Trust: reviewer independence, failure rejection, scoped security and hashes without claiming signatures.
- Evidence: downloadable proof and reproducible verification commands.
- Honest limits: supported Python profile, bounded/possibly partial indexing, limited static checks, infrastructure/quota dependencies.

Prepare a recording of an actual successful run as a labeled backup only after that run exists. Record a rejected run too. Feature freeze is December 14; submission is December 15, 2026.
