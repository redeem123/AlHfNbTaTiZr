# Rà soát dự án AlHfNbTaTiZr UVNS MD — và đề xuất sửa

Ngày: 2026-08-05 · Phạm vi: toàn bộ thư mục `AlHfNbTaTiZr_UVNS_MD`
Trạng thái: chưa chạy lại được gì (sandbox không lên), toàn bộ nhận định dưới đây rút từ đọc code + log + figure.

---

## 0. Tóm tắt: cái gì đang có

| Thành phần | File | Trạng thái |
|---|---|---|
| Sinh cấu trúc | `simulation/build_structure.py` | Chạy được. BCC ngẫu nhiên đẳng nguyên tử, a0=3.32, 65×42×36, 196.560 nguyên tử |
| Thế nguyên tử | `simulation/{library,AlHfNbTaTiZr}.meam` | 2NN-MEAM đầy đủ 6 nguyên tố + cross-terms. **Không có nguồn trích dẫn** |
| Input LAMMPS | `simulation/Scratch.AlHfNbTaTiZr.UVNS.in` | Chạy được nhưng có lỗi vật lý nghiêm trọng (mục 1) |
| Launcher | `simulation/run_verified_np14.sh` | OK, np=14, path tuyệt đối cứng |
| Run production | `outputs/production_np14_20260803_201350` | Đang/đã chạy tới step 165000. ~8 GB dump |
| ~20 run debug | `outputs/debug_*`, `preflight_*`, `run_np14_test*` | Rác, nên dọn |
| Plot chính | `analysis/plot_uvns_progress.py` | Chạy được, hình xấu + có bug (mục 2) |
| Plot cũ | `docs/plot_*.py` (3 file) | Chết/lạc hậu, path cứng, palette khác nhau |
| Kế hoạch bài báo | `research_paper_plan.pdf` | Tốt, nhưng setup hiện tại **không** chạy được kế hoạch này (mục 3) |

---

## 1. LỖI VẬT LÝ / LOGIC MÔ PHỎNG

Xếp theo mức nghiêm trọng.

### 1.1. 🔴 CHÍ MẠNG — Dao được tạo *xuyên vào trong* phôi

```
region tool_region sphere 240.0 75.0 129.52 30.0
create_atoms 7 region tool_region
delete_atoms overlap 1.0 all all      # → "Deleted 6 atoms"
```

- Phôi: x ∈ [0, 215.8], z ∈ [0, 119.52]. Cầu dao: x ∈ [210, 270], z ∈ [99.52, 159.52].
- Phần giao nhau (x 210–215.8, z 99.5–119.5) chứa **nguyên tử kim loại nằm bên trong quả cầu carbon**.
- `delete_atoms overlap 1.0` chỉ xóa cặp gần hơn 1 Å → xóa được **6 nguyên tử**. Hàng nghìn cặp C–kim loại còn lại ở khoảng cách 1–2 Å, trong khi σ(LJ) = 1.87–2.2 Å.
- Hậu quả trong log: `Force max component initial = 2491.756`, `c_tool_force[1] = 4000 eV/Å` ở step 0 → chính là **đỉnh 6400 nN ở t=0 trong panel (c)**.
- Rồi `minimize` chạy 10.000 vòng (2,1 giờ CPU!) để "gỡ" cái chồng lấn đó → **phôi bị biến dạng dẻo sẵn trước khi mô phỏng bắt đầu**. Toàn bộ trạng thái ban đầu hỏng.

**Sửa:** tạo dao **phía trên mặt tự do**, không chạm phôi, rồi *ấn xuống* bằng một pha indentation riêng.

```
variable z_surf   equal 119.52
variable R_tool   equal 30.0
variable gap      equal 3.0            # khe hở an toàn > cutoff LJ
region  tool_region sphere ${x0} ${y0} $(v_z_surf+v_R_tool+v_gap) ${R_tool} units box
create_atoms 7 region tool_region
# KHÔNG cần delete_atoms nữa
```

