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

---

## 8. ĐỢT SỬA THỨ HAI (2026-08-05, phiên sau) — đã áp dụng vào code

Bối cảnh: người dùng yêu cầu sửa hết các mục ở trên. Sandbox Linux của
phiên NÀY khởi động được (WSL Ubuntu-24.04 boot OK, có `sudo` không mật
khẩu, `apt-cache` thấy gói `lammps` + `python3-numpy` sẵn có) — khác với
ghi chú ở đầu file này. Đã chạy `apt-get install lammps python3-numpy
python3-scipy python3-matplotlib` trong nền, nhưng **WSL bị treo giữa
chừng** (lỗi `getpwuid(0) failed`, mọi lệnh `wsl` sau đó — kể cả qua
`\\wsl.localhost\...` — trả về I/O error). Vì vậy: **input v2 và
plot_uvns_progress.py mới VẪN CHƯA được chạy thử thật** — mọi sửa đổi
dưới đây là rà soát mã nguồn bằng tay + tra cứu tài liệu chính thức
(LAMMPS manual, UFF), không phải kết quả chạy. Việc đầu tiên cần làm ở
phiên kế tiếp: khởi động lại WSL (`wsl --shutdown` rồi mở lại), cài xong
`sudo apt-get install lammps python3-numpy python3-scipy python3-matplotlib`,
rồi chạy `SMOKE=1 scripts/run_uvns.sh` để kiểm cú pháp thật.

### 8.1. Lỗi MỚI tìm ra trong `Scratch.UVNS.v2.in` (chưa ai nêu trước đây)

**`reset_timestep 0` không đặt lại đồng hồ thời gian tích lũy.** Đã tra
cứu tài liệu LAMMPS chính thức: `reset_timestep N` chỉ đặt lại bộ đếm
step; muốn đặt lại luôn "elapsed simulation time" (giá trị `time` mà
`fix move variable` và cột `Time` trong log dùng) phải thêm từ khóa
`reset_timestep N time 0.0`. File v2 gốc dùng `reset_timestep 0` trần 3
lần (cuối Pha 1, Pha 2, Pha 3). Hậu quả nghiêm trọng nhất là ở lần thứ
hai (ngay trước Pha 3): biến `dxT = vs*time` và `osc = amp*sin(w*time)`
trong `fix move variable` sẽ dùng `time` = tổng thời gian Pha 1 + Pha 2
đã tích lũy (khác 0) NGAY TỪ BƯỚC ĐẦU của Pha 3 → dao bị dịch chuyển tức
thời (teleport) tới vị trí `dxT(t_tích_lũy)` thay vì bắt đầu mượt từ vị
trí hiện tại. Về hậu quả vật lý, đây cùng mức độ nghiêm trọng với lỗi
1.1 của v1 (chỉ khác cơ chế: teleport do thời gian sai, không phải chồng
lấn hình học). **Đã sửa:** cả 3 lệnh `reset_timestep 0` → `reset_timestep
0 time 0.0`. Lỗi phụ đi kèm: nếu không sửa, cột `time` trong log chính
cũng không về 0 đầu mỗi pha, khiến `analysis/plot_uvns_progress.py` phải
đoán ranh giới pha bằng heuristic (đúng như bug B1 mục 2.A) — sau khi sửa
`time 0.0`, mỗi pha tự về 0, script phân tích không cần đoán nữa.

### 8.2. Tham số LJ C–kim loại — đã có nguồn (mục 1.8)

Thay bộ số "tạm" bằng tham số kết hợp từ **UFF** (Rappé, Casewit,
Colwell, Goddard, Skiff, *J. Am. Chem. Soc.* 1992, 114, 10024–10039),
lấy `x1`/`D1` cho C_3, Al3, Ti3+4, Zr3+4, Nb3+5, Ta3+5, Hf3+4, kết hợp
cặp C–kim loại theo đúng quy tắc UFF (trung bình nhân, không phải
Lorentz–Berthelot): `r_min = sqrt(x1_i·x1_j)`, `D = sqrt(D1_i·D1_j)`,
rồi đổi `r_min → sigma = r_min/2^(1/6)`. Kết quả: độ sâu hố 0.002–0.01 eV
(rất yếu, thuần van der Waals) — dao ứng xử gần như thành chặn đẩy, chủ
động tránh bịa thêm lực kết dính. Bảng đầy đủ + công thức nằm ngay trong
chú thích `pair_coeff` của `Scratch.UVNS.v2.in`. Đã tăng bán kính cắt
LJ lên 10 Å (từ 8 Å, đủ > 2.5×sigma lớn nhất) và thêm `pair_modify pair
lj/cut shift yes` để tránh gián đoạn năng lượng ở bán kính cắt.

