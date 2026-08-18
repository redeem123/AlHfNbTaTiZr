#!/usr/bin/env bash
# =============================================================================
# Chay toan bo bo kiem dinh the (ke hoach UVNS muc 3): NPT bulk (a0) ->
# elastic constants -> surface energy -> vacancy energy -> stress-strain.
# Sau do goi analysis/validate_potential.py de gom PASS/FAIL vao chinh thu
# muc output validation (khong ghi de bao cao cua lan chay/nhiet do khac).
#
# Cach dung:
#   scripts/run_validation_suite.sh                  # x_al=1.0 mac dinh
#   X_AL=0.5 scripts/run_validation_suite.sh
#   SMOKE=1 scripts/run_validation_suite.sh           # hop o nho, kiem cu phap nhanh
#
# Bien moi truong:
#   X_AL    he so hop thuc Al (0 / 0.5 / 1.0)     mac dinh 1.0
#   A0      hang so mang khoi dau (A)              mac dinh 3.32 (chi initial NPT guess)
#   TEMP    nhiet do NPT de lay a0(T), K            mac dinh 300
#   NP      so tien trinh MPI                       mac dinh: so core
#   SMOKE   1 = dung o nho + rut ngan NPT/minimize/strain de kiem cu phap
#   N_BULK/N_SMALL/MINITER/... co the override cho convergence testing
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
# Moi job chay trong output subdirectory rieng de restart files khong ghi de
# nhau/repo. Potential files duoc copy vao jobdir vi pair_coeff dung relative path.
SIM="$ROOT/simulation"
X_AL="${X_AL:-1.0}"
A0="${A0:-3.32}"
# Windows always exports TEMP as the system temp-directory path, colliding
# with this script's own TEMP=<Kelvin> variable -- verified by real
# invocation. A valid Kelvin value is always numeric; treat a non-numeric
# inherited TEMP as unset before defaulting (see scripts/run_uvns.sh).
[[ "${TEMP:-}" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || unset TEMP
TEMP="${TEMP:-300}"
SMOKE="${SMOKE:-0}"
[[ "$SMOKE" =~ ^[01]$ ]] || { echo "LOI: SMOKE phai la 0 hoac 1." >&2; exit 1; }

command -v lmp >/dev/null || { echo "LOI: khong tim thay lmp." >&2; exit 1; }
command -v mpirun >/dev/null || { echo "LOI: khong tim thay mpirun." >&2; exit 1; }
if command -v nproc >/dev/null 2>&1; then DEFAULT_NP="$(nproc)"; else DEFAULT_NP=4; fi
NP="${NP:-$DEFAULT_NP}"

export HWLOC_COMPONENTS=-gl
if [[ "$(id -u)" == "0" ]]; then
  export OMPI_ALLOW_RUN_AS_ROOT=1
  export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
fi
export OMP_NUM_THREADS=1

N_BULK="${N_BULK:-8}"
N_SMALL="${N_SMALL:-8}"
MINITER="${MINITER:-5000}"
MAXEVAL="${MAXEVAL:-20000}"
NPT_RELAX="${NPT_RELAX:-30000}"
NPT_SAMPLE="${NPT_SAMPLE:-50000}"
STRAIN_STEPS="${STRAIN_STEPS:-20}"
STEP_MINITER="${STEP_MINITER:-2000}"
STEP_MAXEVAL="${STEP_MAXEVAL:-10000}"
if [[ "$SMOKE" == "1" ]]; then
  N_BULK="${N_BULK_SMOKE:-4}"
  N_SMALL="${N_SMALL_SMOKE:-6}"
  MINITER="${MINITER_SMOKE:-50}"
  MAXEVAL="${MAXEVAL_SMOKE:-500}"
  NPT_RELAX="${NPT_RELAX_SMOKE:-200}"
  NPT_SAMPLE="${NPT_SAMPLE_SMOKE:-200}"
  STRAIN_STEPS="${STRAIN_STEPS_SMOKE:-2}"
  STEP_MINITER="${STEP_MINITER_SMOKE:-20}"
  STEP_MAXEVAL="${STEP_MAXEVAL_SMOKE:-200}"
fi
for pair in "NP:$NP" "N_BULK:$N_BULK" "N_SMALL:$N_SMALL" "MINITER:$MINITER" "MAXEVAL:$MAXEVAL" "NPT_RELAX:$NPT_RELAX" "NPT_SAMPLE:$NPT_SAMPLE" "STRAIN_STEPS:$STRAIN_STEPS" "STEP_MINITER:$STEP_MINITER" "STEP_MAXEVAL:$STEP_MAXEVAL"; do
  key="${pair%%:*}"; value="${pair#*:}"
  [[ "$value" =~ ^[1-9][0-9]*$ ]] || { echo "LOI: $key phai la so nguyen duong." >&2; exit 1; }
done
for pair in "X_AL:$X_AL" "A0:$A0" "TEMP:$TEMP"; do
  key="${pair%%:*}"; value="${pair#*:}"
  [[ "$value" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || {
    echo "LOI: $key khong phai so khong am hop le." >&2; exit 1;
  }
done
awk -v x="$X_AL" -v a="$A0" -v t="$TEMP" 'BEGIN{exit !(x>=0 && a>0 && t>0)}' || {
  echo "LOI: X_AL phai >=0; A0 va TEMP phai >0." >&2; exit 1;
}

STAMP="$(date +%Y%m%d_%H%M%S)"
MODE="prod"
if [[ "$SMOKE" == "1" ]]; then MODE="smoke"; fi
OUT="$ROOT/outputs/validation_x${X_AL}_T${TEMP}_${MODE}_${STAMP}"
mkdir -p "$OUT"
echo "==> Ket qua: $OUT"

LAMMPS_ACCEL=()
if lmp -h 2>/dev/null | grep -qiE 'OPENMP|OPENMP package|omp'; then
  LAMMPS_ACCEL=(-sf omp -pk omp 1)
fi

run_one() {
  local infile="$1"; shift
  local logname="$1"; shift
  local jobdir="$OUT/${logname%.log}"
  mkdir -p "$jobdir"
  infile="$SIM/$infile"
  [[ -f "$infile" ]] || { echo "LOI: thieu validation input $infile" >&2; return 1; }
  local cmd=(mpirun -np "$NP" lmp)
  cmd+=("${LAMMPS_ACCEL[@]}")
  cmd+=(-screen none -log "$jobdir/$logname")
  cmd+=("$@" -in "$infile")
  echo "--- $logname ---"
  (
    cd "$jobdir"
    cp "$SIM/library.meam" "$SIM/AlHfNbTaTiZr.meam" .
    "${cmd[@]}"
  )
  [[ -s "$jobdir/$logname" ]] || { echo "LOI: validation job khong tao $jobdir/$logname" >&2; return 1; }
  # Anchor to line start: a thrown LAMMPS error always starts its own log
  # line, whereas an unanchored match could hit an echoed input comment
  # (see the matching guard/comment in run_uvns.sh for a confirmed case).
  if grep -q "^ERROR: Lost atoms" "$jobdir/$logname"; then
    echo "LOI: validation job $logname bao Lost atoms." >&2
    return 1
  fi
  cp "$jobdir/$logname" "$OUT/$logname"
}

run_one NPT_bulk_validation.in npt_bulk.log \
  -var x_al "$X_AL" -var a0_guess "$A0" -var Temp "$TEMP" -var n "$N_BULK" \
  -var miniter "$MINITER" -var maxeval "$MAXEVAL" \
  -var npt_relax "$NPT_RELAX" -var npt_sample "$NPT_SAMPLE"

# Moi phep kiem dinh tiep theo PHAI dung a0 can bang vua do, khong duoc dung
# lai a0_guess. Parser chi chap nhan marker ket qua ro rang cua NPT job.
A0_EQ="$(awk '/EQUILIBRIUM a0 / {for (i=1; i<=NF; i++) if ($i == "=") value=$(i+1)} END {print value}' "$OUT/npt_bulk.log")"
if [[ ! "$A0_EQ" =~ ^[0-9]+([.][0-9]+)?([eE][+-]?[0-9]+)?$ ]]; then
  echo "LOI: khong trich duoc a0 can bang tu $OUT/npt_bulk.log; dung validation suite." >&2
  exit 1
fi
echo "==> Dung a0 can bang = ${A0_EQ} A cho cac validation con lai"
printf '%s\n' "$A0_EQ" > "$OUT/a0_equilibrium_A.txt"

run_one validation/elastic_constants.in elastic.log \
  -var x_al "$X_AL" -var a0 "$A0_EQ" -var n "$N_SMALL" -var miniter "$MINITER" -var maxeval "$MAXEVAL"
run_one validation/surface_energy.in surface.log \
  -var x_al "$X_AL" -var a0 "$A0_EQ" -var nx "$N_SMALL" -var ny "$N_SMALL" -var nz "$((N_SMALL * 2))" \
  -var miniter "$MINITER" -var maxeval "$MAXEVAL"
run_one validation/vacancy_energy.in vacancy.log \
  -var x_al "$X_AL" -var a0 "$A0_EQ" -var n "$N_SMALL" -var miniter "$MINITER" -var maxeval "$MAXEVAL"
run_one validation/stress_strain.in stress_strain.log \
  -var x_al "$X_AL" -var a0 "$A0_EQ" -var n "$N_SMALL" -var miniter "$MINITER" -var maxeval "$MAXEVAL" \
  -var strain_steps "$STRAIN_STEPS" -var step_miniter "$STEP_MINITER" -var step_maxeval "$STEP_MAXEVAL"

echo "==> Xong. Gom bao cao:"
if command -v python3 >/dev/null 2>&1; then
  PY=(python3)
elif command -v python >/dev/null 2>&1; then
  PY=(python)
elif command -v py >/dev/null 2>&1; then
  PY=(py -3)
else
  echo "LOI: khong tim thay Python de gom bao cao validation." >&2
  exit 1
fi
VALIDATE_ARGS=("$OUT" --x-al "$X_AL")
if [[ "$SMOKE" == "1" ]]; then VALIDATE_ARGS+=(--smoke); fi
set +e
"${PY[@]}" "$ROOT/analysis/validate_potential.py" "${VALIDATE_ARGS[@]}"
REPORT_STATUS=$?
set -e
if [[ "$SMOKE" == "1" ]]; then
  echo "==> Smoke validation completed (syntax only; report intentionally not PASS)."
  exit 0
fi
exit "$REPORT_STATUS"
