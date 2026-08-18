# Cài đặt trên Windows (WSL2 + conda)

Hướng dẫn từ máy Windows trắng đến chạy được mô phỏng đầu tiên. Ước tính **45–75 phút**, phần lớn là thời gian tải.

> **Vì sao bắt buộc WSL2?**
> `lammps` và `ovito` trên conda-forge **không có build cho Windows native**. LAMMPS có binary Windows chính thức nhưng dùng MS-MPI, phải viết lại toàn bộ launcher sang PowerShell, và OVITO Python trên Windows thiếu một số modifier. WSL2 cho môi trường Linux thật, chạy nguyên xi mọi script `.sh`, hiệu năng gần bằng native (~95 %).

---

## Bước 0 — Yêu cầu phần cứng & hệ điều hành

| Hạng mục | Tối thiểu | Khuyến nghị |
|---|---|---|
| Windows | 10 phiên bản 2004 (build 19041) / 11 | Windows 11 |
| RAM | 16 GB | 32 GB+ |
| CPU | 4 nhân | 8–16 nhân (LAMMPS scale gần tuyến tính) |
| Ổ đĩa trống | 60 GB | 200 GB+ (`outputs/` phình rất nhanh) |
| Ảo hóa | Bật trong BIOS/UEFI (Intel VT-x / AMD-V) | |

Kiểm tra ảo hóa: Task Manager → Performance → CPU → dòng *Virtualization: Enabled*.

> **GPU không cần.** Gói MEAM của LAMMPS không có bản tăng tốc GPU/KOKKOS hữu ích. Toàn bộ chạy trên CPU.

---

## Bước 1 — Cài WSL2 + Ubuntu

Mở **PowerShell với quyền Administrator**:

```powershell
wsl --install -d Ubuntu-22.04
```

Khởi động lại máy. Lần đầu mở Ubuntu sẽ hỏi username/password (đây là tài khoản Linux, độc lập với tài khoản Windows).

Xác nhận đang dùng WSL **2**, không phải 1:

```powershell
wsl -l -v
#   NAME            STATE     VERSION
#   Ubuntu-22.04    Running   2        <-- phải là 2
```

Nếu là 1: `wsl --set-version Ubuntu-22.04 2`

### 1.1. Giới hạn RAM/CPU cho WSL2 (nên làm)

Mặc định WSL2 chiếm tới 50 % RAM và có thể làm treo Windows khi LAMMPS chạy. Tạo file `C:\Users\<TênBạn>\.wslconfig`:

```ini
[wsl2]
memory=24GB          # để lại ≥8 GB cho Windows
processors=14        # số nhân dành cho WSL
swap=8GB
localhostForwarding=true
```

Áp dụng: trong PowerShell chạy `wsl --shutdown` rồi mở lại Ubuntu.

---

## Bước 2 — Chuẩn bị Ubuntu

Trong terminal **Ubuntu** (không phải PowerShell):

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y build-essential git curl wget unzip \
                    libgl1 libglu1-mesa libxrender1 libxi6 libsm6 libxext6
```

Mấy gói `lib*` là thư viện đồ họa OVITO cần để render **offscreen**, kể cả khi không mở GUI. Thiếu chúng sẽ gặp lỗi `libGL.so.1: cannot open shared object file`.

---

## Bước 3 — Cài Miniforge (conda + mamba)

Dùng Miniforge chứ không phải Anaconda: nhẹ hơn, mặc định trỏ vào conda-forge, và không vướng vấn đề bản quyền Anaconda cho tổ chức.

```bash
cd ~
wget https://github.com/conda-forge/miniforge/releases/latest/download/Miniforge3-Linux-x86_64.sh
bash Miniforge3-Linux-x86_64.sh -b -p "$HOME/miniforge3"
"$HOME/miniforge3/bin/conda" init bash
source ~/.bashrc
conda --version
```

---

## Bước 4 — Lấy mã nguồn

> **Quan trọng:** clone vào **hệ thống file của Linux** (`~/…`), **KHÔNG** vào `/mnt/c/…`.
> Ổ đĩa Windows được mount qua lớp 9p rất chậm — I/O của LAMMPS trên `/mnt/c` chậm hơn **5–20×**. Đây là sai lầm phổ biến nhất khi dùng WSL2.

```bash
mkdir -p ~/research && cd ~/research
git clone https://github.com/redeem123/AlHfNbTaTiZr.git
cd AlHfNbTaTiZr
```

---

## Bước 5 — Tạo môi trường conda

```bash
conda install -n base -c conda-forge mamba -y     # mamba giải phụ thuộc nhanh hơn nhiều
mamba env create -f environment.yml               # ~10–20 phút
conda activate hea-md
```

Nếu `mamba env create` báo xung đột ở `lammps=2025.07.22`, bỏ ghim phiên bản:

```bash
mamba create -n hea-md -c conda-forge python=3.11 lammps openmpi ovito \
      numpy scipy pandas matplotlib-base pillow statsmodels scikit-learn tqdm pyyaml -y