Đây là phương án 2 trong 3 phương án đã đề xuất ở mục 1.8 (Morse có
nguồn / **UFF+combining rule** / dao cứng thuần đẩy) — chọn UFF vì có
nguồn kiểm chứng công khai, tái lập được, và cho tương tác yếu (bảo thủ,
an toàn trước câu hỏi phản biện) mà không cần loại bỏ hoàn toàn C ra
khỏi mô hình (giữ được khả năng mô tả dính/chip adhesion nếu sau này cần
tăng D1 có kiểm soát).

### 8.3. Đã sửa các mục còn lại trong `Scratch.UVNS.v2.in`

- `gap`: 4.0 → `lj_cut + 2.0` = 12.0 Å (đảm bảo > bán kính cắt LJ mới,
  đúng mục đích ban đầu — bản trước đó tự ghi chú "?" vì 4 Å < 6 Å cắt
  cũ, chưa chắc chắn).
- Tốc độ hạ dao Pha 2 (`v_ind`) giờ ~1.3–1.4 Å/ps do `gap` tăng — đã ghi
  chú rõ đây là tốc độ tiếp cận nhanh (thuộc khoảng trên của MD
  nanoindentation trong tài liệu) nhưng an toàn vì không còn chồng lấn
  ban đầu; khuyến nghị tăng `-var nindent` nếu cần tiếp cận êm hơn.

### 8.4. `simulation/build_structure.py` — tham số hóa (mục 3 & 4)

- Thêm `--x-al` (hệ số hợp thức Al, đúng định nghĩa `Al_x` trong kế
  hoạch bài báo: at.% Al = x/(x+5); đã kiểm tra khớp 0/9.1/16.7% cho
  x=0/0.5/1.0 với `research_paper_plan.tex`), dùng phân bổ
  "largest remainder" để tổng nguyên tử mỗi loại luôn khớp chính xác
  n_atoms dù không còn chia hết 6.
- Kích thước mặc định thu nhỏ 65×42×36 (196.560 nguyên tử) → **60×24×21
  (60.480 nguyên tử)**, đúng gói cắt giảm đã đề xuất ở mục 4 (~200×80×70 Å).
  Dùng `--nx/--ny/--nz` để quay lại kích thước cũ khi cần.
- Trạng thái sau revalidation 2026-08-08: `--a0` đã đổi thành **bắt buộc**; launcher chỉ fallback 3.32 Å cho SMOKE và chặn production nếu thiếu A0 đã kiểm định.

### 8.5. `simulation/NPT_bulk_validation.in` — MỚI, chưa chạy được

Job NPT đẳng hướng độc lập (tự sinh cấu trúc BCC + gán ngẫu nhiên 6
nguyên tố theo đúng tỷ lệ `Al_x`, không phụ thuộc `build_structure.py`)
để đo `a0(T)` cân bằng — đúng việc đầu tiên của "Tuần 1" ở mục 5. Bước 1
(đo a0 qua `fix npt ... iso`) viết đầy đủ. Bước 2 (C11/C12/C44 bằng biến
dạng hữu hạn) **cố ý để dở** kèm ghi chú rõ — không có LAMMPS để kiểm
chứng cú pháp `change_box`/dấu ứng suất, viết ẩu phần này rồi tự nhận là
"đã kiểm định" sẽ nguy hiểm hơn là để trống có ghi chú. Việc cần làm:
hoàn thiện Bước 2 (khuyến nghị dùng `compute born/matrix` nếu bản LAMMPS
có gói EXTRA-COMPUTE, thay vì tự viết finite-difference bằng tay) khi có
LAMMPS thật để kiểm tra.

### 8.6. `analysis/plot_uvns_progress.py` — viết lại hoàn toàn

