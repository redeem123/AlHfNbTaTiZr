#!/usr/bin/env python3
"""Create one publication-style UVNS result figure.

The output is a single PNG containing:

  top row: OVITO/Tachyon 3D full structure and CNA-filtered structure;
  bottom row: force, instantaneous/configured Vx, temperature, and energy.

The script always prefers the newest dump in the live production directory.
If production has not written a dump yet, it uses the corrected preflight dump
and labels the figure as preflight. This prevents an old test trajectory from
being presented as a production result.

Run from the project root:

    python analysis/plot_uvns_progress.py

The only result image is written to ``figures/uvns_publication_latest.png``.
"""
from __future__ import annotations

import argparse
import math
import re
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message=".*OVITO.*PyPI")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator

from ovito.io import import_file
from ovito.modifiers import (
    AtomicStrainModifier,
    ColorCodingModifier,
    CommonNeighborAnalysisModifier,
    ComputePropertyModifier,
    DeleteSelectedModifier,
    ExpressionSelectionModifier,
)
from ovito.vis import ParticlesVis, TachyonRenderer, Viewport

EV_A_TO_NN = 1.602176634
NRELAX = 30000
SCRATCH_V = -0.3
VIBRATION_A = 2.0
VIBRATION_F = 0.05

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_LOG = PROJECT / "outputs/production_np14_20260803_201350/lammps.log"
DEFAULT_OUT = PROJECT / "figures/uvns_publication_latest.png"

PALETTE = {
    1: ("Al", "#59C7F0"),
    2: ("Hf", "#59D959"),
    3: ("Nb", "#F24040"),
    4: ("Ta", "#3359E6"),
    5: ("Ti", "#FAE640"),
    6: ("Zr", "#B366D9"),
    7: ("C tool", "#333340"),
}

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 9,
    "axes.linewidth": 1.0,
    "axes.labelsize": 10,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "xtick.major.size": 4.5,
    "ytick.major.size": 4.5,
    "xtick.minor.size": 2.5,
    "ytick.minor.size": 2.5,
    "legend.frameon": False,
    "legend.fontsize": 7.5,
    "figure.dpi": 180,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
})


def newest_dump(log_path: Path) -> tuple[Path, bool]:
    production = log_path.parent
    candidates = []
    for pattern in ("relax.*.dump", "indent_UVNS.*.dat", "unload.*.dat"):
        for path in production.glob(pattern):
            match = re.search(r"\.(\d+)(?:\.dump|\.dat)$", path.name)
            if match:
                candidates.append((int(match.group(1)), path))
    if candidates:
        return max(candidates, key=lambda item: item[0])[1], True
    preflight = PROJECT / "outputs/preflight_20260803_v4/relax.0.dump"
    return preflight, False


def parse_log(path: Path) -> dict[str, np.ndarray]:
    rows = []
    headers = None
    previous_time = None
    time_offset = 0.0
    numeric = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$")
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            tokens = raw.strip().split()
            if tokens and tokens[0] == "Step" and "Temp" in tokens and "PotEng" in tokens:
                headers = tokens
                continue
            if headers is None or len(tokens) != len(headers):
                continue
            if not all(numeric.match(token) for token in tokens):
                continue
            row = dict(zip(headers, (float(token) for token in tokens)))
            local_time = row.get("Time", row.get("Step", 0.0) * 0.001)
            if previous_time is not None and local_time < previous_time - 1e-12:
                time_offset += previous_time
            row["ElapsedTime"] = local_time + time_offset
            rows.append(row)
            previous_time = local_time
    if not rows:
        raise RuntimeError(f"No complete thermo rows found in {path}")
    keys = sorted({key for row in rows for key in row})
    return {key: np.asarray([row.get(key, np.nan) for row in rows]) for key in keys}


def col(data: dict[str, np.ndarray], *names: str, default=np.nan) -> np.ndarray:
    for name in names:
        if name in data:
            return data[name]
    return np.full_like(next(iter(data.values())), default, dtype=float)


