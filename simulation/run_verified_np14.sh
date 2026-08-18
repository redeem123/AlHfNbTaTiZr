#!/bin/zsh
# =============================================================================
# DA THAY THE boi scripts/run_uvns.sh (2026-08-05). Giu lai file nay CHI de
# tai lap dung nguyen ban run san xuat cu (outputs/production_np14_...,
# input v1 Scratch.AlHfNbTaTiZr.UVNS.in -- co loi vat ly da biet, xem
# docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md muc 1.1-1.4). KHONG dung cho
# run moi -- duong dan homebrew/macOS ben duoi la cung, chi chay tren may
# da tao run nay. Cho run moi: `scripts/run_uvns.sh` (portable, dung input
# v2 da sua loi, tham so hoa day du qua bien moi truong).
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SIM="$ROOT/simulation"
STAMP="$(date +%Y%m%d_%H%M%S)"
OUT="$ROOT/outputs/run_np14_${STAMP}"
mkdir -p "$OUT"

cd "$SIM"
export OMP_NUM_THREADS=1
export OMP_PROC_BIND=spread
export OMP_PLACES=cores

exec /opt/homebrew/Caskroom/miniforge/base/envs/hea-md/bin/prterun \
  -np 14 --mapby :oversubscribe \
  /opt/homebrew/Caskroom/miniforge/base/envs/hea-md/bin/lmp \
  -sf omp -pk omp 1 \
  -screen none -log "$OUT/lammps.log" \
  -var outdir "$OUT" \
  -var nrelax 30000 \
  -var nscratch 150000 \
  -var nunload 15000 \
  -var miniter 10000 \
  -var maxeval 100000 \
  -in Scratch.AlHfNbTaTiZr.UVNS.in
