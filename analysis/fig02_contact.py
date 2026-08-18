#!/usr/bin/env python3
"""Figure 2 -- Contact mechanics (ke hoach UVNS muc 14, Figure 2).

Implemented panels: (a) contact duty cycle D_c vs condition, (b) phase-
averaged F_n over one vibration period for an example run, (c) F_t during
contact only (F_t,contact) vs condition -- THE panel that discriminates
contact-intermittency (Truong hop A, muc 12.1) from plasticity change
(Truong hop B, muc 12.2): if (a) drops but (c) stays flat, it's A; if (c)
also drops, it's B. Deferred: instantaneous depth-in-cycle, contact
atom-count/area (need per-frame contact-area estimation, not built this
session).

Cach dung:
    python analysis/fig02_contact.py outputs/results.csv --example outputs/C1_S1_.../
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperstyle import COLORS, apply_style, figure, panel_label  # noqa: E402
from figutils import plot_metric_vs_condition, read_results  # noqa: E402
from metrics import load_scratch_series, phase_average_signal  # noqa: E402
from logparse import col  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results_csv", type=Path, nargs="?", default=PROJECT / "outputs" / "results.csv")
    parser.add_argument("--example", type=Path, default=None)
    parser.add_argument("--freq", type=float, default=None,
                        help="Example-run frequency; default reads run_config.txt.")
    parser.add_argument("--f-th", type=float, default=0.05,
                        help="Compressive contact threshold, nN.")
    parser.add_argument("--out", type=Path, default=PROJECT / "figures" / "fig02_contact.pdf")
    args = parser.parse_args()
    if not np.isfinite(args.f_th) or args.f_th < 0:
        parser.error("--f-th must be finite and non-negative")
    if args.freq is not None and (not np.isfinite(args.freq) or args.freq < 0):
        parser.error("--freq must be finite and non-negative")

    apply_style()
    rows = read_results(args.results_csv) if args.results_csv.exists() else []
    example = args.example
    if example is None and rows:
        example = PROJECT / "outputs" / rows[0]["run_dir"]

    fig, axs = figure(nrows=1, ncols=3, width="double", height=2.4)

    plot_metric_vs_condition(axs[0], rows, "D_c", color=COLORS["green"], ylabel=r"$D_{\mathrm{c}}$")

    if example is not None and (example / "scratch.log").exists():
        try:
            data = load_scratch_series(example, phase="scratch")
            t = col(data, "time")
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
            _, bin_means = phase_average_signal(t, data["Fn_nN"], example_freq, n_bins=36)
            phase_axis = (np.arange(len(bin_means)) + 0.5) / len(bin_means)
            axs[1].plot(phase_axis, bin_means, "-o", color=COLORS["purple"], ms=3)
            axs[1].set_xlabel("Vibration phase (cycle fraction)" if example_freq > 0 else "No-vibration reference")
            axs[1].set_ylabel(r"Phase-averaged $F_{\mathrm{n}}$ (nN)")
        except (FileNotFoundError, KeyError, RuntimeError, ValueError) as exc:
            axs[1].text(0.5, 0.5, f"invalid example data: {exc}", transform=axs[1].transAxes,
                        ha="center", va="center", fontsize=7, wrap=True)
            axs[1].set_axis_off()
    else:
        axs[1].text(0.5, 0.5, "no example run given", transform=axs[1].transAxes, ha="center", va="center", fontsize=7)
        axs[1].set_axis_off()

    plot_metric_vs_condition(axs[2], rows, "Ft_contact_nN", color=COLORS["red"], ylabel=r"$F_{\mathrm{t,contact}}$ (nN)")

    for i, letter in enumerate("abc"):
        panel_label(axs[i], letter)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out)
    fig.savefig(args.out.with_suffix(".png"), dpi=600)
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
