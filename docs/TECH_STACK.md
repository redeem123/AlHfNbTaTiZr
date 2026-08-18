# Tech stack

Toàn bộ thành phần phần mềm của dự án, vì sao chọn, và ghi chú tương thích.

## Tổng quan

```
                    ┌──────────────────────────────────────┐
   build_structure  │  Python 3.11 + NumPy                 │  sinh cấu trúc BCC ngẫu nhiên
        .py         └──────────────────┬───────────────────┘
                                       │  .lmp (LAMMPS data)
                    ┌──────────────────▼───────────────────┐
   Scratch.UVNS     │  LAMMPS 2025.07.22                   │  MD: minimize → equil →
      .v2.in        │  + MANYBODY (MEAM)  + OPENMP         │       indent → scratch → unload
                    │  + OpenMPI 4.x                       │
                    └──────────────────┬───────────────────┘
                                       │  dump / thermo log
                    ┌──────────────────▼───────────────────┐
     analysis/      │  OVITO 3.10 Python                   │  CNA, DXA, AtomicStrain,
                    │  (CNA / DXA / Strain / Surface)      │  ConstructSurface, Tachyon
                    └──────────────────┬───────────────────┘
                                       │  scalar CSV + PNG render
                    ┌──────────────────▼───────────────────┐
     figures/       │  Matplotlib 3.8 + SciPy + paperstyle │  hình chuẩn tạp chí (PDF vector)
                    │  statsmodels / pyDOE3                │  ANOVA + D-optimal DoE
                    └──────────────────────────────────────┘
```

## Bảng thành phần

| Thành phần | Phiên bản ghim | Vai trò | Ghi chú |
|---|---|---|---|
| **LAMMPS** | `2025.07.22` | Nhân mô phỏng MD | Cùng phiên bản với run tham chiếu (`22 Jul 2025 - Update 4`). Bắt buộc có gói **MANYBODY** (pair `meam`) và **OPENMP**. Bản `apt install lammps` của Ubuntu thường thiếu MEAM — dùng conda-forge. |
| **OpenMPI** | `>=4.1` | Song song hóa MPI | Đổi sang `mpich` nếu OpenMPI lỗi trên WSL2. LAMMPS scale gần tuyến tính tới ~16 rank cho hệ 200k nguyên tử. |
| **Python** | `3.11` | Toàn bộ pre/post-processing | 3.12+ chưa được OVITO 3.10 hỗ trợ chính thức. |
| **NumPy** | `>=1.26,<2.1` | Xử lý mảng | Ghim `<2.1` theo môi trường OVITO hiện tại. |
| **SciPy** | `>=1.11` | `savgol_filter` làm mượt đường lực; `median_filter` cho bản đồ bề mặt | |
| **OVITO (Python)** | `3.10` | Phân tích cấu trúc + render | **Phải lấy từ conda-forge**, không phải PyPI. Bản PyPI là OVITO Basic, **thiếu `DislocationAnalysisModifier` (DXA)** → không tính được `ρ_dislocation`. |
| **Matplotlib** | `>=3.8` | Toàn bộ hình 2D | Cần `layout="constrained"` (3.6+). Xuất PDF với `pdf.fonttype=42` để font editable trong Illustrator. |
| **Pillow** | `>=10.0` | Cắt viền trắng ảnh render OVITO | |
| **pandas** | `>=2.1` | Gom kết quả nhiều run thành bảng | |
| **statsmodels** | `>=0.14` | Mô hình ANOVA của kế hoạch bài báo | `ols(formula=...)` + `anova_lm` |
| **scikit-learn** | `>=1.4` | Hồi quy / sàng lọc yếu tố | |
| **pyDOE3** | `>=1.0` | Sinh thiết kế D-optimal / factorial (Giai đoạn 2) | |
| **ASE** | `>=3.23` | Đọc/ghi & đổi định dạng cấu trúc, sinh SQS | Chỉ có trên PyPI |

## Thế nguyên tử

