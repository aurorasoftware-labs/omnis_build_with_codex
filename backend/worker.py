import asyncio
import logging
import inspect
import httpx
from pydantic import SecretStr

from backend.config import Settings
from backend.contracts import ACTIVE_STATES, Diagnosis, NormalizedIssue, Plan, Repair, Review, State
from backend.demo_repair import (DemoRepairEdits, concise_demo_context, demo_batch_context, demo_repair_batches,
                                 demo_test_excerpt, patch_from_demo_edits)
from backend.models import ModelProvider
from backend.router import ProviderOutputError, ProviderResponseError, RouterProvider
from backend.patching import prepare_patch, repaired_files
from backend.proof import build_proof
from backend.sandbox import configured_runner, RunnerUnavailable
from backend.security import inspect_changes
from backend.invoice_demo_fixture import INVOICE_FIXTURE_BRANCH, invoice_fixture_index
from backend.repository import fixture_index, github_index, safe_path
from backend.storage import Conflict, Store
from backend.model_settings import effective_settings, resolved_choice
from backend.public_demo import AUTO_DEMO_PREFIX, DEMO_REPOSITORY, TWO_FILE_DEMO_REVISION, LIVE_PREFIX, PublicDemo, is_demo_sample

logger = logging.getLogger(__name__)


class DemoProvidersExhausted(ValueError):
    def __init__(self, message: str, *, can_split: bool):
        super().__init__(message)
        self.can_split = can_split


def validate_citations(diagnosis: Diagnosis, index: dict):
    files = {f["path"]: f for f in index["files"]}
    for citation in diagnosis.evidence:
        file = files.get(citation.path)
        if file is None or citation.line > file["lines"]:
            raise ValueError("Model cited a file or line that was not inspected. Diagnosis rejected.")


def validate_plan(plan: Plan, index: dict):
    paths = {f["path"] for f in index["files"]}
    for change in plan.changes:
        if not safe_path(change.path) or change.path not in paths:
            raise ValueError("Plan targeted an unsafe or uninspected file. Plan rejected.")


