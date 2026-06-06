"""Load prompts and eval cases from the `prompts/` and `evals/` directories."""

from __future__ import annotations

from pathlib import Path

import yaml

from lpl.types import EvalCase, PromptSpec, TaskName


def load_prompts(root: Path) -> list[PromptSpec]:
    """Recursively load every `*.yaml` under `root/prompts/`."""
    prompts: list[PromptSpec] = []
    base = root / "prompts" if (root / "prompts").exists() else root
    for path in sorted(base.rglob("*.yaml")):
        data = yaml.safe_load(path.read_text())
        prompts.append(PromptSpec.model_validate(data))
    return prompts


def load_eval_cases(eval_yaml: Path) -> list[EvalCase]:
    """Load eval cases from a single YAML file (list of dicts)."""
    data = yaml.safe_load(eval_yaml.read_text())
    return [EvalCase.model_validate(d) for d in data]


def group_by_task(prompts: list[PromptSpec]) -> dict[TaskName, list[PromptSpec]]:
    grouped: dict[TaskName, list[PromptSpec]] = {}
    for p in prompts:
        grouped.setdefault(p.task, []).append(p)
    for plist in grouped.values():
        plist.sort(key=lambda p: p.version)
    return grouped
