# AlₓHfNbTaTiZr — UVNS Nanoscratch MD

Mô phỏng động lực học phân tử (MD) quá trình **cào xước nano có hỗ trợ rung siêu âm** (Ultrasonic Vibration-assisted Nano-Scratching, UVNS) trên hợp kim entropi cao chịu nhiệt BCC **AlₓHfNbTaTiZr**.

**Kế hoạch nghiên cứu hiện hành**: [`AlHfNbTaTiZr_vibration_assisted_nanoscratching_plan.md`](AlHfNbTaTiZr_vibration_assisted_nanoscratching_plan.md) — câu hỏi trung tâm: rung cưỡng bức làm giảm lực cào chủ yếu do **contact intermittency** (tiếp xúc gián đoạn) hay do **defect-mediated plasticity** (biến dạng dẻo do khuyết tật thay đổi)? Kế hoạch này **thay thế** thiết kế Al×T×depth cũ ở [`docs/paper_plan/`](docs/paper_plan/) (giữ lại làm tham chiếu lịch sử).

---

## ⚠️ Trạng thái dự án — đọc trước khi chạy

`simulation/Scratch.UVNS.v2.in` là input LAMMPS đang dùng. Bản trước revalidation đã chạy smoke qua đủ 5 pha trên LAMMPS 29 Aug 2024 (MEAM 6 nguyên tố, MPI+OpenMP); launcher hiện còn tự kiểm completion marker, `Qtherm`, `c_pe_atom` và các final reference dumps. Các sửa vật lý 2026-08-08 (a0 bắt buộc, độ sâu/phase/force sign/composition validation) cần smoke lại trước production. Input v1 chỉ giữ làm lịch sử.

Toàn bộ lịch sử sửa lỗi (14+ lỗi mô phỏng, 14 lỗi vẽ hình, và các lỗi chỉ lộ ra khi chạy LAMMPS thật — biến "sống" bị tưởng nhầm là ảnh chụp, `reset_timestep` không tự đặt lại đồng hồ thời gian, `fix langevin` cần từ khóa `tally yes` thay vì `fix_modify energy yes`, v.v.): **[`docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md`](docs/REVIEW_va_DE_XUAT_SUA_2026-08-05.md)**.

> Chạy production thật (ma trận 12–20 run) nên thực hiện trên máy đủ mạnh (vd Mac np=14) — đo thật trên WSL2 dùng để phát triển: ~0,55 s/bước cho 60k nguyên tử/2 rank ⇒ ~56 giờ/run, không khả thi để chạy ma trận đầy đủ ở đó.

---

> **Production gate:** do not launch pilot/main matrices unless the current smoke checks pass, the non-smoke validation report for the exact composition and temperature is PASS, and the six-element MEAM provenance is documented.

## Bắt đầu nhanh

**Windows:** làm theo **[`docs/INSTALL_WINDOWS_WSL2.md`](docs/INSTALL_WINDOWS_WSL2.md)** trước (WSL2 + Miniforge/apt), rồi quay lại đây.

```bash
git clone https://github.com/redeem123/AlHfNbTaTiZr.git
cd AlHfNbTaTiZr

python scripts/check_env.py                    # kiểm tra LAMMPS + MEAM + MPI + OVITO/DXA
SMOKE=1 scripts/run_validation_suite.sh         # chỉ kiểm cú pháp validation
TEMP=300 scripts/run_validation_suite.sh        # chạy NPT + validation thật, lấy a0(T)
python simulation/build_structure.py --a0 <a0_từ_validation>
A0=<a0_từ_validation> scripts/gen_seed_structures.sh
# Existing simulation/structures/S1.lmp..S5.lmp embed a0=3.32 and must be regenerated after validation.

chmod +x scripts/*.sh
SMOKE=1 scripts/run_uvns.sh                     # syntax smoke; tự dùng a0=3.32 tạm
A0=<a0_từ_validation> NP=14 scripts/run_uvns.sh # production 1 run

A0=<a0> scripts/run_pilot.sh                    # pilot 6 nonzero-frequency/nonzero-amplitude cases
python analysis/collect_results.py "outputs/*pilot*" --skip-ovito --out outputs/pilot_results.csv
CONDITION_RATIOS='C0:0 C1:<r1> C2:<r2> C3:<r3>' A0=<a0> scripts/run_matrix_vibration.sh

python analysis/collect_results.py              # gom ma trận chính -> outputs/results.csv
python analysis/stats_seeds.py outputs/results.csv
python analysis/fig01_force.py                  # + fig02_contact / fig03_strain / fig04_dislocation_energy
```