### 1.2. 🔴 Hình học cào sai vị trí — cào vào *cạnh* mẫu, không phải mặt trên

Tâm dao x=240, mặt tự do của phôi kết thúc ở x=215.8. Dao đi theo −x với ⟨v⟩ = 0,3 Å/ps, sau 150 ps chỉ đi được **45 Å**. Toàn bộ rãnh nằm trong dải x = 175–216 — tức **sát mép tự do**. Đó chính là vùng đỏ khổng lồ, bão hòa ở panel (b): dao đang **bẻ vỡ góc mẫu**, không phải cày rãnh.

**Sửa:**
- Đặt dao ở giữa mặt trên: `x0 = 60`, `y0 = Ly/2`.
- Cào theo **+x** một quãng ≥ 120 Å (≥ 4× đường kính tiếp xúc) để có đoạn steady-state để lấy trung bình lực.
- Chừa ≥ 40 Å không dùng ở hai đầu (đoạn run-in và run-out).
- Với `v = 0.3 Å/ps` → cần 400 ps. Nếu quá đắt, xem mục 4 (thu nhỏ mô hình).

### 1.3. 🔴 Nhiệt độ báo cáo là vô nghĩa

```
compute T_all all temp
thermo_modify temp T_all
```

`T_all` gộp cả 16.632 nguyên tử bị `setforce 0` **và** 19.916 nguyên tử dao (đứng yên) → DOF bị tính dư ~36.500×3. Đó là lý do log ghi `Temp = 249 K` trong khi `c_T_dynamic = 300 K`. Panel (e) đang vẽ đúng hai đường sai này.

**Sửa:**
```
compute T_mob mobile temp
compute_modify T_mob dynamic/dof yes
thermo_modify temp T_mob
```
và trong hình chỉ vẽ `T_mob` (+ nếu muốn, nhiệt độ cục bộ vùng tiếp xúc bằng `compute chunk/atom` + `compute temp/chunk`).

### 1.4. 🔴 Thermostat đặt sai chỗ → mẫu nóng lên không kiểm soát

```
region r_thermo block 18.0 30.0 INF INF 18.0 201.0    # 1 phiến mỏng ở x = 18–30
```
Vùng cào ở x ≈ 175–216. Nhiệt sinh ra phải khuếch tán **~180 Å** mới tới được thermostat. Panel (e) cho thấy T tăng đơn điệu 275 → 350 K và chưa có dấu hiệu dừng. Sai số này lan vào mọi đại lượng (lực, mật độ lệch mạng, chuyển pha).

**Sửa** — dùng sơ đồ 3 lớp chuẩn của nanoscratch MD:
```
# lớp 1: fixed  (2 lớp mạng ở đáy + 2 mặt bên ⟂ y? không, y tuần hoàn)
# lớp 2: thermostat = VỎ bao quanh, dày ~2·a0, ở đáy + 2 đầu x, TRỪ mặt trên tự do
# lớp 3: Newtonian (NVE) = phần còn lại
region r_therm_bot  block INF INF INF INF ${zf} $(v_zf+2*v_a0) units box
region r_therm_xlo  block ${xf} $(v_xf+2*v_a0) INF INF INF INF units box
region r_therm_xhi  block $(v_xhi-2*v_a0) ${xhi} INF INF INF INF units box
region r_therm      union 3 r_therm_bot r_therm_xlo r_therm_xhi
group  therm region r_therm
group  therm subtract therm fixed
group  newton subtract work fixed therm

fix nve_all  newton nve
fix nve_th   therm  nve
fix lang_th  therm  langevin 300.0 300.0 0.1 ${seed} zero yes
```
Langevin trên vỏ + NVE ở lõi tốt hơn `fix nvt` trên vỏ (Nosé–Hoover trên nhóm nhỏ dễ gây "flying ice cube"/ringing).

