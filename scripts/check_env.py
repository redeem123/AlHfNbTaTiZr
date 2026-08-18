#!/usr/bin/env python3
"""Kiem tra moi truong truoc khi chay production.

    python scripts/check_env.py

Kiem tra: Python packages, LAMMPS + goi MEAM, MPI, OVITO + DXA, file the
nguyen tu, va uoc luong tai nguyen. Thoat voi ma != 0 neu co loi chan.
"""
from __future__ import annotations

import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

OK, WARN, FAIL = "  OK  ", " WARN ", " FAIL "
_fail = 0
_warn = 0


def report(status: str, name: str, detail: str = "") -> None:
    global _fail, _warn
    if status == FAIL:
        _fail += 1
    elif status == WARN:
        _warn += 1
    print(f"[{status}] {name:<28} {detail}")


def check_python() -> None:
    v = sys.version_info
    if (v.major, v.minor) < (3, 11):
        report(FAIL, "Python", f"{v.major}.{v.minor} — can >= 3.11")
    else:
        report(OK, "Python", f"{v.major}.{v.minor}.{v.micro}")


def check_packages() -> None:
    required = ["numpy", "scipy", "pandas", "matplotlib", "PIL"]
    optional = ["statsmodels", "sklearn", "pyDOE3", "ase", "tqdm"]
    for mod in required:
        try:
            m = importlib.import_module(mod)
            version = getattr(m, "__version__", "")
            if mod == "numpy":
                try:
                    major_minor = tuple(int(p) for p in version.split(".")[:2])
                except ValueError:
                    major_minor = (0, 0)
                report(OK if (1, 26) <= major_minor < (2, 1) else FAIL, mod, version)
            else:
                report(OK, mod, version)
        except ImportError:
            report(FAIL, mod, "thieu — pip/conda install")
    for mod in optional:
        try:
            m = importlib.import_module(mod)
            report(OK, f"{mod} (tuy chon)", getattr(m, "__version__", ""))
        except ImportError:
            report(WARN, f"{mod} (tuy chon)", "thieu — chi can cho ANOVA/DoE")


def check_lammps() -> None:
    lmp = (shutil.which("lmp") or shutil.which("lmp.exe") or
           shutil.which("lmp_serial") or shutil.which("lmp_mpi"))
    if not lmp:
        report(FAIL, "LAMMPS (lmp)", "khong tim thay trong PATH")
        return
    try:
        out = subprocess.run([lmp, "-h"], capture_output=True, text=True,
                             timeout=60).stdout
    except Exception as exc:                     # noqa: BLE001
        report(FAIL, "LAMMPS (lmp)", f"chay that bai: {exc}")
        return

    ver = next((ln for ln in out.splitlines() if "Large-scale" in ln or "LAMMPS" in ln), "")
    report(OK, "LAMMPS (lmp)", f"{lmp}  {ver[:60]}")

    low = out.lower()
    for style, why in [("meam", "BAT BUOC — the 2NN-MEAM"),
                       ("lj/cut", "BAT BUOC — tuong tac dao-phoi"),
                       ("nvt", "BAT BUOC"),
                       ("langevin", "BAT BUOC — thermostat vo")]:
        report(OK if style in low else FAIL, f"  pair/fix {style}", "" if style in low else why)
    report(OK if "born/matrix" in low else WARN, "  compute born/matrix",
           "" if "born/matrix" in low else "thieu — elastic validation se khong chay")
    if "omp" not in low:
        report(WARN, "  goi OPENMP", "khong co — launcher se tu dong chay khong co -sf omp")

    # Some distro builds compile legacy MEAM with maxelt=5. A help-text check
    # cannot detect that compile-time limit, so run a zero-step six-element
    # parse against this repository's potential files.
    probe = """units metal
atom_style atomic
boundary p p p
lattice bcc 3.32
region b block 0 1 0 1 0 1 units lattice
create_box 6 b
create_atoms 1 box
mass 1 26.9815
mass 2 178.49
mass 3 92.906
mass 4 180.95
mass 5 47.88
mass 6 91.22
pair_style meam
pair_coeff * * library.meam Al Hf Nb Ta Ti Zr AlHfNbTaTiZr.meam Al Hf Nb Ta Ti Zr
run 0
"""
    try:
        probe_path = ROOT / "simulation" / ".check_env_meam.in"
        probe_path.write_text(probe, encoding="utf-8")
        try:
            result = subprocess.run([lmp, "-screen", "none", "-log", "none", "-in", probe_path.name],
                                    cwd=probe_path.parent, capture_output=True, text=True,
                                    timeout=120)
        finally:
            try:
                probe_path.unlink()
            except FileNotFoundError:
                pass
        detail = (result.stdout + result.stderr).strip().splitlines()
        report(OK if result.returncode == 0 else FAIL, "  MEAM 6-element probe",
               "" if result.returncode == 0 else (detail[-1][:100] if detail else "failed"))
    except Exception as exc:  # noqa: BLE001
        report(FAIL, "  MEAM 6-element probe", str(exc))