class Worker:
    def __init__(self, store: Store, settings: Settings, provider: ModelProvider | None = None, runner=None, public_demo=None):
        self.store, self.settings = store, settings
        self.provider = provider or RouterProvider(settings)
        self.custom_provider = provider is not None
        self.runner = runner or configured_runner(settings)
        self.public_demo = public_demo or PublicDemo()

    def context(self, run: dict, index: dict) -> dict:
        import re
        words = set(re.findall(r"[a-z_]{3,}", (run["title"] + " " + run["description"]).lower()))
        findings = run['artifacts'].get('automatic_inspection', {}).get('data', {}).get('findings', [])
        affected = {finding['path'] for finding in findings}
        def score(file):
            text = (file["path"] + " " + " ".join(s["name"] for s in file["symbols"])).lower()
            return sum(word in text for word in words) + (20 if file['path'] in affected else 0) + (1 if file["path"].endswith(".py") else 0)
        selected, size = [], 0
        for file in sorted(index["files"], key=score, reverse=True):
            if len(selected) >= 12 or size + len(file["content"].encode()) > 90000:
                continue
            selected.append(file)
            size += len(file["content"].encode())
        return {"issue": {"title": run["title"], "actual": run["description"], "expected": run["expected"],
                          "reproduction_steps": run.get("reproduction_steps", ""), "logs": run.get("logs", "")},
                "repository": {"revision": index["revision"], "partial_index": index["truncated"],
                               "files": selected, "all_indexed_paths": [f["path"] for f in index["files"]]},
                "static_findings": [f for f in findings if f['path'] in {s['path'] for s in selected}],
                "test_status": "NOT_RUN"}

    async def model_stage(self, run_id: str, stage: str, context: dict, schema, *, validate=None):
        execution = self.store.agent_start(run_id, stage)
        try:
            if not self.custom_provider:
                run = self.store.get(run_id)
                if run["owner_uid"].startswith(AUTO_DEMO_PREFIX):
                    output, usage = await self.demo_model_stage(run, stage, context, schema, validate=validate)
                else:
                    selected = effective_settings(self.public_demo.model_settings(
                        self.store, self.settings, run["owner_uid"], fixed_fixture=is_demo_sample(run)),
                        run["artifacts"].get("model_routing", {}).get("data") or {})
                    output, usage = await RouterProvider(selected).generate(stage, context, schema)
            else:
                output, usage = await self.provider.generate(stage, context, schema)
            self.store.usage(run_id, stage, self.settings.model_name, usage)
            self.store.agent_finish(execution, "COMPLETED")
            return output
        except asyncio.CancelledError:
            self.store.agent_finish(execution, "INTERRUPTED", "Backend interrupted the model request.")
            raise
        except Exception:
            self.store.agent_finish(execution, "FAILED", "Model request or output validation failed.")
            raise

    async def demo_model_stage(self, run, stage, context, schema, *, validate=None):
        if not (is_demo_sample(run) and self.public_demo.permits(self.settings, run["owner_uid"])):
            raise ValueError("Automatic demo routing is unavailable for this investigation.")
        failed = []
        can_split = False
        for name, provider in self.public_demo.routes(self.settings, stage):
            if failed and self.store.get(run["id"])["state"] == State.CANCELLED:
                raise Conflict("Demo run was cancelled before the next provider attempt.")
            try:
                output, usage = await provider.generate(stage, context, schema)
                if validate is not None:
                    output = validate(output)
            except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError) as exc:
                if isinstance(exc, ProviderResponseError):
                    reason = f"HTTP {exc.status_code}"
                    can_split |= exc.status_code in {413, 422}
                elif isinstance(exc, ProviderOutputError):
                    reason = str(exc)
                    can_split |= exc.token_limit
                elif isinstance(exc, httpx.TimeoutException):
                    reason = "request timed out"
                else:
                    reason = "request or output rejected"
                    can_split |= not isinstance(exc, httpx.HTTPError)
                failed.append(f"{name} ({reason})")
                continue
            if failed:
                self.store.note(run["id"], f"{stage}: accepted {name} after {', '.join(failed)}.")
            return output, usage
        detail = ", ".join(failed) or "no configured providers"
        raise DemoProvidersExhausted(f"No demo provider completed the {stage} stage: {detail}.", can_split=can_split)

    async def action_stage(self, run_id, stage, action):
        execution = self.store.agent_start(run_id, stage)
        try:
            output = action()
            if inspect.isawaitable(output):
                output = await output
            self.store.agent_finish(execution, "COMPLETED")
            return output
        except asyncio.CancelledError:
            self.store.agent_finish(execution, "INTERRUPTED", "Execution interrupted")
            raise
        except Exception:
            self.store.agent_finish(execution, "FAILED", "Stage failed; inspect the workflow event and evidence")
            raise

    async def loop(self):
        while True:
            try:
                pending = self.store.pending()
                if pending:
                    await self.process(pending[0]["id"])
                else:
                    await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Worker iteration failed")
                await asyncio.sleep(1)

    async def process(self, run_id: str):
        run = self.store.get(run_id)
        if not run:
            return
        if not self.custom_provider:
            automatic_demo = run["owner_uid"].startswith(AUTO_DEMO_PREFIX)
            if run["owner_uid"].startswith(LIVE_PREFIX) and (automatic_demo or run["state"] != State.CREATED) and not (
                self.public_demo.permits(self.settings, run["owner_uid"]) and is_demo_sample(run)
            ):
                message = "The public live demo expired or was disabled before the next stage."
                self.store.transition(run_id, State(run["state"]), State.FAILED, message, error=message)
                self.failure_proof(run_id)
                return
            if automatic_demo:
                if "model_routing" not in run["artifacts"]:
                    self.store.artifact(run_id, "model_routing", {"mode": "fallback", "order": self.public_demo.providers(self.settings)})
                await self._process(run_id)
                return
            choice = run["artifacts"].get("model_routing", {}).get("data") or self.store.preferences(run["owner_uid"]).get("model_routing") or {}
            has_explicit_choice = bool(choice)
            try:
                base = self.public_demo.model_settings(self.store, self.settings, run["owner_uid"], fixed_fixture=is_demo_sample(run))
                if "model_routing" not in run["artifacts"]:
                    choice = resolved_choice(base, choice)
                selected = effective_settings(base, choice)
            except ValueError:
                self.store.transition(run_id, State(run["state"]), State.FAILED,
                                      "Saved model selection is no longer available in this server's approved catalog.",
                                      error="Model routing configuration changed. Review settings before creating a new investigation.")
                self.failure_proof(run_id)
                return
            # Store only non-secret routing. Pin it once; account edits cannot
            # change the provider after a plan has been investigated/approved.
            if "model_routing" not in run["artifacts"] and (selected.model_ready or has_explicit_choice):
                self.store.artifact(run_id, "model_routing", choice)
            scoped = Worker(self.store, selected, runner=self.runner, public_demo=self.public_demo)
            await scoped._process(run_id)
            return
        await self._process(run_id)

    async def _process(self, run_id: str):
        try:
            run = self.store.get(run_id)
            if run["state"] == State.SANDBOX_INITIALIZATION:
                await self.execute_repair(run_id)
                return
            if run["state"] == State.CREATED:
                self.store.transition(run_id, State.CREATED, State.REPOSITORY_ANALYSIS,
                                      "Reading source text and extracting Python symbols. Repository code is not executed.")
                index = await self.action_stage(run_id, "repository", lambda: self.load_repository(run))
                guest_paused = run["owner_uid"].startswith("demo-") and not (
                    self.public_demo.permits(self.settings, run["owner_uid"]) and is_demo_sample(run)
                )
                model_ready = self.settings.model_ready or run["owner_uid"].startswith(AUTO_DEMO_PREFIX)
                next_state = State.ISSUE_ANALYSIS if model_ready and not guest_paused else State.AWAITING_CONFIGURATION
                message = f"Indexed {len(index['files'])} files and {sum(len(f['symbols']) for f in index['files'])} symbols. "
                message += ("Guest demo: source exploration is ready. Sign in for live AI investigation. No diagnosis or test results generated." if guest_paused else "Starting model investigation." if model_ready else
                            "AI investigation paused: no model key/name configured. No diagnosis or test results generated.")
                self.store.transition(run_id, State.REPOSITORY_ANALYSIS, next_state, message, ("repository", index))
                if next_state == State.AWAITING_CONFIGURATION:
                    return
            run = self.store.get(run_id)
            if run["state"] != State.ISSUE_ANALYSIS:
                return
            index = run["artifacts"]["repository"]["data"]
            context = self.context(run, index)
            if run['artifacts'].get('inspection_request', {}).get('data', {}).get('mode') == 'automatic':
                from backend.discovery import Discovery, validate_discovery
                discovery = await self.model_stage(run_id, 'discovery', context, Discovery)
                validate_discovery(discovery, context['repository']['files'])
                self.store.artifact(run_id, 'discovery', discovery.model_dump())
                if discovery.candidate is None:
                    raise ValueError('Automatic discovery found no supported repair target in the captured context. No repair plan was created. This is not a bug-free guarantee.')
                context['discovery_hypothesis'] = discovery.candidate.model_dump()
            normalized = await self.model_stage(run_id, "issue", context, NormalizedIssue)
            if any(path not in {f["path"] for f in index["files"]} for path in normalized.relevant_paths):
                raise ValueError("Issue agent referenced an uninspected path.")
            self.store.transition(run_id, State.ISSUE_ANALYSIS, State.DIAGNOSIS,
                                  "Issue normalized. Requesting a source-backed diagnosis (prompt v2).", ("issue", normalized.model_dump()))
            diagnosis = await self.model_stage(run_id, "diagnosis", {**context, "normalized_issue": normalized.model_dump()}, Diagnosis)
            validate_citations(diagnosis, {"files": context["repository"]["files"]})
            self.store.transition(run_id, State.DIAGNOSIS, State.REPAIR_PLANNING,
                                  "Diagnosis schema and source locations validated. Root cause remains an AI hypothesis until tested.",
                                  ("diagnosis", diagnosis.model_dump()))
            plan = await self.model_stage(run_id, "plan", {**context, "diagnosis": diagnosis.model_dump()}, Plan)
            validate_plan(plan, {"files": context["repository"]["files"]})
            self.store.transition(run_id, State.REPAIR_PLANNING, State.AWAITING_APPROVAL,
                                  "Repair plan ready. Human approval is required. No files have been modified.", ("plan", plan.model_dump()))
        except Conflict:
            # Cancellation invalidates any result still in flight.
            return
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            run = self.store.get(run_id)
            if run and run["state"] in ACTIVE_STATES:
                # Only our own validation errors are exposed; transport/provider bodies
                # may contain credentials or source and must not appear in the UI.
                message = str(exc) if type(exc) is ValueError or isinstance(exc, (RunnerUnavailable, ProviderResponseError, ProviderOutputError, DemoProvidersExhausted)) else "Investigation failed. Check connectivity and backend configuration; no unvalidated result was accepted."
                try:
                    self.store.transition(run_id, State(run["state"]), State.FAILED, message, error=message)
                except Conflict:
                    pass
                self.failure_proof(run_id)

    def failure_proof(self, run_id):
        run = self.store.get(run_id)
        if run and "proof" not in run["artifacts"]:
            proof = build_proof(run)
            if run["state"] == State.FAILED:
                proof["verification_status"] = "FAILED"
                proof["concerns"].append(run["error"] or "Workflow failed before full verification.")
            self.store.artifact(run_id, "proof", proof)

    async def load_repository(self, run):
        live_guest = run["owner_uid"].startswith(LIVE_PREFIX)
        if live_guest and not is_demo_sample(run):
            raise ValueError("The live demo requires the approved invoice fixture.")
        if run["source"] == "fixture":
            if live_guest and run["branch"] == INVOICE_FIXTURE_BRANCH:
                return invoice_fixture_index()
            return fixture_index()
        if not live_guest:
            return await self.index_github(run)
        public_settings = self.settings.model_copy(update={"github_token": SecretStr("")})
        revision = run["branch"]
        index = await github_index(DEMO_REPOSITORY, revision, public_settings)
        source_files = {"pricing.py"}
        test_files = {"test_pricing.py"}
        if revision == TWO_FILE_DEMO_REVISION:
            source_files.update(("line_items.py", "discounts.py"))
            test_files.update(("test_line_items.py", "test_discounts.py"))
        if (index.get("revision") != revision or index.get("truncated") or not test_files.issubset(index["test_files"])
                or not source_files.issubset(file["path"] for file in index["files"])):
            raise ValueError("The pinned live-demo snapshot or its original pricing tests could not be captured.")
        return index

    async def index_github(self, run):
        from backend.integrations import GitHub
        from backend.inspection import inspect_github
        index, report = await inspect_github(GitHub(self.store, self.settings), run)
        self.store.artifact(run['id'], 'automatic_inspection', report)
        return index

    async def generate_demo_patch(self, run_id, context, index, plan):
        try:
            return await self.model_stage(run_id, "repair", context, DemoRepairEdits,
                                          validate=lambda proposal: patch_from_demo_edits(index, plan, proposal))
        except DemoProvidersExhausted as exc:
            batches = demo_repair_batches(plan) if exc.can_split else []
            if len(batches) < 2:
                raise
            self.store.note(run_id, f"The full repair returned no usable edits. Trying {len(batches)} smaller batches within the approved plan.")

        edits = []
        for number, batch in enumerate(batches, start=1):
            if self.store.get(run_id)["state"] == State.CANCELLED:
                raise Conflict("Demo run was cancelled before the next patch batch.")

            def validate_batch(proposal):
                patch_from_demo_edits(index, batch, proposal)
                return proposal

            batch_context = demo_batch_context(context, batch, number, len(batches), edits)
            proposal = await self.model_stage(run_id, "repair", batch_context, DemoRepairEdits, validate=validate_batch)
            edits.extend(proposal.edits)
        combined = DemoRepairEdits(summary="Combine the validated source edits for the approved demo repair.", edits=edits)
        return patch_from_demo_edits(index, plan, combined)

    async def execute_repair(self, run_id):
        run = self.store.get(run_id)
        index = run['artifacts']['repository']['data']
        plan_paths = [change['path'] for change in run['artifacts']['plan']['data']['changes']]
        supported = {'py', 'js', 'mjs', 'cjs', 'jsx', 'ts', 'tsx', 'java', 'kt', 'kts', 'c', 'h', 'cpp', 'cc', 'cxx', 'hpp', 'rs', 'go', 'r', 'html', 'css'}
        if self.settings.runner_image == 'omnis-runner:polyglot-v1' and any(path.rsplit('.', 1)[-1].lower() not in supported for path in plan_paths):
            self.store.transition(run_id, State.SANDBOX_INITIALIZATION, State.AWAITING_SANDBOX,
                                  'No installed execution profile matches every changed file. Flutter/Dart is deferred; source investigation and proposal exports remain available.')
            return
        if self.settings.runner_image != 'omnis-runner:polyglot-v1' and (not any(f['path'].endswith('.py') for f in index['files']) or any(not path.endswith('.py') for path in plan_paths)):
            self.store.transition(run_id, State.SANDBOX_INITIALIZATION, State.AWAITING_SANDBOX,
                                  'Source investigation is available. Verified execution requires a matching language runner; the current isolated execution profile is Python/pytest.')
            return
        ready = await self.runner.availability()
        if not ready["available"]:
            self.store.transition(run_id, State.SANDBOX_INITIALIZATION, State.AWAITING_SANDBOX, ready["reason"])
            return
        index = run["artifacts"]["repository"]["data"]
        plan = run["artifacts"]["plan"]["data"]
        self.store.transition(run_id, State.SANDBOX_INITIALIZATION, State.BASELINE_TEST_EXECUTION,
                              "Restricted Docker runner ready. Executing preserved baseline tests before any changes.")
        cancelled = lambda: self.store.get(run_id)["state"] == State.CANCELLED
        baseline = await self.action_stage(run_id, "testing_baseline", lambda: self.runner.execute(index["files"], cancelled))
        self.store.transition(run_id, State.BASELINE_TEST_EXECUTION, State.REPAIR_EXECUTION,
                              f"Baseline captured: exit {baseline['exit_code']}, {baseline['counts']['tests']} tests. Requesting approved source replacements.",
                              ("baseline_tests", baseline))
        context = self.context(run, index)
        automatic_demo = not self.custom_provider and run["owner_uid"].startswith(AUTO_DEMO_PREFIX)
        if automatic_demo:
            context = concise_demo_context(context)
            context.update(approved_plan=plan, baseline_tests=demo_test_excerpt(baseline))
            patch = await self.generate_demo_patch(run_id, context, index, plan)
        else:
            context.update({"approved_plan": plan, "diagnosis": run["artifacts"]["diagnosis"]["data"],
                            "baseline_tests": {**baseline, "stdout": baseline["stdout"][-12000:]}})
            repair = await self.model_stage(run_id, "repair", context, Repair)
            patch = prepare_patch(index, plan, repair)
        self.store.transition(run_id, State.REPAIR_EXECUTION, State.TEST_EXECUTION,
                              f"Validated targeted patch for {len(patch['changes'])} files. Shared repository is unchanged. Running patched snapshot in Docker.", ("patch", patch))
        tests = await self.action_stage(run_id, "testing", lambda: self.runner.execute(repaired_files(index, patch), cancelled))
        self.store.transition(run_id, State.TEST_EXECUTION, State.SECURITY_ANALYSIS,
                              f"Post-change execution captured: exit {tests['exit_code']}, {tests['counts']['tests']} tests. Inspecting changed source.", ("tests", tests))
        security = await self.action_stage(run_id, "security", lambda: inspect_changes(patch))
        self.store.transition(run_id, State.SECURITY_ANALYSIS, State.INDEPENDENT_REVIEW,
                              f"Scoped static checks complete: {len(security['findings'])} findings. Requesting independent fresh-context review.", ("security", security))
        # Fresh context: deliberately omit repair reasoning and diagnosis claims.
        # Supply objective issue/source/patch/execution evidence to the reviewer.
        review_context = self.context(run, index)
        if automatic_demo:
            review_context = concise_demo_context(review_context)
        review_context.update({"actual_patch": {"diff": patch["diff"], "patch_sha256": patch["patch_sha256"], "changed_files": [c["path"] for c in patch["changes"]]},
                               "baseline": demo_test_excerpt(baseline) if automatic_demo else {**baseline, "stdout": baseline["stdout"][-16000:]},
                               "post_change_tests": demo_test_excerpt(tests) if automatic_demo else {**tests, "stdout": tests["stdout"][-16000:]},
                               "security": security, "test_status": "EXECUTED: inspect captured results, do not assume success"})
        review = await self.model_stage(run_id, "review", review_context, Review)
        review_usage = next((entry for entry in reversed(self.store.get(run_id)["usage"]) if entry["stage"] == "review"), {})
        review_data = {**review.model_dump(), "context_independence": "Fresh request; repair reasoning and diagnostic conclusions omitted.",
                       "reviewer_provider": review_usage.get("provider") or self.settings.reviewer_provider or self.settings.provider}
        self.store.transition(run_id, State.INDEPENDENT_REVIEW, State.REPAIR_PROOF_GENERATION,
                              "Independent review recorded. Applying deterministic evidence and verification rules.", ("review", review_data))
        proof = await self.action_stage(run_id, "proof", lambda: build_proof(self.store.get(run_id)))
        verified = proof["verification_status"] in {"VERIFIED", "VERIFIED_WITH_WARNINGS"}
        self.store.transition(run_id, State.REPAIR_PROOF_GENERATION,
                              State.AWAITING_RELEASE_APPROVAL if verified else State.COMPLETED,
                              f"Repair Proof generated: {proof['verification_status']}. " + ("Owner release approval required." if verified else "No release is permitted for this outcome."), ("proof", proof))
        if verified:
            from backend.publication import publish_if_authorized
            await publish_if_authorized(self.store, self.settings, run_id)
