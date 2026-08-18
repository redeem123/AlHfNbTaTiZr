#!/usr/bin/env bash
# =============================================================================
# Chay 1 mo phong UVNS nanoscratch.
#
# Thay the run_verified_np14.sh (path tuyet doi cung, khong tham so hoa).
# Chay duoc tren Linux, macOS va WSL2 -- khong hardcode duong dan nao.
#
# Cach dung:
#   A0=3.29 scripts/run_uvns.sh                # production voi a0 da validation
#   A0=3.29 NP=8 TEMP=700 AMP=0 scripts/run_uvns.sh
#   A0=3.29 VDIR=3 TAG=peening scripts/run_uvns.sh
#   SMOKE=1 scripts/run_uvns.sh                # chay thu 30 giay de kiem cu phap
#
# Bien moi truong (tru A0 production, tat ca deu co mac dinh):
#   NP        so tien trinh MPI            (mac dinh: so core vat ly)
#   INPUT     file input LAMMPS            (mac dinh: Scratch.UVNS.v2.in)
#   DATAFILE  file cau truc .lmp, TUONG DOI so voi simulation/ hoac tuyet
#             doi (mac dinh: AlHfNbTaTiZr_structure_fixed.lmp). Dung
#             `structures/S3.lmp` de chon 1 trong 5 cau hinh hoa hoc doc
#             lap sinh boi scripts/gen_seed_structures.sh (ke hoach UVNS
#             muc 4.1 -- paired-seed comparison).
#   TEMP      nhiet do (K)                 100 | 300 | 700
#   A0        hang so mang BCC (A)         BAT BUOC cho production; 3.32 chi
#                                           duoc phep lam gia tri smoke tam
#   DEPTH     do sau cao (A)               10 | 15 | 20
#   VS        toc do cao (A/ps)            0.1 | 0.3 | 0.5
#   AMP       bien do rung (A)             0 = khong rung (U=0)
#   FREQ      tan so rung (1/ps)           0.05 = 50 GHz
#   VDIR      huong rung                   1=X  2=Y  3=Z
#   PHASE     lech pha rung ban dau (rad)  0.0 mac dinh; vd 1.5708 (=PI/2)
#             de kiem tra phu thuoc pha (ke hoach UVNS muc 6.3)
#   SEED      seed van toc
#   TAG       hau to ten thu muc output
#   SMOKE     1 = chay rat ngan de test (dat ca MINITER/MAXEVAL nho, xem duoi)
#   NRELAX/NINDENT/NSCRATCH/NUNLOAD/VINDENT/DUMP_EVERY co the override
#   MINITER   so vong toi da cua minimize        (mac dinh: 5000, hoac 200 neu SMOKE)
#   MAXEVAL   so lan danh gia luc toi da cua minimize (mac dinh: 20000, hoac 2000 neu SMOKE)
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

# --- python: uu tien python3/python (Linux/macOS/WSL), roi `py -3` (Windows
# py launcher -- git-bash tren Windows thuong khong co python/python3 tren
# PATH). Dung cho build_structure.py va tinh duong dan tuong doi ben duoi.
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

