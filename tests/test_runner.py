"""End-to-end runner smoke test."""

from __future__ import annotations

from pathlib import Path

from lpl.runner import run

ROOT = Path(__file__).resolve().parents[1]


def test_end_to_end(tmp_path: Path) -> None:
    out = tmp_path / "out"
    result = run(ROOT, out)
    assert result["n_prompts"] == 16
    assert result["n_cases"] == 16
    assert len(result["summaries"]) == 16  # 8 tasks x 2 versions
    assert (out / "summary.json").exists()


def test_simulate_regression_flags_v2(tmp_path: Path) -> None:
    result = run(ROOT, tmp_path / "out", simulate_regression=True)
    regs = result["regressions"]
    assert isinstance(regs, list)
    assert len(regs) >= 1
    assert all(r["version"] == "v2" for r in regs)
