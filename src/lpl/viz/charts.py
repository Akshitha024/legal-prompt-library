"""Five distinct chart families for the prompt library."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from lpl.evals.aggregate import VersionSummary


def _save(fig: Figure, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out, dpi=160)
    plt.close(fig)
    return out


def pass_rate_grouped_bar(summaries: list[VersionSummary], out: Path) -> Path:
    tasks = sorted({s.task for s in summaries})
    versions = sorted({s.version for s in summaries})
    x = np.arange(len(tasks))
    w = 0.8 / max(1, len(versions))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    colors = plt.get_cmap("tab10")
    for i, v in enumerate(versions):
        ys = [
            next((s.pass_rate for s in summaries if s.task == t and s.version == v), 0.0)
            for t in tasks
        ]
        ax.bar(x + i * w - w * (len(versions) - 1) / 2, ys, w, label=v, color=colors(i))
    ax.set_xticks(x)
    ax.set_xticklabels(tasks, rotation=30, ha="right")
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("pass rate")
    ax.set_title("Pass rate by task and version")
    ax.legend()
    return _save(fig, out)


def cost_per_task_bar(summaries: list[VersionSummary], out: Path) -> Path:
    tasks = sorted({s.task for s in summaries})
    versions = sorted({s.version for s in summaries})
    x = np.arange(len(tasks))
    w = 0.8 / max(1, len(versions))
    fig, ax = plt.subplots(figsize=(8.5, 4.5))
    colors = plt.get_cmap("Pastel1")
    for i, v in enumerate(versions):
        ys = [
            next((s.total_cost_usd * 1e6 for s in summaries if s.task == t and s.version == v), 0.0)
            for t in tasks
        ]
        ax.bar(x + i * w - w * (len(versions) - 1) / 2, ys, w, label=v, color=colors(i))
    ax.set_xticks(x)
    ax.set_xticklabels(tasks, rotation=30, ha="right")
    ax.set_ylabel("total cost (USD x 1e6)")
    ax.set_title("Cost per task by version")
    ax.legend()
    return _save(fig, out)


def tokens_in_out_scatter(summaries: list[VersionSummary], out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for v in sorted({s.version for s in summaries}):
        xs = [s.mean_tokens_in for s in summaries if s.version == v]
        ys = [s.mean_tokens_out for s in summaries if s.version == v]
        ax.scatter(xs, ys, label=v, alpha=0.8)
    ax.set_xlabel("mean tokens in")
    ax.set_ylabel("mean tokens out")
    ax.set_title("Token profile by version")
    ax.legend()
    return _save(fig, out)


def pass_rate_delta_hbar(deltas: list[tuple[str, str, float]], out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(8, 4))
    if not deltas:
        ax.text(0.5, 0.5, "no regressions detected", ha="center", va="center", fontsize=14)
        ax.set_axis_off()
        return _save(fig, out)
    labels = [f"{t}@{v}" for t, v, _ in deltas]
    values = [d for _, _, d in deltas]
    colors = ["#c25a4f" if v < 0 else "#5b8d4a" for v in values]
    ax.barh(labels, values, color=colors)
    ax.set_xlabel("delta pass-rate (curr - prev)")
    ax.set_title("Pass-rate regressions")
    return _save(fig, out)


def per_task_pass_rate_radar(summaries: list[VersionSummary], out: Path) -> Path:
    versions = sorted({s.version for s in summaries})
    tasks = sorted({s.task for s in summaries})
    angles = np.linspace(0, 2 * np.pi, len(tasks), endpoint=False).tolist()
    angles += angles[:1]
    fig, ax = plt.subplots(figsize=(6, 6), subplot_kw={"projection": "polar"})
    for v in versions:
        vals = [
            next((s.pass_rate for s in summaries if s.task == t and s.version == v), 0.0)
            for t in tasks
        ]
        vals += vals[:1]
        ax.plot(angles, vals, label=v)
        ax.fill(angles, vals, alpha=0.1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(tasks, fontsize=8)
    ax.set_ylim(0, 1)
    ax.set_title("Per-task pass rate (radar)")
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    return _save(fig, out)
