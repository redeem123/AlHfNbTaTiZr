#!/usr/bin/env bash
# =============================================================================
# Sinh 5 cau hinh hoa hoc doc lap S1..S5 cho thiet ke paired-seed cua ke
# hoach vibration-assisted nanoscratching (muc 4.1):
#
#   "Tao it nhat nam cau hinh phan bo nguyen to doc lap S1..S5. Cac cau hinh
#    phai co: cung kich thuoc, cung thanh phan tong the, cung mat tinh the,
#    cung huong cao, cung dieu kien bien. Chi khac seed phan bo nguyen tu."
#
# Moi Sj se duoc dung cho CA dieu kien conventional VA vibration (paired
# comparison) -- xem scripts/run_matrix_vibration.sh.
#
# Cach dung:
#   scripts/gen_seed_structures.sh                  # 5 cau hinh mac dinh
#   X_AL=0.5 scripts/gen_seed_structures.sh          # doi thanh phan Al
#   N_SEEDS=8 scripts/gen_seed_structures.sh         # sinh nhieu hon 5
#
# Bien moi truong (deu co mac dinh):
#   X_AL      he so hop thuc Al (Al_x-Hf-Nb-Ta-Ti-Zr)     mac dinh 1.0
#   NX NY NZ  kich thuoc o don vi (xem build_structure.py) mac dinh 60 24 21
#   A0        hang so mang BCC da kiem dinh, A             BAT BUOC
#   N_SEEDS   so cau hinh can sinh                          mac dinh 5
# =============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SIM="$ROOT/simulation"
OUT_DIR="$SIM/structures"
mkdir -p "$OUT_DIR"

X_AL="${X_AL:-1.0}"
NX="${NX:-60}"
NY="${NY:-24}"
NZ="${NZ:-21}"
A0="${A0:-}"
N_SEEDS="${N_SEEDS:-5}"

if [[ -z "$A0" ]]; then
  echo "LOI: A0 bat buoc. Lay a0 tu NPT validation cua dung thanh phan truoc khi sinh S1..S${N_SEEDS}." >&2
  exit 1
fi
for pair in "A0:$A0" "X_AL:$X_AL"; do
  key="${pair%%:*}"; value="${pair#*:}"
  [[ "$value" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || {
    echo "LOI: $key khong hop le." >&2; exit 1;
  }
done
awk -v a="$A0" 'BEGIN{exit !(a>0)}' || { echo "LOI: A0 phai > 0." >&2; exit 1; }

# Seed nguyen tu (chemical arrangement) -- co CHU Y doc lap voi seed van toc
# mac dinh cua run_uvns.sh (482748) va seed mac dinh cua build_structure.py
# (42, dung cho file AlHfNbTaTiZr_structure_fixed.lmp don le cu).
BASE_SEED=101

# Tim python: uu tien python3/python (Linux/macOS/WSL), roi den `py -3`
# (Windows py launcher -- git-bash tren Windows thuong KHONG co `python`/
# `python3` tren PATH, chi co `py`).
if command -v python3 >/dev/null 2>&1; then
  PY=(python3)
elif command -v python >/dev/null 2>&1; then
  PY=(python)
elif command -v py >/dev/null 2>&1; then
  PY=(py -3)
else
  echo "LOI: khong tim thay python3/python/py." >&2
  exit 1
fi

echo "Sinh ${N_SEEDS} cau hinh hoa hoc doc lap vao ${OUT_DIR}/"
echo "  x_Al=${X_AL}  kich thuoc=${NX}x${NY}x${NZ}  a0=${A0}"

[[ "$N_SEEDS" =~ ^[1-9][0-9]*$ ]] || { echo "LOI: N_SEEDS phai la so nguyen duong." >&2; exit 1; }
for pair in "NX:$NX" "NY:$NY" "NZ:$NZ"; do
  key="${pair%%:*}"; value="${pair#*:}"
  [[ "$value" =~ ^[1-9][0-9]*$ ]] || { echo "LOI: $key phai la so nguyen duong." >&2; exit 1; }
done

for ((i = 1; i <= N_SEEDS; i++)); do
  seed=$((BASE_SEED + i - 1))
  out="${OUT_DIR}/S${i}.lmp"
  echo "==> S${i} (seed=${seed}) -> ${out}"
  "${PY[@]}" "${SIM}/build_structure.py" \
    --x-al "$X_AL" --nx "$NX" --ny "$NY" --nz "$NZ" --a0 "$A0" \
    --seed "$seed" --out "$out"
done

echo "Xong: ${N_SEEDS} cau hinh o ${OUT_DIR}/S1.lmp .. S${N_SEEDS}.lmp"
