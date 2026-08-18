#!/usr/bin/env python3
"""Figure 4 -- Dislocation and energy (ke hoach UVNS muc 14, Figure 4).

Implemented panels: (a) dislocation density rho_d vs condition, (b)
scratch work W_scratch vs condition (specific energy u_s = W/V_removed
needs a groove-volume estimate not built this session -- see
docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 8.9), (c) mechanism-
classification scatter: per-seed paired difference in F_t,mean (x) vs.
paired difference in D_c (y), colored by condition -- muc 12's
discriminator visualized directly (points falling mostly along one axis
indicate which mechanism dominates). Deferred: nucleation-position panel
(needs analysis/ovito_pipeline.find_nucleation swept across every run,
expensive -- callable per-run but not batched into this figure yet).

Cach dung:
    python analysis/fig04_dislocation_energy.py outputs/results.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperstyle import COLORS, apply_style, figure, panel_label  # noqa: E402
from figutils import plot_metric_vs_condition, read_results  # noqa: E402
from stats_seeds import paired_diff_summary  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results_csv", type=Path, nargs="?", default=PROJECT / "outputs" / "results.csv")
    parser.add_argument("--baseline", default="C0")
    parser.add_argument("--out", type=Path, default=PROJECT / "figures" / "fig04_dislocation_energy.pdf")
    args = parser.parse_args()

    apply_style()
    rows = read_results(args.results_csv) if args.results_csv.exists() else []

    fig, axs = figure(nrows=1, ncols=3, width="double", height=2.4)

    plot_metric_vs_condition(axs[0], rows, "rho_d_Ainv2", color=COLORS["red"], ylabel=r"$\rho_{\mathrm{d}}$ (Å$^{-2}$)")
    plot_metric_vs_condition(axs[1], rows, "W_scratch_eV", color=COLORS["orange"], ylabel=r"$W_{\mathrm{scratch}}$ (eV)")

    conditions = sorted({r.get("condition", "") for r in rows
                         if r.get("condition") and r.get("condition") != args.baseline})
    palette = [COLORS["blue"], COLORS["orange"], COLORS["green"], COLORS["purple"], COLORS["red"]]
    plotted_any = False
    for i, cond in enumerate(conditions):
        try:
            dF = paired_diff_summary(rows, "Ft_mean_nN", args.baseline, cond)
            dDc = paired_diff_summary(rows, "D_c", args.baseline, cond)
        except ValueError:
            continue
        common_seeds = sorted(set(dF["per_seed"]) & set(dDc["per_seed"]), key=str)
        if not common_seeds:
            continue
        xs = [dF["per_seed"][s] for s in common_seeds]
        ys = [dDc["per_seed"][s] for s in common_seeds]
        axs[2].scatter(xs, ys, color=palette[i % len(palette)], label=cond, s=18, zorder=3)
        plotted_any = True
    if plotted_any:
        axs[2].axhline(0, color="0.6", lw=0.6, zorder=1)
        axs[2].axvline(0, color="0.6", lw=0.6, zorder=1)
        axs[2].set_xlabel(r"$\Delta F_{\mathrm{t}}$ (baseline $-$ condition, nN)")
        axs[2].set_ylabel(r"$\Delta D_{\mathrm{c}}$ (baseline $-$ condition)")
        axs[2].legend(loc="best", fontsize=6)
    else:
        axs[2].text(0.5, 0.5, "no paired data", transform=axs[2].transAxes, ha="center", va="center", fontsize=7)
        axs[2].set_axis_off()

    for i, letter in enumerate("abc"):
        panel_label(axs[i], letter)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out)
    fig.savefig(args.out.with_suffix(".png"), dpi=600)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
