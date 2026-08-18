#!/usr/bin/env python3
"""Shared helpers for the 4 publication figures (ke hoach UVNS muc 14):
reading results.csv (analysis/collect_results.py) and drawing the
"metric vs condition, mean +/- std across seeds, reliability starred"
panel that Figures 1/2/4 all need in some form.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from stats_seeds import paired_diff_summary  # noqa: E402


def read_results(csv_path: Path) -> list[dict]:
    with Path(csv_path).open("r", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r for r in rows if r.get("analysis_valid_for_physics", "1") != "0"]


def condition_order(rows: list[dict], baseline: str = "C0") -> list[str]:
    others = sorted({r.get("condition", "") for r in rows
                     if r.get("condition") and r.get("condition") != baseline})
    present = [baseline] if any(r.get("condition") == baseline for r in rows) else []
    return present + others


def grouped_mean_std(rows: list[dict], metric: str) -> dict[str, tuple[float, float, int]]:
    """condition -> (mean, std, n_seeds), skipping missing/NaN values."""
    by_cond: dict[str, list[float]] = {}
    for r in rows:
        try:
            v = float(r[metric])
        except (KeyError, TypeError, ValueError):
            continue
        if not np.isfinite(v):
            continue
        condition = r.get("condition")
        if not condition:
            continue
        by_cond.setdefault(condition, []).append(v)
    out = {}
    for cond, vals in by_cond.items():
        arr = np.asarray(vals)
        std = float(arr.std(ddof=1)) if len(arr) > 1 else 0.0
        out[cond] = (float(arr.mean()), std, len(arr))
    return out


def plot_metric_vs_condition(ax, rows: list[dict], metric: str, baseline: str = "C0",
                              color: str = "#0173B2", ylabel: str | None = None) -> None:
    """Bar chart of `metric` grouped by condition (mean +/- std across
    seeds), baseline first, with a "*" above any condition whose paired
    difference from baseline is statistically reliable (analysis/stats_seeds.py)."""
    order = condition_order(rows, baseline)
    grouped = grouped_mean_std(rows, metric)
    order = [c for c in order if c in grouped]
    if not order:
        ax.text(0.5, 0.5, f"no data for {metric}", transform=ax.transAxes, ha="center", va="center", fontsize=7)
        ax.set_axis_off()
        return

    means = [grouped[c][0] for c in order]
    stds = [grouped[c][1] for c in order]
    x = np.arange(len(order))
    ax.bar(x, means, yerr=stds, color=color, capsize=3, width=0.6, zorder=2, alpha=0.75)
    for xi, cond in zip(x, order):
        vals = []
        for row in rows:
            if row.get("condition") != cond:
                continue
            try:
                value = float(row[metric])
            except (KeyError, TypeError, ValueError):
                continue
            if np.isfinite(value):
                vals.append(value)
        if vals:
            jitter = np.linspace(-0.08, 0.08, len(vals)) if len(vals) > 1 else np.array([0.0])
            ax.scatter(xi + jitter, vals, s=10, facecolor="white", edgecolor="#222222",
                       linewidth=0.5, zorder=4)
    ax.set_xticks(x)
    ax.set_xticklabels(order)
    if ylabel:
        ax.set_ylabel(ylabel)

    if baseline in order:
        y_top = max((m + s) for m, s in zip(means, stds)) if means else 0.0
        for cond in order:
            if cond == baseline:
                continue
            try:
                summary = paired_diff_summary(rows, metric, baseline, cond)
            except ValueError:
                continue
            if summary["reliable"]:
                xi = order.index(cond)
                ax.text(xi, y_top * 1.05 if y_top else 0.05, "*", ha="center", va="bottom",
                        fontsize=10, color="#111111")
