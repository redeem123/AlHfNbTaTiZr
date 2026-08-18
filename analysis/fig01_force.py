#!/usr/bin/env python3
"""Figure 1 -- Model and scratch force (ke hoach UVNS muc 14, Figure 1).

Implemented panels: (a) F_t(x)/F_n(x) for one example run, (b) cycle-
averaged F_t for that run, (c) mean F_t vs vibration condition (all
seeds, reliability-starred against C0). The plan also lists a model
schematic and "delta F vs amplitude" -- deferred (need a rendered model
image and the full amplitude sweep respectively; NOT built this session,
see docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 8.9).

Cach dung:
    python analysis/fig01_force.py outputs/results.csv --example outputs/C1_S1_.../
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperstyle import COLORS, apply_style, figure, panel_label, raw_and_smooth  # noqa: E402
from figutils import plot_metric_vs_condition, read_results  # noqa: E402
from metrics import cycle_averaged, load_scratch_series  # noqa: E402
from logparse import col  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results_csv", type=Path, nargs="?", default=PROJECT / "outputs" / "results.csv")
    parser.add_argument("--example", type=Path, default=None, help="Run dir for panels (a)/(b); default: first row's run_dir under outputs/.")
    parser.add_argument("--freq", type=float, default=None,
                        help="Example-run frequency; default reads run_config.txt.")
    parser.add_argument("--out", type=Path, default=PROJECT / "figures" / "fig01_force.pdf")
    args = parser.parse_args()
    if args.freq is not None and (not np.isfinite(args.freq) or args.freq < 0):
        parser.error("--freq must be finite and non-negative")

    apply_style()
    rows = read_results(args.results_csv) if args.results_csv.exists() else []

    example = args.example
    if example is None and rows:
        example = PROJECT / "outputs" / rows[0]["run_dir"]

    fig, axs = figure(nrows=1, ncols=3, width="double", height=2.4)

    if example is not None and (example / "scratch.log").exists():
        try:
            data = load_scratch_series(example, phase="scratch")
            t = col(data, "time")
            x = col(data, "tool_x")
            raw_and_smooth(axs[0], x, data["Ft_nN"], COLORS["red"], label=r"$F_{\mathrm{t}}$", window=11)
            raw_and_smooth(axs[0], x, data["Fn_nN"], COLORS["blue"], label=r"$F_{\mathrm{n}}$", window=11)
            axs[0].set_xlabel("Tool x (Å)")
            axs[0].set_ylabel("Force (nN)")
            axs[0].legend(loc="best")

            example_freq = args.freq
            if example_freq is None:
                import re
                cfg = example / "run_config.txt"
                text = cfg.read_text(errors="replace") if cfg.exists() else ""
                m_freq = re.search(r"\bfreq=(\S+)", text)
                m_amp = re.search(r"\bamp=(\S+)", text)
                example_freq = float(m_freq.group(1)) if m_freq else 0.0
                if m_amp and float(m_amp.group(1)) == 0:
                    example_freq = 0.0
            cycles, means = cycle_averaged(t, data["Ft_nN"], example_freq)
            axs[1].plot(cycles, means, "o-", color=COLORS["orange"], ms=3)
            axs[1].set_xlabel("Vibration cycle #")
            axs[1].set_ylabel(r"Cycle-averaged $F_{\mathrm{t}}$ (nN)")
        except (FileNotFoundError, KeyError, RuntimeError, ValueError) as exc:
            for ax in axs[:2]:
                ax.text(0.5, 0.5, f"invalid example data: {exc}", transform=ax.transAxes,
                        ha="center", va="center", fontsize=7, wrap=True)
                ax.set_axis_off()
    else:
        for ax in axs[:2]:
            ax.text(0.5, 0.5, "no example run given", transform=ax.transAxes, ha="center", va="center", fontsize=7)
            ax.set_axis_off()

    plot_metric_vs_condition(axs[2], rows, "Ft_mean_nN", color=COLORS["blue"], ylabel=r"$\overline{F_{\mathrm{t}}}$ (nN)")

    for i, letter in enumerate("abc"):
        panel_label(axs[i], letter)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out)
    fig.savefig(args.out.with_suffix(".png"), dpi=600)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
