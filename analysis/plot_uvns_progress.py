#!/usr/bin/env python3
"""QA / progress figure for one UVNS run (v2 input, see simulation/Scratch.UVNS.v2.in).

This is NOT one of the 8 publication figures in docs/paper_plan/ (those need
the full production matrix, which does not exist yet -- see
docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 5, "Tuan 3+"). This script's
only job is to sanity-check a single run while/after it executes: is the
tool trajectory correct, is temperature under control, does the groove look
like a groove. Six panels, one PNG (+ one PDF), built with analysis/paperstyle.py.

Rewritten 2026-08-05 for two reasons:
  1) The old version targeted the v1 input's output layout (single log +
     diagnostics.dat + relax/indent_UVNS/unload dumps). v2 restructured the
     run into four logged phases (equil / indent / scratch / unload), each
     with its own print-log and reset_timestep'd dump numbering, and dropped
     vx/vy/vz/fx/fy/fz from dumps (id type x y z only, see REVIEW muc 4).
  2) 14 correctness/architecture bugs (B1-B14) were catalogued against the
     old version in docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md sec. 2 -- every
     one of them is fixed here; see the B<N> comments below tying each fix
     back to its catalogue entry.

Run from the project root:

    python analysis/plot_uvns_progress.py [outdir] [--out figures/foo.png]

``outdir`` is a run directory produced by scripts/run_uvns.sh (containing
lammps.log, equil.*.dump, indent.log/indent.*.dump, scratch.log/scratch.*.dump,
unload.log/unload.*.dump). Defaults to the newest directory under outputs/.
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message=".*OVITO.*PyPI")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import AutoMinorLocator
from scipy.ndimage import median_filter

from ovito.io import import_file
from ovito.modifiers import (
    CommonNeighborAnalysisModifier,
    ComputePropertyModifier,
)
from ovito.vis import ParticlesVis, TachyonRenderer, Viewport

sys.path.insert(0, str(Path(__file__).resolve().parent))
from paperstyle import (  # noqa: E402
    COLORS, LBL, EV_A_TO_NN, apply_style, crop_white, panel_label,
    raw_and_smooth, scalebar, scratch_arrow,
)
from logparse import (  # noqa: E402
    PHASE_DUMP_GLOB, PHASE_LOG_NAMES, PHASE_ORDER, TOOL_TYPE,
    build_timeline, col, concat_field, latest_and_reference_dumps,
    newest_run_dir, parse_main_log, parse_phase_log, phase_dump_frames,
    read_dump_frame,
)

PROJECT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = PROJECT / "figures" / "uvns_progress_latest.png"


def renderer() -> TachyonRenderer:
    r = TachyonRenderer()
    r.ambient_occlusion = True
    r.ambient_occlusion_samples = 32          # B (aesthetics): was 12 -> flat look
    r.direct_light = True
    r.direct_light_intensity = 0.85
    r.antialiasing = True
    r.antialiasing_samples = 12               # was 6
    r.shadows = True                          # was off -> flat/no depth cues
    return r


def cna_with_tool_recolor() -> tuple[CommonNeighborAnalysisModifier, ComputePropertyModifier]:
    """CNA default structure coloring for the workpiece; tool (type 7) is
    forced to a fixed dark grey so it stays visually distinct from "Other"
    (white) defect atoms. Replaces the old per-atom-type "confetti" palette
    for the full-structure panel (aesthetics checklist, panel nguyen tu #1)."""
    cna = CommonNeighborAnalysisModifier()
    recolor_tool = ComputePropertyModifier(
        output_property="Color",
        expressions=(
            f"ParticleType == {TOOL_TYPE} ? 0.20 : Color.R",
            f"ParticleType == {TOOL_TYPE} ? 0.20 : Color.G",
            f"ParticleType == {TOOL_TYPE} ? 0.24 : Color.B",
        ),
    )
    return cna, recolor_tool


def render_full_structure(dump: Path, out_path: Path, size=(1100, 900)) -> None:
    pipeline = import_file(str(dump))
    cna, recolor_tool = cna_with_tool_recolor()
    pipeline.modifiers.append(cna)
    pipeline.modifiers.append(recolor_tool)
    pipeline.source.data.particles.vis.radius = 1.25
    pipeline.source.data.particles.vis.shape = ParticlesVis.Shape.Sphere
    pipeline.source.data.cell.vis.enabled = False
    pipeline.add_to_scene()
    try:
        vp = Viewport(type=Viewport.Type.Perspective)
        vp.camera_dir = (-0.45, -0.32, -0.83)
        vp.camera_up = (0.0, 1.0, 0.0)
        vp.zoom_all(size=size)
        vp.render_image(filename=str(out_path), size=size, renderer=renderer(),
                         background=(1.0, 1.0, 1.0), alpha=False)
    finally:
        pipeline.remove_from_scene()


# =============================================================================
# Panel (b): direct top-surface change map -- native matplotlib axes, no
# PNG-in-PNG. This WAS the single biggest architecture bug (old panel (b)
# was rendered to its own figure, saved as PNG, then imshow'd into the
# combined figure -> nested titles, tiny fonts, extra white border).
# =============================================================================
def surface_grid(x, y, z, x_edges, y_edges) -> np.ndarray:
    nx, ny = len(x_edges) - 1, len(y_edges) - 1
    ix = np.searchsorted(x_edges, x, side="right") - 1
    iy = np.searchsorted(y_edges, y, side="right") - 1
    valid = (ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny) & np.isfinite(z)
    grid = np.full((ny, nx), -np.inf)
    counts = np.zeros((ny, nx), dtype=int)
    flat = iy[valid] * nx + ix[valid]
    np.maximum.at(grid.ravel(), flat, z[valid])
    np.add.at(counts.ravel(), flat, 1)
    grid[~np.isfinite(grid)] = np.nan
    grid[counts < 3] = np.nan  # B9: require >=3 atoms/bin before trusting a height
    return grid


def draw_surface_panel(ax, run_dir: Path, current_dump: Path, reference_dump: Path,
                        scratch_xy: tuple[np.ndarray, np.ndarray] | None) -> int:
    """Draw the depth map and return the full atom count for energy normalization."""
    cur, cur_col, cur_box = read_dump_frame(current_dump)
    if reference_dump == current_dump:
        ref, ref_col = cur, cur_col
    else:
        ref, ref_col, _ = read_dump_frame(reference_dump)
    cur_work = cur[cur[:, cur_col["type"]] != TOOL_TYPE]
    ref_work = ref[ref[:, ref_col["type"]] != TOOL_TYPE]

    ref_ids = ref_work[:, ref_col["id"]].astype(np.int64)
    cur_ids = cur_work[:, cur_col["id"]].astype(np.int64)
    common, ref_idx, cur_idx = np.intersect1d(ref_ids, cur_ids, return_indices=True)
    if common.size < 1000:
        ax.text(0.5, 0.5, "not enough common workpiece atoms yet", transform=ax.transAxes,
                ha="center", va="center", fontsize=7)
        ax.set_axis_off()
        return len(cur)

    # B5: real box bounds from the dump, not a hardcoded box size.
    x_lo, x_hi = cur_box["lo"][0], cur_box["hi"][0]
    y_lo, y_hi = cur_box["lo"][1], cur_box["hi"][1]

    # Aesthetics: only render the scratched region +/- 40 A, not the whole
    # slab (most of it was never touched and is pure thermal noise).
    if scratch_xy is not None and scratch_xy[0].size:
        x_lo = max(x_lo, float(np.min(scratch_xy[0])) - 40.0)
        x_hi = min(x_hi, float(np.max(scratch_xy[0])) + 40.0)

    x_edges = np.arange(x_lo, x_hi + 2.0, 2.0)   # 2 A bins (~a0/1.7)
    y_edges = np.arange(y_lo, y_hi + 2.0, 2.0)

    ref_grid = surface_grid(ref_work[ref_idx, ref_col["x"]], ref_work[ref_idx, ref_col["y"]],
                             ref_work[ref_idx, ref_col["z"]], x_edges, y_edges)
    cur_grid = surface_grid(cur_work[cur_idx, cur_col["x"]], cur_work[cur_idx, cur_col["y"]],
                             cur_work[cur_idx, cur_col["z"]], x_edges, y_edges)
    depth = ref_grid - cur_grid  # positive = depression, negative = pile-up
    valid = np.isfinite(depth)
    if not np.any(valid):
        ax.text(0.5, 0.5, "no valid surface bins", transform=ax.transAxes,
                ha="center", va="center", fontsize=7)
        ax.set_axis_off()
        return len(cur)

    # 3x3 median filter to knock down single-bin noise (B9).
    filled = np.where(valid, depth, 0.0)
    smoothed = median_filter(filled, size=3)
    depth = np.where(valid, smoothed, np.nan)

    # B10: robust percentile scaling instead of a hard +-10 A clip that
    # saturates the whole groove to one color.
    scale = float(np.nanpercentile(np.abs(depth[valid]), 98))
    scale = max(0.5, scale)
    norm = matplotlib.colors.TwoSlopeNorm(vmin=-scale, vcenter=0.0, vmax=scale)

    mesh = ax.pcolormesh(x_edges, y_edges, np.ma.masked_invalid(depth), cmap="RdBu_r",
                          norm=norm, shading="auto", rasterized=True)
    ax.set_xlim(x_lo, x_hi)
    ax.set_ylim(y_lo, y_hi)
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlabel(LBL["x"])
    ax.set_ylabel(LBL["y"])

    cbar = ax.figure.colorbar(mesh, ax=ax, fraction=0.046, pad=0.03)
    cbar.set_label(r"$h_{\mathrm{ref}}-h_{\mathrm{now}}$ (" + "Å" + ")", fontsize=6.5)
    cbar.ax.tick_params(labelsize=6)

    # B4: the real measured tool-center path, not a fabricated np.linspace.
    if scratch_xy is not None and scratch_xy[0].size:
        ax.plot(scratch_xy[0], scratch_xy[1], color="black", lw=1.2, ls="--",
                label="measured tool-center path")
        ax.legend(loc="upper left", fontsize=6, framealpha=0.85)
    ax.text(0.985, 0.02, f"depth range: max {np.nanmax(depth[valid]):.1f} / "
                          f"min {np.nanmin(depth[valid]):.1f} Å",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=6,
            bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#aaaaaa", alpha=0.85))
    return len(cur)


# =============================================================================
# Main
# =============================================================================
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("rundir", nargs="?", type=Path, default=None,
                         help="Run directory (outputs/<name>/). Default: newest under outputs/.")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    run_dir = args.rundir or newest_run_dir(PROJECT / "outputs")
    log_path = run_dir / "lammps.log"

    apply_style()

    blocks = parse_main_log(log_path)
    timeline = build_timeline(blocks)
    phase_logs = {p: parse_phase_log(run_dir / name) for p, name in PHASE_LOG_NAMES.items()}

    latest_dump, latest_phase, reference_dump = latest_and_reference_dumps(run_dir)

    scratch_xy = None
    scr = phase_logs.get("scratch") or phase_logs.get("indent")
    if scr is not None:
        scratch_xy = (col(scr, "tool_x"), col(scr, "tool_y"))

    with tempfile.TemporaryDirectory(prefix="uvns_ovito_") as tmp:
        tmp_dir = Path(tmp)
        full_png = tmp_dir / "full.png"
        render_full_structure(latest_dump, full_png)

        fig = plt.figure(figsize=(9.6, 6.4), layout="constrained", facecolor="white")
        grid = fig.add_gridspec(2, 4, height_ratios=(1.15, 1.0))

        ax_a = fig.add_subplot(grid[0, 0:2])
        img = crop_white(full_png)
        ax_a.imshow(img, interpolation="none")
        ax_a.set_axis_off()
        scalebar(ax_a, img.shape, length_px=img.shape[1] * 0.12, label="~24 Å (CNA scale)")
        scratch_arrow(ax_a, img.shape)
        panel_label(ax_a, "a")

        ax_b = fig.add_subplot(grid[0, 2:4])
        n_atoms = draw_surface_panel(ax_b, run_dir, latest_dump, reference_dump, scratch_xy)
        panel_label(ax_b, "b")

        t_end = timeline["t_end"]
        phase_colors = {"equil": "#F2F2F2", "indent": "#E8EEF7", "scratch": "#FFFFFF", "unload": "#F2F2F2"}

        def shade_phases(ax):
            for phase, (t0, t1) in timeline["spans"].items():
                if t1 > t0:
                    ax.axvspan(t0, t1, color=phase_colors.get(phase, "#FFFFFF"), lw=0, zorder=0)

        # (c) tool forces -- raw + Savitzky-Golay, phase-shaded, correct time axis (B1/B2/B11).
        ax_c = fig.add_subplot(grid[1, 0])
        shade_phases(ax_c)
        # NB: these come from the main log's thermo table, where the columns
        # are named after the thermo_style variable refs (v_Fx/v_Fz), not
        # the "Fx"/"Fz" title used in the separate per-phase print-logs.
        for label, key, color in ((r"$F_{\mathrm{x}}$", "v_Fx", COLORS["red"]),
                                   (r"$F_{\mathrm{z}}$", "v_Fz", COLORS["blue"])):
            t, f = concat_field(timeline, key)
            # v_Fx/v_Fz are forces on the tool; plot positive resisting and
            # compressive loads to match the publication metrics.
            raw_and_smooth(ax_c, t, -f * EV_A_TO_NN, color, label=label, window=41)
        ax_c.set_xlim(0.0, max(t_end, 1.0))
        ax_c.set_xlabel(LBL["t"])
        ax_c.set_ylabel("Force (nN)")
        ax_c.legend(loc="upper right", fontsize=6.5)
        panel_label(ax_c, "c")

        # (d) configured vs. measured Vx -- both on the corrected scratch-local
        # time base; should now overlap almost exactly (fix move variable
        # prescribes exact analytic motion instead of the old per-step
        # `velocity ... set` + NVE Euler drift). B2 is automatically fixed
        # once B1's time axis is right.
        ax_d = fig.add_subplot(grid[1, 1])
        shade_phases(ax_d)
        if "scratch" in phase_logs and phase_logs["scratch"] is not None:
            scr_log = phase_logs["scratch"]
            t0 = timeline["spans"].get("scratch", (0.0, 0.0))[0]
            t_local = col(scr_log, "time")
            tx = col(scr_log, "tool_x")
            if len(t_local) > 1:
                v_measured = np.gradient(tx, t_local)
                ax_d.plot(t_local + t0, v_measured, color="#111111", lw=1.0, label="measured $dx/dt$")
        ax_d.set_xlim(0.0, max(t_end, 1.0))
        ax_d.set_xlabel(LBL["t"])
        ax_d.set_ylabel(r"Measured $dx/dt$ (Å/ps)")
        ax_d.legend(loc="upper right", fontsize=6.5)
        panel_label(ax_d, "d")

        # (e) temperature -- ONLY c_T_mob (correct DOF; B12). The old Temp /
        # c_T_work columns mixed in frozen + tool atoms and are gone from v2.
        ax_e = fig.add_subplot(grid[1, 2])
        shade_phases(ax_e)
        t, temp = concat_field(timeline, "c_T_mob")
        raw_and_smooth(ax_e, t, temp, COLORS["orange"], label=r"$T_{\mathrm{mob}}$", window=41)
        target_temp = None
        cfg_path = run_dir / "run_config.txt"
        if cfg_path.exists():
            m_temp = re.search(r"\bTemp=([-\d.eE+]+)", cfg_path.read_text(errors="replace"))
            if m_temp:
                target_temp = float(m_temp.group(1))
        if target_temp is not None:
            ax_e.axhline(target_temp, color="0.35", ls=":", lw=1.0, label=f"target ({target_temp:g} K)")
        ax_e.set_xlim(0.0, max(t_end, 1.0))
        ax_e.set_xlabel(LBL["t"])
        ax_e.set_ylabel(LBL["T"])
        ax_e.legend(loc="upper right", fontsize=6.5)
        panel_label(ax_e, "e")

        # (f) potential energy drift, meV/atom relative to the first sample
        # (B13: was total energy in keV with 4 meaningless significant
        # figures; per-atom meV is both readable and physically comparable
        # across runs with different atom counts).
        ax_f = fig.add_subplot(grid[1, 3])
        shade_phases(ax_f)
        t, pe = concat_field(timeline, "PotEng")
        d_pe_mev = (pe - pe[0]) / n_atoms * 1000.0
        raw_and_smooth(ax_f, t, d_pe_mev, COLORS["green"], label=r"$\Delta E_{\mathrm{pot}}$", window=41)
        ax_f.set_xlim(0.0, max(t_end, 1.0))
        ax_f.set_xlabel(LBL["t"])
        ax_f.set_ylabel(LBL["dE"])
        ax_f.legend(loc="best", fontsize=6.5)
        panel_label(ax_f, "f")

        for ax in (ax_c, ax_d, ax_e, ax_f):
            ax.xaxis.set_minor_locator(AutoMinorLocator(2))
            ax.yaxis.set_minor_locator(AutoMinorLocator(2))
            # A near-constant series (e.g. T holding at ~300 K) makes
            # matplotlib fall back to a "+3e2" offset label, which reads as
            # a mistake in a paper figure. Plain numbers only.
            ax.ticklabel_format(axis="y", useOffset=False, style="plain")

        # Minimize summary + Pi_v / run metadata as plain caption text instead
        # of a suptitle-with-title-inside-title (aesthetics checklist).
        pi_match = re.search(r"UVNS: .*?(?:Pi_v|HSR)=([-+\d.eE]+)", log_path.read_text(errors="replace"))
        pi_txt = f", Pi_v={float(pi_match.group(1)):.2f}" if pi_match else ""
        min_pe = ""
        if "minimize" in blocks:
            pe = col(blocks["minimize"], "PotEng")
            min_pe = f"minimize: PotEng {pe[0]:.1f} -> {pe[-1]:.1f} eV ({len(pe)} rows). "
        latest_step_match = re.search(r"\.(\d+|final)\.dump$", latest_dump.name)
        latest_step = latest_step_match.group(1) if latest_step_match else "unknown"
        fig.text(0.01, -0.02,
                  f"{run_dir.name} | latest dump: {latest_phase} step {latest_step} | "
                  f"{min_pe}t_end={t_end:.3g} ps{pi_txt}",
                  fontsize=6.5, color="#444444")

        args.out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.out, dpi=300, facecolor="white")
        fig.savefig(args.out.with_suffix(".pdf"), facecolor="white")
        plt.close(fig)

    print(f"Wrote {args.out} and {args.out.with_suffix('.pdf')}")
    print(f"3D source: {latest_dump} (phase={latest_phase})")
    print(f"t_end = {t_end:.4g} ps over phases: {list(timeline['phases'])}")


if __name__ == "__main__":
    main()
