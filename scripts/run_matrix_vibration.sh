#!/usr/bin/env bash
# =============================================================================
# Ma tran mo phong CHINH cho ke hoach vibration-assisted nanoscratching
# (AlHfNbTaTiZr_vibration_assisted_nanoscratching_plan.md, muc 7):
#
#   4 dieu kien (C0-C3) x 5 cau hinh hoa hoc = 20 run  (phuong an khuyen nghi)
#   3 dieu kien (C0-C2) x 4 cau hinh hoa hoc = 12 run  (phuong an toi thieu,
#                                                        MINIMAL=1)
#
# Day la thiet ke PAIRED: moi cau hinh Sj duoc chay voi TAT CA dieu kien,
# giu nguyen seed van toc giua cac dieu kien cua CUNG mot Sj (chi doi
# amp/freq) -- de co the tinh Delta_F_j = F_t,j^0 - F_t,j^UV theo tung
# seed (muc 13).
#
# !!! CANH BAO -- DEFAULT CHI DUNG SMOKE/DRYRUN: ty le 0.15/0.40/0.80
# KHONG PHAI gia tri da kiem chung qua contact duty cycle D_c. Truoc khi
# chay ma tran nay that:
#   1. Chay scripts/run_pilot.sh (6 case ngan).
#   2. Phan tich D_c tung case bang analysis/metrics.py.
#   3. Truyen CONDITION_RATIOS theo dung nguong C1 (D_c~1) / C2
#      (0.8<D_c<1) / C3 (D_c<0.8) cua muc 6.2.
#
# Cach dung:
#   scripts/gen_seed_structures.sh              # sinh S1..S5 truoc
#   scripts/run_matrix_vibration.sh              # 4 dieu kien x 5 seed
#   MINIMAL=1 scripts/run_matrix_vibration.sh    # 3 dieu kien x 4 seed
#   SMOKE=1 scripts/run_matrix_vibration.sh      # kiem cu phap toan bo
#                                                 # ma tran (moi run ngan)
#   DRYRUN=1 scripts/run_matrix_vibration.sh     # chi in ra se chay gi
#
# Bien moi truong:
#   A0        hang so mang BCC da kiem dinh (A)        BAT BUOC neu SMOKE=0
#   DEPTH     do sau cao danh nghia h0 (A)             mac dinh 15
#   FREQ      tan so rung dung cho C1-C3 (1/ps)        mac dinh 0.05
#   PHASE     pha rung ban dau, rad                         mac dinh 0
#   VDIR      huong rung (3 = Z, khop cong thuc
#             z(t)=z0+A sin(2 pi f t+phi) cua ke hoach) mac dinh 3
#   N_SEEDS   so cau hinh hoa hoc (bo qua neu MINIMAL=1 da co N_SEEDS rieng)
#   CONDITION_RATIOS  danh sach name:A/h0 do pilot chon; BAT BUOC production
#   MINIMAL   1 = phuong an toi thieu (3 dieu kien x 4 seed)
#   SMOKE     truyen thang xuong run_uvns.sh
#   DRYRUN    1 = chi in danh sach run, khong chay
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

A0="${A0:-}"
DEPTH="${DEPTH:-15}"
FREQ="${FREQ:-0.05}"
VDIR="${VDIR:-3}"
PHASE="${PHASE:-0.0}"
MINIMAL="${MINIMAL:-0}"
SMOKE="${SMOKE:-0}"
DRYRUN="${DRYRUN:-0}"
[[ "$SMOKE" =~ ^[01]$ && "$DRYRUN" =~ ^[01]$ && "$MINIMAL" =~ ^[01]$ ]] || {
  echo "LOI: SMOKE/DRYRUN/MINIMAL phai la 0 hoac 1." >&2; exit 1;
}

# --- dinh nghia dieu kien: ten:ty_le_A/h0 (0.0 = C0, khong rung) -----------
# Production is blocked unless pilot-selected ratios are supplied explicitly;
# the original 0.15/0.40/0.80 values are hypotheses, not validated conditions.
if [[ "$MINIMAL" == "1" ]]; then
  DEFAULT_CONDITIONS="C0:0.0 C1:0.15 C2:0.40"
  N_SEEDS="${N_SEEDS:-4}"
else
  DEFAULT_CONDITIONS="C0:0.0 C1:0.15 C2:0.40 C3:0.80"
  N_SEEDS="${N_SEEDS:-5}"
fi
if [[ -z "${CONDITION_RATIOS:-}" && "$SMOKE" != "1" && "$DRYRUN" != "1" ]]; then
  echo "LOI: CONDITION_RATIOS bat buoc cho production sau pilot, vd:" >&2
  echo "  CONDITION_RATIOS='C0:0 C1:0.12 C2:0.35 C3:0.70' scripts/run_matrix_vibration.sh" >&2
  exit 1