def check_mpi() -> None:
    mpi = (shutil.which("mpirun") or shutil.which("mpirun.exe") or
           shutil.which("mpiexec") or shutil.which("mpiexec.exe"))
    if not mpi:
        report(FAIL, "MPI (mpirun)", "khong tim thay")
        return
    try:
        version_lines = subprocess.run([mpi, "--version"], capture_output=True, text=True,
                                       timeout=30).stdout.splitlines()
        out = version_lines[0] if version_lines else ""
    except Exception:                            # noqa: BLE001
        out = ""
    report(OK, "MPI (mpirun)", f"{mpi}  {out[:50]}")
    report(OK, "  so CPU", str(os.cpu_count()))


def check_ovito() -> None:
    try:
        import ovito
    except ImportError:
        report(FAIL, "OVITO", "thieu — conda install -c conda-forge ovito")
        return
    report(OK, "OVITO", getattr(ovito, "version_string", ""))
    from ovito import modifiers as M
    for name, why in [("CommonNeighborAnalysisModifier", "BAT BUOC — phan tich pha"),
                      ("AtomicStrainModifier", "BAT BUOC — ban do bien dang"),
                      ("ConstructSurfaceModifier", "BAT BUOC — A_groove / V_pileup")]:
        report(OK if hasattr(M, name) else FAIL, f"  {name[:26]}", "" if hasattr(M, name) else why)
    has_dxa = hasattr(M, "DislocationAnalysisModifier")
    report(OK if has_dxa else WARN, "  DislocationAnalysis (DXA)",
           "" if has_dxa else "thieu — can OVITO Pro/conda-forge cho rho_dislocation")


def check_files() -> None:
    for rel, required in [("simulation/library.meam", True),
                          ("simulation/AlHfNbTaTiZr.meam", True),
                          ("simulation/Scratch.UVNS.v2.in", True),
                          ("simulation/build_structure.py", True),
                          ("simulation/AlHfNbTaTiZr_structure_fixed.lmp", False)]:
        p = ROOT / rel
        if p.exists():
            report(OK, Path(rel).name, f"{p.stat().st_size / 1024:.0f} KB")
        elif required:
            report(FAIL, Path(rel).name, "THIEU")
        else:
            report(WARN, Path(rel).name, "chua sinh — chay build_structure.py --a0 <validated>")


def check_disk() -> None:
    free = shutil.disk_usage(ROOT).free / 1e9
    report(OK if free > 50 else WARN, "Dung luong trong",
           f"{free:.0f} GB" + ("" if free > 50 else " — nen co >= 50 GB cho outputs/"))


def main() -> int:
    print(f"\nKiem tra moi truong  —  {ROOT}\n" + "=" * 72)
    for section, fn in [("Python", check_python), ("Goi Python", check_packages),
                        ("LAMMPS", check_lammps), ("MPI", check_mpi),
                        ("OVITO", check_ovito), ("File du an", check_files),
                        ("Tai nguyen", check_disk)]:
        print(f"\n-- {section} " + "-" * (68 - len(section)))
        fn()
    print("\n" + "=" * 72)
    if _fail:
        print(f"{_fail} loi CHAN, {_warn} canh bao. Xem docs/INSTALL_WINDOWS_WSL2.md")
        return 1
    print(f"Moi truong san sang. ({_warn} canh bao)")
    print("Buoc tiep theo:  SMOKE=1 scripts/run_validation_suite.sh, roi SMOKE=1 scripts/run_uvns.sh")
    return 0


if __name__ == "__main__":
    sys.exit(main())