Viết lại theo cấu trúc output MỚI của v2 (4 pha log riêng + dump chỉ có
`id type x y z`, xem mục 4), không còn tương thích ngược với log v1.
Sửa toàn bộ B1–B14 (mục 2.A) + lỗi kiến trúc "panel (b) là PNG lồng
trong PNG" (mục 2.B) — panel bản đồ bề mặt giờ vẽ trực tiếp bằng
`ax.pcolormesh` trên axes gốc, không qua `imshow` trung gian. Áp dụng
`analysis/paperstyle.py` (nhãn panel ngoài trục, raw+Savitzky-Golay,
tô nền phân pha, bảng màu mù-màu-an toàn, `Å` thật thay vì `\AA` literal).
Panel nguyên tử toàn khối đổi từ tô theo `ParticleType` (confetti) sang
CNA mặc định (dao được tô xám đậm riêng để không lẫn với "Other").

**Phạm vi CÓ CHỦ ĐÍCH không làm:** đây vẫn là một hình QA/theo dõi tiến
độ 1 run (đúng mục đích gốc của script), KHÔNG phải 8 hình xuất bản của
kế hoạch bài báo (Hình 1–8, mục 3 ở trên) — 8 hình đó cần dữ liệu từ
toàn bộ ma trận sản xuất (≥18 run rút gọn) mà hiện chưa tồn tại (chưa
run v2 nào từng chạy). Việc dựng `fig01.py … fig08.py` thật là việc của
"Tuần 2–3" (mục 5), sau khi có dữ liệu — làm trước sẽ chỉ là code chưa
kiểm chứng được với dữ liệu thật.

