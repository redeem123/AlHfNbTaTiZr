#!/usr/bin/env python3
"""Shared, lightweight (numpy-only, no OVITO/matplotlib) parsers for UVNS
run output: the phase-segmented main LAMMPS log, per-phase print-fix logs,
and custom dump frames.

Extracted from analysis/plot_uvns_progress.py (2026-08-05 build-out for
AlHfNbTaTiZr_vibration_assisted_nanoscratching_plan.md) so that
analysis/metrics.py and analysis/ovito_pipeline.py can reuse the same,
already-validated parsing logic without pulling in matplotlib/OVITO as a
side effect of importing it (plot_uvns_progress.py now imports these
functions from here instead of defining them itself).
"""
from __future__ import annotations

import re
from itertools import islice
from pathlib import Path

import numpy as np

# Type 1..6 = Al Hf Nb Ta Ti Zr (workpiece), type 7 = C (rigid tool).
TOOL_TYPE = 7
PHASE_ORDER = ("equil", "indent", "scratch", "unload")
PHASE_LOG_NAMES = {"indent": "indent.log", "scratch": "scratch.log", "unload": "unload.log"}
PHASE_DUMP_GLOB = {p: f"{p}.*.dump" for p in PHASE_ORDER}

_NUMERIC = re.compile(r"^[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?$")


def parse_main_log(path: Path) -> dict[str, dict[str, np.ndarray]]:
    """Split the LAMMPS log into blocks by run/minimize, tag by position.

    Minimize's thermo block is kept separate (key "minimize") and never
    placed on a physical time axis -- LAMMPS reports Time for minimize
    too, but it is meaningless (no dynamics). Only the four real `run`
    blocks, tagged by their position (1st=equil, 2nd=indent, 3rd=scratch,
    4th=unload -- matches Scratch.UVNS.v2.in's fixed phase order), become
    the physical timeline. Each block's own step/time already restarts at
    0 (`reset_timestep 0 time 0.0`), so no guessing at phase boundaries
    via "time went backwards" heuristics.
    """
    minimize_block: dict[str, np.ndarray] | None = None
    run_blocks: list[dict[str, np.ndarray]] = []
    pending_kind: str | None = None
    header: list[str] | None = None
    rows: list[dict[str, float]] = []

    def flush():
        nonlocal rows, header, minimize_block
        if header is not None and rows:
            keys = sorted({k for r in rows for k in r})
            arr = {k: np.asarray([r.get(k, np.nan) for r in rows]) for k in keys}
            if pending_kind == "minimize":
                if minimize_block is None:
                    minimize_block = arr
            else:
                run_blocks.append(arr)
        rows = []
        header = None

    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw in handle:
            line = raw.rstrip("\n")
            if line.startswith("Setting up"):
                flush()
                pending_kind = "minimize" if "minimiz" in line.lower() else "run"
                continue
            if line.startswith("Loop time of"):
                flush()
                continue
            tokens = line.strip().split()
            if tokens and tokens[0] == "Step" and any(t.startswith("c_T") or t == "PotEng" for t in tokens):
                flush()
                header = tokens
                continue
            if header is None or len(tokens) != len(header):
                continue
            if not all(_NUMERIC.match(t) for t in tokens):
                continue
            rows.append(dict(zip(header, (float(t) for t in tokens))))
        flush()

    tagged: dict[str, dict[str, np.ndarray]] = {}
    if minimize_block is not None:
        tagged["minimize"] = minimize_block
    if len(run_blocks) > len(PHASE_ORDER):
        raise RuntimeError(f"Expected at most {len(PHASE_ORDER)} run blocks, found {len(run_blocks)} in {path}")
    for name, arr in zip(PHASE_ORDER, run_blocks):
        tagged[name] = arr
    if not tagged:
        raise RuntimeError(f"No thermo blocks found in {path}")
    return tagged


def parse_phase_log(path: Path) -> dict[str, np.ndarray] | None:
    """Parse an indent.log / scratch.log / unload.log print-fix file."""
    if not path.exists():
        return None
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        columns = handle.readline().split()
        if not columns:
            return None

        def numbers():
            for raw in handle:
                parts = raw.split()
                if len(parts) != len(columns):
                    continue
                try:
                    row = [float(v) for v in parts]
                except ValueError:
                    continue
                yield from row

        arr = np.fromiter(numbers(), dtype=float).reshape(-1, len(columns))
    if not len(arr):
        return None
    # Duplicate step lines can occur after append/restart. Keep the LAST
    # occurrence, which is the newest state for that step.
    _, reverse_idx = np.unique(arr[::-1, 0], return_index=True)
    keep = len(arr) - 1 - reverse_idx
    arr = arr[np.sort(keep)]
    return {name: arr[:, i] for i, name in enumerate(columns)}


def col(data: dict[str, np.ndarray], *names: str) -> np.ndarray:
    """Missing column is a hard error, never a silent NaN line."""
    for name in names:
        if name in data:
            return data[name]
    raise KeyError(f"None of {names} found; available columns: {sorted(data)}")


