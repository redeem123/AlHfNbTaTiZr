#!/usr/bin/env python3
"""Ty le nguyen tu duoc nhan dang BCC sau can bang nhiet (truoc khi cao).

Ke hoach UVNS muc 3.1 item 8 va muc 3.2 (tieu chi dung): "Phan lon nguyen
tu khong con duoc nhan dang la BCC" -> dung scratching. Muc 10.1 cung yeu
cau bao cao ty le nay TRUOC khi tin DXA la bang chung co che chinh (muc
10.5: "Neu ty le BCC recognition qua thap, DXA khong nen la bang chung co
che chinh").

KHONG can chay LAMMPS moi -- dung truc tiep equil.*.dump da co san tu bat
ky run UVNS nao (analysis/ovito_pipeline.py cung dung lai ham nay).

Cach dung:
    python analysis/check_bcc_fraction.py outputs/<run>/equil.5000.dump
    python analysis/check_bcc_fraction.py outputs/<run>       # tu tim frame cuoi
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from ovito.io import import_file
from ovito.modifiers import CommonNeighborAnalysisModifier

STRUCTURE_NAMES = {0: "Other", 1: "FCC", 2: "HCP", 3: "BCC", 4: "ICO"}
# Nguong canh bao (muc 3.2): duoi nguong nay -> khong nen tin DXA lam bang
# chung co che chinh, va nen xem lai the/qua trinh can bang.
BCC_FRACTION_WARN = 0.90


def find_latest_equil_dump(run_dir: Path) -> Path:
    frames = []
    for p in run_dir.glob("equil.*.dump"):
        suffix = p.stem.split(".")[-1]
        if suffix == "final":
            step = 10**18
        else:
            try:
                step = int(suffix)
            except ValueError:
                continue
        frames.append((step, p))
    if not frames:
        raise FileNotFoundError(f"Khong thay equil.*.dump nao trong {run_dir}")
    return max(frames, key=lambda t: t[0])[1]


def check_bcc_fraction(dump_path: Path, tool_type: int = 7, margin: float = 6.64) -> dict:
    """Return CNA counts for interior workpiece atoms only.

    ``margin`` excludes free-surface atoms that conventional CNA necessarily
    labels Other because their neighbor shells are incomplete.
    """
    pipeline = import_file(str(dump_path))
    pipeline.modifiers.append(CommonNeighborAnalysisModifier())
    data = pipeline.compute()

    ptype = np.asarray(data.particles["Particle Type"])
    stype = np.asarray(data.particles["Structure Type"])
    pos = np.asarray(data.particles["Position"])
    work_mask = ptype != tool_type
    if not np.any(work_mask):
        raise RuntimeError(f"No workpiece atoms found in {dump_path}")
    # Conventional CNA cannot classify atoms at free surfaces because they
    # lack a full neighbor shell. Exclude a conservative 2*a0 boundary shell
    # from the denominator; otherwise slab geometry alone can trigger FAIL.
    interior = np.ones(len(pos), dtype=bool)
    # x and z are free in Scratch.UVNS.v2.in; y remains periodic.
    for axis in (0, 2):
        pmin = float(np.min(pos[work_mask, axis]))
        pmax = float(np.max(pos[work_mask, axis]))
        interior &= (pos[:, axis] > pmin + margin)
        interior &= (pos[:, axis] < pmax - margin)
    work_mask &= interior
    stype_work = stype[work_mask]
    total = int(work_mask.sum())

    counts = {name: int(np.sum(stype_work == code)) for code, name in STRUCTURE_NAMES.items()}
    bcc_fraction = counts.get("BCC", 0) / total if total else float("nan")

    return {
        "dump": str(dump_path),
        "n_workpiece_atoms": total,
        "counts": counts,
        "bcc_fraction": bcc_fraction,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="equil.*.dump hoac thu muc run")
    parser.add_argument("--tool-type", type=int, default=7)
    parser.add_argument("--margin", type=float, default=6.64,
                        help="Boundary shell excluded from CNA denominator, Angstrom.")
    args = parser.parse_args()
    if not np.isfinite(args.margin) or args.margin < 0:
        parser.error("--margin must be finite and non-negative")

    dump_path = args.path
    if dump_path.is_dir():
        dump_path = find_latest_equil_dump(dump_path)

    result = check_bcc_fraction(dump_path, tool_type=args.tool_type, margin=args.margin)

    print(f"Dump: {result['dump']}")
    print(f"So nguyen tu phoi (khong tinh dao): {result['n_workpiece_atoms']}")
    for name, n in result["counts"].items():
        pct = 100.0 * n / result["n_workpiece_atoms"] if result["n_workpiece_atoms"] else 0.0
        print(f"  {name:6s}: {n:8d} ({pct:5.1f}%)")
    print(f"BCC fraction: {result['bcc_fraction']:.4f}")

    if result["bcc_fraction"] < BCC_FRACTION_WARN:
        print(f"CANH BAO: BCC fraction < {BCC_FRACTION_WARN:.2f} -- xem ke hoach UVNS muc 3.2/10.5.")
        return 1
    print("BCC_CHECK: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
