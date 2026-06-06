"""Run one prompt version against the full eval set; aggregate per-version."""

from __future__ import annotations

from collections.abc import Callable

from jinja2 import Environment, StrictUndefined

from lpl.providers.mock import CompletionResult, mock_complete
from lpl.types import EvalCase, EvalResult, PromptSpec

Completer = Callable[[str, str], CompletionResult]

_env = Environment(undefined=StrictUndefined, autoescape=False, keep_trailing_newline=True)


def render(spec: PromptSpec, inputs: dict[str, str]) -> str:
    """Render the prompt template against the case inputs."""
    return _env.from_string(spec.template).render(**inputs)


def grade(case: EvalCase, output: str) -> bool:
    """Apply the case's rubric. Only two rubrics are supported here:
    `exact` (whitespace-normalized exact match) and `substring` (case-insensitive
    substring match). Real deployments would extend this with a regex rubric and
    an LLM-judge rubric.
    """
    out_norm = " ".join(output.split())
    exp_norm = " ".join(case.expected.split())
    if case.rubric == "exact":
        return out_norm == exp_norm
    if case.rubric == "substring":
        return exp_norm.lower() in out_norm.lower()
    raise ValueError(f"unknown rubric {case.rubric}")


def run_version(
    spec: PromptSpec, cases: list[EvalCase], completer: Completer = mock_complete
) -> list[EvalResult]:
    """Run `spec` against the cases for its task."""
    out: list[EvalResult] = []
    for case in cases:
        if case.task != spec.task:
            continue
        prompt = render(spec, case.inputs)
        comp = completer(prompt, case.expected)
        passed = grade(case, comp.text)
        out.append(
            EvalResult(
                case_id=case.case_id,
                task=spec.task,
                version=spec.version,
                passed=passed,
                tokens_in=comp.tokens_in,
                tokens_out=comp.tokens_out,
                cost_usd=comp.cost_usd,
                output=comp.text,
            )
        )
    return out
