# AlₓHfNbTaTiZr — UVNS Nanoscratch MD

Mô phỏng động lực học phân tử (MD) quá trình **cào xước nano có hỗ trợ rung siêu âm** (Ultrasonic Vibration-assisted Nano-Scratching, UVNS) trên hợp kim entropi cao chịu nhiệt BCC **AlₓHfNbTaTiZr**.

Mục tiêu khoa học: xác định ảnh hưởng của hàm lượng Al, nhiệt độ, tải pháp tuyến, tốc độ cào và **hướng rung siêu âm** đến chuyển tiếp cơ chế từ *biến dạng dẻo cày rãnh* sang *phá hủy giòn*. Chi tiết: [`docs/paper_plan/research_paper_plan.pdf`](docs/paper_plan/research_paper_plan.pdf).

---

## ⚠️ Trạng thái dự án — đọc trước khi chạy

Repo này chứa **hai thế hệ** input mô phỏng:

| File | Trạng thái | Dùng khi nào |
|---|---|---|
| `simulation/Scratch.UVNS.v2.in` | ✅ **Bản đang phát triển** | Dùng cái này |
| `simulation/Scratch.AlHfNbTaTiZr.UVNS.in` | ❌ **Có lỗi vật lý nghiêm trọng** | Chỉ giữ để tham chiếu lịch sử |

Bản v1 có ba lỗi chí mạng khiến mọi kết quả đã chạy **không dùng được**: dao được tạo xuyên vào trong phôi, cào vào cạnh mẫu thay vì mặt trên, và thermostat đặt cách vùng cào 180 Å. Phân tích đầy đủ (14 lỗi mô phỏng + 14 lỗi vẽ hình): **[`docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md`](docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md)**.

> Bản v2 **chưa được chạy thử**. Chạy `SMOKE=1 scripts/run_uvns.sh` để kiểm cú pháp trước khi chạy production.

---

## Bắt đầu nhanh

**Windows:** làm theo **[`docs/INSTALL_WINDOWS_WSL2.md`](docs/INSTALL_WINDOWS_WSL2.md)** trước (WSL2 + Miniforge), rồi quay lại đây.

**Linux / macOS / WSL2:**

```bash
git clone https://github.com/redeem123/AlHfNbTaTiZr.git
cd AlHfNbTaTiZr

mamba env create -f environment.yml     # hoặc: conda env create -f environment.yml
conda activate hea-md

python scripts/check_env.py             # kiểm tra LAMMPS + MEAM + MPI + OVITO/DXA
python simulation/build_structure.py    # sinh cấu trúc (KHÔNG có trong repo)

chmod +x scripts/*.sh
SMOKE=1 scripts/run_uvns.sh             # chạy thử 30 giây
NP=14 scripts/run_uvns.sh               # chạy thật
```

---

## Cấu trúc thư mục

```
├── simulation/
│   ├── Scratch.UVNS.v2.in            ← input LAMMPS đang dùng (đã tham số hóa)
│   ├── Scratch.AlHfNbTaTiZr.UVNS.in  ← v1, có lỗi, giữ để tham chiếu
│   ├── build_structure.py            ← sinh BCC ngẫu nhiên đẳng nguyên tử (seed 42)
│   ├── library.meam                  ← tham số MEAM đơn nguyên tố
│   ├── AlHfNbTaTiZr.meam             ← tham số cặp 2NN-MEAM
│   └── run_verified_np14.sh          ← launcher cũ (path cứng — KHÔNG chạy trên máy mới)
├── scripts/
│   ├── run_uvns.sh                   ← launcher chính, tham số hóa, đa nền tảng
│   ├── run_matrix.sh                 ← chạy ma trận DoE 18 run
│   └── check_env.py                  ← kiểm tra môi trường
├── analysis/
│   ├── paperstyle.py                 ← style + helper vẽ hình chuẩn tạp chí
│   └── plot_uvns_progress.py         ← script vẽ cũ (14 bug đã liệt kê trong REVIEW)
├── reference/                        ← dữ liệu run production nén lại (156 KB)
├── figures/                          ← hình đối chứng "trước khi sửa"
├── docs/
│   ├── REVIEW_va_DE_XUAT_SUA_*.md    ← ★ rà soát đầy đủ + kế hoạch sửa
│   ├── INSTALL_WINDOWS_WSL2.md       ← ★ cài đặt trên Windows
│   ├── TECH_STACK.md                 ← thành phần phần mềm, phiên bản, hiệu năng
│   └── paper_plan/                   ← kế hoạch bài báo + technical report (LaTeX + PDF)
├── outputs/                          ← kết quả chạy (ĐÃ GITIGNORE — không lên repo)
└── archive/                          ← script/file cũ, giữ để truy vết
```

