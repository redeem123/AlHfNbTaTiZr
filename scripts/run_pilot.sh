#!/usr/bin/env bash
# =============================================================================
# Pilot chon tham so rung (ke hoach UVNS muc 6.1):
#
#   "Dung mot cau hinh hoa hoc va chay: hai muc tan so, ba muc bien do.
#    Tong cong sau case ngan."
#   "Gia tri khoi dau co the chon: A/h0 = 0.15, 0.40, 0.80."
#
# Sau khi chay xong, dung analysis/metrics.py (D_c = contact duty cycle,
# muc 6.2) tren tung scratch.log de phan loai C0-C3 va chon amp/freq that
# cho ma tran chinh (scripts/run_matrix_vibration.sh).
#
# Cach dung:
#   scripts/run_pilot.sh                       # 6 case mac dinh, cau hinh S1
#   SMOKE=1 scripts/run_pilot.sh                # kiem cu phap nhanh, khong
#                                                # chay that (moi case chi
#                                                # vai tram buoc)
#   PILOT_FREQS="0.025 0.1" scripts/run_pilot.sh
#
# Bien moi truong:
#   SEED_STRUCT     cau hinh hoa hoc dung cho pilot   mac dinh: structures/S1.lmp
#   A0              hang so mang BCC da kiem dinh (A) BAT BUOC neu SMOKE=0
#   DEPTH           do sau cao danh nghia h0 (A)      mac dinh: 15
#   PILOT_FREQS     2 muc tan so (1/ps), cach nhau bang dau cach   mac dinh: "0.025 0.05"
#   PILOT_RATIOS    3 muc A/h0, cach nhau bang dau cach            mac dinh: "0.15 0.40 0.80"
#   PHASE           pha rung ban dau, rad                     mac dinh 0
#   VDIR            huong rung (mac dinh 3 = Z, dung cong thuc
#                    z(t)=z0+A sin(2 pi f t + phi) trong ke hoach)
#   NSCRATCH_PILOT  so buoc cao cho moi case pilot (production, bo qua
#                   neu SMOKE=1)                           production: 200000; smoke: 500
#   SMOKE           1 = kiem cu phap nhanh (truyen thang xuong run_uvns.sh)
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

SEED_STRUCT="${SEED_STRUCT:-structures/S1.lmp}"
A0="${A0:-}"
DEPTH="${DEPTH:-15}"
VDIR="${VDIR:-3}"
PHASE="${PHASE:-0.0}"
SMOKE="${SMOKE:-0}"
[[ "$SMOKE" =~ ^[01]$ ]] || { echo "LOI: SMOKE phai la 0 hoac 1." >&2; exit 1; }
NSCRATCH_PILOT="${NSCRATCH_PILOT:-200000}"
if [[ "$SMOKE" == "1" ]]; then NSCRATCH_PILOT="${NSCRATCH_PILOT_SMOKE:-500}"; fi