def parse_diagnostics(path: Path) -> dict[str, np.ndarray] | None:
    if not path.exists():
        return None
    rows = []
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            if raw.startswith("#") or raw.startswith("step"):
                continue
            parts = raw.split()
            if len(parts) != 9:
                continue
            try:
                rows.append([float(value) for value in parts])
            except ValueError:
                continue
    if not rows:
        return None
    arr = np.asarray(rows)
    return {key: arr[:, i] for i, key in enumerate(
        ("step", "time", "tool_x", "tool_y", "tool_z", "target_vx", "Fx", "Fy", "Fz")
    )}


def uvns_velocity(t: np.ndarray) -> np.ndarray:
    return SCRATCH_V + 2.0 * math.pi * VIBRATION_F * VIBRATION_A * np.cos(
        2.0 * math.pi * VIBRATION_F * t
    )


def renderer() -> TachyonRenderer:
    r = TachyonRenderer()
    r.ambient_occlusion = True
    r.ambient_occlusion_samples = 12
    r.direct_light = True
    r.direct_light_intensity = 0.85
    r.antialiasing = True
    r.antialiasing_samples = 6
    r.shadows = False
    return r


def color_modifier() -> ComputePropertyModifier:
    expressions = []
    for channel in range(3):
        expression = " : ".join(
            f"ParticleType == {type_id} ? {int(PALETTE[type_id][1][1 + 2 * channel:3 + 2 * channel], 16) / 255.0:.6f}"
            for type_id in range(1, 8)
        )
        expressions.append(f"({expression} : 0.75)")
    return ComputePropertyModifier(output_property="Color", expressions=tuple(expressions))


def render_ovito(
    dump: Path,
    out_path: Path,
    hide_bcc: bool = False,
    hide_tool: bool = False,
    heatmap: bool = False,
    reference_dump: Path | None = None,
    size=(1100, 760),
) -> None:
    if heatmap and reference_dump is not None:
        pipeline = import_file([str(reference_dump), str(dump)])
        pipeline.modifiers.append(
            AtomicStrainModifier(
                cutoff=3.5,
                reference_frame=0,
                output_strain_tensors=True,
                output_nonaffine_squared_displacements=True,
            )
        )
        pipeline.modifiers.append(
            ColorCodingModifier(
                property="Nonaffine Squared Displacement",
                gradient=ColorCodingModifier.BlueWhiteRed(),
                start_value=0.0,
                end_value=8.0,
                auto_adjust_range=False,
            )
        )
    else:
        pipeline = import_file(str(dump))
    pipeline.modifiers.append(CommonNeighborAnalysisModifier())
    if hide_bcc:
        # CNA code 3 is BCC. Keep non-BCC atoms for defect visualization.
        pipeline.modifiers.append(ExpressionSelectionModifier(expression="StructureType == 3"))
        pipeline.modifiers.append(DeleteSelectedModifier())
    if hide_tool:
        # Remove only carbon type 7 from the visualization; the trajectory is unchanged.
        pipeline.modifiers.append(ExpressionSelectionModifier(expression="ParticleType == 7"))
        pipeline.modifiers.append(DeleteSelectedModifier())
    if not heatmap:
        pipeline.modifiers.append(color_modifier())
    pipeline.source.data.particles.vis.radius = 1.25
    pipeline.source.data.particles.vis.shape = ParticlesVis.Shape.Sphere
    pipeline.source.data.cell.vis.enabled = False

    pipeline.add_to_scene()
    try:
        vp = Viewport(type=Viewport.Type.Perspective)
        vp.camera_dir = (-0.45, -0.32, -0.83)
        vp.camera_up = (0.0, 1.0, 0.0)
        vp.zoom_all(size=size)
        vp.render_image(
            filename=str(out_path),
            size=size,
            renderer=renderer(),
            background=(1.0, 1.0, 1.0),
            alpha=False,
        )
    finally:
        pipeline.remove_from_scene()


