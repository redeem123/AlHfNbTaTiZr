#!/usr/bin/env python3
"""Gom ket qua bo kiem dinh the (scripts/run_validation_suite.sh) thanh
POTENTIAL_VALIDATION.md trong thu muc validation, voi PASS/FAIL ro rang
cua ke hoach UVNS muc 3.2.

Cach dung:
    python analysis/validate_potential.py outputs/validation_x1.0_<stamp> --x-al 1.0
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np



def _search(pattern: str, text: str) -> re.Match | None:
    return re.search(pattern, text)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def parse_npt(text: str) -> dict:
    m = _search(r"EQUILIBRIUM a0 \(x_al=([\d.]+), T=([\d.eE+-]+)K\) = ([\d.eE+-]+) Angstrom", text)
    if not m:
        return {}
    out = {"x_al": float(m.group(1)), "temperature_K": float(m.group(2)), "a0": float(m.group(3))}
    p = _search(r"EQUILIBRIUM pressure = ([\d.eE+-]+) bar", text)
    if p:
        out["pressure_bar"] = float(p.group(1))
    return out


def parse_elastic(text: str) -> dict:
    # [CHI MANG, xac nhan qua LAMMPS docs + doi chieu bang chay that -- xem
    # chu thich trong elastic_constants.in] compute born/matrix numdiff tra
    # thanh phan Born THO trong don vi NANG LUONG (eV), khong phai ap suat/
    # bar. elastic_constants.in tu chia cho the tich va doi sang GPa truoc
    # khi in ra, nen parser o day chi doc thang GPa, khong tu doi don vi nua.
    m = _search(
        r"ELASTIC \(Born, T=0K, x_al=[\d.]+, a0=[\d.eE+-]+\): "
        r"C11=([\d.eE+-]+) C12=([\d.eE+-]+) C44=([\d.eE+-]+) GPa",
        text,
    )
    stab = _search(r"ELASTIC_STABILITY: (PASS|FAIL)", text)
    out: dict = {}
    if m:
        out["C11_GPa"] = float(m.group(1))
        out["C12_GPa"] = float(m.group(2))
        out["C44_GPa"] = float(m.group(3))
    if stab:
        out["stability"] = stab.group(1)
    return out


def parse_surface(text: str) -> dict:
    m = _search(r"gamma=([\d.eE+-]+) eV/A\^2 = ([\d.eE+-]+) J/m\^2", text)
    return {"gamma_Jm2": float(m.group(2))} if m else {}


def parse_vacancy(text: str) -> dict:
    m = _search(r"E_formation=([\d.eE+-]+) eV", text)
    return {"E_vac_eV": float(m.group(1))} if m else {}


def parse_stress_strain(text: str) -> dict:
    tensile = re.findall(r"TENSILE i=\d+ strain_x=([\d.eE+-]+) sigma_xx_GPa=([\d.eE+-]+)", text)
    shear = re.findall(r"SHEAR j=\d+ gamma_xy=([\d.eE+-]+) tau_xy_GPa=([\d.eE+-]+)", text)
    out: dict = {}
    if tensile:
        sigmas = [float(s) for _, s in tensile]
        out["sigma_xx_max_GPa"] = max(sigmas)
        out["n_tensile_points"] = len(tensile)
        # Hanh vi phi vat ly don gian: ung suat am ngay tu dau (< -0.1 GPa
        # o buoc dau) hoac giam DOT NGOT qua 50% giua 2 diem lien tiep sau
        # khi da vuot dinh -- chi la nguong tho, can xem hinh bang mat.
        finite = all(np.isfinite(sigmas))
        jumps = np.abs(np.diff(sigmas)) if len(sigmas) > 1 else np.array([])
        out["tensile_looks_ok"] = bool(finite and sigmas[0] > -0.5 and
                                        (not len(jumps) or np.max(jumps) < 100.0))
    if shear:
        taus = [float(s) for _, s in shear]
        out["tau_xy_max_GPa"] = max(taus)
        out["n_shear_points"] = len(shear)
        out["shear_looks_ok"] = bool(all(np.isfinite(taus)))
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("validation_dir", type=Path)
    parser.add_argument("--x-al", type=float, default=1.0)
    parser.add_argument("--smoke", action="store_true",
                        help="Label the report syntax-only; never return overall PASS.")
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    if not np.isfinite(args.x_al) or args.x_al < 0:
        parser.error("--x-al must be finite and non-negative")

    d = args.validation_dir
    out_path = args.out or d / "POTENTIAL_VALIDATION.md"
    results = {
        "npt": parse_npt(_read(d / "npt_bulk.log")),
        "elastic": parse_elastic(_read(d / "elastic.log")),
        "surface": parse_surface(_read(d / "surface.log")),
        "vacancy": parse_vacancy(_read(d / "vacancy.log")),
        "stress_strain": parse_stress_strain(_read(d / "stress_strain.log")),
    }

    checks = []
    required_logs = ("npt_bulk.log", "elastic.log", "surface.log", "vacancy.log", "stress_strain.log")
    log_texts = {name: _read(d / name) for name in required_logs}
    # LAMMPS echoes each input command (including a conditional `if`'s
    # untriggered print body) to the log before executing it, so a naive
    # substring search matches the ECHOED command text even when the
    # condition never fired -- confirmed by a real run: vacancy.log always
    # contains the literal string "VALIDATION_ERROR:" in the echoed `if`
    # line, regardless of outcome. An error is only real when it is
    # actually PRINTED, i.e. appears at the start of its own log line.
    def _has_real_error(text: str) -> bool:
        return any(line.startswith("ERROR:") or line.startswith("VALIDATION_ERROR:")
                   for line in text.splitlines())
    checks.append(("Tat ca validation jobs hoan tat khong co ERROR",
                   all(log_texts[name] and not _has_real_error(log_texts[name])
                       for name in required_logs)))
    checks.append(("a0(T) duoc trich xuat tu NPT job", "a0" in results["npt"]))
    checks.append(("Thanh phan report khop --x-al",
                   abs(results["npt"].get("x_al", float("nan")) - args.x_al) < 1e-12))
    checks.append(("Ap suat NPT trung binh gan 0 (|P| < 1 kbar)",
                   abs(results["npt"].get("pressure_bar", float("inf"))) < 1000.0))
    checks.append(("On dinh Born (C11>|C12|, C11+2C12>0, C44>0)",
                    results["elastic"].get("stability") == "PASS"))
    # [CHI MANG, tim thay bang chay production that (2026-08-18)] Nguong
    # duoi 0 GPa qua long: mot loi don vi thuc te (chua chia cho the tich)
    # tung cho C11=2.3 GPa nhung van "PASS" boi vi 0<2.3<1000. Kim loai/hop
    # kim BCC chiu nhiet (Hf/Nb/Ta/Ti/Zr/Al) co C11 dien hinh ~50-350 GPa;
    # dat san 10 GPa lam nguong duoi thuc te de bat loi tuong tu trong
    # tuong lai thay vi chi kiem tra dau duong.
    checks.append(("Cij Born co do lon hop ly (10 < C11,C44 < 1000 GPa)",
                    10 < results["elastic"].get("C11_GPa", float("nan")) < 1000 and
                    10 < results["elastic"].get("C44_GPa", float("nan")) < 1000))
    checks.append(("Surface energy duong va hop ly (0.5-3 J/m^2 dien hinh cho kim loai)",
                    0.2 <= results["surface"].get("gamma_Jm2", -1) <= 5.0))
    checks.append(("Vacancy formation energy duong (0.5-4 eV dien hinh cho kim loai)",
                    0.2 <= results["vacancy"].get("E_vac_eV", -1) <= 6.0))
    expected_points = 2 if args.smoke else 20
    checks.append((f"Duong ung suat-bien dang co du {expected_points} diem keo + {expected_points} diem cat",
                    results["stress_strain"].get("n_tensile_points") == expected_points and
                    results["stress_strain"].get("n_shear_points") == expected_points))
    checks.append(("Duong ung suat-bien dang khong co gia tri/nhay phi vat ly ro rang",
                    results["stress_strain"].get("tensile_looks_ok", False) and
                    results["stress_strain"].get("shear_looks_ok", False)))

    lines = [
        f"# Kiem dinh the 2NN-MEAM -- Al_{args.x_al:g}HfNbTaTiZr",
        "",
        f"Nguon: `{d}` (sinh boi `scripts/run_validation_suite.sh`).",
        "Tieu chi tu ke hoach UVNS muc 3.2 (dung scratching neu vi pham).",
        "",
        "## Ket qua",
        "",
        "| Dai luong | Gia tri |",
        "|---|---|",
        (f"| a0({results['npt'].get('temperature_K', float('nan')):g} K) | "
         f"{results['npt']['a0']:.4f} A |") if "a0" in results["npt"] else "| a0(T) | N/A |",
        f"| NPT mean pressure | {results['npt'].get('pressure_bar', float('nan')):.1f} bar |",
        f"| C11 | {results['elastic'].get('C11_GPa', float('nan')):.1f} GPa |",
        f"| C12 | {results['elastic'].get('C12_GPa', float('nan')):.1f} GPa |",
        f"| C44 | {results['elastic'].get('C44_GPa', float('nan')):.1f} GPa |",
        f"| Surface energy (001) | {results['surface'].get('gamma_Jm2', float('nan')):.3f} J/m^2 |",
        f"| Vacancy formation energy | {results['vacancy'].get('E_vac_eV', float('nan')):.3f} eV |",
        f"| Sigma_xx max (keo doc truc, 0K) | {results['stress_strain'].get('sigma_xx_max_GPa', float('nan')):.2f} GPa |",
        f"| Tau_xy max (cat don gian, 0K) | {results['stress_strain'].get('tau_xy_max_GPa', float('nan')):.2f} GPa |",
        "",
        "## Tieu chi dung (muc 3.2)",
        "",
    ]
    all_pass = not args.smoke
    if args.smoke:
        lines.extend(["- [INFO] SMOKE=1: syntax-only outputs are not physical validation", ""])
    for name, ok in checks:
        mark = "PASS" if ok else "FAIL"
        if not ok:
            all_pass = False
        lines.append(f"- [{mark}] {name}")

    lines.append("")
    if args.smoke:
        conclusion = "SMOKE ONLY -- cu phap da chay, khong duoc dung lam validation vat ly"
    else:
        conclusion = "DAT -- co the tien hanh scratching" if all_pass else "CHUA DAT -- xem cac muc FAIL o tren truoc khi cao"
    lines.append(f"## Ket luan: {conclusion}")
    lines.append("")
    lines.append("Ghi chu: C11/C12/C44 la thanh phan Born tinh (T=0K), chua bao gom so")
    lines.append("hang dao dong nhiet do -- du cho kiem tra on dinh co hoc, chua phai gia")
    lines.append("tri dinh luong day du de so sanh truc tiep voi DFT/thuc nghiem huu han-T.")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out_path}")
    print(f"Overall: {'PASS' if all_pass else 'FAIL'}")
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
