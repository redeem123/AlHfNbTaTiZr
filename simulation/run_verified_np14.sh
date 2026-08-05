#!/bin/zsh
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
