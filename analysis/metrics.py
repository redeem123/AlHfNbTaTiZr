#!/usr/bin/env python3
"""Force / contact-mechanics metrics for one UVNS run (ke hoach UVNS muc 8).

Builds on analysis/logparse.py's already-validated log/dump parsers. This
module answers the plan's central question for a single run: does the
mean force drop because contact got shorter (contact intermittency,
muc 8.5-8.6), or because the material itself got softer while in contact
(defect-mediated plasticity)?

Cach dung (CLI, tom tat nhanh 1 run -- pha cao):
    python analysis/metrics.py outputs/<run>   # reads amp/freq from run_config.txt

Dung nhu thu vien (collect_results.py, cac script hinh):
    from metrics import load_scratch_series, force_summary, contact_duty_cycle, ...
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logparse import col, parse_phase_log  # noqa: E402

EV_A_TO_NN = 1.602176634  # 1 eV/A = 1.602176634 nN


def load_scratch_series(run_dir: Path, phase: str = "scratch") -> dict[str, np.ndarray]:
    """Load one phase's print-log (tool_x/y/z, Fx/Fy/Fz, T[, Qtherm]) as a
    dict of arrays, force columns converted to nN. Raises if the phase log
    is missing -- callers should check the run actually reached that phase.
    """
    names = {"indent": "indent.log", "scratch": "scratch.log", "unload": "unload.log"}
    if phase not in names:
        raise ValueError(f"Unknown phase {phase!r}; expected one of {list(names)}")
    data = parse_phase_log(run_dir / names[phase])
    if data is None:
        raise FileNotFoundError(f"{names[phase]} not found or empty in {run_dir}")
    out = dict(data)
    lengths = {len(col(data, name)) for name in ("time", "Fx", "Fy", "Fz")}
    if len(lengths) != 1:
        raise RuntimeError(f"Inconsistent phase-log column lengths in {run_dir}")
    # LAMMPS logs force ON THE TOOL. Scratching resistance and compressive
    # normal load are reported as positive magnitudes opposing +x and -z.
    # Keep raw signed columns (Fx/Fy/Fz) for energy integrals.
    out["Fx_tool_nN"] = col(data, "Fx") * EV_A_TO_NN
    out["Fy_tool_nN"] = col(data, "Fy") * EV_A_TO_NN
    out["Fz_tool_nN"] = col(data, "Fz") * EV_A_TO_NN
    out["Ft_nN"] = -out["Fx_tool_nN"]
    out["Fn_nN"] = -out["Fz_tool_nN"]
    return out


# =============================================================================
# 8.1-8.3: mean force, reduction, peak/percentile (ke hoach muc 8.1-8.3)
# =============================================================================
def force_summary(F: np.ndarray) -> dict[str, float]:
    """Mean/max/95th-percentile of a finite force series."""
    F = np.asarray(F, dtype=float)
    F = F[np.isfinite(F)]
    if len(F) == 0:
        return {"mean": float("nan"), "max": float("nan"), "p95": float("nan")}
    return {
        "mean": float(np.mean(F)),
        "max": float(np.max(F)),
        "p95": float(np.percentile(F, 95)),
    }


def delta_force_pct(F0_mean: float, F_uv_mean: float) -> float:
    """Delta F_t (%) giua conventional (F0) va UVNS (F_uv), muc 8.2."""
    if not np.isfinite(F0_mean) or not np.isfinite(F_uv_mean) or F0_mean == 0:
        return float("nan")
    return 100.0 * (F0_mean - F_uv_mean) / F0_mean


# =============================================================================
# 8.4: phase-average / residual decomposition
# =============================================================================
def phase_average_signal(t: np.ndarray, y: np.ndarray, freq: float,
                          n_bins: int = 36) -> tuple[np.ndarray, np.ndarray]:
    """Fold t into vibration phase (0..1) at the given freq, bin y, and
    return (y_phase_average evaluated at each t, per-bin means). For
    freq<=0 (conventional/C0, no vibration) phase-averaging is meaningless
    -- returns arrays of the plain mean instead (a defensible fallback:
    the "phase average" of a non-oscillating signal is just its mean).
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(t) != len(y):
        raise ValueError("t and y must have the same length")
    if n_bins < 1:
        raise ValueError("n_bins must be positive")
    if freq is None or not np.isfinite(freq) or freq <= 0 or len(t) == 0:
        mean = float(np.nanmean(y)) if np.any(np.isfinite(y)) else float("nan")
        return np.full_like(y, mean, dtype=float), np.full(n_bins, mean, dtype=float)
    valid = np.isfinite(t) & np.isfinite(y)
    if not np.any(valid):
        return np.full_like(y, np.nan, dtype=float), np.full(n_bins, np.nan)
    phase = np.mod((t - t[valid][0]) * freq, 1.0)
    bin_idx = np.clip((phase * n_bins).astype(int), 0, n_bins - 1)
    bin_sum = np.zeros(n_bins)
    bin_count = np.zeros(n_bins)
    np.add.at(bin_sum, bin_idx[valid], y[valid])
    np.add.at(bin_count, bin_idx[valid], 1)
    bin_mean = np.divide(bin_sum, bin_count, out=np.full(n_bins, np.nan), where=bin_count > 0)
    phase_average = bin_mean[bin_idx]
    phase_average[~valid] = np.nan
    return phase_average, bin_mean


