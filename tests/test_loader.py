"""Tests for prompt + eval loaders."""

from __future__ import annotations

from pathlib import Path

from lpl.registry.loader import group_by_task, load_eval_cases, load_prompts
from lpl.types import TaskName

ROOT = Path(__file__).resolve().parents[1]


def test_load_all_prompts() -> None:
    prompts = load_prompts(ROOT)
    assert len(prompts) == 16  # 8 tasks x 2 versions


def test_each_task_has_at_least_two_versions() -> None:
    grouped = group_by_task(load_prompts(ROOT))
    for task, plist in grouped.items():
        assert len(plist) >= 2, f"{task} has only {len(plist)} version(s)"


def test_load_eval_cases_returns_all() -> None:
    cases = load_eval_cases(ROOT / "evals" / "cases.yaml")
    assert len(cases) == 16
    assert {c.task for c in cases} == set(TaskName)


def test_every_task_has_at_least_one_case() -> None:
    cases = load_eval_cases(ROOT / "evals" / "cases.yaml")
    seen = {c.task for c in cases}
    assert seen == set(TaskName)