### 1.5. 🟠 `run ... every 1` — cách điều khiển dao sai kỹ thuật

```
run 150000 every 1 "velocity tool set v_tool_vx 0.0 0.0 sum no units box"
```
Hậu quả quan sát được:
- Log bị chèn header thermo + "Loop time" **150.000 lần** → file log khổng lồ, không parse nổi.
- `diagnostics.dat` bị **lặp đôi mọi dòng** (đã kiểm chứng: step 52000 xuất hiện 2 lần) → mọi thống kê trên file này bị sai trọng số.
- Vận tốc được *gán* mỗi bước rồi `fix nve` tích phân → quỹ đạo thực tế là tích phân Euler bậc thấp của v(t), **không khớp chính xác** x(t) = x₀ + vt + A·sin(2πft).

**Sửa:** dùng `fix move variable`, chạy 1 lần duy nhất, quỹ đạo giải tích chính xác:
```
variable t0 equal 0.0
variable dx equal v_vs*(time-v_t0)+v_A*sin(2*PI*v_f*(time-v_t0))
variable vx equal v_vs+2*PI*v_f*v_A*cos(2*PI*v_f*(time-v_t0))
fix tool_move tool move variable v_dx NULL NULL v_vx NULL NULL
run ${nscratch}                     # KHÔNG có 'every'
```
Đo lực vẫn dùng `fix tool_raw tool store/force` (khai báo **trước** `fix tool_move`) + `compute reduce sum`.
Lợi ích phụ: đổi hướng rung X/Y/Z (Hình 1 & 6 của kế hoạch) chỉ là đổi 3 tham số của cùng một `fix move`.

### 1.6. 🟠 Biên độ rung > vận tốc cào → dao **tách khỏi** phôi mỗi chu kỳ

2πfA = 2π·0,05·2 = **0,628 Å/ps** > |v| = 0,3 Å/ps.
Kiểm chứng trong `diagnostics.dat`: `target_vx(t=0) = +0.328` — dao chạy **ngược** chiều cào.

Đây là chế độ "separation-type UVNS", **hợp lệ và thú vị** (đó chính là cơ chế giảm ma sát), nhưng:
- Phải khai báo rõ tỷ số **HSR = 2πfA/v = 2,09** trong bài báo.
- Nên khảo sát cả HSR < 1 (dao không tách) để có so sánh. Kế hoạch đang chọn v = 0,1 và 0,5 Å/ps → HSR = 6,3 và 1,26, **đều > 1**. Nên thêm một mức A hoặc f cho HSR < 1.

### 1.7. 🟠 Hằng số mạng a0 = 3.32 Å chưa được kiểm định

Log: sau minimize, `Press ≈ 10.000 bar = 1 GPa`; sau 30 ps NVT vẫn ~5.000 bar. Với hộp cố định, áp suất dư 0,5–1 GPa nghĩa là **a0 lệch khỏi giá trị cân bằng của thế MEAM này**.

**Sửa:** trước khi tạo mặt tự do, chạy một job riêng:
```
boundary p p p
fix npt all npt temp 300 300 0.1 iso 0.0 0.0 1.0
run 50000
```
→ lấy a0(300 K), rồi mới build lại `build_structure.py` với a0 đó. Đồng thời xuất C11/C12/C44 (`compute born/matrix` hoặc phương pháp biến dạng hữu hạn) để **kiểm định thế** — reviewer Q1 chắc chắn hỏi.

### 1.8. 🟠 Tham số LJ C–kim loại là "bịa"

```
pair_coeff 4 7 lj/cut 0.0410 1.865 6.0     # Ta–C : σ = 1.865 Å
```
r_min = 2^(1/6)·σ = 2,09 Å. Bán kính kim loại Ta ~1,46 Å + C ~0,70 Å ≈ 2,16 Å → σ nên vào khoảng **2,4–2,9 Å**, không phải 1,87. Với σ quá nhỏ, dao "sắc" giả tạo, dễ đâm xuyên và ma sát bị đánh giá thấp.

