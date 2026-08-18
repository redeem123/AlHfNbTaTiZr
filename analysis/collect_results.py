#!/usr/bin/env python3
"""Gom cac dai luong vo huong tu nhieu run UVNS thanh MOT dong/run trong
results.csv -- buoc ma docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md tu lau da
liet ke la can lam nhung chua bao gio duoc xay ("gom scalar moi run -> 1
CSV"). Day la nguon du lieu cho analysis/stats_seeds.py va cac hinh.

Cach dung:
    python analysis/collect_results.py outputs/C0_S1_* outputs/C1_S1_* ...
    python analysis/collect_results.py "outputs/*_S*"   # 1 glob pattern (dat trong ngoac kep)

Neu khong truyen tham so: tu dong gom TAT CA thu muc outputs/*_S<n>_* (dung
quy uoc dat ten cua scripts/run_matrix_vibration.sh: <dieu_kien>_S<seed>_<timestamp>).
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logparse import col, phase_dump_frames  # noqa: E402
from metrics import contact_duty_cycle, force_during_contact, force_summary, load_scratch_series, residual_rms  # noqa: E402

PROJECT = Path(__file__).resolve().parents[1]

_TAG_RE = re.compile(r"_(?:smoke_)?([A-Za-z0-9]+)_S(\d+)_\d{8}_\d{6}$", re.IGNORECASE)
_PILOT_RE = re.compile(r"_(?:smoke_)?(pilot_[A-Za-z0-9_.-]+)_\d{8}_\d{6}$", re.IGNORECASE)


def parse_run_name(run_dir: Path) -> dict:
    """Best-effort split of a run_matrix_vibration.sh-style directory name
    into (condition, seed). Falls back to the raw name if it doesn't match
    the expected pattern (e.g. a run launched directly via run_uvns.sh)."""
    m = _TAG_RE.search(run_dir.name)
    if m:
        return {"condition": m.group(1).upper(), "seed_id": int(m.group(2))}
    pilot = _PILOT_RE.search(run_dir.name)
    if pilot:
        return {"condition": pilot.group(1).lower(), "seed_id": 1}
    return {"condition": run_dir.name, "seed_id": -1}


def parse_run_config(run_dir: Path) -> dict:
    """Read amp/freq/depth/... back out of run_config.txt (written by
    scripts/run_uvns.sh) -- avoids re-deriving them from the run name."""
    cfg_path = run_dir / "run_config.txt"
    out: dict[str, str] = {}
    if not cfg_path.exists():
        return out
    text = cfg_path.read_text(encoding="utf-8", errors="replace")
    for key in ("Temp", "a0", "depth", "vs", "amp", "freq", "vdir", "phase", "seed", "datafile", "smoke", "scratch_length_A", "dump_every"):
        m = re.search(rf"\b{key}=(\S+)", text)
        if m:
            out[key] = m.group(1)
    return out


def work_of_scratch(run_dir: Path) -> float:
    """Mechanical work supplied by prescribed +x tool motion, in eV.

    The logged ``Fx`` is the workpiece force *on* the tool, so the external
    actuator supplies ``-Fx dx``. Integrating signed force directly would
    report useful scratching work with the wrong sign.
    """
    data = load_scratch_series(run_dir, phase="scratch")
    fx_eVA = col(data, "Fx")
    x = col(data, "tool_x")
    valid = np.isfinite(fx_eVA) & np.isfinite(x)
    fx_eVA, x = fx_eVA[valid], x[valid]
    if len(x) < 2:
        raise ValueError("Need at least two finite scratch samples for work integration")
    dx = np.diff(x)
    return float(-np.sum(0.5 * (fx_eVA[:-1] + fx_eVA[1:]) * dx))


def excess_pe_drift(run_dir: Path) -> float | None:
    """Change in total potential energy during the scratch phase only."""
    from logparse import parse_main_log
    log_path = run_dir / "lammps.log"
    if not log_path.exists():
        return None
    try:
        scratch = parse_main_log(log_path)["scratch"]
        pe = col(scratch, "PotEng")
    except (RuntimeError, KeyError):
        return None
    if len(pe) < 2:
        return None
    return float(pe[-1] - pe[0])


def thermostat_exchange(run_dir: Path) -> float | None:
    """Net Langevin energy exchange over scratch, in eV.

    ``fix langevin tally yes`` is created before indentation and Qtherm is
    cumulative across indent/scratch/unload. Subtract the scratch endpoints
    to isolate this phase. Preserve LAMMPS' sign convention rather than
    relabeling it as heat removed without evidence.
    """
    try:
        data = load_scratch_series(run_dir, phase="scratch")
        q = col(data, "Qtherm")
    except (FileNotFoundError, KeyError):
        return None
    return float(q[-1] - q[0]) if len(q) else None


def collect_one(run_dir: Path, freq_override: float | None = None, f_th_nN: float = 0.05,
                 skip_ovito: bool = False) -> dict | None:
    if not (run_dir / "scratch.log").exists():
        return None  # run never reached the scratch phase -- skip, don't crash the batch
    lammps_log = run_dir / "lammps.log"
    log_text = lammps_log.read_text(errors="replace") if lammps_log.exists() else ""
    completed = "UVNS v2 run completed" in log_text
    if not completed and "smoke" not in run_dir.name.lower():
        return None

    meta = parse_run_name(run_dir)
    cfg = parse_run_config(run_dir)
    run_name_lower = run_dir.name.lower()
    is_smoke = cfg.get("smoke") == "1" or "_smoke" in run_name_lower or "smoke_" in run_name_lower
    if freq_override is None and "freq" not in cfg:
        if is_smoke:
            freq = 0.0
            cfg["freq"] = "0"
            cfg["amp"] = cfg.get("amp", "0")
        else:
            raise ValueError(f"{run_dir}/run_config.txt has no freq")
    else:
        freq = freq_override if freq_override is not None else float(cfg["freq"])
    if "amp" not in cfg:
        if is_smoke:
            cfg["amp"] = "0"
        else:
            raise ValueError(f"{run_dir}/run_config.txt has no amp")
    amp = float(cfg["amp"])
    if not np.isfinite(freq) or freq < 0 or not np.isfinite(amp) or amp < 0:
        raise ValueError(f"Invalid amp/freq in {run_dir}/run_config.txt")
    phase_freq = 0.0 if amp == 0 else freq

    row: dict = {"run_dir": run_dir.name, **meta, **cfg, "F_threshold_nN": f_th_nN}
    if not completed:
        row["run_completion_error"] = "missing UVNS v2 completion marker"
    row["analysis_valid_for_physics"] = int(not is_smoke and completed)
    if "a0" not in cfg:
        row["analysis_valid_for_physics"] = 0
        row["metadata_error"] = "run_config.txt has no a0"
    else:
        try:
            a0_value = float(cfg["a0"])
            if not np.isfinite(a0_value) or a0_value <= 0:
                raise ValueError
        except (TypeError, ValueError):
            row["analysis_valid_for_physics"] = 0
            row["metadata_error"] = "run_config.txt has invalid a0"

    try:
        data = load_scratch_series(run_dir, phase="scratch")
        t = col(data, "time")
        Ft, Fn = data["Ft_nN"], data["Fn_nN"]
        ft_summary = force_summary(Ft)
        fn_summary = force_summary(Fn)
        row["Ft_mean_nN"] = ft_summary["mean"]
        row["Ft_max_nN"] = ft_summary["max"]
        row["Ft_p95_nN"] = ft_summary["p95"]
        row["Fn_mean_nN"] = fn_summary["mean"]
        row["Fn_max_nN"] = fn_summary["max"]
        row["Fn_p95_nN"] = fn_summary["p95"]
        row["F_res_RMS_nN"] = residual_rms(t, Ft, phase_freq)
        row["D_c"] = contact_duty_cycle(t, Fn, f_th_nN)
        row["Ft_contact_nN"] = force_during_contact(Ft, Fn, f_th_nN)
    except (FileNotFoundError, KeyError, RuntimeError, ValueError) as exc:
        row["force_error"] = str(exc)

    try:
        row["W_scratch_eV"] = work_of_scratch(run_dir)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        row["work_error"] = str(exc)

    dpe = excess_pe_drift(run_dir)
    if dpe is not None:
        row["delta_PE_scratch_eV"] = dpe
    qtherm = thermostat_exchange(run_dir)
    if qtherm is not None:
        row["Qtherm_scratch_eV"] = qtherm

    # Strain/DXA are the expensive (OVITO) steps -- only run if scratch
    # dumps actually exist (they do by default, id type x y z c_pe_atom).
    scratch_frames = phase_dump_frames(run_dir, "scratch")
    equil_frames = phase_dump_frames(run_dir, "equil")
    if not scratch_frames and not is_smoke:
        row["analysis_valid_for_physics"] = 0
        row.setdefault("metadata_error", "missing scratch atomistic dump")
    if scratch_frames and not equil_frames:
        row["analysis_valid_for_physics"] = 0
        row.setdefault("metadata_error", "missing equilibrated reference dump")
    if scratch_frames and not skip_ovito:
        try:
            from ovito_pipeline import dxa_analysis, strain_summary
            ref = equil_frames[-1][1]
            cur = scratch_frames[-1][1]
            if "a0" not in cfg:
                raise ValueError("run_config.txt has no a0; cannot estimate atomic volume consistently")
            strain = strain_summary(ref, cur, a0=float(cfg["a0"]))
            for k, v in strain.items():
                row[f"strain_{k}"] = v
            dxa = dxa_analysis(cur, atomic_volume=float(cfg["a0"])**3 / 2.0)
            row["rho_d_Ainv2"] = dxa["rho_d"]
            row["dxa_workpiece_volume_A3"] = dxa["workpiece_volume"]
            row["dxa_total_line_length_A"] = dxa["total_line_length"]
            row["dxa_n_segments"] = dxa["n_segments"]
        except (ImportError, KeyError, RuntimeError, ValueError) as exc:
            row["ovito_error"] = str(exc)

    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dirs", nargs="*", type=str,
                        help="Run directories or glob patterns (quote globs for portability).")
    parser.add_argument("--out", type=Path, default=PROJECT / "outputs" / "results.csv")
    parser.add_argument("--skip-ovito", action="store_true", help="Skip strain/DXA (fast, force-only pass).")
    parser.add_argument("--include-smoke", action="store_true",
                        help="Include smoke rows in CSV (flagged invalid for physics).")
    parser.add_argument("--f-th", type=float, default=0.05,
                        help="Compressive contact threshold, nN; recorded in results.csv.")
    args = parser.parse_args()
    if not np.isfinite(args.f_th) or args.f_th < 0:
        parser.error("--f-th must be finite and non-negative")

    run_dirs: list[Path] = []
    if args.run_dirs:
        import glob
        for item in args.run_dirs:
            matches = [Path(p) for p in glob.glob(item)]
            run_dirs.extend(matches or [Path(item)])
    else:
        candidates = sorted((PROJECT / "outputs").glob("*_S*"))
        # Auto mode keeps only the newest completed directory per paired key.
        latest: dict[tuple[object, object], Path] = {}
        for d in candidates:
            if d.is_dir() and (d / "scratch.log").exists():
                meta = parse_run_name(d)
                latest[(meta["condition"], meta["seed_id"])] = d
        run_dirs = list(latest.values())
    run_dirs = sorted({d.resolve() for d in run_dirs if d.is_dir()})

    rows = []
    seen_keys: set[tuple[object, object]] = set()
    for d in run_dirs:
        try:
            row = collect_one(d, f_th_nN=args.f_th, skip_ovito=args.skip_ovito)
        except (OSError, ValueError) as exc:
            print(f"SKIP {d.name} ({exc})")
            continue
        if row is not None:
            if row.get("analysis_valid_for_physics") == 0 and not args.include_smoke:
                reason = row.get("metadata_error") or row.get("run_completion_error") or "smoke output"
                print(f"SKIP {d.name} ({reason}; use --include-smoke only for smoke QA)")
                continue
            key = (row.get("condition"), row.get("seed_id"))
            if key in seen_keys and row.get("seed_id") != -1:
                print(f"SKIP {d.name} (duplicate condition/seed {key}; select runs explicitly)")
                continue
            seen_keys.add(key)
            rows.append(row)
            print(f"OK   {d.name}")
        else:
            print(f"SKIP {d.name} (missing scratch.log or completion marker)")

    if not rows:
        print("No runs collected.")
        return 1

    fieldnames: list[str] = []
    for row in rows:
        for k in row:
            if k not in fieldnames:
                fieldnames.append(k)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nWrote {len(rows)} rows to {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