conda activate hea-md
pip install pyDOE3 ase
```

---

## Bước 6 — Kiểm tra môi trường

```bash
python scripts/check_env.py
```

Script kiểm tra Python packages, LAMMPS + pair style `meam`, MPI, OVITO + DXA, và các file thế nguyên tử. Phải thấy `Môi trường sẵn sàng`.

Kiểm tra thủ công nhanh:

```bash
lmp -h | grep -i -E "meam|lj/cut"     # phải có cả hai
mpirun -np 2 lmp -h > /dev/null && echo "MPI OK"
python -c "from ovito.modifiers import DislocationAnalysisModifier; print('DXA OK')"
```

---

## Bước 7 — Sinh cấu trúc & chạy thử

File cấu trúc (~7,7 MB) **không nằm trong repo** — nó được sinh lại từ seed cố định để tránh phình repo:

```bash
SMOKE=1 scripts/run_validation_suite.sh   # syntax-only validation
scripts/run_validation_suite.sh           # production validation; note a0 equilibrium
python simulation/build_structure.py --a0 <a0_equilibrium>
A0=<a0_equilibrium> scripts/gen_seed_structures.sh  # regenerate paired S1..S5 too
# Generated 60480 workpiece atoms with the validated lattice constant
```

Chạy thử 30 giây để kiểm cú pháp input:

```bash
chmod +x scripts/*.sh          # chỉ cần làm 1 lần
SMOKE=1 scripts/run_uvns.sh
```

Nếu chạy trót lọt, chạy thật:

```bash
A0=<a0_equilibrium> NP=14 scripts/run_uvns.sh                       # 300 K, rung X
A0=<a0_equilibrium_700K> NP=14 TEMP=700 AMP=0 scripts/run_uvns.sh   # 700 K, không rung
A0=<a0_equilibrium> NP=14 VDIR=3 TAG=peening scripts/run_uvns.sh    # rung Z
```

---

## Bước 8 — Vẽ hình

```bash
python analysis/paperstyle.py       # tạo paperstyle_demo.pdf để kiểm style
```

OVITO render **offscreen**, không cần X server. Nếu vẫn gặp lỗi liên quan đến display:

```bash
export QT_QPA_PLATFORM=offscreen
export OVITO_HEADLESS=1
# thêm vào ~/.bashrc để khỏi gõ lại
```

---

## Truy cập file từ Windows

Không cần copy. Trong Explorer gõ vào thanh địa chỉ:

```
\\wsl$\Ubuntu-22.04\home\<user-linux>\research\AlHfNbTaTiZr
```

Hoặc từ Ubuntu: `explorer.exe .` để mở thư mục hiện tại bằng Explorer.

Ghim vào Quick Access để dùng lại. Có thể mở PDF/PNG trực tiếp bằng ứng dụng Windows.

**VS Code:** cài extension *WSL*, rồi từ Ubuntu chạy `code .` — VS Code chạy trên Windows, còn terminal và Python interpreter chạy trong WSL.

---

## Xử lý sự cố

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| `bad interpreter: /bin/bash^M` | File `.sh` bị đổi sang CRLF | `.gitattributes` của repo đã ngăn việc này. Nếu vẫn gặp: `sed -i 's/\r$//' scripts/*.sh` |
| `libGL.so.1: cannot open shared object file` | Thiếu thư viện đồ họa | Chạy lại lệnh `apt install` ở Bước 2 |
| `qt.qpa.plugin: could not load "xcb"` | OVITO đòi X server | `export QT_QPA_PLATFORM=offscreen` |
| Mô phỏng cực chậm | Repo nằm trên `/mnt/c/…` | Chuyển vào `~/research/…` (Bước 4) |
| Windows treo/lag khi chạy | WSL2 chiếm hết RAM | Tạo `.wslconfig` (Bước 1.1) |
| `mpirun ... not enough slots` | Yêu cầu nhiều tiến trình hơn số nhân | Giảm `NP`, hoặc thêm `--oversubscribe` |
| OpenMPI báo lỗi lúc khởi động | Xung đột OpenMPI/WSL | `mamba install -c conda-forge mpich` (thay OpenMPI) rồi cài lại `lammps` |
| `lmp: command not found` | Chưa kích hoạt env | `conda activate hea-md` |
| `Unknown pair style meam` | Build LAMMPS thiếu gói MANYBODY | Cài lại `lammps` từ conda-forge (bản apt của Ubuntu thường thiếu) |
| Hết dung lượng | `outputs/` phình | Xem `docs/REVIEW…md` mục 4; giảm tần suất dump |

---

## Phụ lục A — Windows native

Cập nhật 2026-08-18: đã xác minh bằng chạy thật (không chỉ đọc tài liệu) rằng
production đầy đủ -- kể cả DXA -- CHẠY ĐƯỢC trên Windows native, không cần
license OVITO Pro. Vẫn nên dùng WSL2 nếu tiện (bash script chạy nguyên xi
hơn), nhưng phụ lục cũ nói "mất DXA, cần OVITO Pro" là SAI -- xác nhận lại
dưới đây.

1. **LAMMPS**: `pip install lammps` (gói PyPI chính thức) tải sẵn
   `lmp.exe` đã build voi MEAM/MANYBODY/OPENMP/EXTRA-COMPUTE (born/matrix)
   -- không cần tải installer rời. Xac nhan: `lmp -h | grep -iE
   "meam|born/matrix"`.
2. **MS-MPI**: cài `msmpisetup.exe`. MS-MPI chỉ cung cấp lệnh `mpiexec`,
   không co `mpirun` -- cac script trong repo goi `mpirun`. Tao shim:
   ```
   mkdir -p ~/bin
   printf '#!/usr/bin/env bash\nexec "/c/Program Files/Microsoft MPI/Bin/mpiexec.exe" "$@"\n' > ~/bin/mpirun
   chmod +x ~/bin/mpirun
   export PATH="$HOME/bin:$PATH"   # them vao PATH truoc khi chay scripts/*.sh
   ```
3. **Python 3.11 + OVITO (co DXA thuc)**: Miniforge, roi:
   ```
   conda create -n hea-analysis -c conda-forge python=3.11 \
     "numpy>=1.26,<2.1" "scipy>=1.11" "pandas>=2.1" "matplotlib-base>=3.8" \
     "pillow>=10.0" tqdm pyyaml "statsmodels>=0.14" "scikit-learn>=1.4" \
     "pyDOE3>=1.0" -y
   # QUAN TRONG: OVITO tren kenh conda-forge la ban GUI-ONLY (khong co
   # "import ovito" duoc) -- da xac nhan bang chay that: khong co file .py
   # nao trong site-packages, chi co ovito.exe + DLL. Ban co Python module
   # (bao gom DXA, KHONG can license Pro) nam o kenh rieng cua nha phat
   # trien: https://www.ovito.org/manual/python/introduction/installation.html
   conda install -n hea-analysis --strict-channel-priority \
     -c https://conda.ovito.org -c conda-forge "ovito=3.10" -y
   "$HOME/miniforge3/envs/hea-analysis/python.exe" -m pip install "ase>=3.23"
   ```
4. **[CHI MANG, tim thay bang chay that] Loi crash cung MKL**: moi
   truong tren co the tu dong chon `liblapack`/`libblas` ban MKL (kenh
   conda-forge uu tien MKL tren Windows). Ket hop MKL + OVITO (nhieu
   thu vien native/Qt) gay CRASH CUNG (khong co Python traceback, exit
   code 127) ngay khi goi `np.linalg.det(...)` -- da xac nhan bang
   `np.linalg.det(np.eye(3))` don gian cung crash. Trieu chung: chay
   `analysis/ovito_pipeline.py` hoac `collect_results.py` (khong
   `--skip-ovito`) tu nhien dung giua chung khong co loi in ra. Sua bang
   cach ep dung OpenBLAS thay MKL:
   ```
   conda install -n hea-analysis -c conda-forge "libblas=*=*openblas" "blas=*=openblas" -y
   ```
   Xac minh: `python -c "import numpy as np; print(np.linalg.det(np.eye(3)))"`
   phai in ra `1.0` khong crash.
5. **Launcher**: `scripts/run_uvns.sh` va cac script `.sh` khac CHAY DUOC
   nguyen xi qua Git Bash (di kem Git for Windows) mien la `lmp`/`mpirun`
   co tren PATH nhu buoc 1-2 o tren. Khong can viet lai sang PowerShell.
6. **check_env.py**: chay bang Python cua moi truong `hea-analysis`
   (`"$HOME/miniforge3/envs/hea-analysis/python.exe" scripts/check_env.py`)
   sau khi da them `lmp`/`mpirun` vao PATH -- se bao OK cho ca LAMMPS,
   MPI, va OVITO/DXA neu setup dung nhu tren.

---

## Phụ lục B — Khác biệt so với máy macOS gốc

| | macOS (máy gốc) | WSL2 (máy mới) |
|---|---|---|
| Trình khởi chạy MPI | `prterun` (đường dẫn tuyệt đối) | `mpirun` (từ PATH) |
| Đường dẫn conda | `/opt/homebrew/Caskroom/miniforge/…` | `~/miniforge3/envs/hea-md` |
| Launcher | `simulation/run_verified_np14.sh` (path cứng) | `scripts/run_uvns.sh` (tham số hóa, không path cứng) |
| Số nhân | 14 (cố định trong script) | tự dò, ghi đè bằng `NP=` |

`run_verified_np14.sh` cũ được giữ lại làm tham chiếu lịch sử nhưng **sẽ không chạy được** trên máy mới. Dùng `scripts/run_uvns.sh`.