---

## Cấu trúc thư mục

```
├── simulation/
│   ├── Scratch.UVNS.v2.in            ← input LAMMPS đang dùng; cần smoke lại sau revalidation
│   ├── Scratch.AlHfNbTaTiZr.UVNS.in  ← v1, có lỗi, giữ để tham chiếu
│   ├── build_structure.py            ← sinh BCC ngẫu nhiên, tham số hóa x_Al/kích thước/seed
│   ├── NPT_bulk_validation.in        ← đo a0(T) cân bằng (bước 1 của kiểm định thế)
│   ├── validation/                   ← elastic_constants / surface_energy / vacancy_energy / stress_strain (.in)
│   ├── structures/                   ← S1..S5, cấu hình hóa học độc lập (sinh bởi gen_seed_structures.sh)
│   ├── library.meam, AlHfNbTaTiZr.meam
│   └── run_verified_np14.sh          ← ĐÃ THAY THẾ bởi scripts/run_uvns.sh, giữ để tái lập lịch sử
├── scripts/
│   ├── run_uvns.sh                   ← launcher chính, tham số hóa đầy đủ (DATAFILE/PHASE/AMP/FREQ/...)
│   ├── run_pilot.sh                  ← pilot 6 case (2 tần số × 3 biên độ, mục 6.1)
│   ├── run_matrix_vibration.sh       ← ma trận chính C0-C3 × 5 seed (mục 7) — kế hoạch hiện hành
│   ├── run_matrix.sh                 ← ĐÃ THAY THẾ, ma trận Al×T×depth của kế hoạch cũ
│   ├── run_validation_suite.sh       ← chạy toàn bộ bộ kiểm định thế + gom báo cáo
│   ├── gen_seed_structures.sh        ← sinh S1..S5
│   └── check_env.py
├── analysis/
│   ├── logparse.py                   ← parser log/dump dùng chung (thuần numpy, không kéo OVITO)
│   ├── metrics.py                    ← lực, contact duty cycle D_c, F_t,contact (mục 8)
│   ├── ovito_pipeline.py             ← atomic strain/D²min/participation ratio (mục 9), DXA (mục 10)
│   ├── collect_results.py            ← gom 1 dòng/run → outputs/results.csv
│   ├── stats_seeds.py                ← paired-seed, bootstrap CI 95%, Cohen's d (mục 13)
│   ├── figutils.py, paperstyle.py    ← helper vẽ hình chuẩn tạp chí
│   ├── fig01_force.py … fig04_dislocation_energy.py  ← 4 hình chính (mục 14)
│   ├── check_bcc_fraction.py         ← kiểm tỷ lệ BCC trước khi tin DXA (mục 10.5)
│   ├── validate_potential.py         ← gom PASS/FAIL vào từng thư mục outputs/validation_*/
│   └── plot_uvns_progress.py         ← hình QA/theo dõi tiến độ 1 run (KHÔNG phải 1 trong 4 hình chính)
├── reference/                        ← dữ liệu run production nén lại (156 KB)
├── docs/
│   ├── REVIEW_va_DE_XUAT_SUA_*.md    ← ★ rà soát đầy đủ + toàn bộ lịch sử sửa lỗi (đọc trước)
│   ├── INSTALL_WINDOWS_WSL2.md       ← ★ cài đặt trên Windows
│   ├── TECH_STACK.md
│   └── paper_plan/                   ← kế hoạch bài báo CŨ (Al×T×depth) — lịch sử, không dùng nữa
├── outputs/                          ← kết quả chạy (ĐÃ GITIGNORE)
└── archive/                          ← script/file cũ, giữ để truy vết
```