**Sửa (chọn 1):**
1. **Morse** đã được dùng rộng rãi cho tiếp xúc kim cương–kim loại trong nanoscratch MD; lấy bộ tham số từ literature và **trích dẫn**.
2. **Lorentz–Berthelot** từ bộ LJ công bố (UFF hoặc Girifalco) cho C và cho từng kim loại — có thể tái lập được, dễ bảo vệ.
3. **Dao cứng thuần đẩy** (`fix indent` style sphere) — tránh hoàn toàn vấn đề tham số, nhưng mất khả năng mô tả dính/chip adhesion.

Dù chọn cách nào: **phải có bảng tham số + nguồn** trong bài báo.

### 1.9. 🟡 Minimization lãng phí

`Stopping criterion = max iterations`, `Iterations = 10000`, `Loop time = 7580 s`. Tức 2,1 giờ CPU mà **không hội tụ**, chỉ để gỡ chồng lấn ở mục 1.1. Sau khi sửa 1.1, `minimize 1e-10 1e-8 5000 20000` sẽ hội tụ trong vài trăm vòng.

### 1.10. 🟡 Các điểm nhỏ

| Vấn đề | Sửa |
|---|---|
| `velocity dynamic create 300.0` rồi NVT 300 K | Tạo ở **600 K** (equipartition sẽ hạ còn ~300) hoặc equilibrate lâu hơn — log cho thấy T tụt xuống 137 K ngay sau khi bắt đầu |
| `group fixed_side` chỉ ở **x thấp**, không đối xứng | Cố định cả hai đầu x, hoặc chỉ đáy nếu x tuần hoàn |
| Không có thế đối chứng **U=0** (không rung) | Kế hoạch bắt buộc so sánh U=0/U=1. Thêm biến `-var A 0.0` |
| Dump mỗi 500 bước, 11 cột, 216k nguyên tử | ≈ **8 GB/run** × 54 run = 430 GB. Xem mục 4 |
| `outputs/` chứa ~20 thư mục debug | Xóa/gộp vào `archive/` |
| Path tuyệt đối cứng trong `run_*.sh` và `docs/plot_*.py` | Dùng `$(dirname $0)` / `Path(__file__)` |
| Không có `git`, không có README, không có ghi chú version | Khởi tạo repo + `PROVENANCE.md` cho thế MEAM |

---

## 2. LỖI ĐỒ THỊ (`analysis/plot_uvns_progress.py`)

Yêu cầu: đẹp như hình trong các paper Cu/Ta nanoscratch. Hiện tại còn xa. Chia thành **bug** (sai) và **thẩm mỹ** (xấu).

### 2.A. Bug — sai số liệu