def residual_rms(t: np.ndarray, y: np.ndarray, freq: float, n_bins: int = 36) -> float:
    """F_RMS,res (muc 8.4): RMS of y after removing its phase-locked
    (periodic) component -- the genuinely aperiodic/noise part of the
    signal, not conflated with the deliberate forced oscillation."""
    y_avg, _ = phase_average_signal(t, y, freq, n_bins)
    residual = y - y_avg
    return float(np.sqrt(np.nanmean(residual**2))) if np.any(np.isfinite(residual)) else float("nan")


def cycle_averaged(t: np.ndarray, y: np.ndarray, freq: float) -> tuple[np.ndarray, np.ndarray]:
    """One mean value of y per full vibration period (Figure 1's
    "cycle-averaged force", muc 14 Figure 1). For freq<=0, returns a
    single "cycle" covering the whole series."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(t) != len(y):
        raise ValueError("t and y must have the same length")
    if freq is None or not np.isfinite(freq) or freq <= 0 or len(t) == 0:
        mean = float(np.nanmean(y)) if np.any(np.isfinite(y)) else float("nan")
        return np.array([0]), np.array([mean])
    valid = np.isfinite(t) & np.isfinite(y)
    t, y = t[valid], y[valid]
    if len(t) == 0:
        return np.array([], dtype=int), np.array([], dtype=float)
    period = 1.0 / freq
    cycle_idx = np.floor((t - t[0]) / period).astype(int)
    n_cycles = int(cycle_idx.max()) + 1 if len(cycle_idx) else 0
    cycles, means = [], []
    for c in range(n_cycles):
        mask = cycle_idx == c
        if np.any(mask):
            cycles.append(c)
            means.append(float(np.mean(y[mask])))
    return np.asarray(cycles), np.asarray(means)


# =============================================================================
# 8.5-8.6: contact duty cycle D_c and F_t during contact -- the key
# discriminator between "less contact time" (Truong hop A, muc 12.1) and
# "material actually softened while in contact" (Truong hop B, muc 12.2).
# =============================================================================
def contact_mask(Fn: np.ndarray, F_th: float) -> np.ndarray:
    """Contact indicator H(F_n - F_th) (muc 6.2/8.5).

    ``Fn`` is the positive compressive load, defined as ``-Fz_tool`` for a
    tool approaching the top surface from +z. Using ``abs(Fz)`` would count
    tensile/adhesive force as compressive contact and bias the duty cycle.
    """
    Fn = np.asarray(Fn, dtype=float)
    if not np.isfinite(F_th) or F_th < 0:
        raise ValueError("F_th must be finite and non-negative")
    return np.isfinite(Fn) & (Fn > F_th)


def contact_duty_cycle(t: np.ndarray, Fn: np.ndarray, F_th: float) -> float:
    """D_c = (1/T) * integral of H(Fn - F_th) dt.

    ``F_th`` must be justified from the non-contact noise/adhesion baseline;
    the CLI default is only a reproducible starting point, not a universal
    material-independent threshold.

    Time-weighted (trapezoidal), not a bare fraction-of-samples count, so
    uneven sampling doesn't bias the result."""
    t = np.asarray(t, dtype=float)
    Fn = np.asarray(Fn, dtype=float)
    valid = np.isfinite(t) & np.isfinite(Fn)
    t, Fn = t[valid], Fn[valid]
    if len(t) < 2:
        return float(np.mean(contact_mask(Fn, F_th))) if len(t) else float("nan")
    order = np.argsort(t)
    t, Fn = t[order], Fn[order]
    mask = contact_mask(Fn, F_th).astype(float)
    # Trapezoidal integral of the (0/1) contact indicator over t.
    dt = np.diff(t)
    integral = np.sum(0.5 * (mask[:-1] + mask[1:]) * dt)
    total_T = t[-1] - t[0]
    return float(integral / total_T) if total_T > 0 else float("nan")