## Tham số mô phỏng

`scripts/run_uvns.sh` nhận tham số qua biến môi trường:

```bash
A0=<a0_700K> TEMP=700 AMP=0 DEPTH=20 VS=0.5 VDIR=2 DATAFILE=structures/S3.lmp NP=14 scripts/run_uvns.sh
```

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `NP` | số nhân | số tiến trình MPI |
| `DATAFILE` | cấu trúc mặc định | file `.lmp`, tương đối so với `simulation/` — vd `structures/S3.lmp` |
| `TEMP` | `300` | nhiệt độ (K) — 100 / 300 / 700 |
| `A0` | không có | hằng số mạng BCC đã kiểm định (Å); phải khớp `a0=` trong header DATAFILE |
| `DEPTH` | `15` | độ sâu cào danh nghĩa h₀ (Å) |
| `VS` | `0.3` | tốc độ cào (Å/ps) |
| `AMP` | `2.0` | biên độ rung (Å); **`0` = không rung (C0)** |
| `FREQ` | `0.05` | tần số rung (1/ps); C0 dùng `AMP=0` nên analysis tự coi frequency hiệu dụng = 0 |
| `VDIR` | `1` | hướng rung: `1`=X dọc, `2`=Y ngang, `3`=Z pháp tuyến |
| `PHASE` | `0.0` | lệch pha rung ban đầu φ (rad) |
| `SEED` | `482748` | seed vận tốc |
| `DUMP_EVERY` | `2500` | khoảng cách dump nguyên tử (steps); smoke mặc định 100 |
| `SMOKE` | `0` | `1` = chạy rất ngắn để kiểm cú pháp; output không có giá trị vật lý |

Chuyển động rung dùng displacement liên tục tại đầu pha: $q(t)=A[\sin(2\pi f t+\varphi)-\sin\varphi]$; rung X có $x(t)=v_st+q(t)$. Tỷ số **Π_v = 2πfA/v_s** là tỷ số vận tốc, không tự nó chứng minh tách tiếp xúc; trạng thái C1–C3 phải phân loại từ $D_c$ đo được.

## Dữ liệu tham chiếu

`reference/production_np14_20260803_201350/` chứa bản nén của run production ngày 2026-08-03 (dùng input v1 **có lỗi**) làm mốc so sánh trước/sau khi sửa. Toàn bộ dump/restart thật (~8 GB/run) **không** được commit — xem `.gitignore`.

## Việc cần làm

- [ ] Chạy `TEMP=<T> scripts/run_validation_suite.sh` **thật** (không SMOKE) cho từng nhiệt độ production để lấy a₀(T); truyền đúng giá trị qua `A0=` khi sinh cấu trúc/chạy UVNS (launcher chặn production nếu thiếu)
- [ ] Chạy `scripts/run_pilot.sh` thật, phân tích D_c để chốt tham số C0–C3
- [ ] Chạy `scripts/run_matrix_vibration.sh` thật trên máy đủ mạnh (20 run, ~vài ngày)
- [ ] `ConstructSurfaceModifier` cho thể tích rãnh thật (cần cho specific scratching energy u_s)
- [ ] Hoàn thiện panel còn thiếu trong 4 hình chính sau khi có dữ liệu ma trận thật

## Giấy phép & trích dẫn

Chưa chọn giấy phép. `simulation/library.meam` ghi nguồn Huang et al., *Materials & Design* 2021, 202, 109560 (doi:10.1016/j.matdes.2021.109560), nhưng provenance/calibration của toàn bộ cross-term mở rộng Al–Hf–Nb–Ta–Ti–Zr trong `AlHfNbTaTiZr.meam` vẫn phải xác minh trước khi công bố. Tham số LJ C–kim loại lấy từ UFF (Rappé et al., *J. Am. Chem. Soc.* 1992, 114, 10024–10039).