| # | Bug | Vị trí | Sửa |
|---|---|---|---|
| B1 | **Trục thời gian sai**. `parse_log` nuốt cả 10.000 dòng thermo của **minimization** (Time = step×0.001 = 0→10 ps, không phải thời gian vật lý) rồi cộng dồn offset. Kết quả: hình ghi "t = 205 ps" trong khi MD thật chỉ có 30 + 135 = **165 ps** | `parse_log`, L104–130 | Parse theo **section**: bỏ block minimize, gán `phase ∈ {equil, scratch, unload}`, thời gian mỗi phase tính lại từ 0 |
| B2 | Hệ quả của B1: panel (d) đường "configured V_x" (tím) **lệch hẳn** khỏi "diagnostic target" (đen) — thấy rõ trong hình, tím chỉ xuất hiện ở 165–205 ps | panel (d) | Sửa B1 là hết |
| B3 | `diagnostics.dat` **lặp đôi mọi dòng** (do `run every 1`) → mọi trung bình bị sai | `parse_diagnostics` | `np.unique(arr[:,0], return_index=True)` để dedupe theo step; và sửa mục 1.5 ở gốc |
| B4 | Đường "diamond center path" **hardcode** `np.linspace(220.5, 195.0, 300)` — bịa, không phải quỹ đạo thật | `render_surface_heatmap` L333 | Lấy `tool_x` từ `diagnostics.dat` |
| B5 | Kích thước hộp **hardcode** `x_edges = linspace(0, 220.8, 112)`, `y_edges = (0, 139.5, 71)`. Hộp thật là **215.8 × 139.44** | L299–300 | Đọc `ITEM: BOX BOUNDS` từ dump |
| B6 | `NRELAX = 30000`, `DEFAULT_LOG = .../production_np14_20260803_201350/` hardcode | L50–56 | Đọc từ log (`run <N>`) / truyền qua CLI |
| B7 | `r"$x$ (\AA)"` — không bật usetex → **in ra chữ "\AA"** literal. Thấy rõ trên trục hình (b) | L326–327, L330 | Dùng `"x (Å)"` (font có Å) hoặc `r"$x$ ($\mathrm{\AA}$)"` |
| B8 | `"...(\AA)\nred = ..."` trong **raw-string / escaped `\\n`** → in ra literal `\n`. Thấy trên colorbar và text box hình (b) | L330, L342 | Dùng xuống dòng thật `"\n"` (không escape) |
| B9 | Bản đồ độ cao: chỉ lấy `max(z)` mỗi bin, **không lọc** nguyên tử văng/bay hơi → nhiễu muối tiêu khắp panel (b) | `_surface_grid` | Lọc `z > z_surf − 20`, yêu cầu ≥3 nguyên tử/bin, median filter 3×3, mask bin rỗng |
| B10 | Thang màu clip cứng ±10 Å → **cả vùng cào bão hòa đỏ đậm**, mất hết thông tin hình dạng rãnh | L314–316 | Tách 2 map: (i) độ sâu rãnh (chỉ giá trị âm, 0→d_max), (ii) pile-up (chỉ dương). Hoặc dùng thang phi tuyến + ghi rõ giá trị cực trị |
| B11 | Panel (c): đỉnh 6400 nN ở t=0 (artifact mục 1.1) **đè bẹp** toàn bộ tín hiệu thật | panel (c) | Sửa 1.1; đồng thời chỉ vẽ pha scratch, autoscale theo pha đó |
| B12 | Panel (e) vẽ `Temp` và `c_T_work` — cả hai đều sai DOF (mục 1.3) | panel (e) | Vẽ `c_T_mob` |
| B13 | Panel (f) trục −1190…−1210 **keV** — 4 chữ số vô nghĩa, không đọc được | panel (f) | Vẽ **ΔE_pot / nguyên tử (meV/atom)** so với t=0 |
| B14 | `col()` fallback `np.nan` im lặng → nếu đổi tên cột, hình vẽ ra **đường trống** mà không báo lỗi | L133–137 | `raise KeyError` |

### 2.B. Thẩm mỹ — làm sao giống paper Cu/Ta

**Lỗi kiến trúc lớn nhất:** panel (b) được vẽ thành **một figure matplotlib riêng → lưu PNG → `imshow` nhét vào figure khác**. Vì thế nó có title lồng trong title, font tí xíu, tỷ lệ méo, viền trắng thừa. Đây là lý do chính khiến hình trông "nghiệp dư".

> **Quy tắc:** chỉ ảnh **OVITO/Tachyon** mới được nhét vào bằng `imshow`. Mọi thứ matplotlib phải là **axes gốc** trong cùng một figure.

**Checklist làm hình chuẩn Q1:**