def force_during_contact(Ft: np.ndarray, Fn: np.ndarray, F_th: float) -> float:
    """F_t,contact (muc 8.6): mean tangential force restricted to samples
    where contact is active. This is THE quantity that separates the two
    mechanisms (muc 12): if this stays ~constant across vibration
    conditions while D_c drops, force reduction is intermittency-driven
    (Truong hop A); if this itself drops, plasticity/contact response
    changed (Truong hop B)."""
    Ft = np.asarray(Ft, dtype=float)
    Fn = np.asarray(Fn, dtype=float)
    valid = np.isfinite(Ft) & np.isfinite(Fn)
    Ft, Fn = Ft[valid], Fn[valid]
    mask = contact_mask(Fn, F_th)
    if not np.any(mask):
        return float("nan")
    return float(np.mean(Ft[mask]))


# =============================================================================
# CLI: quick one-run summary
# =============================================================================
def summarize_run(run_dir: Path, freq: float, F_th_nN: float = 0.05,
                   phase: str = "scratch") -> dict:
    data = load_scratch_series(run_dir, phase=phase)
    t = col(data, "time")
    Ft = data["Ft_nN"]
    Fn = data["Fn_nN"]

    if len(t) == 0:
        raise ValueError(f"No scratch samples in {run_dir}")
    summary = {
        "run_dir": str(run_dir),
        "phase": phase,
        "n_samples": len(t),
        "Ft": force_summary(Ft),
        "Fn": force_summary(Fn),
        "F_res_RMS_nN": residual_rms(t, Ft, freq),
        "D_c": contact_duty_cycle(t, Fn, F_th_nN),
        "F_t_contact_nN": force_during_contact(Ft, Fn, F_th_nN),
    }
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--phase", default="scratch", choices=("indent", "scratch", "unload"))
    parser.add_argument("--freq", type=float, default=None,
                        help="Vibration freq (1/ps); default reads run_config.txt, amp=0 implies freq=0.")
    parser.add_argument("--f-th", type=float, default=0.05, help="Contact-force threshold, nN.")
    args = parser.parse_args()
    if not np.isfinite(args.f_th) or args.f_th < 0:
        parser.error("--f-th must be finite and non-negative")
    if args.freq is not None and (not np.isfinite(args.freq) or args.freq < 0):
        parser.error("--freq must be finite and non-negative")

    freq = args.freq
    if freq is None:
        cfg = args.run_dir / "run_config.txt"
        if not cfg.exists():
            parser.error("--freq is required when run_config.txt is missing")
        import re
        text = cfg.read_text(encoding="utf-8", errors="replace")
        m_freq = re.search(r"\bfreq=(\S+)", text)
        m_amp = re.search(r"\bamp=(\S+)", text)
        if not m_freq:
            parser.error("run_config.txt has no freq")
        freq = float(m_freq.group(1))
        if m_amp and float(m_amp.group(1)) == 0:
            freq = 0.0
    summary = summarize_run(args.run_dir, freq, args.f_th, args.phase)

    print(f"Run: {summary['run_dir']}  phase={summary['phase']}  N={summary['n_samples']}")
    print(f"  F_t (tangential, nN): mean={summary['Ft']['mean']:.4f}  max={summary['Ft']['max']:.4f}  p95={summary['Ft']['p95']:.4f}")
    print(f"  F_n (normal, nN):     mean={summary['Fn']['mean']:.4f}  max={summary['Fn']['max']:.4f}  p95={summary['Fn']['p95']:.4f}")
    print(f"  F_t residual RMS (nN, non-periodic component): {summary['F_res_RMS_nN']:.4f}")
    print(f"  Contact duty cycle D_c: {summary['D_c']:.4f}")
    print(f"  F_t during contact only (nN): {summary['F_t_contact_nN']:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