def build_timeline(blocks: dict[str, dict[str, np.ndarray]]) -> dict[str, dict]:
    """Concatenate equil/indent/scratch/unload onto one physical time axis.

    Offsets are taken from each phase's OWN last sample, not from the
    nrelax/nindent/... command-line variables -- this stays correct even
    for a run that is still in progress.
    """
    timeline: dict[str, dict] = {}
    phase_spans: dict[str, tuple[float, float]] = {}
    offset = 0.0
    for phase in PHASE_ORDER:
        if phase not in blocks:
            continue
        b = blocks[phase]
        t_local = col(b, "Time")
        t_global = t_local + offset
        timeline[phase] = {**b, "t_global": t_global}
        phase_spans[phase] = (offset, float(t_global[-1]))
        # Adjacent phases both contain a t=0 sample. Offset by one local
        # sample interval so the concatenated physical axis is monotonic.
        positive_dt = np.diff(t_local)
        positive_dt = positive_dt[positive_dt > 0]
        dt = float(np.median(positive_dt)) if len(positive_dt) else 0.0
        offset = float(t_global[-1] + max(dt, np.finfo(float).eps))
    t_end = max((span[1] for span in phase_spans.values()), default=0.0)
    return {"phases": timeline, "spans": phase_spans, "t_end": t_end}


def concat_field(timeline: dict, *names: str) -> tuple[np.ndarray, np.ndarray]:
    """Concatenate one field across all present phases, with its t_global."""
    ts, vs = [], []
    for phase in PHASE_ORDER:
        if phase not in timeline["phases"]:
            continue
        b = timeline["phases"][phase]
        ts.append(b["t_global"])
        vs.append(col(b, *names))
    return np.concatenate(ts), np.concatenate(vs)


def newest_run_dir(outputs_root: Path) -> Path:
    candidates = [p for p in outputs_root.glob("*") if p.is_dir() and (p / "lammps.log").exists()]
    if not candidates:
        raise RuntimeError(f"No run directory with lammps.log found under {outputs_root}")
    return max(candidates, key=lambda p: (p / "lammps.log").stat().st_mtime)


def phase_dump_frames(run_dir: Path, phase: str) -> list[tuple[int, Path]]:
    frames = []
    for path in run_dir.glob(PHASE_DUMP_GLOB[phase]):
        m = re.search(r"\.(\d+|final)\.dump$", path.name)
        if m:
            # A final one-frame write_dump has no timestep in its filename;
            # sort it after numbered trajectory frames.
            step = int(m.group(1)) if m.group(1).isdigit() else 10**18
            frames.append((step, path))
    return sorted(frames)


def latest_and_reference_dumps(run_dir: Path) -> tuple[Path, str, Path]:
    """Latest available dump (any phase) + which phase it's from, and the
    post-equilibration reference dump used for the surface-change map /
    atomic-strain reference configuration."""
    latest = None
    latest_phase = None
    for phase in reversed(PHASE_ORDER):
        frames = phase_dump_frames(run_dir, phase)
        if frames:
            latest = frames[-1][1]
            latest_phase = phase
            break
    if latest is None:
        raise RuntimeError(f"No phase dump files (equil/indent/scratch/unload) found in {run_dir}")

    equil_frames = phase_dump_frames(run_dir, "equil")
    if not equil_frames:
        raise RuntimeError(f"No equilibrated reference dump found in {run_dir}")
    return latest, latest_phase, equil_frames[-1][1]


def read_dump_frame(path: Path) -> tuple[np.ndarray, dict[str, int], dict[str, np.ndarray]]:
    """Read only the first frame, without staging a second copy as Python rows."""
    with path.open(encoding="utf-8", errors="replace") as handle:
        def section(label: str, error: str) -> str:
            for line in handle:
                if line.startswith(label):
                    return line
            raise RuntimeError(f"{error}: {path}")

        section("ITEM: TIMESTEP", "Not a complete LAMMPS dump frame")
        try:
            next(handle)  # timestep
            next(handle)  # ITEM: NUMBER OF ATOMS
            n_atoms = int(next(handle))
            if n_atoms <= 0:
                raise ValueError
        except (StopIteration, ValueError) as exc:
            raise RuntimeError(f"Dump frame has no valid atom count: {path}") from exc
        section("ITEM: BOX BOUNDS", "Dump frame has no box bounds")
        box_lo = np.empty(3)
        box_hi = np.empty(3)
        try:
            for d in range(3):
                lo, hi, *_ = next(handle).split()
                box_lo[d], box_hi[d] = float(lo), float(hi)
        except (StopIteration, ValueError) as exc:
            raise RuntimeError(f"Dump frame has invalid box bounds: {path}") from exc
        columns = section("ITEM: ATOMS", "Dump frame has no atom table").split()[2:]
        required = {"id", "type", "x", "y", "z"}
        if not required.issubset(columns):
            raise RuntimeError(f"Dump {path} missing required columns {sorted(required - set(columns))}")
        try:
            values = np.loadtxt(islice(handle, n_atoms), comments=None, ndmin=2)
        except ValueError as exc:
            raise RuntimeError(f"Non-numeric or truncated atom row in {path}") from exc
    if values.shape[0] != n_atoms:
        raise RuntimeError(f"Truncated atom table in {path}: expected {n_atoms}, found {values.shape[0]}")
    if values.shape[1] != len(columns):
        raise RuntimeError(f"Unexpected atom data shape in {path}: {values.shape}")
    cols = {name: i for i, name in enumerate(columns)}
    return values, cols, {"lo": box_lo, "hi": box_hi}
