"""Automatic investigation may legitimately find no supported repair target."""
from pydantic import BaseModel, ConfigDict, Field


class Candidate(BaseModel):
    model_config = ConfigDict(extra='forbid')
    path: str
    line: int = Field(ge=1)
    description: str = Field(min_length=10, max_length=2000)
    expected_behavior: str = Field(min_length=5, max_length=1200)


class Discovery(BaseModel):
    model_config = ConfigDict(extra='forbid')
    summary: str = Field(min_length=5, max_length=2000)
    candidate: Candidate | None


def validate_discovery(report, files):
    if report.candidate:
        file = next((f for f in files if f['path'] == report.candidate.path), None)
        if file is None or report.candidate.line > max(file['lines'], 1):
            raise ValueError('Automatic discovery cited an uninspected source location.')
