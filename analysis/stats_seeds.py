#!/usr/bin/env python3
"""Paired-seed statistics across a vibration matrix (ke hoach UVNS muc 13).

Statistical unit is the CHEMICAL CONFIGURATION (S1..S5), not individual
timesteps -- for each seed Sj, pairs the baseline condition (default C0,
no vibration) against every other condition, computes:

    Delta_metric_j = metric_baseline_j - metric_condition_j

then reports mean paired difference, std across seeds, bootstrap 95% CI,
Cohen's d effect size, and the per-seed values. An effect is "reliable"
when CI_95%(Delta) does not straddle 0 (muc 13: "CI_95%(Delta F) > 0").

Cach dung:
    python analysis/stats_seeds.py outputs/results.csv
    python analysis/stats_seeds.py outputs/results.csv --metric D_c --baseline C0
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np

# Metrics the plan explicitly calls out as candidates for this analysis
# (muc 13: "co the ap dung ... cho D_c, F_t,contact, P_gamma, rho_d, u_s").
DEFAULT_METRICS = (
    "Ft_mean_nN", "D_c", "Ft_contact_nN",
    "strain_participation_ratio", "rho_d_Ainv2",
)


def load_results(csv_path: Path) -> list[dict]:
    with csv_path.open("r", newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return [r for r in rows if r.get("analysis_valid_for_physics", "1") != "0"]


def group_by_seed(rows: list[dict], condition: str, seed_col: str = "seed_id",
                   condition_col: str = "condition") -> dict[str, dict]:
    """seed_id -> row, restricted to one condition. Assumes at most one row
    per (condition, seed) pair -- true for scripts/run_matrix_vibration.sh's
    output naming."""
    out = {}
    for row in rows:
        if row.get(condition_col) == condition:
            seed = row.get(seed_col)
            if seed in out:
                raise ValueError(f"Duplicate ({condition_col}={condition}, {seed_col}={seed}) rows")
            out[seed] = row
    return out


def bootstrap_ci(diffs: np.ndarray, n_boot: int = 10000, ci: float = 0.95, seed: int = 0) -> tuple[float, float]:
    if len(diffs) == 0:
        return float("nan"), float("nan")
    if len(diffs) == 1:
        # Bootstrap of a single point is degenerate -- report the point twice.
        return float(diffs[0]), float(diffs[0])
    if n_boot < 1 or not 0 < ci < 1:
        raise ValueError("n_boot must be positive and ci must be in (0, 1)")
    rng = np.random.default_rng(seed)
    n = len(diffs)
    boot_means = np.array([rng.choice(diffs, size=n, replace=True).mean() for _ in range(n_boot)])
    lo_pct, hi_pct = (1 - ci) / 2 * 100, (1 + ci) / 2 * 100
    return float(np.percentile(boot_means, lo_pct)), float(np.percentile(boot_means, hi_pct))


def cohens_d(diffs: np.ndarray) -> float:
    """One-sample Cohen's d (paired difference vs. 0)."""
    if len(diffs) < 2 or np.std(diffs, ddof=1) == 0:
        return float("nan")
    return float(np.mean(diffs) / np.std(diffs, ddof=1))


def paired_diff_summary(rows: list[dict], metric: str, baseline: str, condition: str,
                         seed_col: str = "seed_id") -> dict:
    base = group_by_seed(rows, baseline, seed_col)
    cond = group_by_seed(rows, condition, seed_col)
    common = sorted(set(base) & set(cond), key=lambda s: str(s))

    per_seed: dict[str, float] = {}
    for s in common:
        try:
            b = float(base[s][metric])
            c = float(cond[s][metric])
        except (KeyError, TypeError, ValueError):
            continue
        if not np.isfinite(b) or not np.isfinite(c):
            continue
        per_seed[s] = b - c

    diffs = np.array(list(per_seed.values()), dtype=float)
    lo, hi = bootstrap_ci(diffs)
    # Two-sided reliability (CI excludes 0 on EITHER side): most of the
    # plan's hypotheses (H2-H5, muc 15) are non-directional ("!="), so a
    # confidently NEGATIVE diff is just as reliable as a positive one.
    # Only H1 (force) is framed one-sided ("Delta F > 0" if vibration is
    # expected to reduce force) -- (lo > 0) alone would ALSO satisfy this
    # two-sided check, so this stays correct for H1 too.
    # With fewer than two independent chemical configurations, a degenerate
    # bootstrap interval is not evidence of reproducibility.
    reliable = bool(len(diffs) >= 2 and (lo > 0 or hi < 0))
    return {
        "metric": metric,
        "baseline": baseline,
        "condition": condition,
        "n_seeds": len(diffs),
        "mean_diff": float(np.mean(diffs)) if len(diffs) else float("nan"),
        "std_diff": float(np.std(diffs, ddof=1)) if len(diffs) > 1 else float("nan"),
        "ci95_lo": lo,
        "ci95_hi": hi,
        "reliable": reliable,
        "cohens_d": cohens_d(diffs),
        "per_seed": per_seed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results_csv", type=Path)
    parser.add_argument("--baseline", default="C0")
    parser.add_argument("--metric", action="append", default=None,
                         help="Metric column(s) to analyze; repeatable. Default: a standard set.")
    args = parser.parse_args()
    if not args.baseline:
        parser.error("--baseline must not be empty")

    rows = load_results(args.results_csv)
    if not rows:
        print(f"No rows in {args.results_csv}")
        return 1

    conditions = sorted({r.get("condition", "") for r in rows
                         if r.get("condition") and r.get("condition") != args.baseline})
    metrics = args.metric or [m for m in DEFAULT_METRICS if any(m in row for row in rows)]

    if not conditions:
        print(f"Only baseline condition '{args.baseline}' present -- nothing to compare against.")
        return 1
    if not metrics:
        print("No requested/default metric columns found.")
        return 1

    for metric in metrics:
        print(f"\n=== {metric} (baseline={args.baseline}) ===")
        for cond in conditions:
            try:
                s = paired_diff_summary(rows, metric, args.baseline, cond)
            except ValueError as exc:
                print(f"  {cond}: ERROR: {exc}")
                continue
            if s["n_seeds"] == 0:
                print(f"  {cond}: no paired seeds found")
                continue
            reliability = "RELIABLE" if s["reliable"] else "not reliable (CI crosses 0)"
            print(f"  {cond}: n={s['n_seeds']}  mean_diff={s['mean_diff']:.4g}  "
                  f"std={s['std_diff']:.4g}  CI95=[{s['ci95_lo']:.4g}, {s['ci95_hi']:.4g}]  "
                  f"d={s['cohens_d']:.3g}  -> {reliability}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
