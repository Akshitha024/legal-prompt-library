"""Tests for the render/grade/run_version harness."""

from __future__ import annotations

import pytest

from lpl.harness.runner import grade, render, run_version
from lpl.providers.mock import mock_complete, mock_complete_wrong
from lpl.types import EvalCase, PromptSpec, TaskName


def _spec() -> PromptSpec:
    return PromptSpec(
        task=TaskName.CITATION_FORMAT,
        version="v1",
        template="Citation: {{ raw }}",
        variables=["raw"],
    )


def _case() -> EvalCase:
    return EvalCase(
        case_id="c-1",
        task=TaskName.CITATION_FORMAT,
        inputs={"raw": "X v Y"},
        expected="Citation: X v Y",
        rubric="exact",
    )


def test_render_substitutes_variables() -> None:
    assert render(_spec(), {"raw": "X v Y"}) == "Citation: X v Y"


def test_grade_exact() -> None:
    assert grade(_case(), "Citation: X v Y") is True
    assert grade(_case(), "different") is False


def test_grade_unknown_rubric_raises() -> None:
    case = _case()
    case.rubric = "unknown"
    with pytest.raises(ValueError, match="unknown rubric"):
        grade(case, "x")


def test_run_version_filters_by_task() -> None:
    spec = _spec()
    cases = [
        _case(),
        EvalCase(
            case_id="c-2", task=TaskName.HOLDING_SUMMARY, inputs={}, expected="x", rubric="exact"
        ),
    ]
    results = run_version(spec, cases, completer=mock_complete)
    assert len(results) == 1
    assert results[0].task == TaskName.CITATION_FORMAT


def test_mock_wrong_completes_to_regression_marker() -> None:
    spec = _spec()
    results = run_version(spec, [_case()], completer=mock_complete_wrong)
    assert "REGRESSION_MARKER" in results[0].output
    assert results[0].passed is False
