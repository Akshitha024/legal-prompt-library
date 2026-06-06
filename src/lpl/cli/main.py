"""Typer CLI for the prompt library."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from lpl.runner import run

app = typer.Typer(no_args_is_help=True, help="Versioned legal prompt library + CI harness.")
console = Console()


@app.command()
def evaluate(
    root: Path = typer.Option(Path("."), help="Repo root containing prompts/ and evals/"),
    out_dir: Path = typer.Option(Path("runs/latest")),
    simulate_regression: bool = typer.Option(False, help="Force v2 prompts to fail"),
) -> None:
    """Run every prompt version against every eval case for its task."""
    result = run(root, out_dir, simulate_regression=simulate_regression)
    console.print_json(
        json.dumps({k: v for k, v in result.items() if k != "summaries"}, default=str)
    )


@app.command()
def report(out_dir: Path = typer.Option(Path("runs/latest"))) -> None:
    """Pretty-print per-version pass rate and cost."""
    data = json.loads((out_dir / "summary.json").read_text())
    table = Table(title="Per (task, version) summary")
    for col in (
        "task",
        "version",
        "n",
        "pass_rate",
        "mean_tokens_in",
        "mean_tokens_out",
        "total_cost_usd",
    ):
        table.add_column(col)
    for s in data["summaries"]:
        table.add_row(
            s["task"],
            s["version"],
            str(s["n"]),
            f"{s['pass_rate']:.2f}",
            f"{s['mean_tokens_in']:.1f}",
            f"{s['mean_tokens_out']:.1f}",
            f"${s['total_cost_usd']:.6f}",
        )
    console.print(table)


if __name__ == "__main__":
    app()
