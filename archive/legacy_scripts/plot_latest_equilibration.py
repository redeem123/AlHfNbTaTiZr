#!/usr/bin/env python3
"""Plot the newest thermo snapshot from the live production LAMMPS log."""
from pathlib import Path
import re

import matplotlib.pyplot as plt
import numpy as np

OUT = Path("/Users/hust-hwashin621m/Downloads/research_new_material/AlHfNbTaTiZr_UVNS_MD/outputs/production_np14_20260803_175439")
LOG = OUT / "lammps.log"
PNG = OUT / "latest_equilibration_plot.png"
PDF = OUT / "latest_equilibration_plot.pdf"

# Columns from thermo_style in Scratch.AlHfNbTaTiZr.UVNS.in.
columns = [
    "step", "time_ps", "temp_K", "T_work_K", "PotEng_eV", "KinEng_eV",
    "TotEng_eV", "Press_bar", "Fx_tool", "Fy_tool", "Fz_tool",
]
rows = []
number = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
pattern = re.compile(r"^\s*(\d+)\s+(" + number + r")(?:\s+|$)")
with LOG.open("r", encoding="utf-8", errors="replace") as handle:
    for line in handle:
        match = pattern.match(line)
        if not match:
            continue
        fields = line.split()
        if len(fields) != len(columns):
            continue
        try:
            rows.append([float(value) for value in fields])
        except ValueError:
            continue

if not rows:
    raise SystemExit(f"No thermo rows found in {LOG}")

arr = np.asarray(rows, dtype=float)
step = arr[:, 0]
time_ps = arr[:, 1]
latest = arr[-1]

plt.style.use("seaborn-v0_8-whitegrid")
fig, axes = plt.subplots(2, 2, figsize=(13, 8.2), constrained_layout=True)
fig.suptitle(
    "Al–Hf–Nb–Ta–Ti–Zr UVNS MD — latest live equilibration snapshot\n"
    f"Production run: 14 MPI ranks | latest step = {int(latest[0])} | t = {latest[1]:.3g} ps",
    fontsize=14,
    fontweight="bold",
)

ax = axes[0, 0]
ax.plot(time_ps, arr[:, 2], lw=2, label="Temp (all)")
ax.plot(time_ps, arr[:, 3], lw=2, label="T_work")
ax.axhline(300.0, color="k", ls="--", lw=1, alpha=0.7, label="Target 300 K")
ax.set_xlabel("Time (ps)")
ax.set_ylabel("Temperature (K)")
ax.set_title("Temperature")
ax.legend(frameon=True)

ax = axes[0, 1]
ax.plot(time_ps, arr[:, 4], lw=2, label="Potential energy")
ax.plot(time_ps, arr[:, 6], lw=2, label="Total energy")
ax.set_xlabel("Time (ps)")
ax.set_ylabel("Energy (eV)")
ax.set_title("Energy")
ax.legend(frameon=True)

ax = axes[1, 0]
ax.plot(time_ps, arr[:, 7], color="tab:purple", lw=2)
ax.set_xlabel("Time (ps)")
ax.set_ylabel("Pressure (bar)")
ax.set_title("Pressure")

ax = axes[1, 1]
ax.plot(time_ps, arr[:, 8], lw=2, label="$F_x$")
ax.plot(time_ps, arr[:, 9], lw=2, label="$F_y$")
ax.plot(time_ps, arr[:, 10], lw=2, label="$F_z$")
ax.set_xlabel("Time (ps)")
ax.set_ylabel("Tool force (LAMMPS force units)")
ax.set_title("Carbon tool force")
ax.legend(frameon=True)

for ax in axes.flat:
    ax.axvline(time_ps[-1], color="0.35", ls=":", lw=1)

summary = (
    f"Latest: T={latest[2]:.3f} K, T_work={latest[3]:.3f} K\n"
    f"P={latest[7]:.3f} bar, Fx={latest[8]:.6g}, Fy={latest[9]:.6g}, Fz={latest[10]:.6g}"
)
fig.text(0.5, 0.008, summary, ha="center", va="bottom", fontsize=10)

fig.savefig(PNG, dpi=180)
fig.savefig(PDF)
print(f"rows={len(rows)} latest_step={int(latest[0])} latest_time_ps={latest[1]:.6g}")
print(f"png={PNG}")
print(f"pdf={PDF}")
