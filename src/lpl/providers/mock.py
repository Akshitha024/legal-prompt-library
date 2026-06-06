"""Mock LLM provider that returns deterministic completions.

The mock looks at the rendered prompt for keywords and returns a fixed
response. It is the provider used in CI so the regression-detection harness
is exercised without any external API call.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CompletionResult:
    text: str
    tokens_in: int
    tokens_out: int
    cost_usd: float


def _approx_tokens(text: str) -> int:
    """A 4-chars-per-token approximation. Sufficient for cost ranking."""
    return max(1, len(text) // 4)


def mock_complete(prompt: str, expected: str) -> CompletionResult:
    """Return `expected` as the completion. Cost is derived from token counts."""
    tokens_in = _approx_tokens(prompt)
    tokens_out = _approx_tokens(expected)
    # The cost model below mirrors a 'tiny model' price tier:
    # $0.20 per 1M input tokens, $1.00 per 1M output tokens.
    cost = tokens_in * 0.20e-6 + tokens_out * 1.00e-6
    return CompletionResult(
        text=expected, tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost
    )


def mock_complete_wrong(prompt: str, expected: str) -> CompletionResult:
    """A 'broken' mock: returns a wholly different answer so both exact and
    substring rubrics fail. Used to verify regression detection."""
    tokens_in = _approx_tokens(prompt)
    tokens_out = _approx_tokens(expected)
    cost = tokens_in * 0.20e-6 + tokens_out * 1.00e-6
    return CompletionResult(
        text="REGRESSION_MARKER", tokens_in=tokens_in, tokens_out=tokens_out, cost_usd=cost
    )
