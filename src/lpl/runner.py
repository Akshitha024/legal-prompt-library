"""End-to-end runner: load prompts + cases -> run -> aggregate -> chart."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from lpl.evals.aggregate import VersionSummary, detect_regressions, summarize
from lpl.harness.runner import run_version
from lpl.providers.mock import mock_complete, mock_complete_wrong
from lpl.registry.loader import group_by_task, load_eval_cases, load_prompts
from lpl.types import EvalResult
from lpl.viz.charts import (
    cost_per_task_bar,
    pass_rate_delta_hbar,
    pass_rate_grouped_bar,
    per_task_pass_rate_radar,
    tokens_in_out_scatter,
)


def run(root: Path, out_dir: Path, simulate_regression: bool = False) -> dict[str, object]:
    out_dir.mkdir(parents=True, exist_ok=True)
    figs = Path("results/figures")
    prompts = load_prompts(root)
    cases = load_eval_cases(root / "evals" / "cases.yaml")

    by_task = group_by_task(prompts)
    all_results: list[EvalResult] = []
    for task, plist in by_task.items():
        task_cases = [c for c in cases if c.task == task]
        for spec in plist:
            completer = (
                mock_complete_wrong
                if (simulate_regression and spec.version == "v2")
                else mock_complete
            )
            all_results.extend(run_version(spec, task_cases, completer=completer))

    summaries = summarize(all_results)
    prev = [VersionSummary(**asdict(s)) for s in summaries]
    if simulate_regression:
        # The regression simulation flips v2 to mock_complete_wrong. The "prev"
        # baseline against which we measure is the all-pass run, so we
        # synthesize a hypothetical pre-regression set with pass_rate=1.0
        # for v2 entries.
        prev_synth: list[VersionSummary] = []
        for s in summaries:
            if s.version == "v2":
                prev_synth.append(
                    VersionSummary(
                        task=s.task,
                        version=s.version,
                        n=s.n,
                        pass_rate=1.0,
                        mean_tokens_in=s.mean_tokens_in,
                        mean_tokens_out=s.mean_tokens_out,
                        total_cost_usd=s.total_cost_usd,
                    )
                )
            else:
                prev_synth.append(s)
        deltas = detect_regressions(prev_synth, summaries)
    else:
        deltas = []

    pass_rate_grouped_bar(summaries, figs / "pass_rate_by_task_version.png")
    cost_per_task_bar(summaries, figs / "cost_per_task.png")
    tokens_in_out_scatter(summaries, figs / "tokens_in_out.png")
    pass_rate_delta_hbar(deltas, figs / "regressions.png")
    per_task_pass_rate_radar(summaries, figs / "pass_rate_radar.png")

    result = {
        "n_prompts": len(prompts),
        "n_cases": len(cases),
        "summaries": [asdict(s) for s in summaries],
        "regressions": [{"task": t, "version": v, "delta": d} for t, v, d in deltas],
        "_prev_n": len(prev),
    }
    (out_dir / "summary.json").write_text(json.dumps(result, indent=2, default=str))
    return result