| File | Nội dung | Trạng thái |
|---|---|---|
| `simulation/library.meam` | Tham số MEAM đơn nguyên tố cho Al, Hf, Nb, Ta, Ti, Zr | Header ghi Huang et al., *Materials & Design* 2021, 202, 109560; cần kiểm tra phạm vi áp dụng của từng nguyên tố |
| `simulation/AlHfNbTaTiZr.meam` | Tham số cặp 2NN-MEAM (15 cặp, `lattce = b2`), `rc = 5.0 Å` | ⚠️ Provenance/calibration của toàn bộ cross-term 6 nguyên tố chưa được xác minh |
| LJ C–kim loại (nội tuyến trong `.in`) | Tương tác dao kim cương ↔ phôi | Tham số UFF theo Rappé et al. (1992), phối trộn hình học UFF; vẫn cần sensitivity analysis trước công bố. |

> **Việc chặn trước khi nộp bài:** phải xác minh nguồn/cách ghép toàn bộ cross-term 6 nguyên tố và ghi vào `docs/POTENTIAL_VALIDATION.md`, kèm kiểm định a₀, C₁₁/C₁₂/C₄₄ so với DFT/thực nghiệm.

## Hiệu năng đo được (máy gốc: Apple Silicon, 14 rank MPI)

| Pha | Hệ | Chi phí |
|---|---|---|
| Minimize (10.000 vòng) | 216.470 nguyên tử | 7.581 s (**không hội tụ** — xem `REVIEW…md` mục 1.9) |
| Equilibration | 216.470 nguyên tử | 4.714 s / 30.000 bước = **0,157 s/bước** |
| Scratch | 216.470 nguyên tử | ~0,14 s/bước |
| **1 run đầy đủ** | | **≈ 8,5 giờ, ≈ 8 GB dump** |

Với mô hình đã thu nhỏ như đề xuất (~60k nguyên tử, dump mỗi 2.500 bước): **≈ 2 giờ, ≈ 0,7 GB/run**.

## Yêu cầu hệ điều hành

| OS | Trạng thái |
|---|---|
| Linux (Ubuntu 22.04+) | ✅ Hỗ trợ đầy đủ |
| macOS (Apple Silicon / Intel) | ✅ Hỗ trợ đầy đủ — môi trường gốc |
| **Windows qua WSL2** | ✅ **Hỗ trợ đầy đủ — đường đi khuyến nghị.** Xem `INSTALL_WINDOWS_WSL2.md` |
| Windows native | ✅ Hỗ trợ đầy đủ kể cả DXA — xác nhận bằng chạy thật 2026-08-18 (LAMMPS qua pip, OVITO qua kênh conda.ovito.org, `mpirun` shim quanh MS-MPI `mpiexec`, ép OpenBLAS thay MKL để tránh crash cứng). Không cần viết lại launcher sang PowerShell. Xem `INSTALL_WINDOWS_WSL2.md` phụ lục A |

## Quyết định thiết kế

**Vì sao conda chứ không phải pip?** LAMMPS và OVITO là binary có phụ thuộc hệ thống (MPI, Qt, OpenGL). conda-forge cung cấp bản dựng sẵn nhất quán trên mọi nền tảng; pip thì không.

**Vì sao Miniforge chứ không phải Anaconda?** Nhẹ hơn, mặc định trỏ conda-forge, và không vướng điều khoản bản quyền Anaconda cho tổ chức trên 200 người.

**Vì sao không dùng Docker?** Cấu hình MPI và pinning CPU trong container trên Windows phức tạp, và mất khoảng 10–20 % hiệu năng. WSL2 + conda đơn giản và nhanh hơn cho khối lượng công việc này.

**Vì sao file cấu trúc `.lmp` không được commit?** Có thể tái tạo từ `build_structure.py --a0 <validated>` (và `A0=<validated> scripts/gen_seed_structures.sh` cho S1..S5) với seed cố định; `a0` phải được ghi trong run metadata. Commit binary sinh ra được là phản mẫu (anti-pattern).
