#!/usr/bin/env python3
"""Build a reproducible equiatomic BCC Al-Hf-Nb-Ta-Ti-Zr structure."""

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

# BCC lattice and dimensions in Angstrom.
a0 = 3.32
nx, ny, nz = 65, 42, 36
basis = ((0.0, 0.0, 0.0), (0.5, 0.5, 0.5))
seed = 42

n_atoms = nx * ny * nz * len(basis)
if n_atoms % len(ELEMENTS):
    raise ValueError("The atom count must be divisible by six for an exact equiatomic alloy")

rng = np.random.default_rng(seed)
types = np.repeat(np.arange(1, len(ELEMENTS) + 1), n_atoms // len(ELEMENTS))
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

output_file = Path(__file__).resolve().parent / "AlHfNbTaTiZr_structure_fixed.lmp"
with output_file.open("w", encoding="utf-8") as handle:
    handle.write("LAMMPS Data File: equiatomic Al-Hf-Nb-Ta-Ti-Zr BCC\n\n")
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

counts = np.bincount(types, minlength=len(ELEMENTS) + 1)[1:]
print(f"Generated {len(atoms)} workpiece atoms")
print(f"Box: {nx * a0:.2f} x {ny * a0:.2f} x {nz * a0:.2f} Angstrom")
print("Composition:", ", ".join(f"{ELEMENTS[i + 1][0]}={count}" for i, count in enumerate(counts)))
print(f"Wrote {output_file}")
