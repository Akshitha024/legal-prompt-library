"""Aggregate per-version results into headline metrics."""

from __future__ import annotations

from dataclasses import dataclass

from lpl.types import EvalResult


@dataclass
class VersionSummary:
    task: str
    version: str
    n: int
    pass_rate: float
    mean_tokens_in: float
    mean_tokens_out: float
    total_cost_usd: float


def summarize(results: list[EvalResult]) -> list[VersionSummary]:
    """Bucket results by (task, version) and reduce."""
    buckets: dict[tuple[str, str], list[EvalResult]] = {}
    for r in results:
        buckets.setdefault((r.task.value, r.version), []).append(r)
    summaries: list[VersionSummary] = []
    for (task, version), rs in sorted(buckets.items()):
        n = len(rs)
        summaries.append(
            VersionSummary(
                task=task,
                version=version,
                n=n,
                pass_rate=sum(r.passed for r in rs) / n,
                mean_tokens_in=sum(r.tokens_in for r in rs) / n,
                mean_tokens_out=sum(r.tokens_out for r in rs) / n,
                total_cost_usd=sum(r.cost_usd for r in rs),
            )
        )
    return summaries


def detect_regressions(
    prev: list[VersionSummary], curr: list[VersionSummary], pass_rate_threshold: float = 0.05
) -> list[tuple[str, str, float]]:
    """Return (task, version, delta_pass_rate) for any version whose pass-rate
    dropped by more than `pass_rate_threshold` versus the same (task, version)
    in `prev`."""
    prev_idx = {(s.task, s.version): s.pass_rate for s in prev}
    regressions: list[tuple[str, str, float]] = []
    for s in curr:
        before = prev_idx.get((s.task, s.version))
        if before is None:
            continue
        delta = s.pass_rate - before
        if delta < -pass_rate_threshold:
            regressions.append((s.task, s.version, delta))
    return regressions