read -ra FREQS  <<< "${PILOT_FREQS:-0.025 0.05}"
read -ra RATIOS <<< "${PILOT_RATIOS:-0.15 0.40 0.80}"
[[ ${#FREQS[@]} -gt 0 && ${#RATIOS[@]} -gt 0 ]] || {
  echo "LOI: PILOT_FREQS va PILOT_RATIOS khong duoc rong." >&2; exit 1;
}
if [[ "$SMOKE" != "1" ]]; then
  [[ -n "$A0" && "$A0" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || {
    echo "LOI: A0 hop le bat buoc cho pilot production." >&2; exit 1;
  }
  awk -v a="$A0" 'BEGIN{exit !(a>0)}' || {
    echo "LOI: A0 phai >0 cho pilot production." >&2; exit 1;
  }
fi
[[ "$NSCRATCH_PILOT" =~ ^[1-9][0-9]*$ ]] || { echo "LOI: NSCRATCH_PILOT phai la so nguyen duong." >&2; exit 1; }
[[ "$DEPTH" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)$ ]] || { echo "LOI: DEPTH khong hop le." >&2; exit 1; }
[[ "$PHASE" =~ ^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || { echo "LOI: PHASE khong hop le." >&2; exit 1; }
awk -v d="$DEPTH" 'BEGIN{exit !(d>0)}' || { echo "LOI: DEPTH phai >0." >&2; exit 1; }
[[ "$VDIR" =~ ^[123]$ ]] || { echo "LOI: VDIR phai la 1, 2, hoac 3." >&2; exit 1; }
pilot_freq_seen=" "
pilot_ratio_seen=" "
for f in "${FREQS[@]}"; do
  [[ "$f" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)$ ]] || {
    echo "LOI: tan so pilot khong hop le: '$f'." >&2; exit 1;
  }
  awk -v f="$f" 'BEGIN{exit !(f>0)}' || {
    echo "LOI: tan so pilot phai >0: '$f'." >&2; exit 1;
  }
  case " $pilot_freq_seen " in
    *" $f "*) echo "LOI: tan so pilot bi lap: '$f'." >&2; exit 1 ;;
  esac
  pilot_freq_seen="${pilot_freq_seen}${f} "
done
for r in "${RATIOS[@]}"; do
  [[ "$r" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)$ ]] || {
    echo "LOI: ty le pilot khong hop le: '$r'." >&2; exit 1;
  }
  awk -v r="$r" 'BEGIN{exit !(r>0)}' || {
    echo "LOI: ty le pilot phai >0: '$r'." >&2; exit 1;
  }
  case " $pilot_ratio_seen " in
    *" $r "*) echo "LOI: ty le pilot bi lap: '$r'." >&2; exit 1 ;;
  esac
  pilot_ratio_seen="${pilot_ratio_seen}${r} "
done

if [[ ! -f "$ROOT/simulation/$SEED_STRUCT" ]]; then
  echo "LOI: khong thay '$ROOT/simulation/$SEED_STRUCT'." >&2
  echo "  Chay scripts/gen_seed_structures.sh truoc." >&2
  exit 1
fi

if [[ "$SMOKE" != "1" ]]; then
  for f in "${FREQS[@]}"; do
    cycles="$(awk -v f="$f" -v n="$NSCRATCH_PILOT" 'BEGIN{print f*n*0.001}')"
    awk -v c="$cycles" 'BEGIN{exit !(c>=5)}' || {
      echo "LOI: NSCRATCH_PILOT chi cho ${cycles} chu ky tai f=${f}; can >=5." >&2; exit 1;
    }
  done
fi

total=$(( ${#FREQS[@]} * ${#RATIOS[@]} ))
n=0
echo "=== Pilot: ${#FREQS[@]} tan so x ${#RATIOS[@]} bien do (A/h0) = ${total} case ==="
echo "    cau hinh=${SEED_STRUCT}  depth(h0)=${DEPTH}  vdir=${VDIR}  phase=${PHASE}"

for f in "${FREQS[@]}"; do
  for r in "${RATIOS[@]}"; do
    n=$((n + 1))
    amp="$(awk -v d="$DEPTH" -v r="$r" 'BEGIN{printf "%.4f", d*r}')"
    tag="pilot_f${f}_Ah0${r}"
    echo ""
    echo "=== [$n/$total] freq=${f} /ps  A/h0=${r} (A=${amp} A)  tag=${tag} ==="
    DATAFILE="$SEED_STRUCT" A0="$A0" FREQ="$f" AMP="$amp" DEPTH="$DEPTH" VDIR="$VDIR" PHASE="$PHASE" \
      NSCRATCH="$NSCRATCH_PILOT" TAG="$tag" SMOKE="$SMOKE" \
      "$ROOT/scripts/run_uvns.sh"
  done
done

echo ""
echo "Hoan tat $total case pilot. Buoc tiep theo:"
if [[ "$SMOKE" == "1" ]]; then
  echo "  python analysis/collect_results.py \"outputs/*pilot*\" --skip-ovito --include-smoke --out outputs/pilot_smoke_qa.csv"
else
  echo "  python analysis/collect_results.py \"outputs/*pilot*\" --skip-ovito --out outputs/pilot_results.csv"
fi
echo "  Xem D_c/Ft_contact trong pilot_results.csv, roi truyen CONDITION_RATIOS da chon cho run_matrix_vibration.sh."
