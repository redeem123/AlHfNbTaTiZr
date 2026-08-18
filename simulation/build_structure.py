#!/usr/bin/env python3
"""Build a reproducible BCC Al_x-Hf-Nb-Ta-Ti-Zr structure.

Sua doi 2026-08-05 (xem docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 3 & 4):
  * Tham so hoa thanh phan Al theo dung dinh nghia cua ke hoach bai bao
    (Al_x HfNbTaTiZr, ty le mol x:1:1:1:1:1 -> at.% Al = x/(x+5)):
        x=0.0 ->  0.0 at.% Al  (HfNbTaTiZr)
        x=0.5 ->  9.1 at.% Al  (Al0.5HfNbTaTiZr)
        x=1.0 -> 16.7 at.% Al  (AlHfNbTaTiZr, mac dinh, giong ban cu)
  * Kich thuoc mac dinh THU NHO tu 65x42x36 (196.560 nguyen tu, ~215.8 x
    139.4 x 119.5 A) xuong 60x24x21 (60.480 nguyen tu, ~199.2 x 79.7 x
    69.7 A) -- dung ngan sach tinh toan da de xuat (muc 4: phoi ~60k
    nguyen tu, du >=5x ban kinh dao R_tool=20 A theo huong x/z tu do).
    Truyen --nx/--ny/--nz de dung lai kich thuoc cu (65 42 36) khi can.
  * --a0 la BAT BUOC; lay tu simulation/NPT_bulk_validation.in tai dung
    thanh phan va nhiet do thay vi ngam dung gia tri 3.32 A chua kiem dinh.
"""

import argparse
from pathlib import Path

import numpy as np

ELEMENTS = {
    1: ("Al", 26.9815),
    2: ("Hf", 178.4900),
    3: ("Nb", 92.9060),
    4: ("Ta", 180.9500),
    5: ("Ti", 47.8800),
    6: ("Zr", 91.2200),
}
# Cac nguyen to "nen" luon co ty le mol = 1 (Hf, Nb, Ta, Ti, Zr); Al co ty
# le mol = x. Xem docstring o tren.
BASE_ELEMENTS = (2, 3, 4, 5, 6)


def composition_counts(n_atoms: int, x_al: float) -> dict[int, int]:
    """So nguyen tu moi loai theo ty le mol Al_x : Hf : Nb : Ta : Ti : Zr = x:1:1:1:1:1.

    Dung phuong phap "largest remainder" de tong dung bang n_atoms ma khong
    lam lech ty le qua nhieu do lam tron.
    """
    if x_al < 0.0:
        raise ValueError("x_al phai >= 0")
    moles = {1: x_al, **{t: 1.0 for t in BASE_ELEMENTS}}
    total_moles = sum(moles.values())
    ideal = {t: n_atoms * m / total_moles for t, m in moles.items()}
    counts = {t: int(np.floor(v)) for t, v in ideal.items()}
    remainder = n_atoms - sum(counts.values())
    # Giao them 1 nguyen tu cho cac loai co phan du lon nhat, cho den khi du.
    order = sorted(ideal, key=lambda t: ideal[t] - counts[t], reverse=True)
    for t in order[:remainder]:
        counts[t] += 1
    assert sum(counts.values()) == n_atoms
    return counts


def build(nx: int, ny: int, nz: int, a0: float, x_al: float, seed: int,
          out_path: Path) -> None:
    basis = ((0.0, 0.0, 0.0), (0.5, 0.5, 0.5))
    n_atoms = nx * ny * nz * len(basis)

    counts = composition_counts(n_atoms, x_al)
    rng = np.random.default_rng(seed)
    types = np.concatenate([np.full(c, t, dtype=int) for t, c in counts.items()])
    rng.shuffle(types)

    atoms = []
    atom_index = 0
    for ix in range(nx):
        for iy in range(ny):
            for iz in range(nz):
                for bx, by, bz in basis:
                    atoms.append(
                        (
                            len(atoms) + 1,
                            int(types[atom_index]),
                            (ix + bx) * a0,
                            (iy + by) * a0,
                            (iz + bz) * a0,
                        )
                    )
                    atom_index += 1

    with out_path.open("w", encoding="utf-8") as handle:
        handle.write(
            f"LAMMPS Data File: Al_{x_al:g}-Hf-Nb-Ta-Ti-Zr BCC "
            f"(a0={a0} A, {nx}x{ny}x{nz} conventional cells)\n\n"
        )
        handle.write(f"{len(atoms)} atoms\n")
        handle.write("7 atom types\n\n")
        handle.write(f"0.0 {nx * a0:.6f} xlo xhi\n")
        handle.write(f"0.0 {ny * a0:.6f} ylo yhi\n")
        handle.write(f"0.0 {nz * a0:.6f} zlo zhi\n\n")
        handle.write("Masses\n\n")
        for atom_type, (name, mass) in ELEMENTS.items():
            handle.write(f"{atom_type} {mass:.4f}   # {name}\n")
        handle.write("7 12.0110   # C (rigid indenter)\n\n")
        handle.write("Atoms # atomic\n\n")
        for atom_id, atom_type, x, y, z in atoms:
            handle.write(f"{atom_id} {atom_type} {x:.6f} {y:.6f} {z:.6f}\n")

    print(f"Generated {len(atoms)} workpiece atoms")
    print(f"Box: {nx * a0:.2f} x {ny * a0:.2f} x {nz * a0:.2f} Angstrom")
    total_metal = sum(counts.values())
    comp_str = ", ".join(
        f"{ELEMENTS[t][0]}={counts[t]} ({100.0 * counts[t] / total_metal:.1f} at.%)"
        for t in sorted(counts)
    )
    print(f"Composition (x_Al={x_al:g}):", comp_str)
    print(f"Wrote {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--nx", type=int, default=60)
    parser.add_argument("--ny", type=int, default=24)
    parser.add_argument("--nz", type=int, default=21)
    parser.add_argument("--a0", type=float, required=True,
                         help="Validated BCC lattice constant, Angstrom (from NPT at the target composition/T).")
    parser.add_argument("--x-al", type=float, default=1.0, dest="x_al",
                         help="He so hop thuc Al trong Al_x-Hf-Nb-Ta-Ti-Zr (0 / 0.5 / 1.0).")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=None,
                         help="Duong dan file .lmp xuat ra (mac dinh: "
                              "simulation/AlHfNbTaTiZr_structure_fixed.lmp)")
    args = parser.parse_args()

    if min(args.nx, args.ny, args.nz) <= 0:
        parser.error("--nx/--ny/--nz must all be positive")
    if not np.isfinite(args.a0) or args.a0 <= 0:
        parser.error("--a0 must be finite and positive")
    if not np.isfinite(args.x_al) or args.x_al < 0:
        parser.error("--x-al must be finite and non-negative")

    out_path = args.out or (Path(__file__).resolve().parent / "AlHfNbTaTiZr_structure_fixed.lmp")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    build(args.nx, args.ny, args.nz, args.a0, args.x_al, args.seed, out_path)


if __name__ == "__main__":
    main()
