#!/usr/bin/env bash
# =============================================================================
# Chay ma tran mo phong Giai doan 1 (rut gon) cua ke hoach bai bao.
#
#   scripts/run_matrix.sh              # chay that
#   DRYRUN=1 scripts/run_matrix.sh     # chi in ra se chay gi
#
# Ma tran rut gon: 3 nhiet do x 2 che do rung x 3 do sau = 18 run
# (xem docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 4 ve ngan sach tinh toan)
#
# Uoc luong: ~2 h/run voi mo hinh 60k nguyen tu tren 14 core -> ~36 gio.
# Chay tuan tu, moi run dung TOAN BO core. KHONG chay song song nhieu run.
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DRYRUN="${DRYRUN:-0}"
LOG="$ROOT/outputs/matrix_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/outputs"

TEMPS=(100 300 700)
AMPS=(0.0 2.0)          # 0.0 = khong rung (U=0);  2.0 = co rung (U=1)
DEPTHS=(10 15 20)       # 3 muc "tai" -> bao cao F_N do duoc

n=0
total=$(( ${#TEMPS[@]} * ${#AMPS[@]} * ${#DEPTHS[@]} ))

for T in "${TEMPS[@]}"; do
  for A in "${AMPS[@]}"; do
    for D in "${DEPTHS[@]}"; do
      n=$((n + 1))
      echo "=== [$n/$total] T=${T}K  amp=${A}A  depth=${D}A ==="
      if [[ "$DRYRUN" == "1" ]]; then
        echo "    TEMP=$T AMP=$A DEPTH=$D scripts/run_uvns.sh"
        continue
      fi
      TEMP="$T" AMP="$A" DEPTH="$D" VDIR=1 TAG="m1" \
        "$ROOT/scripts/run_uvns.sh" 2>&1 | tee -a "$LOG"
    done
  done
done

echo "Hoan tat $total run. Log tong: $LOG"
echo "Buoc tiep theo: python analysis/collect_results.py  (gom scalar -> results.csv)"