*Bố cục*
- 1 hình = 1 thông điệp. Kế hoạch đã có 8 hình — **bỏ hẳn cái "single publication figure" gộp 6 panel**, tách theo Hình 1–8.
- Chiều rộng cố định: **3,5 in** (1 cột) hoặc **7,2 in** (2 cột). Không bao giờ `figsize=(14,10)`.
- Nhãn panel **(a) (b) (c)** in đậm, đặt **ngoài** góc trên-trái của axes (`ax.text(-0.12, 1.05, ...)`, `transform=ax.transAxes`), không dùng `set_title("(c) Tool forces")`.
- Bỏ hết `suptitle`. Bài báo không có title trong hình — nội dung đó thuộc về caption.
- `constrained_layout=True` thay cho `tight_layout` + `hspace/wspace` chỉnh tay.

*Typography*
- Arial/Helvetica **7–8 pt** cho tick, **8–9 pt** cho nhãn trục. Không đổi cỡ font giữa các panel (hiện có 6.5, 6.8, 7.2, 7.5, 8, 9, 10, 15 pt — loạn).
- Ký hiệu toán bằng mathtext nhất quán: `$F_{\mathrm{n}}$`, `$\mu_{\mathrm{app}}$`.
- Xuất **PDF vector** (+ TIFF 600 dpi nếu tạp chí đòi), không PNG 300 dpi.

*Đường và màu*
- Dữ liệu lực/nhiệt độ: vẽ **raw ở alpha 0,25** + **Savitzky–Golay làm mượt ở lw 1,4** đè lên. Đây là chuẩn de-facto của mọi hình lực nanoscratch.
- Tô nền phân pha: `axvspan` cho indent / scratch / unload, màu xám rất nhạt, có nhãn.
- Bảng màu: tối đa 3–4 màu/panel, mù màu-an toàn (`#0173B2 #DE8F05 #029E73 #CC78BC`). Bỏ palette 6 màu neon hiện tại của atom types trong panel (a).
- Legend: `frameon=False`, đặt ngoài hoặc trong vùng trống, không đè dữ liệu.

*Panel nguyên tử (OVITO)*
- **Không** tô theo `ParticleType` cho panel toàn khối — nhìn như confetti, zero thông tin (đúng như panel (a) hiện tại).
- Dùng, theo đúng thứ tự ưu tiên của paper nanoscratch:
  1. **CNA** — BCC xanh dương, FCC xanh lá, HCP đỏ, Other trắng; **ẩn BCC** để lộ khuyết tật.
  2. **DXA** (`DislocationAnalysisModifier`, input structure = BCC) — xuất đường lệch mạng, tô theo vector Burgers ½⟨111⟩ / ⟨100⟩; **ρ_dislocation = total_line_length / V** chính là đại lượng Y trong kế hoạch.
  3. **Mặt cắt ngang** (`SliceModifier`, normal (1,0,0), width ~10 Å) tô theo **von Mises atomic strain** — đây là panel bắt buộc cho "4 giai đoạn chuyển đổi cơ chế" (Hình 5).
  4. **Surface mesh** (`ConstructSurfaceModifier`, alpha-shape, probe 3,5 Å) để lấy `A_groove`, `V_pile-up` **định lượng** thay vì ước lượng từ height map.
- Camera **orthographic** cho mặt cắt, **perspective** cho tổng thể. Cố định `camera_pos`/`fov` giữa các frame để so sánh được.
- Tachyon: `shadows = True`, `ambient_occlusion_samples ≥ 30`, `antialiasing_samples ≥ 12`. Hiện đang tắt shadow và để 12/6 → ảnh phẳng, thiếu chiều sâu.
- **Crop viền trắng** sau render (`PIL.Image.getbbox()` trên inverse) trước khi `imshow`, và `ax.set_anchor('C')`. Panel (a) hiện phí ~60 % diện tích cho khoảng trắng.
- Thêm **scale bar** (thanh + "5 nm") và **mũi tên chỉ chiều cào** vào mọi panel nguyên tử.