def _read_dump_frame(path: Path) -> tuple[np.ndarray, dict[str, int], int]:
    """Read one LAMMPS custom dump frame without modifying the trajectory."""
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    timestep_line = next(i for i, line in enumerate(lines) if line.startswith("ITEM: TIMESTEP"))
    timestep = int(lines[timestep_line + 1].strip())
    n_atoms = int(lines[timestep_line + 3].strip())
    atoms_line = next(i for i in range(timestep_line + 4, len(lines)) if lines[i].startswith("ITEM: ATOMS"))
    columns = lines[atoms_line].split()[2:]
    atom_lines = lines[atoms_line + 1:atoms_line + 1 + n_atoms]
    values = np.asarray([[float(value) for value in line.split()] for line in atom_lines], dtype=float)
    if values.shape != (n_atoms, len(columns)):
        raise RuntimeError(f"Unexpected atom data shape in {path}: {values.shape}")
    return values, {name: i for i, name in enumerate(columns)}, timestep


def _surface_grid(x: np.ndarray, y: np.ndarray, z: np.ndarray,
                  x_edges: np.ndarray, y_edges: np.ndarray) -> np.ndarray:
    """Return the topmost workpiece atom in each x-y bin."""
    nx, ny = len(x_edges) - 1, len(y_edges) - 1
    ix = np.searchsorted(x_edges, x, side="right") - 1
    iy = np.searchsorted(y_edges, y, side="right") - 1
    valid = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny) & np.isfinite(z)
    grid = np.full((ny, nx), -np.inf, dtype=float)
    flat = iy[valid] * nx + ix[valid]
    np.maximum.at(grid.ravel(), flat, z[valid])
    grid[~np.isfinite(grid)] = np.nan
    return grid


def render_surface_heatmap(reference_dump: Path, current_dump: Path, out_path: Path,
                           size=(1100, 760)) -> None:
    """Render direct post-scratch surface change, not a proxy atom property."""
    ref, ref_col, ref_step = _read_dump_frame(reference_dump)
    cur, cur_col, cur_step = _read_dump_frame(current_dump)
    ref_work = ref[ref[:, ref_col["type"]] <= 6]
    cur_work = cur[cur[:, cur_col["type"]] <= 6]

    # Match atoms by immutable LAMMPS id before constructing the two surfaces.
    ref_ids = ref_work[:, ref_col["id"]].astype(np.int64)
    cur_ids = cur_work[:, cur_col["id"]].astype(np.int64)
    common, ref_idx, cur_idx = np.intersect1d(ref_ids, cur_ids, return_indices=True)
    if common.size < 1000:
        raise RuntimeError("Reference/current dumps do not contain enough common workpiece atoms")

    x_edges = np.linspace(0.0, 220.8, 112)
    y_edges = np.linspace(0.0, 139.5, 71)
    ref_grid = _surface_grid(
        ref_work[ref_idx, ref_col["x"]], ref_work[ref_idx, ref_col["y"]],
        ref_work[ref_idx, ref_col["z"]], x_edges, y_edges,
    )
    cur_grid = _surface_grid(
        cur_work[cur_idx, cur_col["x"]], cur_work[cur_idx, cur_col["y"]],
        cur_work[cur_idx, cur_col["z"]], x_edges, y_edges,
    )
    depth = ref_grid - cur_grid
    valid = np.isfinite(depth)
    if not np.any(valid):
        raise RuntimeError("Could not construct a valid workpiece surface map")
    # Robust limits keep thermal/ejected-atom outliers from hiding the groove.
    scale = float(np.nanpercentile(np.abs(depth[valid]), 98))
    scale = max(1.0, min(10.0, scale))
    norm = matplotlib.colors.TwoSlopeNorm(vmin=-scale, vcenter=0.0, vmax=scale)

    fig, ax = plt.subplots(figsize=(size[0] / 100, size[1] / 100), dpi=100)
    mesh = ax.pcolormesh(
        x_edges, y_edges, np.ma.masked_invalid(depth), cmap="RdBu_r", norm=norm,
        shading="auto",
    )
    ax.set_xlim(0.0, 220.8)
    ax.set_ylim(0.0, 139.5)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel(r"$x$ (\AA)")
    ax.set_ylabel(r"$y$ (\AA)")
    ax.set_title("Direct workpiece surface-change heat map", fontweight="bold", pad=8)
    cbar = fig.colorbar(mesh, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label(r"$h_{\rm eq} - h_{\rm final}$ (\AA)\nred = depression; blue = uplift")

    # The line is the actual prescribed indenter-center trajectory, clipped to the slab.
    path_x = np.linspace(220.5, 195.0, 300)
    ax.plot(path_x, np.full_like(path_x, 75.0), color="black", lw=1.7,
            ls="--", label="diamond center path")
    ax.annotate("scratch direction", xy=(198.0, 75.0), xytext=(207.0, 112.0),
                arrowprops=dict(arrowstyle="->", color="black", lw=1.0),
                fontsize=8, color="black")
    ax.legend(loc="upper left", fontsize=7.2, framealpha=0.9)
    ax.text(
        0.99, 0.015,
        f"equilibrated reference: step {ref_step}\\ncurrent surface: step {cur_step}",
        transform=ax.transAxes, ha="right", va="bottom", fontsize=7.2,
        color="#222222", bbox=dict(boxstyle="round,pad=0.28", fc="white", ec="#aaaaaa", alpha=0.9),
    )
    ax.grid(True, color="white", lw=0.35, alpha=0.35)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, facecolor="white")
    plt.close(fig)


