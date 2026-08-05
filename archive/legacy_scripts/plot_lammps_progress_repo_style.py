#!/usr/bin/env python3
"""Plot live LAMMPS thermo data using the repository plotting workflow.

This follows ../plot_lammps_progress.py:
  1. detect the thermo header;
  2. read only complete numeric thermo rows;
  3. build a 2x2 progress figure;
  4. save a high-resolution PNG and a PDF beside the live run.

The current UVNS input uses a different thermo_style from the older Cu-Ta
workflow, so the column mapping is adapted to the active input file.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

OUT = Path(
    "/Users/hust-hwashin621m/Downloads/research_new_material/"
    "AlHfNbTaTiZr_UVNS_MD/outputs/production_np14_20260803_175439"
)
LOG = OUT / "lammps.log"
PNG = OUT / "latest_equilibration_repo_style.png"
PDF = OUT / "latest_equilibration_repo_style.pdf"

# Exact thermo_style fields in the active Scratch input.
THERMO_COLUMNS = [
    "Step", "Time", "Temp", "T_work", "PotEng", "KinEng", "TotEng",
    "Press", "Fx", "Fy", "Fz",
]

if not LOG.exists():
    raise SystemExit(f"Error: {LOG} not found")

rows = []
reading_thermo = False
with LOG.open("r", encoding="utf-8", errors="replace") as handle:
    for raw in handle:
        line = raw.strip()
        if line.startswith("Step") and "c_tool_force[1]" in line:
            reading_thermo = True
            continue
        if not reading_thermo:
            continue
        if line.startswith("Loop time"):
            break
        parts = line.split()
        if len(parts) != len(THERMO_COLUMNS):
            continue
        try:
            rows.append([float(value) for value in parts])
        except ValueError:
            # Ignore echoed commands and incomplete lines while the job writes.
            continue

if not rows:
    raise SystemExit("Chưa có dữ liệu thermo hoàn chỉnh trong lammps.log")

df = pd.DataFrame(rows, columns=THERMO_COLUMNS)
print(f"Đã trích xuất {len(df)} mốc thời gian từ {LOG}")
print(f"Latest step: {int(df['Step'].iloc[-1])}; time: {df['Time'].iloc[-1]:g} ps")

# Same visual conventions as the repository's plot_lammps_progress.py.
plt.style.use(
    "seaborn-v0_8-whitegrid"
    if "seaborn-v0_8-whitegrid" in plt.style.available
    else "default"
)
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 9,
    "axes.linewidth": 1.0,
    "axes.labelsize": 10,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "legend.frameon": False,
    "figure.dpi": 150,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})

fig, axes = plt.subplots(2, 2, figsize=(13, 9))
fig.suptitle(
    "Tiến độ mô phỏng LAMMPS UVNS Al–Hf–Nb–Ta–Ti–Zr "
    "(BCC equiatomic, 14 MPI ranks)",
    fontsize=15,
    fontweight="bold",
)

# (a) Tool forces: same location and style as the repository workflow.
ax1 = axes[0, 0]
ax1.plot(df["Step"], df["Fx"], label="Fx (lực cào xước)", color="#d9534f", linewidth=1.2)
ax1.plot(df["Step"], df["Fy"], label="Fy (lực ngang)", color="#5cb85c", linewidth=1.2)
ax1.plot(df["Step"], df["Fz"], label="Fz (lực pháp tuyến)", color="#0275d8", linewidth=1.2)
ax1.set_title("Lực tác động lên đầu cào carbon")
ax1.set_xlabel("Bước tính toán (Step)")
ax1.set_ylabel("Lực (eV/Å)")
ax1.legend(loc="upper right")
ax1.grid(True, linestyle="--", alpha=0.5)

# (b) Temperature; the active input provides both all-atom and workpiece T.
ax2 = axes[0, 1]
ax2.plot(df["Step"], df["Temp"], label="Temp (all)", color="#f0ad4e", linewidth=1.2)
ax2.plot(df["Step"], df["T_work"], label="T_work", color="#e83e8c", linewidth=1.2)
ax2.axhline(300.0, color="0.25", linestyle="--", linewidth=1.0, label="Mục tiêu 300 K")
ax2.set_title("Nhiệt độ hệ thống")
ax2.set_xlabel("Bước tính toán (Step)")
ax2.set_ylabel("Nhiệt độ (K)")
ax2.legend(loc="best")
ax2.grid(True, linestyle="--", alpha=0.5)

# (c) Energies, matching repository plot_lammps_progress.py.
ax3 = axes[1, 0]
ax3.plot(df["Step"], df["PotEng"], label="Thế năng (PotEng)", color="#5bc0de", linewidth=1.2)
ax3.plot(df["Step"], df["TotEng"], label="Tổng năng lượng (TotEng)", color="#6f42c1", linewidth=1.2)
ax3.set_title("Biến thiên năng lượng")
ax3.set_xlabel("Bước tính toán (Step)")
ax3.set_ylabel("Năng lượng (eV)")
ax3.legend(loc="lower left")
ax3.grid(True, linestyle="--", alpha=0.5)

# (d) Pressure, matching repository plot_lammps_progress.py.
ax4 = axes[1, 1]
ax4.plot(df["Step"], df["Press"], color="#20c997", linewidth=1.2)
ax4.set_title("Áp suất hệ thống")
ax4.set_xlabel("Bước tính toán (Step)")
ax4.set_ylabel("Áp suất (bar)")
ax4.grid(True, linestyle="--", alpha=0.5)

latest = df.iloc[-1]
fig.text(
    0.5,
    0.012,
    f"Snapshot: Step {int(latest['Step'])}, t = {latest['Time']:.3g} ps | "
    f"Temp = {latest['Temp']:.3f} K | T_work = {latest['T_work']:.3f} K | "
    f"P = {latest['Press']:.3f} bar",
    ha="center",
    fontsize=9,
)
fig.tight_layout(rect=[0, 0.035, 1, 0.95])
fig.savefig(PNG, dpi=300, facecolor="white")
fig.savefig(PDF, facecolor="white")
print(f"Đã lưu PNG: {PNG}")
print(f"Đã lưu PDF: {PDF}")