## Tham số mô phỏng

`scripts/run_uvns.sh` nhận tham số qua biến môi trường:

```bash
TEMP=700 AMP=0 DEPTH=20 VS=0.5 VDIR=2 NP=14 scripts/run_uvns.sh
```

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `NP` | số nhân | số tiến trình MPI |
| `TEMP` | `300` | nhiệt độ (K) — 100 / 300 / 700 |
| `DEPTH` | `15` | độ sâu cào (Å) — 10 / 15 / 20 |
| `VS` | `0.3` | tốc độ cào (Å/ps) |
| `AMP` | `2.0` | biên độ rung (Å); **`0` = không rung (U=0)** |
| `FREQ` | `0.05` | tần số rung (1/ps) — 0,05 = 50 GHz |
| `VDIR` | `1` | hướng rung: `1`=X dọc, `2`=Y ngang, `3`=Z nén đứng |
| `SEED` | `482748` | seed vận tốc |
| `SMOKE` | `0` | `1` = chạy rất ngắn để kiểm cú pháp |

Chuyển động dao trong pha cào:

$$x(t) = v_s t + A\sin(2\pi f t), \qquad v_x(t) = v_s + 2\pi f A\cos(2\pi f t)$$

Tỷ số **HSR = 2πfA / v_s** quyết định dao có **tách khỏi phôi** mỗi chu kỳ hay không. Với mặc định (A=2 Å, f=0,05/ps, v=0,3 Å/ps) thì HSR = **2,09 > 1** → chế độ *separation-type UVNS*. Giá trị này được in ra log mỗi lần chạy.

## Ngân sách tính toán

| | Mô hình hiện tại | Sau khi thu nhỏ (đề xuất) |
|---|---|---|
| Số nguyên tử | 216.470 | ~60.000 |
| Thời gian / run (14 core) | ~8,5 giờ | ~2 giờ |
| Dung lượng dump / run | ~8 GB | ~0,7 GB |
| Ma trận Giai đoạn 1 | 54 run → ~28 ngày, 430 GB | 18 run → ~36 giờ, 13 GB |

Chi tiết cắt giảm: `docs/REVIEW…md` mục 4.

## Dữ liệu tham chiếu

`reference/production_np14_20260803_201350/` chứa bản nén của run production ngày 2026-08-03 (dùng input v1 **có lỗi**) làm mốc so sánh trước/sau khi sửa:

- `thermo.csv.gz` — dữ liệu thermo đã lọc trùng, gán nhãn pha (304 MB → 51 KB)
- `diagnostics.csv.gz` — quỹ đạo & lực trên dao, đã bỏ dòng lặp đôi
- `lammps_setup_head.log` — phần đầu log, giữ thông tin cấu hình

Toàn bộ dump/restart (~8 GB) **không** được commit — xem `.gitignore`.

## Việc cần làm

- [ ] Chạy NPT bulk lấy a₀(300 K) — hiện dùng 3,32 Å, áp suất dư ~1 GPa cho thấy sai
- [ ] Xác định nguồn trích dẫn cho thế MEAM và tham số LJ C–kim loại
- [ ] Kiểm định thế: C₁₁/C₁₂/C₄₄ so với DFT/thực nghiệm
- [ ] Chạy thử `Scratch.UVNS.v2.in` (chưa được thực thi lần nào)
- [ ] Thu nhỏ mô hình xuống ~60k nguyên tử + kiểm tra hội tụ kích thước
- [ ] Viết lại pipeline phân tích: parser theo pha, OVITO CNA/DXA/Strain/Surface
- [ ] Tham số hóa `build_structure.py` theo x = 0 / 0,5 / 1,0
- [ ] Dựng 8 hình theo roadmap trong kế hoạch bài báo

## Giấy phép & trích dẫn

Chưa chọn giấy phép. Tham số MEAM **không phải** sản phẩm của dự án này — phải truy nguồn và trích dẫn tác giả gốc trước khi công bố.
