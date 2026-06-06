"""Type definitions for the prompt library."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field


class TaskName(StrEnum):
    CLAUSE_EXTRACTION = "clause_extraction"
    CITATION_FORMAT = "citation_format"
    HOLDING_SUMMARY = "holding_summary"
    STATUTE_INTERPRETATION = "statute_interpretation"
    ISSUE_SPOTTING = "issue_spotting"
    REDLINE_EXPLANATION = "redline_explanation"
    CONTRACT_QA = "contract_qa"
    CASE_BRIEF = "case_brief"


class PromptSpec(BaseModel):
    """A single versioned prompt entry."""

    task: TaskName
    version: str = Field(..., description="Semantic version, e.g. v1, v2, v2.1")
    template: str = Field(..., description="Jinja2 template body")
    variables: list[str] = Field(default_factory=list)
    notes: str = ""


class EvalCase(BaseModel):
    """A single (input, expected_output) pair for one task."""

    case_id: str
    task: TaskName
    inputs: dict[str, str]
    expected: str
    rubric: str = "exact"


class EvalResult(BaseModel):
    """Result of running one prompt version against one eval case."""

    case_id: str
    task: TaskName
    version: str
    passed: bool
    tokens_in: int
    tokens_out: int
    cost_usd: float
    output: str = ""