NP="${NP:-$DEFAULT_NP}"
INPUT="${INPUT:-Scratch.UVNS.v2.in}"
DATAFILE_ARG="${DATAFILE:-AlHfNbTaTiZr_structure_fixed.lmp}"
# Windows always exports TEMP (and TMP) as the system temp-directory path,
# which collides with this script's own TEMP=<Kelvin> variable. ${TEMP:-300}
# only fires when TEMP is unset, so on native Windows/Git-Bash shells the
# inherited path silently survives instead of defaulting to 300 -- verified
# by real invocation (TEMP resolved to "C:\Users\...\AppData\Local\Temp").
# A valid Kelvin value is always numeric, so a non-numeric inherited TEMP is
# never a legitimate user override; treat it as unset before defaulting.
[[ "${TEMP:-}" =~ ^([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]] || unset TEMP
TEMP="${TEMP:-300}"
A0="${A0:-}"
DEPTH="${DEPTH:-15}"
VS="${VS:-0.3}"
AMP="${AMP:-2.0}"
FREQ="${FREQ:-0.05}"
VDIR="${VDIR:-1}"
PHASE="${PHASE:-0.0}"
SEED="${SEED:-482748}"
TAG="${TAG:-}"
SMOKE="${SMOKE:-0}"
[[ "$SMOKE" =~ ^[01]$ ]] || { echo "LOI: SMOKE phai la 0 hoac 1." >&2; exit 1; }

# --- so buoc ----------------------------------------------------------------
if [[ "$SMOKE" == "1" ]]; then
  NRELAX="${NRELAX:-200}"
  NINDENT="${NINDENT:-200}"
  NSCRATCH="${NSCRATCH:-500}"
  NUNLOAD="${NUNLOAD:-200}"
  VINDENT="${VINDENT:-1.5}"     # smoke chi tiep can an toan, khong dat full depth
  DUMP_EVERY="${DUMP_EVERY:-100}"
  MINITER="${MINITER:-200}"
  MAXEVAL="${MAXEVAL:-2000}"   # minimize KHONG tu dong rut ngan theo SMOKE
                                 # (hardcode 5000/20000 trong .in truoc day
                                 # co the mat ~50 phut du la "smoke test" --
                                 # da do that tren WSL2, xem REVIEW muc 8.8)
  TAG="smoke${TAG:+_$TAG}"
else
  NRELAX="${NRELAX:-50000}"      # 50 ps can bang; kiem tra hoi tu T/PE
  # Chon ~1.5 A/ps; neu override NINDENT ma khong override VINDENT, launcher
  # tinh lai toc do de dao ket thuc dung depth.
  NINDENT="${NINDENT:-$(awk -v d="$DEPTH" 'BEGIN{print int((10.0+d)/(1.5*0.001)+0.999999)}')}"
  VINDENT="${VINDENT:-$(awk -v d="$DEPTH" -v n="$NINDENT" 'BEGIN{printf "%.12g", (10.0+d)/(n*0.001)}')}"
  # Mac dinh luon cào 120 A, bat ke VS; override NSCRATCH neu can convergence.
  NSCRATCH="${NSCRATCH:-$(awk -v v="$VS" 'BEGIN{print int(120.0/(v*0.001)+0.999999)}')}"
  NUNLOAD="${NUNLOAD:-10000}"     # 10 ps rut dao
  DUMP_EVERY="${DUMP_EVERY:-2500}"
  MINITER="${MINITER:-5000}"
  MAXEVAL="${MAXEVAL:-20000}"
fi

# a0=3.32 chua duoc validation. Cho phep fallback CHI trong smoke test de
# kiem cu phap; run production phai truyen gia tri NPT da kiem dinh.
if [[ -z "$A0" ]]; then
  if [[ "$SMOKE" == "1" ]]; then
    A0=3.32
    echo "CANH BAO: SMOKE dung A0=3.32 chua kiem dinh; khong dung output nay cho vat ly."
  else
    echo "LOI: A0 bat buoc cho production. Chay validation NPT, sau do goi A0=<gia_tri> scripts/run_uvns.sh." >&2
    exit 1
  fi
fi

is_pos_int() { [[ "$1" =~ ^[1-9][0-9]*$ ]]; }
is_number() { [[ "$1" =~ ^[+-]?([0-9]+([.][0-9]*)?|[.][0-9]+)([eE][+-]?[0-9]+)?$ ]]; }
for pair in "NP:$NP" "NRELAX:$NRELAX" "NINDENT:$NINDENT" "NSCRATCH:$NSCRATCH" "NUNLOAD:$NUNLOAD" "DUMP_EVERY:$DUMP_EVERY" "MINITER:$MINITER" "MAXEVAL:$MAXEVAL" "SEED:$SEED"; do
  key="${pair%%:*}"; value="${pair#*:}"
  is_pos_int "$value" || { echo "LOI: $key phai la so nguyen duong (nhan '$value')." >&2; exit 1; }
done
for pair in "TEMP:$TEMP" "A0:$A0" "DEPTH:$DEPTH" "VS:$VS" "AMP:$AMP" "FREQ:$FREQ" "PHASE:$PHASE" "VINDENT:$VINDENT"; do
  key="${pair%%:*}"; value="${pair#*:}"
  is_number "$value" || { echo "LOI: $key phai la so hop le (nhan '$value')." >&2; exit 1; }
done
[[ "$VDIR" =~ ^[123]$ ]] || { echo "LOI: VDIR phai la 1, 2, hoac 3." >&2; exit 1; }
awk -v T="$TEMP" -v a="$A0" -v d="$DEPTH" -v v="$VS" -v A="$AMP" -v f="$FREQ" -v vi="$VINDENT" \
  'BEGIN{exit !(T>0 && a>0 && d>0 && v>0 && A>=0 && f>=0 && vi>0)}' || {
  echo "LOI: can TEMP/A0/DEPTH/VS/VINDENT>0 va AMP/FREQ>=0." >&2; exit 1;
}

# --- ten thu muc output tu dong mo ta cau hinh ------------------------------
U=$(awk -v a="$AMP" 'BEGIN{print (a+0==0)?"U0":"U1"}')
STAMP="$(date +%Y%m%d_%H%M%S)"
NAME="T${TEMP}_d${DEPTH}_v${VS}_${U}_D${VDIR}_s${SEED}${TAG:+_$TAG}_${STAMP}"
OUT="$ROOT/outputs/$NAME"
OUT_REL="../outputs/$NAME"   # tuong doi so voi $SIM, xem chu thich o DATAFILE_REL

# --- kiem tra dieu kien tien quyet ------------------------------------------
command -v lmp     >/dev/null || { echo "LOI: khong tim thay 'lmp'. Da 'conda activate hea-md' chua?" >&2; exit 1; }
command -v mpirun  >/dev/null || { echo "LOI: khong tim thay 'mpirun'." >&2; exit 1; }
case "$INPUT" in
  /*|[A-Za-z]:*) INPUT_PATH="$INPUT" ;;
  *)              INPUT_PATH="$SIM/$INPUT" ;;
esac
[[ -f "$INPUT_PATH" ]] || { echo "LOI: khong tim thay input '$INPUT_PATH'." >&2; exit 1; }

# --- xac dinh DATAFILE_REL (duong dan TUONG DOI so voi $SIM) --------------
# LAMMPS ${var} substitution KHONG hoat dong ben trong dau ngoac kep (quote
# tat ca $-substitution -- da kiem chung bang chay that: `read_data "${datafile}"`
# bao loi "Cannot open file ${datafile}"), nen mot gia tri co khoang trang
# (vd duong dan nam duoi "Research Projects" tren may nay) se bi tach thanh
# nhieu "tu" sau khi the vao unquoted ${datafile}/${outdir} trong file .in,
# lam vo lenh read_data/dump/write_restart. Sua bang cach truyen duong dan
# TUONG DOI (khong co khoang trang) tinh tu $SIM -- noi `cd` truoc khi chay
# lmp ben duoi -- thay vi duong dan tuyet doi.
case "$DATAFILE_ARG" in
  /*|[A-Za-z]:*)
    # Duong dan tuyet doi (Unix "/..." hoac Windows "C:...") -- tinh lai
    # dang tuong doi so voi $SIM bang python (da la yeu cau bat buoc).
    DATAFILE="$DATAFILE_ARG"
    DATAFILE_REL="$("${PY[@]}" -c "import os,sys; print(os.path.relpath(sys.argv[1], sys.argv[2]))" "$DATAFILE_ARG" "$SIM")"
    ;;
  *)
    DATAFILE_REL="$DATAFILE_ARG"
    DATAFILE="$SIM/$DATAFILE_REL"
    ;;
esac

if [[ ! -f "$DATAFILE" ]]; then
  if [[ "$DATAFILE_ARG" == "AlHfNbTaTiZr_structure_fixed.lmp" ]]; then
    echo "Chua co file cau truc, dang sinh bang build_structure.py voi A0=$A0 ..."
    "${PY[@]}" "$SIM/build_structure.py" --a0 "$A0"
  else
    echo "LOI: khong tim thay file cau truc '$DATAFILE'." >&2
    echo "  Neu dung cau hinh S1..S5: chay scripts/gen_seed_structures.sh truoc." >&2
    exit 1
  fi
fi

# Refuse a structure whose embedded a0 metadata disagrees with A0. This
# catches accidentally reusing S1..S5 generated for another temperature.
header=""
IFS= read -r header < "$DATAFILE" || true
if [[ "$header" =~ a0=([0-9]+([.][0-9]*)?|[.][0-9]+) ]]; then
  DATA_A0="${BASH_REMATCH[1]}"
  awk -v x="$DATA_A0" -v y="$A0" 'BEGIN{d=x-y; if(d<0)d=-d; exit !(d<=1.0e-6)}' || {
    echo "LOI: DATAFILE a0=$DATA_A0 khong khop A0=$A0. Sinh lai structure." >&2; exit 1;
  }
else
  echo "LOI: DATAFILE header khong ghi a0; khong the xac minh structure." >&2
  exit 1
fi

mkdir -p "$OUT"
export OMP_NUM_THREADS=1

# --- workaround cho 2 loi moi truong da gap khi test tren WSL2 apt-lammps ---
# 1) hwloc (dung boi Open MPI de do topology) co component "gl" tu dong quet
#    lan luot cac X display (Unix socket X0..Xn VA TCP 127.0.0.1:6000+n) de
#    tim GPU qua OpenGL. Khong co man hinh that trong WSL2 headless -> moi
#    lan quet TCP toi 1 cong dong roi vao mot do tre vai giay cua WSL2 (xem
#    duoi day), khien lmp treo VAI PHUT truoc khi in duoc dong dau tien.
#    Tat han component nay -- khong can GPU topology cho MD tren CPU.
export HWLOC_COMPONENTS=-gl
# 2) Neu WSL distro khong co user thuong (chi co root, nhu mac dinh cua may
#    test), Open MPI tu choi chay voi tu cach root tru khi duoc xac nhan.
if [[ "$(id -u)" == "0" ]]; then
  export OMPI_ALLOW_RUN_AS_ROOT=1
  export OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1
  echo "CANH BAO: dang chay voi quyen root (khong co user thuong trong WSL nay)."
  echo "  Nen tao user thuong + sudo cho cac run san xuat dai ngay -- xem"
  echo "  docs/INSTALL_WINDOWS_WSL2.md. Chay tam thoi voi quyen root o day."
fi

# --- ghi lai cau hinh de tai lap --------------------------------------------
{
  echo "# run metadata -- $(date -Iseconds)"
  echo "host=$(hostname)"
  echo "np=$NP  input=$INPUT_PATH  datafile=$DATAFILE_REL"
  echo "Temp=$TEMP  a0=$A0  depth=$DEPTH  vs=$VS  amp=$AMP  freq=$FREQ  vdir=$VDIR  phase=$PHASE  seed=$SEED"
  scratch_length="$(awk -v n="$NSCRATCH" -v v="$VS" 'BEGIN{printf "%.8g", n*0.001*v}')"
  echo "nrelax=$NRELAX  nindent=$NINDENT  vindent=$VINDENT  nscratch=$NSCRATCH  scratch_length_A=$scratch_length  nunload=$NUNLOAD"
  echo "dump_every=$DUMP_EVERY  miniter=$MINITER  maxeval=$MAXEVAL  smoke=$SMOKE"
  echo "git=$(git -C "$ROOT" rev-parse --short HEAD 2>/dev/null || echo 'no-git')"
  echo "lmp=$(lmp -h 2>/dev/null | head -1)"
} > "$OUT/run_config.txt"

echo "==> $NAME  (np=$NP)"
cat "$OUT/run_config.txt"

cd "$SIM"
LAMMPS_ACCEL=()
if lmp -h 2>/dev/null | grep -qiE 'OPENMP|OPENMP package|omp'; then
  LAMMPS_ACCEL=(-sf omp -pk omp 1)
else
  echo "CANH BAO: LAMMPS khong bao cao OPENMP; chay khong co -sf omp/-pk omp."
fi

LMP_CMD=(mpirun -np "$NP" lmp)
LMP_CMD+=("${LAMMPS_ACCEL[@]}")
LMP_CMD+=(
  -screen none -log "$OUT/lammps.log"
  -var outdir   "$OUT_REL"
  -var datafile "$DATAFILE_REL"
  -var seed     "$SEED"
  -var Temp     "$TEMP"
  -var a0       "$A0"
  -var depth    "$DEPTH"
  -var vs       "$VS"
  -var amp      "$AMP"
  -var freq     "$FREQ"
  -var vdir     "$VDIR"
  -var phase    "$PHASE"
  -var nrelax   "$NRELAX"
  -var nindent  "$NINDENT"
  -var vindent  "$VINDENT"
  -var dump_every "$DUMP_EVERY"
  -var nscratch "$NSCRATCH"
  -var nunload  "$NUNLOAD"
  -var miniter  "$MINITER"
  -var maxeval  "$MAXEVAL"
  -in "$INPUT_PATH"
)
"${LMP_CMD[@]}" 2>&1 | tee "$OUT/launcher.log"

# `echo both` makes LAMMPS echo every input LINE (comments included) to
# lammps.log, and Scratch.UVNS.v2.in has "ERROR: Lost atoms" inside an
# explanatory comment -- a plain grep would false-positive-fail every run.
# Only match the string at the START of a log line, which is where LAMMPS
# prints an actually-thrown error (never where it echoes commented input).
if grep -q "^ERROR: Lost atoms" "$OUT/lammps.log"; then
  echo "LOI: LAMMPS bao Lost atoms; output khong hop le." >&2
  exit 1
fi
completed=0
while IFS= read -r line; do
  if [[ "$line" == *"UVNS v2 run completed"* ]]; then completed=1; break; fi
done < "$OUT/lammps.log"
[[ "$completed" == "1" ]] || {
  echo "LOI: LAMMPS ket thuc ma khong co completion marker trong $OUT/lammps.log." >&2
  exit 1
}
for required in indent.log scratch.log unload.log; do
  [[ -s "$OUT/$required" ]] || { echo "LOI: thieu/Trong $OUT/$required." >&2; exit 1; }
done
for required in equil.final.dump indent.final.dump scratch.final.dump unload.final.dump; do
  [[ -s "$OUT/$required" ]] || { echo "LOI: thieu reference/final dump $OUT/$required." >&2; exit 1; }
done
for required in equil.final.dump scratch.final.dump; do
  header_line=""
  while IFS= read -r line; do
    if [[ "$line" == "ITEM: ATOMS "* ]]; then header_line="$line"; break; fi
  done < "$OUT/$required"
  [[ "$header_line" == *" id "* && "$header_line" == *" type "* && "$header_line" == *" x "* && "$header_line" == *" y "* && "$header_line" == *" z "* && "$header_line" == *" c_pe_atom"* ]] || {
    echo "LOI: $required khong co cot id/type/x/y/z/c_pe_atom can thiet." >&2; exit 1;
  }
done
IFS= read -r scratch_header < "$OUT/scratch.log"
[[ "$scratch_header" == *Qtherm* ]] || {
  echo "LOI: scratch.log khong co cot Qtherm." >&2; exit 1;
}
first_dump="$OUT/scratch.final.dump"
[[ -s "$first_dump" ]] || { echo "LOI: khong co scratch final dump." >&2; exit 1; }
dump_has_pe=0
while IFS= read -r line; do
  if [[ "$line" == "ITEM: ATOMS "*c_pe_atom* ]]; then dump_has_pe=1; break; fi
done < "$first_dump"
[[ "$dump_has_pe" == "1" ]] || {
  echo "LOI: scratch dump khong co c_pe_atom." >&2; exit 1;
}
echo "==> Xong va da xac minh output: $OUT"
