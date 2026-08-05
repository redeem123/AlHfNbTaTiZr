#!/usr/bin/env python3
"""Render the newest available corrected UVNS structure dump in repo style.

The live production directory does not yet contain a dump while equilibration
is running. Therefore this script uses the newest corrected preflight snapshot
(step 0) and labels the figure accordingly instead of presenting an old or
unrelated trajectory as production data.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Line3DCollection

ROOT = Path("/Users/hust-hwashin621m/Downloads/research_new_material/AlHfNbTaTiZr_UVNS_MD")
DUMP = ROOT / "outputs/preflight_20260803_v4/relax.0.dump"
OUT_DIR = ROOT / "outputs/production_np14_20260803_175439"
PNG = OUT_DIR / "latest_corrected_3d_structure_preflight.png"
PDF = OUT_DIR / "latest_corrected_3d_structure_preflight.pdf"

ELEMENTS = {
    1: ("Al", "#d95f02"),
    2: ("Hf", "#7570b3"),
    3: ("Nb", "#1b9e77"),
    4: ("Ta", "#e7298a"),
    5: ("Ti", "#66a61e"),
    6: ("Zr", "#e6ab02"),
    7: ("C tool", "#202020"),
}

if not DUMP.exists():
    raise SystemExit(f"Dump not found: {DUMP}")


def read_lammps_dump(path):
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    i = 0
    step = None
    n_atoms = None
    bounds = []
    atom_header = None
    while i < len(lines):
        line = lines[i]
        if line == "ITEM: TIMESTEP":
            step = int(lines[i + 1].strip())
            i += 2
        elif line == "ITEM: NUMBER OF ATOMS":
            n_atoms = int(lines[i + 1].strip())
            i += 2
        elif line.startswith("ITEM: BOX BOUNDS"):
            bounds = [list(map(float, lines[i + j].split()[:2])) for j in range(1, 4)]
            i += 4
        elif line.startswith("ITEM: ATOMS"):
            atom_header = line.split()[2:]
            records = [lines[i + j].split() for j in range(1, n_atoms + 1)]
            data = np.asarray(records, dtype=float)
            i += n_atoms + 1
            break
        else:
            i += 1
    if step is None or n_atoms is None or not bounds or atom_header is None:
        raise ValueError(f"Incomplete LAMMPS dump: {path}")
    index = {name: j for j, name in enumerate(atom_header)}
    required = {"id", "type", "x", "y", "z"}
    missing = required - set(index)
    if missing:
        raise ValueError(f"Missing columns {missing} in {path}")
    atoms = {
        key: data[:, index[key]] for key in ("id", "type", "x", "y", "z")
    }
    return step, np.asarray(bounds), atoms


step, bounds, atoms = read_lammps_dump(DUMP)
type_id = atoms["type"].astype(int)
x, y, z = atoms["x"], atoms["y"], atoms["z"]

# Sample only the workpiece for legibility; show all carbon tool atoms.
rng = np.random.default_rng(42)
work_idx = np.flatnonzero(type_id != 7)
tool_idx = np.flatnonzero(type_id == 7)
max_work = 14000
if len(work_idx) > max_work:
    work_idx = rng.choice(work_idx, size=max_work, replace=False)
plot_idx = np.concatenate([np.sort(work_idx), tool_idx])

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 9,
    "axes.linewidth": 1.0,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

fig = plt.figure(figsize=(14, 7.2), facecolor="white")
ax = fig.add_subplot(121, projection="3d")
ax2 = fig.add_subplot(122, projection="3d")

for axis in (ax, ax2):
    axis.set_facecolor("white")
    axis.set_xlabel("X (Å)", fontweight="bold")
    axis.set_ylabel("Y (Å)", fontweight="bold")
    axis.set_zlabel("Z (Å)", fontweight="bold")
    axis.view_init(elev=25, azim=-120)
    axis.set_xlim(bounds[0])
    axis.set_ylim(bounds[1])
    axis.set_zlim(bounds[2])
    axis.set_box_aspect((bounds[0, 1] - bounds[0, 0], bounds[1, 1] - bounds[1, 0], bounds[2, 1] - bounds[2, 0]))

# Left: atom-resolved element map, preserving the full carbon tool.
for t in range(1, 8):
    idx = plot_idx[type_id[plot_idx] == t]
    if len(idx) == 0:
        continue
    label, color = ELEMENTS[t]
    size = 4.0 if t != 7 else 10.0
    alpha = 0.28 if t != 7 else 0.95
    ax.scatter(x[idx], y[idx], z[idx], s=size, c=color, alpha=alpha, linewidths=0, label=label)

# Right: workpiece as a single light cloud plus highlighted carbon sphere.
work_plot = plot_idx[type_id[plot_idx] != 7]
ax2.scatter(x[work_plot], y[work_plot], z[work_plot], s=3.5, c="#9ecae1", alpha=0.23, linewidths=0, label="Workpiece")
ax2.scatter(x[tool_idx], y[tool_idx], z[tool_idx], s=10, c="#222222", alpha=0.95, linewidths=0, label="C tool")

# Draw simulation-box edges on both panels.
x0, x1 = bounds[0]
y0, y1 = bounds[1]
z0, z1 = bounds[2]
edges = []
for xx in (x0, x1):
    for yy in (y0, y1):
        edges.append([(xx, yy, z0), (xx, yy, z1)])
for xx in (x0, x1):
    for zz in (z0, z1):
        edges.append([(xx, y0, zz), (xx, y1, zz)])
for yy in (y0, y1):
    for zz in (z0, z1):
        edges.append([(x0, yy, zz), (x1, yy, zz)])
for axis in (ax, ax2):
    axis.add_collection3d(Line3DCollection(edges, colors="#5b8db8", linewidths=0.45, alpha=0.35))

# Mark tool center and the prescribed scratch direction (-X).
tool_center = (float(x[tool_idx].mean()), float(y[tool_idx].mean()), float(z[tool_idx].mean()))
for axis in (ax, ax2):
    axis.scatter(*tool_center, s=35, c="#dc2626", marker="x", depthshade=False)
    axis.quiver(tool_center[0] + 42, tool_center[1], tool_center[2], -38, 0, 0,
                color="#dc2626", arrow_length_ratio=0.22, linewidth=2.0)
    axis.text(tool_center[0] - 63, tool_center[1], tool_center[2] + 24,
              "Scratch path (−X)", color="#dc2626", fontweight="bold", fontsize=8)

ax.set_title("(a) Corrected BCC equiatomic model\n(element colors; workpiece sampled)", fontsize=11, fontweight="bold", pad=12)
ax2.set_title("(b) Workpiece and carbon spherical tool\n(all C tool atoms shown)", fontsize=11, fontweight="bold", pad=12)
ax.legend(loc="upper left", fontsize=7, frameon=True, ncol=2)
ax2.legend(loc="upper left", fontsize=8, frameon=True)

fig.suptitle(
    "3D snapshot Al–Hf–Nb–Ta–Ti–Zr UVNS MD | "
    f"corrected preflight, Step {step} | 216,470 atoms",
    fontsize=15,
    fontweight="bold",
)
fig.text(
    0.5,
    0.012,
    "Live production has not written a dump yet; this is the newest corrected preflight geometry, not the final production trajectory.",
    ha="center",
    fontsize=9,
)
fig.tight_layout(rect=[0, 0.035, 1, 0.94])
OUT_DIR.mkdir(parents=True, exist_ok=True)
fig.savefig(PNG, facecolor="white")
fig.savefig(PDF, facecolor="white")
print(f"dump={DUMP}")
print(f"step={step} atoms={len(type_id)} plotted_workpiece={len(work_idx)} plotted_tool={len(tool_idx)}")
print(f"tool_center=({tool_center[0]:.3f}, {tool_center[1]:.3f}, {tool_center[2]:.3f}) A")
print(f"png={PNG}")
print(f"pdf={PDF}")
