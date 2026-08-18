#!/usr/bin/env python3
"""Atomic strain (D2min, participation ratio) and dislocation analysis
(DXA) for one UVNS run -- ke hoach UVNS muc 9-10.

Key design choices mandated by the plan:
  - Atomic strain is referenced against the run's OWN equilibrated frame
    (equil.*.dump), NOT an ideal BCC lattice (muc 9: "khong su dung mang
    BCC ly tuong lam reference vi lattice distortion tu nhien cua HEA co
    the bi nham thanh bien dang do scratching").
  - BCC fraction is checked before trusting DXA as primary evidence
    (muc 10.5) -- reuses analysis/check_bcc_fraction.py.

Cach dung (CLI, 1 frame):
    python analysis/ovito_pipeline.py outputs/<run> --frame scratch:latest

Dung nhu thu vien (collect_results.py):
    from ovito_pipeline import atomic_strain, dxa_analysis, participation_ratio
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from ovito.io import import_file
from ovito.modifiers import AtomicStrainModifier, DislocationAnalysisModifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
from logparse import TOOL_TYPE, phase_dump_frames  # noqa: E402
from check_bcc_fraction import check_bcc_fraction  # noqa: E402


# =============================================================================
# 9: Atomic strain / D2min / participation ratio
# =============================================================================
def atomic_strain(reference_dump: Path, current_dump: Path, cutoff: float = 3.5,
                   tool_type: int = TOOL_TYPE) -> dict:
    """Shear strain + D2min for every workpiece atom in current_dump,
    referenced against reference_dump (the run's own equilibrated frame,
    per plan muc 9 -- never an ideal lattice)."""
    from ovito.modifiers import ExpressionSelectionModifier, DeleteSelectedModifier

    pipeline = import_file([str(reference_dump), str(current_dump)])
    # The moving rigid diamond is neither part of the alloy reference nor a
    # physically meaningful neighbor for workpiece strain/D2min.
    pipeline.modifiers.append(ExpressionSelectionModifier(expression=f"ParticleType == {tool_type}"))
    pipeline.modifiers.append(DeleteSelectedModifier())
    pipeline.modifiers.append(AtomicStrainModifier(
        cutoff=cutoff, reference_frame=0,
        output_nonaffine_squared_displacements=True,
    ))
    data = pipeline.compute(1)
    ptype = np.asarray(data.particles["Particle Type"])
    work = ptype != tool_type
    if not np.any(work):
        raise RuntimeError("No workpiece atoms remain after excluding the tool")
    shear = np.asarray(data.particles["Shear Strain"])[work]
    d2min = np.asarray(data.particles["Nonaffine Squared Displacement"])[work]
    pos = np.asarray(data.particles["Position"])[work]
    try:
        invalid_all = np.asarray(data.particles["Atomic Strain.invalid"])
        valid = ~invalid_all[work]
    except KeyError:
        # No atom had too few neighbors within cutoff to invalidate -- all valid.
        valid = np.ones(int(work.sum()), dtype=bool)
    finite = np.isfinite(shear) & np.isfinite(d2min) & np.all(np.isfinite(pos), axis=1)
    valid &= finite
    return {"shear": shear[valid], "d2min": d2min[valid], "pos": pos[valid], "n_atoms": int(valid.sum())}


def participation_ratio(gamma: np.ndarray) -> float:
    """P_gamma (muc 9.2): (sum gamma)^2 / (N * sum gamma^2). High -> strain
    spread over many atoms; low -> localized in a narrow band."""
    if len(gamma) == 0:
        return float("nan")
    s1 = float(np.sum(gamma))
    s2 = float(np.sum(gamma**2))
    n = len(gamma)
    return s1**2 / (n * s2) if s2 > 0 else float("nan")


def large_strain_fraction(gamma: np.ndarray, gamma_c: float) -> float:
    """f_{gamma>gamma_c} (muc 9.3)."""
    return float(np.mean(gamma > gamma_c)) if len(gamma) else float("nan")


def deformation_zone_extent(pos: np.ndarray, gamma: np.ndarray, gamma_c: float,
                             atomic_volume: float) -> dict:
    """Width (y)/depth (z)/estimated volume of the high-strain region
    (muc 9.4). Volume is atom-count * atomic_volume (BCC: a0^3/2 per
    atom) -- an estimate, not a true mesh volume (ConstructSurfaceModifier
    would be more accurate; noted as a follow-up, not built here)."""
    if atomic_volume <= 0 or not np.isfinite(atomic_volume):
        raise ValueError("atomic_volume must be finite and positive")
    mask = gamma > gamma_c
    n = int(np.sum(mask))
    if n == 0:
        return {"width_y": 0.0, "depth_z": 0.0, "volume_est": 0.0, "n_atoms": 0}
    pts = pos[mask]
    return {
        "width_y": float(pts[:, 1].max() - pts[:, 1].min()),
        "depth_z": float(pts[:, 2].max() - pts[:, 2].min()),
        "volume_est": float(n * atomic_volume),
        "n_atoms": n,
    }


def strain_summary(reference_dump: Path, current_dump: Path, gamma_c: float = 0.1,
                    a0: float | None = None, cutoff: float = 3.5) -> dict:
    if a0 is None or not np.isfinite(a0) or a0 <= 0:
        raise ValueError("a0 must be a validated positive lattice constant")
    result = atomic_strain(reference_dump, current_dump, cutoff=cutoff)
    gamma, d2min, pos = result["shear"], result["d2min"], result["pos"]
    zone = deformation_zone_extent(pos, gamma, gamma_c, atomic_volume=a0**3 / 2.0)
    return {
        "n_atoms": result["n_atoms"],
        "shear_mean": float(np.mean(gamma)) if len(gamma) else float("nan"),
        "shear_p95": float(np.percentile(gamma, 95)) if len(gamma) else float("nan"),
        "d2min_mean": float(np.mean(d2min)) if len(d2min) else float("nan"),
        "participation_ratio": participation_ratio(gamma),
        "large_strain_fraction": large_strain_fraction(gamma, gamma_c),
        "gamma_c": gamma_c,
        **{f"zone_{k}": v for k, v in zone.items()},
    }


# =============================================================================
# 10: Dislocation analysis (DXA)
# =============================================================================
def dxa_analysis(dump_path: Path, tool_type: int = TOOL_TYPE,
                 atomic_volume: float | None = None) -> dict:
    """Dislocation density rho_d, Burgers-vector histogram, total line
    length (muc 10.3-10.4). Cross-check n_bcc_fraction (muc 10.5) before
    trusting this as primary mechanistic evidence."""
    from ovito.modifiers import ExpressionSelectionModifier, DeleteSelectedModifier

    pipeline = import_file(str(dump_path))
    # DXA must never process the rigid diamond tool as if it were BCC alloy.
    pipeline.modifiers.append(ExpressionSelectionModifier(expression=f"ParticleType == {tool_type}"))
    pipeline.modifiers.append(DeleteSelectedModifier())
    pipeline.modifiers.append(DislocationAnalysisModifier(
        input_crystal_structure=DislocationAnalysisModifier.Lattice.BCC,
    ))
    data = pipeline.compute()
    total_length = float(data.attributes.get("DislocationAnalysis.total_line_length", 0.0))
    cell_matrix = np.asarray(data.cell.matrix)
    box_volume = float(abs(np.linalg.det(cell_matrix[:, :3])))
    # The dump box contains large x/z vacuum padding. Dividing by full box
    # volume artificially suppresses rho_d. When validated a0 is available,
    # use N*a0^3/2 for BCC; otherwise return NaN instead of inventing a volume.
    n_work = int(data.particles.count)
    volume = n_work * atomic_volume if atomic_volume is not None and atomic_volume > 0 else float("nan")
    rho_d = total_length / volume if volume > 0 else float("nan")

    burgers_counts: dict[str, int] = {}
    network = getattr(data, "dislocations", None)
    n_segments = 0
    if network is not None:
        for seg in network.segments:
            n_segments += 1
            b = tuple(round(float(v), 3) for v in seg.true_burgers_vector)
            key = str(b)
            burgers_counts[key] = burgers_counts.get(key, 0) + 1

    return {
        "total_line_length": total_length,
        "cell_volume": box_volume,
        "workpiece_volume": volume,
        "rho_d": rho_d,
        "n_segments": n_segments,
        "burgers_counts": burgers_counts,
    }


def find_nucleation(run_dir: Path, phase: str = "scratch", length_threshold: float = 1.0,
                    atomic_volume: float | None = None) -> dict:
    """First frame (in step order) whose total dislocation line length
    exceeds length_threshold (Angstrom) -- x_nuc is reported as the frame's
    step number; cross-reference against the phase log's tool_x at that
    step to get a position (muc 10.2)."""
    frames = phase_dump_frames(run_dir, phase)
    for step, path in frames:
        result = dxa_analysis(path, atomic_volume=atomic_volume)
        if result["total_line_length"] > length_threshold:
            return {"phase": phase, "step": step, "dump": str(path), **result}
    return {"phase": phase, "step": None, "dump": None, "total_line_length": 0.0}


# =============================================================================
# CLI
# =============================================================================
def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--phase", default="scratch", choices=("equil", "indent", "scratch", "unload"))
    parser.add_argument("--gamma-c", type=float, default=0.1)
    parser.add_argument("--a0", type=float, required=True,
                        help="Validated lattice constant used by this run, Angstrom.")
    args = parser.parse_args()
    if not np.isfinite(args.a0) or args.a0 <= 0:
        parser.error("--a0 must be finite and positive")
    if not np.isfinite(args.gamma_c) or args.gamma_c < 0:
        parser.error("--gamma-c must be finite and non-negative")

    run_dir = args.run_dir
    print(f"=== BCC fraction check (muc 10.1/10.5) ===")
    equil_frames = phase_dump_frames(run_dir, "equil")
    if not equil_frames:
        print("No equilibrated reference dump: CNA, atomic-strain/D2min, and DXA analysis are invalid.")
        return 1
    bcc = check_bcc_fraction(equil_frames[-1][1])
    print(f"  BCC fraction (post-equil): {bcc['bcc_fraction']:.4f}")

    frames = phase_dump_frames(run_dir, args.phase)
    if not frames:
        print(f"No {args.phase}.*.dump frames found in {run_dir}")
        return 1
    _, latest_dump = frames[-1]
    reference_dump = equil_frames[-1][1]

    # frames[-1][0] is a huge sentinel step (10**18) for a *.final.dump
    # (no numeric step in its filename, used only for sort order -- see
    # logparse.phase_dump_frames), not a real LAMMPS step. Show the
    # filename instead so it never leaks that internal sentinel value.
    print(f"\n=== Atomic strain (frame={latest_dump.name}, ref={reference_dump.name}) ===")
    strain = strain_summary(reference_dump, latest_dump, gamma_c=args.gamma_c, a0=args.a0)
    for k, v in strain.items():
        print(f"  {k}: {v}")

    print(f"\n=== DXA (frame={latest_dump.name}) ===")
    dxa = dxa_analysis(latest_dump, atomic_volume=args.a0**3 / 2.0)
    print(f"  total_line_length: {dxa['total_line_length']:.3f} A")
    print(f"  rho_d: {dxa['rho_d']:.6e} A^-2")
    print(f"  n_segments: {dxa['n_segments']}")
    print(f"  burgers_counts: {dxa['burgers_counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