*Bản đồ bề mặt (panel b làm lại)*
- Bin 2 Å (≈ a0/1,7), median filter 3×3.
- Chỉ vẽ **vùng đã cào ± 40 Å**, không vẽ cả tấm — 80 % panel (b) hiện tại là nhiễu nhiệt của vùng chưa hề bị chạm.
- Kèm **profile mặt cắt**: 1 panel phụ vẽ z(y) tại 3–5 vị trí x, chú thích d_max, h_pileup, w_groove.
- `aspect='equal'`, colorbar **ngang, nằm trong panel**, nhãn `Δz (Å)`.

---

## 3. KHOẢNG CÁCH GIỮA SETUP HIỆN TẠI VÀ KẾ HOẠCH BÀI BÁO

`research_paper_plan.pdf` yêu cầu 5 yếu tố (c_Al, T, F_N, v, D) và ≥54 đường cào giai đoạn 1. Setup hiện tại **không có** các thứ sau:

| Kế hoạch yêu cầu | Hiện có | Cần làm |
|---|---|---|
| x = 0 / 0,5 / 1,0 Al | Chỉ x = 1,0 (đẳng nguyên tử) | Tham số hóa `build_structure.py` theo `x`; kiểm tra thế MEAM có đủ cross-terms cho HfNbTaTiZr không (có) |
| T = 100 / 300 / 700 K | Chỉ 300 K | Thêm `-var T` |
| **Điều khiển tải F_N** (3 mức) | Điều khiển **độ sâu** (dao giữ z cố định) | Hai lựa chọn: (a) chuyển sang điều khiển tải bằng `fix aveforce` hoặc lò xo `fix spring` theo z; (b) **giữ điều khiển độ sâu** (chuẩn hơn cho nanoscratch MD) và **báo cáo F_N đo được** — khuyến nghị (b), chỉ cần sửa lại wording kế hoạch |
| v = 0,1 và 0,5 Å/ps | 0,3 Å/ps | `-var vs` |
| Hướng rung X / Y / Z | Chỉ X | Với `fix move variable` (mục 1.5): thêm `v_dy`, `v_dz` — ~5 dòng |
| U = 0 (không rung) | Không có | `-var A 0.0` |
| 3 lần lặp (seed khác nhau) | 1 seed cứng `482748` | `-var seed` |
| ρ_dislocation, A_groove, V_pile-up | Chưa tính | Pipeline OVITO: DXA + ConstructSurface (mục 2.B) |
| ANOVA / D-optimal | Chưa có | Script Python: gom scalar mỗi run → 1 CSV → `statsmodels.formula.api.ols` |
| XRD, hardness, modulus (Hình 2) | Chưa có | Job riêng: nanoindentation + tensile/elastic constants |

---

## 4. NGÂN SÁCH TÍNH TOÁN — vấn đề lớn nhất chưa ai nói

Số liệu thật từ log:
- 216.470 nguyên tử, 14 MPI ranks
- Equilibration: 4713 s / 30.000 bước = **0,157 s/bước**
- 1 run đầy đủ (10k min + 30k relax + 150k scratch + 15k unload) ≈ **8,5 giờ**
- Dump: 400 file × 216k nguyên tử × 11 cột ≈ **8 GB/run**

Kế hoạch cần ≥54 run giai đoạn 1 + 24–36 run giai đoạn 2 → **~28 ngày CPU liên tục và ~650 GB đĩa**. Không khả thi trên 1 máy.

**Đề xuất cắt giảm (giữ nguyên tính hợp lệ vật lý):**

