from enum import StrEnum
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class State(StrEnum):
    CREATED = "CREATED"
    REPOSITORY_ANALYSIS = "REPOSITORY_ANALYSIS"
    AWAITING_CONFIGURATION = "AWAITING_CONFIGURATION"
    ISSUE_ANALYSIS = "ISSUE_ANALYSIS"
    DIAGNOSIS = "DIAGNOSIS"
    REPAIR_PLANNING = "REPAIR_PLANNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"
    AWAITING_SANDBOX = "AWAITING_SANDBOX"
    SANDBOX_INITIALIZATION = "SANDBOX_INITIALIZATION"
    BASELINE_TEST_EXECUTION = "BASELINE_TEST_EXECUTION"
    REPAIR_EXECUTION = "REPAIR_EXECUTION"
    TEST_EXECUTION = "TEST_EXECUTION"
    SECURITY_ANALYSIS = "SECURITY_ANALYSIS"
    INDEPENDENT_REVIEW = "INDEPENDENT_REVIEW"
    REPAIR_PROOF_GENERATION = "REPAIR_PROOF_GENERATION"
    AWAITING_RELEASE_APPROVAL = "AWAITING_RELEASE_APPROVAL"
    RELEASE_PREPARATION = "RELEASE_PREPARATION"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


TRANSITIONS = {
    State.CREATED: {State.REPOSITORY_ANALYSIS},
    State.REPOSITORY_ANALYSIS: {State.ISSUE_ANALYSIS, State.AWAITING_CONFIGURATION},
    State.AWAITING_CONFIGURATION: {State.ISSUE_ANALYSIS},
    State.ISSUE_ANALYSIS: {State.DIAGNOSIS},
    State.DIAGNOSIS: {State.REPAIR_PLANNING},
    State.REPAIR_PLANNING: {State.AWAITING_APPROVAL},
    State.AWAITING_APPROVAL: {State.AWAITING_SANDBOX},
    State.AWAITING_SANDBOX: {State.SANDBOX_INITIALIZATION},
    State.SANDBOX_INITIALIZATION: {State.BASELINE_TEST_EXECUTION, State.AWAITING_SANDBOX},
    State.BASELINE_TEST_EXECUTION: {State.REPAIR_EXECUTION},
    State.REPAIR_EXECUTION: {State.TEST_EXECUTION},
    State.TEST_EXECUTION: {State.SECURITY_ANALYSIS},
    State.SECURITY_ANALYSIS: {State.INDEPENDENT_REVIEW},
    State.INDEPENDENT_REVIEW: {State.REPAIR_PROOF_GENERATION},
    State.REPAIR_PROOF_GENERATION: {State.AWAITING_RELEASE_APPROVAL, State.COMPLETED},
    State.AWAITING_RELEASE_APPROVAL: {State.RELEASE_PREPARATION},
    State.RELEASE_PREPARATION: {State.COMPLETED},
    State.COMPLETED: set(),
    State.FAILED: set(),
    State.CANCELLED: set(),
}
TERMINAL_STATES = {State.COMPLETED, State.FAILED, State.CANCELLED}
PAUSED_STATES = {State.AWAITING_CONFIGURATION, State.AWAITING_APPROVAL, State.AWAITING_SANDBOX, State.AWAITING_RELEASE_APPROVAL}
ACTIVE_STATES = set(State) - TERMINAL_STATES - PAUSED_STATES


class RunInput(BaseModel):
    source: Literal["fixture", "github"] = "fixture"
    repository: str = Field(default="aurora-labs/checkout-fixture", max_length=120)
    branch: str = Field(default="main", min_length=1, max_length=200)
    title: str = Field(min_length=5, max_length=160)
    description: str = Field(min_length=15, max_length=6000)
    expected: str = Field(min_length=5, max_length=2000)
    reproduction_steps: str = Field(default="", max_length=4000)
    logs: str = Field(default="", max_length=20000)

    @field_validator("title", "description", "expected", "branch")
    @classmethod
    def nonblank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Must not be blank")
        return value

    @field_validator("repository")
    @classmethod
    def repository_slug(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,99}/[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}", value):
            raise ValueError("Use owner/repository, without a URL")
        if any(part in {".", ".."} for part in value.split("/")):
            raise ValueError("Invalid repository")
        return value


class StrictOutput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Citation(StrictOutput):
    path: str
    line: int = Field(ge=1)
    explanation: str = Field(min_length=1, max_length=1200)


class Diagnosis(StrictOutput):
    root_cause: str = Field(min_length=10, max_length=5000)
    confidence: Literal["low", "medium", "high"]
    evidence: list[Citation] = Field(min_length=1, max_length=12)
    alternatives: list[str] = Field(max_length=8)


class PlannedChange(StrictOutput):
    path: str
    rationale: str = Field(min_length=5, max_length=2000)


class Plan(StrictOutput):
    summary: str = Field(min_length=10, max_length=3000)
    changes: list[PlannedChange] = Field(min_length=1, max_length=8)
    risks: list[str] = Field(min_length=1, max_length=10)
    tests: list[str] = Field(min_length=1, max_length=10)


class ApprovalInput(BaseModel):
    plan_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class Replacement(StrictOutput):
    path: str = Field(min_length=1, max_length=240)
    original_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    content: str = Field(max_length=48000)


class Repair(StrictOutput):
    summary: str = Field(min_length=10, max_length=3000)
    replacements: list[Replacement] = Field(min_length=1, max_length=8)


class Review(StrictOutput):
    decision: Literal["approve", "reject", "needs_changes"]
    summary: str = Field(min_length=10, max_length=5000)
    concerns: list[str] = Field(max_length=20)
    required_corrections: list[str] = Field(max_length=20)
    tests_adequate: bool


class NormalizedIssue(StrictOutput):
    expected_behavior: str
    actual_behavior: str
    reproduction_steps: list[str]
    missing_information: list[str]
    relevant_paths: list[str]


class ReleaseInput(BaseModel):
    proof_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    action: Literal["download", "github_pr"] = "download"
