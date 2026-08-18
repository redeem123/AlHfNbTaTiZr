#!/usr/bin/env python3
"""Figure 3 -- Atomic deformation (ke hoach UVNS muc 14, Figure 3).

Implemented panels: (a) participation ratio P_gamma vs condition, (b)
deformation-zone width/depth vs condition, (c) shear-strain distribution
(histogram) for one example run, referenced against that run's OWN
equilibrated frame (muc 9, via analysis/ovito_pipeline.py). Deferred:
D2min panel (computed but not separately plotted here -- reuse
ovito_pipeline.atomic_strain for a custom plot if needed), residual
deformation after relaxation (needs an unload-phase comparison, not
built this session).

Cach dung:
    python analysis/fig03_strain.py outputs/results.csv --example outputs/C1_S1_.../
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperstyle import COLORS, apply_style, figure, panel_label  # noqa: E402
from figutils import condition_order, grouped_mean_std, plot_metric_vs_condition, read_results  # noqa: E402
from logparse import phase_dump_frames  # noqa: E402
# ovito_pipeline is imported lazily below (panel (c) only) so panels (a)/(b)
# work even without OVITO installed.

PROJECT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results_csv", type=Path, nargs="?", default=PROJECT / "outputs" / "results.csv")
    parser.add_argument("--example", type=Path, default=None)
    parser.add_argument("--out", type=Path, default=PROJECT / "figures" / "fig03_strain.pdf")
    args = parser.parse_args()

    apply_style()
    rows = read_results(args.results_csv) if args.results_csv.exists() else []
    example = args.example
    if example is None and rows:
        example = PROJECT / "outputs" / rows[0]["run_dir"]

    fig, axs = figure(nrows=1, ncols=3, width="double", height=2.4)

    plot_metric_vs_condition(axs[0], rows, "strain_participation_ratio", color=COLORS["blue"], ylabel=r"$P_{\gamma}$")

    # Width/depth is 2 series per condition -- draw as two separate
    # metric_vs_condition calls side by side isn't possible on one axes
    # via the shared helper, so build it directly here.
    order = condition_order(rows)
    w = grouped_mean_std(rows, "strain_zone_width_y")
    d = grouped_mean_std(rows, "strain_zone_depth_z")
    order = [c for c in order if c in w or c in d]
    if order:
        x = np.arange(len(order))
        wm = [w.get(c, (0, 0, 0))[0] for c in order]
        ws = [w.get(c, (0, 0, 0))[1] for c in order]
        dm = [d.get(c, (0, 0, 0))[0] for c in order]
        ds = [d.get(c, (0, 0, 0))[1] for c in order]
        axs[1].bar(x - 0.18, wm, yerr=ws, width=0.32, color=COLORS["orange"], label="width (y)", capsize=2)
        axs[1].bar(x + 0.18, dm, yerr=ds, width=0.32, color=COLORS["purple"], label="depth (z)", capsize=2)
        axs[1].set_xticks(x)
        axs[1].set_xticklabels(order)
        axs[1].set_ylabel("Deformation zone (Å)")
        axs[1].legend(loc="best")
    else:
        axs[1].text(0.5, 0.5, "no data", transform=axs[1].transAxes, ha="center", va="center", fontsize=7)
        axs[1].set_axis_off()

    if example is not None:
        equil = phase_dump_frames(example, "equil")
        scratch = phase_dump_frames(example, "scratch")
        if equil and scratch:
            try:
                from ovito_pipeline import atomic_strain
                result = atomic_strain(equil[-1][1], scratch[-1][1])
            except (ImportError, FileNotFoundError, KeyError, RuntimeError, ValueError) as exc:
                axs[2].text(0.5, 0.5, f"OVITO error: {exc}", transform=axs[2].transAxes,
                            ha="center", va="center", fontsize=7, wrap=True)
                axs[2].set_axis_off()
            else:
                axs[2].hist(result["shear"], bins=40, color=COLORS["green"], alpha=0.85)
                axs[2].set_xlabel("Shear strain (per atom)")
                axs[2].set_ylabel("Count")
        else:
            axs[2].text(0.5, 0.5, "no equil+scratch dumps", transform=axs[2].transAxes, ha="center", va="center", fontsize=7)
            axs[2].set_axis_off()
    else:
        axs[2].text(0.5, 0.5, "no example run given", transform=axs[2].transAxes, ha="center", va="center", fontsize=7)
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
