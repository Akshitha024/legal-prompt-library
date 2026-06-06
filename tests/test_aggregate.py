"""Tests for the aggregation + regression detection."""

from __future__ import annotations

from lpl.evals.aggregate import VersionSummary, detect_regressions, summarize
from lpl.types import EvalResult, TaskName


def _result(task: TaskName, version: str, passed: bool) -> EvalResult:
    return EvalResult(
        case_id="c",
        task=task,
        version=version,
        passed=passed,
        tokens_in=10,
        tokens_out=5,
        cost_usd=0.0001,
    )


def test_summarize_buckets_by_task_and_version() -> None:
    rows = [
        _result(TaskName.CITATION_FORMAT, "v1", True),
        _result(TaskName.CITATION_FORMAT, "v1", False),
        _result(TaskName.CITATION_FORMAT, "v2", True),
    ]
    out = summarize(rows)
    assert len(out) == 2
    by_v = {s.version: s for s in out}
    assert by_v["v1"].pass_rate == 0.5
    assert by_v["v2"].pass_rate == 1.0


def test_detect_regressions_flags_drop() -> None:
    prev = [
        VersionSummary(
            task="citation_format",
            version="v2",
            n=2,
            pass_rate=1.0,
            mean_tokens_in=10,
            mean_tokens_out=5,
            total_cost_usd=0.0,
        ),
    ]
    curr = [
        VersionSummary(
            task="citation_format",
            version="v2",
            n=2,
            pass_rate=0.5,
            mean_tokens_in=10,
            mean_tokens_out=5,
            total_cost_usd=0.0,
        ),
    ]
    deltas = detect_regressions(prev, curr)
    assert len(deltas) == 1
    assert deltas[0][2] == -0.5


def test_detect_regressions_ignores_below_threshold() -> None:
    prev = [
        VersionSummary(
            task="citation_format",
            version="v2",
            n=10,
            pass_rate=1.0,
            mean_tokens_in=10,
            mean_tokens_out=5,
            total_cost_usd=0.0,
        ),
    ]
    curr = [
        VersionSummary(
            task="citation_format",
            version="v2",
            n=10,
            pass_rate=0.98,
            mean_tokens_in=10,
            mean_tokens_out=5,
            total_cost_usd=0.0,
        ),
    ]
    assert detect_regressions(prev, curr) == []
