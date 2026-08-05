#!/usr/bin/env bash
# =============================================================================
# Chay 1 mo phong UVNS nanoscratch.
#
# Thay the run_verified_np14.sh (path tuyet doi cung, khong tham so hoa).
# Chay duoc tren Linux, macOS va WSL2 -- khong hardcode duong dan nao.
#
# Cach dung:
#   scripts/run_uvns.sh                        # tat ca gia tri mac dinh
#   NP=8 TEMP=700 AMP=0 scripts/run_uvns.sh    # 8 core, 700 K, khong rung
#   VDIR=3 TAG=peening scripts/run_uvns.sh     # rung theo Z
#   SMOKE=1 scripts/run_uvns.sh                # chay thu 30 giay de kiem cu phap
#
# Bien moi truong (tat ca deu co mac dinh):
#   NP        so tien trinh MPI            (mac dinh: so core vat ly)
#   INPUT     file input LAMMPS            (mac dinh: Scratch.UVNS.v2.in)
#   TEMP      nhiet do (K)                 100 | 300 | 700
#   DEPTH     do sau cao (A)               10 | 15 | 20
#   VS        toc do cao (A/ps)            0.1 | 0.3 | 0.5
#   AMP       bien do rung (A)             0 = khong rung (U=0)
#   FREQ      tan so rung (1/ps)           0.05 = 50 GHz
#   VDIR      huong rung                   1=X  2=Y  3=Z
#   SEED      seed van toc
#   TAG       hau to ten thu muc output
#   SMOKE     1 = chay rat ngan de test
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$ROOT/simulation"

# --- so core mac dinh (chay duoc tren ca Linux va macOS) ---------------------
if command -v nproc >/dev/null 2>&1; then
  DEFAULT_NP="$(nproc)"
elif command -v sysctl >/dev/null 2>&1; then
  DEFAULT_NP="$(sysctl -n hw.physicalcpu)"
else
  DEFAULT_NP=4
fi

NP="${NP:-$DEFAULT_NP}"
INPUT="${INPUT:-Scratch.UVNS.v2.in}"
TEMP="${TEMP:-300}"
DEPTH="${DEPTH:-15}"
VS="${VS:-0.3}"
AMP="${AMP:-2.0}"
FREQ="${FREQ:-0.05}"
VDIR="${VDIR:-1}"
SEED="${SEED:-482748}"
TAG="${TAG:-}"
SMOKE="${SMOKE:-0}"

# --- so buoc ----------------------------------------------------------------
if [[ "$SMOKE" == "1" ]]; then
  NRELAX=200; NINDENT=200; NSCRATCH=500; NUNLOAD=200
  TAG="smoke${TAG:+_$TAG}"
else
  NRELAX="${NRELAX:-20000}"     # 20 ps can bang
  NINDENT="${NINDENT:-20000}"   # 20 ps an dao xuong
  NSCRATCH="${NSCRATCH:-300000}" # 300 ps cao
  NUNLOAD="${NUNLOAD:-10000}"   # 10 ps rut dao
fi

# --- ten thu muc output tu dong mo ta cau hinh ------------------------------
U=$(awk -v a="$AMP" 'BEGIN{print (a+0==0)?"U0":"U1"}')
STAMP="$(date +%Y%m%d_%H%M%S)"
NAME="T${TEMP}_d${DEPTH}_v${VS}_${U}_D${VDIR}_s${SEED}${TAG:+_$TAG}_${STAMP}"
OUT="$ROOT/outputs/$NAME"
mkdir -p "$OUT"

# --- kiem tra dieu kien tien quyet ------------------------------------------
command -v lmp     >/dev/null || { echo "LOI: khong tim thay 'lmp'. Da 'conda activate hea-md' chua?" >&2; exit 1; }
command -v mpirun  >/dev/null || { echo "LOI: khong tim thay 'mpirun'." >&2; exit 1; }

DATAFILE="$SIM/AlHfNbTaTiZr_structure_fixed.lmp"
if [[ ! -f "$DATAFILE" ]]; then
  echo "Chua co file cau truc, dang sinh bang build_structure.py ..."
  python "$SIM/build_structure.py"
fi

export OMP_NUM_THREADS=1

# --- ghi lai cau hinh de tai lap --------------------------------------------
{
  echo "# run metadata -- $(date -Iseconds)"
  echo "host=$(hostname)"
  echo "np=$NP  input=$INPUT"
  echo "Temp=$TEMP  depth=$DEPTH  vs=$VS  amp=$AMP  freq=$FREQ  vdir=$VDIR  seed=$SEED"
  echo "nrelax=$NRELAX  nindent=$NINDENT  nscratch=$NSCRATCH  nunload=$NUNLOAD"
  echo "git=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo 'no-git')"
  echo "lmp=$(lmp -h 2>/dev/null | head -1)"
} > "$OUT/run_config.txt"

echo "==> $NAME  (np=$NP)"
cat "$OUT/run_config.txt"

cd "$SIM"
mpirun -np "$NP" lmp \
  -sf omp -pk omp 1 \
  -screen none -log "$OUT/lammps.log" \
  -var outdir   "$OUT" \
  -var datafile "$DATAFILE" \
  -var seed     "$SEED" \
  -var Temp     "$TEMP" \
  -var depth    "$DEPTH" \
  -var vs       "$VS" \
  -var amp      "$AMP" \
  -var freq     "$FREQ" \
  -var vdir     "$VDIR" \
  -var nrelax   "$NRELAX" \
  -var nindent  "$NINDENT" \
  -var nscratch "$NSCRATCH" \
  -var nunload  "$NUNLOAD" \
  -in "$INPUT" \
  2>&1 | tee "$OUT/launcher.log"

echo "==> Xong: $OUT"