def panel_image(ax, path: Path, title: str, subtitle: str | None = None) -> None:
    image = plt.imread(path)
    ax.imshow(image)
    ax.set_axis_off()
    ax.set_title(title, fontsize=10, fontweight="bold", pad=3)
    if subtitle:
        ax.text(0.5, -0.025, subtitle, transform=ax.transAxes, ha="center", va="top", fontsize=7.2)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("log", nargs="?", type=Path, default=DEFAULT_LOG)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    data = parse_log(args.log)
    dump, is_production_dump = newest_dump(args.log)
    if not dump.exists():
        raise RuntimeError(f"No corrected dump available: {dump}")

    step = col(data, "Step")
    time = data["ElapsedTime"]
    temp = col(data, "Temp")
    t_work = col(data, "c_T_work")
    pe = col(data, "PotEng", "pe") * 1e-3
    etotal = col(data, "TotEng", "etotal") * 1e-3
    fx = col(data, "c_tool_force[1]", "v_fx") * EV_A_TO_NN
    fy = col(data, "c_tool_force[2]", "v_fy") * EV_A_TO_NN
    fz = col(data, "c_tool_force[3]", "v_fz") * EV_A_TO_NN
    diagnostics = parse_diagnostics(args.log.parent / "diagnostics.dat")

    with tempfile.TemporaryDirectory(prefix="uvns_ovito_") as tmp:
        tmp_dir = Path(tmp)
        full_png = tmp_dir / "full.png"
        surface_png = tmp_dir / "surface_change.png"
        render_ovito(dump, full_png)
        # Panel (b) is a direct top-surface map: carbon is excluded and the
        # color is the height change relative to the equilibrated workpiece.
        reference_dump = args.log.parent / "relax.30000.dump"
        if not reference_dump.exists():
            reference_dump = args.log.parent / "indent_UVNS.0.dat"
        render_surface_heatmap(reference_dump, dump, surface_png)

        fig = plt.figure(figsize=(14.0, 10.0), facecolor="white")
        grid = fig.add_gridspec(2, 4, height_ratios=(1.08, 1.0), hspace=0.29, wspace=0.28)
        ax3d_a = fig.add_subplot(grid[0, :2])
        ax3d_b = fig.add_subplot(grid[0, 2:])
        panel_image(ax3d_a, full_png, "(a) Full corrected atomistic model", "Tachyon + ambient occlusion")
        panel_image(ax3d_b, surface_png, "(b) Direct groove/top-surface heat map", "Red = surface depression; blue = uplift; dashed line = actual tool-center path")

        ax = fig.add_subplot(grid[1, 0])
        ax.plot(time, fx, color="#E63946", lw=1.35, label=r"$F_x$ tangential")
        ax.plot(time, fy, color="#2A9D8F", lw=1.15, label=r"$F_y$ transverse")
        ax.plot(time, fz, color="#1D3557", lw=1.35, label=r"$F_z$ normal")
        ax.set_xlabel("Time (ps)")
        ax.set_ylabel("Force (nN)")
        ax.set_title("(c) Tool forces", fontweight="bold")
        ax.legend(loc="upper right", fontsize=6.8)

        ax = fig.add_subplot(grid[1, 1])
        wave_t = np.linspace(0.0, max(20.0, float(time[-1])), 1200)
        ax.plot(wave_t, uvns_velocity(wave_t), color="#8E44AD", lw=1.2, ls="--",
                label="configured $V_x(t)$")
        if diagnostics is not None:
            ax.plot(diagnostics["time"], diagnostics["target_vx"], color="#111111", lw=1.0,
                    label="diagnostic target")
        if time[-1] < NRELAX * 0.001:
            ax.axvspan(0.0, float(time[-1]), color="#cccccc", alpha=0.22, label="current equilibration")
            ax.text(0.5, 0.5, "UVNS not active yet", transform=ax.transAxes,
                    ha="center", va="center", fontsize=8, color="#555555",
                    bbox=dict(boxstyle="round,pad=0.35", fc="white", ec="#999999"))
        ax.set_xlim(0.0, max(20.0, float(time[-1])))
        ax.set_xlabel("Time (ps)")
        ax.set_ylabel(r"$V_x$ ($\AA$/ps)")
        ax.set_title("(d) Ultrasonic velocity", fontweight="bold")
        ax.legend(loc="upper right", fontsize=6.5)

        ax = fig.add_subplot(grid[1, 2])
        ax.plot(time, temp, color="#D35400", lw=1.3, label="All atoms")
        ax.plot(time, t_work, color="#C2185B", lw=1.2, label="Workpiece")
        ax.axhline(300.0, color="0.35", ls=":", lw=1.0, label="Target 300 K")
        ax.set_xlabel("Time (ps)")
        ax.set_ylabel("Temperature (K)")
        ax.set_title("(e) Temperature", fontweight="bold")
        ax.legend(loc="upper right", fontsize=6.5)

        ax = fig.add_subplot(grid[1, 3])
        ax.plot(time, pe, color="#27AE60", lw=1.3, label=r"$E_{pot}$")
        ax.plot(time, etotal, color="#2980B9", lw=1.3, ls="--", label=r"$E_{total}$")
        ax.set_xlabel("Time (ps)")
        ax.set_ylabel("Energy (keV)")
        ax.set_title("(f) Energy evolution", fontweight="bold")
        ax.legend(loc="best", fontsize=6.8)

        for axis in fig.axes[2:]:
            axis.grid(True, ls="--", alpha=0.32)
            axis.xaxis.set_minor_locator(AutoMinorLocator(2))
            axis.yaxis.set_minor_locator(AutoMinorLocator(2))
            axis.tick_params(which="both", direction="in", top=True, right=True)

        status = "production dump" if is_production_dump else "corrected preflight dump; production dump not written yet"
        fig.suptitle(
            "Al–Hf–Nb–Ta–Ti–Zr UVNS MD — single publication figure\n"
            f"BCC equiatomic | {status} | latest thermo Step {int(step[-1])}, t = {time[-1]:.3g} ps",
            fontsize=15,
            fontweight="bold",
        )
        fig.text(
            0.5, 0.012,
            "Panel (b) excludes C atoms and directly maps the workpiece top-surface height change relative to equilibrated step 30,000; dashed line is the prescribed scratch path.",
            ha="center", fontsize=8,
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.out, dpi=300, facecolor="white")
        plt.close(fig)

    print(f"Single output: {args.out}")
    print(f"3D source: {dump} ({'production' if is_production_dump else 'preflight'})")
    print(f"Latest thermo: Step {int(step[-1])}, time {time[-1]:g} ps")


if __name__ == "__main__":
    main()