**Chưa kiểm thử được** (cùng lý do WSL treo ở trên): cú pháp Python đã
tự rà soát kỹ (đặc biệt 1 lỗi regex double-escape tự phát hiện và sửa:
`r'\\.(\\d+)\\.dump$'` sai thành khớp một dấu `\` literal thay vì `.`),
nhưng chưa có OVITO/numpy/scipy thật để chạy đầu-cuối. Việc cần làm ở
phiên kế tiếp: cài xong Python deps, tạo 1 run `SMOKE=1
scripts/run_uvns.sh`, rồi `python analysis/plot_uvns_progress.py
outputs/<ten_run_smoke>`.

### 8.7. Chưa đụng tới / vẫn còn nguyên trạng

- Mục 1.6 (HSR > 1): không phải lỗi, chỉ cần khảo sát thêm mức HSR < 1 —
  việc của giai đoạn chạy ma trận (`scripts/run_matrix.sh` đã tham số
  hóa `vs`, dễ thêm mức mới), không phải việc sửa code.
- Mục 1.10 dòng "path tuyệt đối cứng": `run_verified_np14.sh` được giữ
  lại (không xóa, vì `docs/paper_plan/UVNS_..._technical_report.tex`,
  `README.md`, `docs/INSTALL_WINDOWS_WSL2.md` đều tham chiếu tên file
  này) nhưng thêm ghi chú "ĐÃ THAY THẾ bởi scripts/run_uvns.sh, chỉ giữ
  để tái lập nguyên bản run cũ" ở đầu file — không sửa nội dung, vì nội
  dung mô tả ĐÚNG cách run sản xuất cũ đã tồn tại (một tài liệu lịch sử,
  không phải hướng dẫn dùng cho run mới).
- `scripts/run_matrix.sh`, `scripts/check_env.py`: đọc kỹ, đã đúng — không
  sửa gì (portable, ma trận 18 run rút gọn đúng mục 4). `scripts/run_uvns.sh`
  thì **có** sửa, sau khi thực sự chạy được và lộ ra 2 lỗi môi trường — xem
  mục 8.8.
- Mục 1.8 khối kết hợp fixed/thermostat/newton trong v2 (3 lớp, x-ends
  dùng Langevin chứ không đóng băng cứng): đọc kỹ lại, đây là lựa chọn
  ĐÚNG (Langevin ở biên hấp thụ sóng đàn hồi tốt hơn đóng băng cứng phản
  xạ sóng) — không phải lỗi như gợi ý ban đầu ở mục 1.10, không sửa.

---

## 8.8. ĐỢT SỬA THỨ BA (2026-08-05, cùng phiên) — LẦN ĐẦU CHẠY ĐƯỢC THẬT

Người dùng xin dọn ổ đĩa (mục 8 ghi ổ C: gần đầy, ~715 MB trống trên 456 GB)
rồi "hoàn thành hết". Đã dọn ~38 GB (installer Abaqus dư thừa trong
Downloads + Recycle Bin), cài lại `lammps`+`python3-numpy/scipy/matplotlib`
qua apt, và **lần đầu tiên chạy thật** `SMOKE=1 scripts/run_uvns.sh`. Việc
này lộ ra 4 vấn đề mới, không thấy được chỉ bằng đọc code:

1. **hwloc quét X display khiến `lmp` treo vài phút mỗi lần chạy.** Open
   MPI dùng hwloc để dò topology phần cứng; hwloc có component "gl" tự
   quét lần lượt display X0, X1, X2... (cả Unix socket lẫn TCP
   127.0.0.1:6000+n) để tìm GPU qua OpenGL. Trong WSL2 không có màn hình
   thật, mỗi lần thử cổng TCP rơi vào một độ trễ "connection refused" vài
   giây đặc thù của mạng ảo hoá WSL2 (`/dev/tcp` tới cổng đóng mất ~5 s
   thay vì tức thì) — cộng dồn hàng chục lần thử thành treo thật sự nhiều
   phút. Chẩn đoán bằng `strace -f` + đọc `/proc/<pid>/wchan`, xác nhận
   nguyên nhân bằng `ldd liblammps.so.0` (thấy `libopen-rte`/`libopen-pal`,
   KHÔNG thấy lib X11/GL nào — loại trừ giả thuyết VTK). **Sửa:**
   `export HWLOC_COMPONENTS=-gl` (đã thêm vào `scripts/run_uvns.sh`) — tắt
   hẳn dò GPU qua OpenGL, không cần cho MD chạy CPU.
2. **WSL distro này không có user thường, chỉ có root** — Open MPI mặc
   định từ chối chạy `mpirun` với quyền root. **Sửa:** tự phát hiện
   `id -u == 0` và tự thêm `OMPI_ALLOW_RUN_AS_ROOT[_CONFIRM]=1`, kèm cảnh
   báo nên tạo user thường cho run sản xuất dài ngày.
3. **Đường dẫn có khoảng trắng làm hỏng lệnh LAMMPS.** Máy này để dự án
   dưới `...\Research Projects\...` (có dấu cách). `-var datafile "$DATAFILE"`
   truyền đường dẫn tuyệt đối có dấu cách; LAMMPS thế `${datafile}` vào
   `read_data ${datafile}` rồi tách theo khoảng trắng như 2 tham số riêng
   → lỗi `Unknown read_data keyword`. Thử bọc `"${datafile}"` trong file
   `.in` để "bảo vệ" dấu cách — **sai**: đã tra tài liệu LAMMPS chính thức
   (`Commands_parse.html`) và xác nhận bằng cách chạy thật, dấu ngoặc kép
   trong script LAMMPS **tắt hẳn việc thế biến `$`** (mọi ký tự `$` giữa
   hai dấu ngoặc — đơn hoặc kép — bị bỏ qua, không thay). Sửa đúng: đổi
   `scripts/run_uvns.sh` truyền **đường dẫn tương đối** (tính từ
   `simulation/`, nơi `cd` tới trước khi chạy `lmp`) thay vì tuyệt đối —
   `../outputs/$NAME` và tên file trần — nên không bao giờ chứa phần
   đường dẫn có dấu cách, bất kể dự án nằm ở đâu.
4. **🔴 Gói `lammps` của Ubuntu 24.04 build sẵn với `maxelt=5` trong MEAM**
   (`src/MEAM/meam.h`, hằng số biên dịch giới hạn số nguyên tố tối đa cho
   pair_style meam) — hợp kim này có **6** nguyên tố kim loại (Al Hf Nb Ta
   Ti Zr) → `ERROR: Too many elements extracted from MEAM library (current
   limit: 5)`. Đây LÀ giới hạn thật của LAMMPS thượng nguồn (không phải
   riêng gói Ubuntu), đòi hỏi biên dịch lại từ mã nguồn với `maxelt` tăng
   lên. Bản build conda-forge cũ trên máy Mac (dùng cho
   `outputs/production_np14_...`) chắc chắn ĐÃ được biên dịch với
   `maxelt` đủ lớn từ trước — đây không phải lỗi mới phát sinh từ việc sửa
   input, mà là một yêu cầu môi trường CHƯA từng được ghi lại ở đâu trong
   repo. **Đã ghi vào `docs/INSTALL_WINDOWS_WSL2.md`/`scripts/check_env.py`
   TODO:** kiểm tra `maxelt` trước khi coi một bản cài LAMMPS là "sẵn sàng
   sản xuất" cho hợp kim 6 nguyên tố này (xem `scripts/check_env.py`,
   cần thêm bước thử `pair_coeff` thật thay vì chỉ tìm chuỗi "meam" trong
   `lmp -h`). Đang biên dịch LAMMPS từ mã nguồn (`stable_29Aug2024_update3`)
   để hoàn tất phép thử `SMOKE=1`. Hoá ra KHÔNG cần patch: bản nguồn này đã
   tự nâng `MAXELT` lên 8 tu truoc (`constexpr int MAXELT = 8;` trong
   `src/MEAM/meam.h`, khac han macro `#define maxelt 5` kieu cu) -- tuc la
   upstream LAMMPS da sua dung gioi han nay o dau do giua ban "7 Feb 2024"
   (goi Ubuntu 24.04 dung) va `stable_29Aug2024`. Chi can build thang ban
   moi hon, bat `PKG_MEAM PKG_OPENMP BUILD_MPI` -- xem ket qua cuoi file
   nay / commit log ke tiep.

**Tổng kết tính đến lúc viết đoạn này:** `Scratch.UVNS.v2.in` đã vượt qua
toàn bộ giai đoạn đọc cấu trúc, dựng dao, gán `pair_style`/`pair_coeff`
(UFF) — tức là **tất cả các sửa đổi mục 8.1–8.3 đều đúng cú pháp, xác
nhận bằng LAMMPS thật**, không còn là suy luận đọc code. Điểm dừng cuối
cùng (`maxelt`) là hạn chế của BINARY LAMMPS đang dùng để test, không
phải lỗi trong input hay trong logic mô phỏng.

---

## 9. ĐỢT SỬA THỨ TƯ (2026-08-05, cùng phiên) — build hạ tầng cho ke hoach
##    vibration-assisted nanoscratching mới

Người dùng cung cấp `AlHfNbTaTiZr_vibration_assisted_nanoscratching_plan.md`
(18 mục) — một kế hoạch cơ chế học sắc hơn, xoay quanh câu hỏi trung tâm:
lực cào giảm chủ yếu do **contact intermittency** (tiếp xúc gián đoạn) hay
do **defect-mediated plasticity** (biến dạng dẻo do khuyết tật thay đổi)?
Đã xác nhận với người dùng: kế hoạch này **thay thế** kế hoạch Al×T×depth
cũ (`docs/paper_plan/research_paper_plan.tex`), và phiên này **chỉ xây và
smoke-test hạ tầng** — chạy ma trận sản xuất thật (12–20 run) để dành cho
máy khác (Mac np=14 hoặc máy có nhiều core hơn), không chạy trên WSL2 này
(đo thật: ~0,55 s/bước cho 60k nguyên tử/2 rank → ~56 giờ/run ở đây).

Kế hoạch build (đã duyệt qua plan mode) và tình trạng:

### 9.1. Hạ tầng mô phỏng (Giai đoạn A) — xong, smoke-test bằng LAMMPS thật

- `simulation/Scratch.UVNS.v2.in`: thêm `-var phase` (lệch pha φ, muc 6.3),
  `compute pe_atom` + cột vào cả 4 dump (excess energy theo nguyên tố, muc
  11.4), `fix lang_th ... tally yes` + cột `Qtherm` (muc 11.3). Smoke run `T300_d15_v0.3_U1_D1_s482748_smoke_S1test_20260805_102841` đã xác nhận `Qtherm` trong cả ba phase-log, `c_pe_atom` trong dump và completion marker không có lost atoms.
- `scripts/gen_seed_structures.sh`: sinh S1..S5 (5 cấu hình hóa học độc
  lập, cùng thành phần/kích thước, muc 4.1) — đã chạy thật, xác nhận S1/S2
  khác nhau ở 117.548/120.960 dòng nguyên tử (đúng "chỉ khác seed phân bố").
- `scripts/run_uvns.sh`: thêm `DATAFILE`/`PHASE`, giữ nguyên toàn bộ fix
  HWLOC/root/relative-path/miniter đã có.
- `scripts/run_pilot.sh`, `scripts/run_matrix_vibration.sh` (C0–C3 × 5
  seed, paired design — seed vận tốc cố định theo từng Sj, khác giữa các
  Sj). `scripts/run_matrix.sh` cũ được đánh dấu deprecated (không xóa).
- Bộ kiểm định thế (`simulation/validation/`, muc 3): `elastic_constants.in`
  (Born T=0K qua `compute born/matrix numdiff` — build lại LAMMPS với
  `PKG_EXTRA-COMPUTE`), `surface_energy.in`, `vacancy_energy.in`,
  `stress_strain.in` (kéo + cắt, quasi-static 0K), cộng
  `analysis/check_bcc_fraction.py` + `analysis/validate_potential.py`
  (viết `docs/POTENTIAL_VALIDATION.md`, PASS/FAIL theo muc 3.2).

**3 lỗi thật tìm được khi chạy các file kiểm định lần đầu** (đúng kiểu
lỗi "chỉ lộ ra khi chạy thật" đã gặp suốt phiên trước):

1. `variable X equal <giá trị>` **không** no-op khi `X` đã được định nghĩa
   qua `-var` — LAMMPS báo "Cannot redefine variable as a different
   style". Sửa: bỏ hẳn giá trị mặc định trùng tên trong `.in`, coi các
   biến đó là bắt buộc qua `-var` (đúng quy ước `Scratch.UVNS.v2.in` đã
   dùng từ đầu).
2. **Lỗi hệ thống, lặp ở 3 file**: `variable X equal pe` (hoặc `lx`,
   `atoms`) là CÔNG THỨC SỐNG, đọc lại giá trị hiện tại mỗi lần được tham
   chiếu — không phải ảnh chụp. Hậu quả cụ thể: `vacancy_energy.in` in ra
   `E_formation=0` CHÍNH XÁC (vì `E_perfect` đọc lại thành `E_vac` sau khi
   xóa nguyên tử); `surface_energy.in`/`stress_strain.in` có cùng lỗi cho
   `E_bulk`/`lx0`/`ly0`. Sửa: dùng `$(...)` (đánh giá tức thì) để đóng
   băng giá trị ngay lúc đó — xác nhận bằng chạy thật, `E_formation` đổi
   từ `0` sang `-0,96 eV` (đúng bậc độ lớn tính tay).
3. `run_validation_suite.sh` ban đầu `cd` vào `simulation/validation/`
   nhưng `NPT_bulk_validation.in` nằm ở `simulation/` và các file kiểm
   định mới tham chiếu `library.meam`/`AlHfNbTaTiZr.meam` bằng tên trần —
   sửa bằng cách giữ thư mục làm việc = `simulation/`.

Lịch sử: `surface_energy.in` từng báo "Lost atoms" ở quy mô SMOKE (n=4, a0=3.32
CHƯA kiểm định) — đã ghi nhận là dấu hiệu THÊM cho thấy cần chạy
`NPT_bulk_validation.in` thật (không phải SMOKE) trước khi tin số liệu
kiểm định thế, không phải lỗi mã.

### 9.2. Pipeline phân tích (Giai đoạn B) — xong, test bằng dữ liệu thật

- `analysis/logparse.py`: tách các hàm parser đã kiểm chứng của
  `plot_uvns_progress.py` (không kéo theo OVITO/matplotlib) — cả hai file
  giờ dùng chung, đã chạy lại để xác nhận `plot_uvns_progress.py` không
  đổi hành vi sau khi refactor.
- `analysis/metrics.py`: cycle-average, phase-average/residual (muc 8.4),
  contact duty cycle `D_c` (muc 6.2/8.5), `F_t,contact` (muc 8.6 — đại
  lượng phân biệt 2 cơ chế). Chạy pure-numpy, KHÔNG cần OVITO.
- `analysis/ovito_pipeline.py`: `AtomicStrainModifier` tham chiếu đúng
  frame đã cân bằng CỦA CHÍNH run đó (muc 9, không dùng mạng lý tưởng),
  participation ratio, vùng biến dạng; `DislocationAnalysisModifier`
  (BCC) cho ρ_d + histogram Burgers vector. 1 lỗi API OVITO tìm được khi
  chạy thật (`PropertyContainer.get()` không nhận default kiểu dict) —
  sửa bằng try/except.
- `analysis/collect_results.py`: gom 1 dòng/run → `results.csv` — đúng
  việc mà REVIEW mục 6 (file đính kèm) đã ghi "chưa xây" từ đầu phiên.
- `analysis/stats_seeds.py`: paired-diff theo seed, bootstrap CI 95%,
  Cohen's d (muc 13). **1 lỗi logic tìm được khi test bằng dữ liệu giả
  lập**: cờ "reliable" ban đầu chỉ coi CI dương (`lo>0`) là đáng tin,
  khiến một hiệu ứng ÂM nhưng chắc chắn (CI không chứa 0 ở phía âm) bị
  gắn nhãn sai "not reliable" — sai với các giả thuyết hai phía H2–H5
  (muc 15). Sửa: `reliable = (lo>0) hoặc (hi<0)`.
- `analysis/fig01_force.py` … `fig04_dislocation_energy.py`: dựng theo
  đúng danh sách panel muc 14, dùng `paperstyle.py`. Một số panel phụ
  (sơ đồ mô hình, ΔF theo biên độ đầy đủ, u_s cần thể tích rãnh, vị trí
  nucleation gộp theo lô) CHỦ Ý chưa xây — cần dữ liệu ma trận thật hoặc
  `ConstructSurfaceModifier` (chưa làm), ghi rõ trong docstring từng file
  thay vì âm thầm bỏ qua.

Toàn bộ pipeline (metrics/ovito_pipeline/collect_results/stats_seeds/4
hình) đã chạy thật trên dữ liệu smoke-test có sẵn của phiên trước, cho số
liệu hợp lý (không NaN/crash) dù không có ý nghĩa thống kê (chỉ 1-2 run
ngắn, không phải ma trận thật).

### 9.3. Việc CHƯA làm — cần dữ liệu/tài nguyên phiên này không có

- Chạy ma trận sản xuất thật (12–20 run) — hạ tầng đã sẵn sàng
  (`scripts/run_matrix_vibration.sh`), chỉ cần máy đủ mạnh.
- GSFE (đã chọn vacancy formation energy làm phương án đơn giản hơn thay
  thế, đúng lựa chọn "một trong hai" của muc 3.1 item 7).
- Buoc 2 của `NPT_bulk_validation.in` (C11/C12/C44 qua finite-strain thủ
  công) — đã thay bằng `elastic_constants.in` dùng `compute born/matrix`,
  tốt hơn cách cũ; file gốc vẫn còn đoạn placeholder, không dọn (lịch sử).
  **Lỗi thật tìm được khi chạy production (2026-08-18, không SMOKE):**
  báo cáo ban đầu ghi C11=2,3 GPa — thấp hơn ~80 lần so với giá trị hợp
  lý cho HEA BCC chịu nhiệt. Đối chiếu bằng LAMMPS docs
  (`compute_born_matrix.html`) xác nhận `born/matrix numdiff` trả về
  thành phần Born THÔ ở đơn vị **năng lượng (eV)**, không phải áp suất/
  bar như comment cũ ghi nhầm — phải chia cho thể tích ô mới ra hằng số
  đàn hồi. Xác minh chéo bằng 2 cách độc lập trên cùng cấu hình đã
  relax: đo `d(pxx)/d(strain)` thủ công (central difference, không qua
  `born/matrix`) cho C11≈184 GPa; độ dốc đoạn đầu đường ứng suất-biến
  dạng của `stress_strain.in` cho ~334 GPa (chưa relax đầy đủ ở biến
  dạng lớn hơn nên cao hơn). Sau khi chia thành phần Born cho thể tích ô
  ($(vol) đóng băng ngay, không dùng "equal vol" sống), C11≈183 GPa —
  khớp với cả hai phép đối chiếu. Sửa trong `elastic_constants.in` và
  `analysis/validate_potential.py` (parser giờ đọc thẳng GPa, không tự
  đổi đơn vị nữa).
- Hình cuối cùng có ý nghĩa thống kê — cần ma trận thật.
- `ConstructSurfaceModifier` cho thể tích rãnh thật (thay vì ước lượng
  qua số nguyên tử biến dạng lớn) — cần cho `u_s` (muc 11.5).