| Biện pháp | Tiết kiệm | Rủi ro |
|---|---|---|
| Thu nhỏ phôi: 200 × 80 × 70 Å ≈ **60k nguyên tử** (đủ ≥5× bán kính dao mọi hướng) | **3,6×** | Thấp — kiểm tra hội tụ kích thước bằng 1 run đối chứng |
| Giảm R_tool 30 → **20 Å** | Cho phép hộp nhỏ hơn nữa | Thấp, phổ biến trong literature |
| Bỏ minimize 10k vòng (sau khi sửa 1.1) | 2,1 h/run | Không |
| Dump mỗi **2500** bước, chỉ `id type x y z` | **11× dung lượng** (8 GB → 0,7 GB) | Không — v,f lấy từ thermo/diagnostics |
| Scratch 300 ps thay vì "càng dài càng tốt"; lấy steady-state ở 100–300 ps | — | Không |
| Giai đoạn 1 rút từ 54 → **18 run** (3 Al × 2 U × 3 F_N, 1 seed), chỉ lặp 3 seed cho 3 điểm then chốt | **3×** | Chấp nhận được nếu báo cáo rõ |

Tổng: từ ~28 ngày xuống **~2–3 ngày**. Đó mới là dự án chạy được.

---

## 5. THỨ TỰ VIỆC CẦN LÀM

**Tuần 1 — sửa nền móng (không sửa cái này thì mọi kết quả đều bỏ)**
1. Job NPT bulk → lấy a0(300 K); xuất C11/C12/C44 → so với DFT/thực nghiệm. Ghi vào `docs/POTENTIAL_VALIDATION.md`.
2. Chốt tham số tương tác C–kim loại + **nguồn trích dẫn** (mục 1.8).
3. Viết lại input (mục 1.1, 1.2, 1.4, 1.5) — bản nháp: `simulation/Scratch.UVNS.v2.in`.
4. Thu nhỏ mô hình + tham số hóa (`x`, `T`, `depth`, `vs`, `A`, `f`, `dir`, `seed`).
5. Chạy **1 run kiểm tra ngắn** (20 ps): kiểm T ổn định ở 300 K, F_z không có spike ở t=0, dao đi đúng x(t).

**Tuần 2 — pipeline phân tích**
6. Parser log/dump theo phase (sửa B1–B6, B14).
7. Pipeline OVITO: CNA + DXA + AtomicStrain + ConstructSurface → xuất **CSV 1 dòng/run** (F_T, F_N, μ, d_max, A_groove, V_pileup, ρ_disloc, N_HCP, N_amorphous).
8. Module style `analysis/paperstyle.py` + 8 script `fig01.py … fig08.py`.

**Tuần 3+ — sản xuất**
9. Chạy ma trận rút gọn (mục 4).
10. ANOVA / interaction plots.
11. Dựng hình theo roadmap.

---

## 6. FILE ĐÍNH KÈM

- `simulation/Scratch.UVNS.v2.in` — bản nháp input đã sửa mục 1.1–1.5, tham số hóa đầy đủ. **Chưa chạy thử** (sandbox không lên) — cần chạy 1 lần với `nscratch 2000` để kiểm cú pháp trước.
- `analysis/paperstyle.py` — style matplotlib + helper nhãn panel / scale bar / làm mượt, dùng chung cho cả 8 hình.

---

## 7. DỌN DẸP

Có thể xóa an toàn (chỉ là run debug 1 bước, không có giá trị khoa học):
```
outputs/debug_*                     (10 thư mục)
outputs/preflight_20260803{,_v2,_v3,_np14}
outputs/run_np14_test{,2}_*
outputs/relax.*.dump                (dump lạc ở gốc outputs/)
outputs/indent_UVNS.*.dat           (dump lạc ở gốc outputs/)
docs/plot_latest_equilibration.py
docs/plot_lammps_progress_repo_style.py
docs/plot_3d_latest_uvns.py         (3 file này path cứng, trỏ run đã chết, palette mâu thuẫn với analysis/)
```
Giữ: `outputs/production_np14_20260803_201350/` (làm reference so sánh trước/sau khi sửa), `archive/root-copies/`.

Nên `git init` + `.gitignore` cho `outputs/**/*.dump`, `outputs/**/*.dat`, `restart_*`.