fi
read -ra CONDITIONS <<< "${CONDITION_RATIOS:-$DEFAULT_CONDITIONS}"
[[ ${#CONDITIONS[@]} -gt 1 ]] || { echo "LOI: can it nhat baseline + 1 condition." >&2; exit 1; }
has_c0=0
has_vibration=0
condition_names=" "
for cond in "${CONDITIONS[@]}"; do
  [[ "$cond" =~ ^[A-Za-z0-9_-]+:([0-9]+([.][0-9]*)?|[.][0-9]+)$ ]] || {
    echo "LOI: condition '$cond' phai co dang NAME:A/h0 (so khong am)." >&2; exit 1;
  }
  name="${cond%%:*}"; ratio="${cond##*:}"
  case " $condition_names " in
    *" $name "*) echo "LOI: condition '$name' bi lap." >&2; exit 1 ;;
  esac
  condition_names="${condition_names}${name} "
  if [[ "$name" == "C0" ]] && awk -v r="$ratio" 'BEGIN{exit !(r==0)}'; then has_c0=1; fi
  if awk -v r="$ratio" 'BEGIN{exit !(r>0)}'; then has_vibration=1; fi
done
[[ "$has_c0" == "1" ]] || { echo "LOI: CONDITION_RATIOS phai co baseline C0:0." >&2; exit 1; }
[[ "$has_vibration" == "1" ]] || { echo "LOI: can it nhat mot condition co A/h0 > 0." >&2; exit 1; }
for pair in "DEPTH:$DEPTH" "FREQ:$FREQ" "PHASE:$PHASE"; do
  key="${pair%%:*}"; value="${pair#*:}"
  [[ "$value" =~ ^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || {
    echo "LOI: $key khong hop le." >&2; exit 1;
  }
done
awk -v d="$DEPTH" -v f="$FREQ" 'BEGIN{exit !(d>0 && f>0)}' || {
  echo "LOI: DEPTH va FREQ phai >0; FREQ=0 khong tao dao dong." >&2; exit 1;
}
if [[ "$SMOKE" != "1" && "$DRYRUN" != "1" ]]; then
  [[ -n "$A0" && "$A0" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || {
    echo "LOI: A0 hop le bat buoc cho ma tran production." >&2; exit 1;
  }
  awk -v a="$A0" 'BEGIN{exit !(a>0)}' || {
    echo "LOI: A0 phai >0 cho ma tran production." >&2; exit 1;
  }
fi

# --- kiem tra cau hinh hoa hoc da duoc sinh chua ---------------------------
[[ "$N_SEEDS" =~ ^[1-9][0-9]*$ ]] || { echo "LOI: N_SEEDS phai la so nguyen duong." >&2; exit 1; }
[[ "$VDIR" =~ ^[123]$ ]] || { echo "LOI: VDIR phai la 1, 2, hoac 3." >&2; exit 1; }
for ((i = 1; i <= N_SEEDS; i++)); do
  if [[ ! -f "$ROOT/simulation/structures/S${i}.lmp" ]]; then
    echo "LOI: thieu simulation/structures/S${i}.lmp." >&2
    echo "  Chay: N_SEEDS=$N_SEEDS scripts/gen_seed_structures.sh" >&2
    exit 1
  fi
done

total=$(( ${#CONDITIONS[@]} * N_SEEDS ))
n=0
LOG="$ROOT/outputs/matrix_vibration_$(date +%Y%m%d_%H%M%S).log"
mkdir -p "$ROOT/outputs"

echo "=== Ma tran rung: ${#CONDITIONS[@]} dieu kien x ${N_SEEDS} seed = ${total} run ==="
echo "    depth(h0)=${DEPTH}  freq=${FREQ}  vdir=${VDIR}  phase=${PHASE}  minimal=${MINIMAL}"

for cond in "${CONDITIONS[@]}"; do
  name="${cond%%:*}"
  ratio="${cond##*:}"
  amp="$(awk -v d="$DEPTH" -v r="$ratio" 'BEGIN{printf "%.4f", d*r}')"
  for ((i = 1; i <= N_SEEDS; i++)); do
    n=$((n + 1))
    struct="structures/S${i}.lmp"
    seed=$((482748 + i))   # co dinh theo Sj (paired), khac nhau giua cac Sj
    tag="${name}_S${i}"
    echo ""
    echo "=== [$n/$total] ${tag}: amp=${amp} A  freq=${FREQ} /ps  struct=${struct}  seed=${seed} ==="
    if [[ "$DRYRUN" == "1" ]]; then
      echo "    DATAFILE=$struct A0=${A0:-<validated>} AMP=$amp FREQ=$FREQ DEPTH=$DEPTH VDIR=$VDIR PHASE=$PHASE SEED=$seed TAG=$tag scripts/run_uvns.sh"
      continue
    fi
    DATAFILE="$struct" A0="$A0" AMP="$amp" FREQ="$FREQ" DEPTH="$DEPTH" VDIR="$VDIR" PHASE="$PHASE" \
      SEED="$seed" TAG="$tag" SMOKE="$SMOKE" \
      "$ROOT/scripts/run_uvns.sh" 2>&1 | tee -a "$LOG"
  done
done

echo ""
echo "Hoan tat ${total} run. Log tong: $LOG"
echo "Buoc tiep theo: python analysis/collect_results.py  (gom scalar -> results.csv)"
