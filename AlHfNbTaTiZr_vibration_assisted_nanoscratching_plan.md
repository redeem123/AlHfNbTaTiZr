# Kế hoạch nghiên cứu MD cho vibration-assisted nanoscratching của AlHfNbTaTiZr

## 1. Mục tiêu nghiên cứu

Nghiên cứu nhằm xác định rung cưỡng bức làm thay đổi lực cào của AlHfNbTaTiZr chủ yếu thông qua:

1. Giảm thời gian tiếp xúc giữa đầu cào và bề mặt.
2. Làm thay đổi sự khởi phát và phát triển biến dạng dẻo ở cấp nguyên tử.
3. Hoặc sự kết hợp của cả hai cơ chế trên.

Câu hỏi nghiên cứu trung tâm:

> Rung cưỡng bức làm thay đổi lực cào của AlHfNbTaTiZr chủ yếu do giảm thời gian tiếp xúc giữa đầu cào và bề mặt, hay do làm thay đổi cơ chế biến dạng dẻo ở cấp nguyên tử?

Hai cơ chế cần được phân biệt:

\[
\text{Rung}
\rightarrow
\text{tiếp xúc gián đoạn}
\rightarrow
\text{lực trung bình giảm}
\]

và

\[
\text{Rung}
\rightarrow
\text{thay đổi khởi phát và chuyển động lệch mạng}
\rightarrow
\text{thay đổi phân bố biến dạng}
\rightarrow
\text{thay đổi lực cào}.
\]

---

## 2. Giai đoạn 0: Xác định vật liệu và mô hình vật lý

Trước khi xây dựng mô hình scratching, cần xác định rõ:

- Thành phần chính xác của hợp kim:
  \[
  \mathrm{Al}_x\mathrm{HfNbTaTiZr}
  \]
  hoặc AlHfNbTaTiZr đẳng nguyên tử.
- Pha ban đầu: BCC đơn pha, hai pha BCC hoặc cấu trúc khác.
- Mô hình random solid solution hay short-range order.
- Mặt bề mặt, ví dụ \((001)\) hoặc \((110)\).
- Hướng cào, ví dụ \([100]\) hoặc \([110]\).
- Nhiệt độ mô phỏng.
- Phương rung.
- Loại đầu cào: đầu carbon nguyên tử hoặc đầu cào hình cầu giải tích.

Nếu chưa có mẫu thực nghiệm cụ thể, có thể lựa chọn:

> Equiatomic BCC AlHfNbTaTiZr random solid solution, được xem là một mô hình HEA lý tưởng hóa.

Tuy nhiên, giả định này chỉ hợp lệ nếu thế tương tác duy trì được cấu trúc BCC ổn định.

---

## 3. Giai đoạn 1: Kiểm chứng interatomic potential

Đây là bước bắt buộc trước khi thực hiện scratching.

### 3.1. Các phép kiểm tra tối thiểu

Thực hiện riêng các bài toán:

1. Tối ưu lattice constant.
2. Tính cohesive energy.
3. Tính các elastic constants:
   \[
   C_{11},\quad C_{12},\quad C_{44}.
   \]
4. Kiểm tra ổn định cấu trúc tại nhiệt độ nghiên cứu.
5. Xây dựng đường cong ứng suất–biến dạng khi kéo và cắt.
6. Tính surface energy của mặt tinh thể được chọn.
7. Kiểm tra vacancy energy hoặc generalized stacking-fault energy nếu có dữ liệu đối chiếu.
8. Kiểm tra tỷ lệ nguyên tử được nhận dạng BCC sau quá trình cân bằng nhiệt.

### 3.2. Tiêu chí dừng

Không tiếp tục scratching nếu xảy ra một trong các trường hợp:

- Cấu trúc tự chuyển pha khi chưa chịu tải.
- Hằng số đàn hồi vi phạm điều kiện ổn định cơ học.
- Phần lớn nguyên tử không còn được nhận dạng là BCC.
- Đường ứng suất–biến dạng xuất hiện hành vi phi vật lý.
- DXA phát hiện nhiều lệch mạng trong mẫu chưa cào.

### 3.3. Tương tác giữa đầu cào và mẫu

Nếu dùng đầu kim cương nguyên tử, cần có tương tác đáng tin cậy cho:

\[
\mathrm{C-Al,\ C-Hf,\ C-Nb,\ C-Ta,\ C-Ti,\ C-Zr}.
\]

Không nên sử dụng tùy ý một bộ tham số Morse hoặc Lennard–Jones giống nhau cho cả sáu nguyên tố.

Phương án an toàn hơn cho nghiên cứu cơ chế là:

> Sử dụng rigid spherical analytical indenter với tương tác đẩy thuần túy.

Phương án này giúp cô lập hiệu ứng cơ học của rung, nhưng không đại diện cho hóa học tiếp xúc thực của đầu kim cương.

---

## 4. Giai đoạn 2: Xây dựng mẫu

### 4.1. Các cấu hình hóa học

Tạo ít nhất năm cấu hình phân bố nguyên tố độc lập:

\[
S_1,\ S_2,\ S_3,\ S_4,\ S_5.
\]

Các cấu hình phải có:

- Cùng kích thước.
- Cùng thành phần tổng thể.
- Cùng mặt tinh thể.
- Cùng hướng cào.
- Cùng điều kiện biên.
- Chỉ khác seed phân bố nguyên tử.

Mỗi cấu hình được sử dụng cho tất cả điều kiện rung:

\[
S_j^{\mathrm{conventional}}
\leftrightarrow
S_j^{\mathrm{vibration}}.
\]

Đây là thiết kế paired comparison, giúp loại bớt ảnh hưởng của bất trật tự hóa học cục bộ.

### 4.2. Điều kiện biên

Chia mẫu thành ba vùng:

1. **Fixed layer:** lớp đáy cố định.
2. **Thermostat layer:** lớp gần đáy hoặc vùng biên.
3. **Newtonian layer:** vùng gia công không thermostat trực tiếp.

Không nên thermostat toàn bộ workpiece vì thermostat có thể loại bỏ năng lượng rung và nhiệt cục bộ trong vùng gia công.

Nếu mẫu được áp đặt dao động, cần loại bỏ vận tốc chuyển động cưỡng bức khỏi phép tính nhiệt độ để thermostat không làm suy giảm chính chuyển động rung được áp đặt.

### 4.3. Quy trình cân bằng

Quy trình đề xuất:

\[
\text{Energy minimization}
\rightarrow
\text{bulk NPT}
\rightarrow
\text{tạo bề mặt}
\rightarrow
\text{slab relaxation}
\rightarrow
\text{NVT equilibration}
\rightarrow
\text{scratching}.
\]

Cấu hình sau cân bằng được lưu làm reference cho Atomic Strain.

---

## 5. Giai đoạn 3: Conventional scratching baseline

Trước tiên chỉ chạy conventional scratching.

Các thông số giữ cố định:

- Bán kính đầu cào \(R\).
- Chiều sâu danh nghĩa \(h_0\).
- Vận tốc cào \(v_s\).
- Nhiệt độ \(T\).
- Chiều dài cào \(L\).
- Mặt tinh thể.
- Hướng cào.
- Điều kiện biên.
- Thermostat.
- Tương tác đầu cào–mẫu.

Quá trình scratching cần đủ dài để phân biệt:

1. Penetration hoặc loading.
2. Transient scratching.
3. Steady scratching.

Không nên tự động loại một tỷ lệ cố định dữ liệu ban đầu. Điểm bắt đầu steady state phải được xác định từ sự ổn định của lực trung bình theo block hoặc theo khoảng quãng đường.

### 5.1. Kiểm tra hội tụ

Thực hiện ít nhất:

- Một mô hình có kích thước lớn hơn.
- Một mô hình có chiều dài cào lớn hơn.
- Một mô hình có thermostat đặt xa vùng cào hơn.

Nếu lực trung bình thay đổi đáng kể, mô hình còn chịu ảnh hưởng của kích thước hoặc điều kiện biên.

---

## 6. Giai đoạn 4: Pilot chọn tham số rung

Với rung theo phương pháp tuyến:

\[
z(t)=z_0+A\sin(2\pi ft+\phi).
\]

Các tham số cần theo dõi:

\[
\frac{A}{h_0},
\qquad
\frac{A}{R},
\qquad
\Pi_v=\frac{2\pi fA}{v_s},
\qquad
N_c=\frac{fL_{\mathrm{steady}}}{v_s}.
\]

Trong đó:

- \(A/h_0\): biên độ rung so với chiều sâu cào.
- \(A/R\): biên độ rung so với bán kính đầu cào.
- \(\Pi_v\): vận tốc rung cực đại so với vận tốc tiến dao.
- \(N_c\): số chu kỳ trong vùng steady state.

### 6.1. Ma trận pilot

Dùng một cấu hình hóa học và chạy:

- Hai mức tần số.
- Ba mức biên độ.
- Tổng cộng sáu case ngắn.

Giá trị khởi đầu có thể chọn:

\[
A/h_0=0.15,\quad 0.40,\quad 0.80.
\]

Các giá trị cuối cùng phải được chọn dựa trên trạng thái tiếp xúc thực tế, không dựa riêng vào phần trăm giảm lực.

### 6.2. Phân loại chế độ rung

#### C0 — Không rung

\[
A=0.
\]

#### C1 — Rung yếu, tiếp xúc liên tục

\[
D_c\approx1.
\]

#### C2 — Rung trung bình, bắt đầu giảm tiếp xúc

\[
0.8<D_c<1.
\]

#### C3 — Tiếp xúc gián đoạn rõ rệt

\[
D_c<0.8.
\]

Contact duty cycle:

\[
D_c=
\frac{1}{T}
\int_0^T
H(F_n-F_{\mathrm{th}})\,dt.
\]

Trong đó:

- \(H\) là hàm bước.
- \(F_{\mathrm{th}}\) là ngưỡng xác định trạng thái tiếp xúc.

### 6.3. Lựa chọn tần số

Tần số dùng cho ma trận chính phải bảo đảm:

- Có đủ số chu kỳ trong vùng steady state.
- Mỗi chu kỳ được phân giải bởi đủ nhiều timestep.
- Không xuất hiện phản xạ sóng mạnh từ biên.
- Kết quả không phụ thuộc đáng kể vào pha rung ban đầu.

Nên kiểm tra ít nhất hai pha:

\[
\phi=0,
\qquad
\phi=\frac{\pi}{2}.
\]

---

## 7. Ma trận mô phỏng chính

### 7.1. Phương án khuyến nghị

| Điều kiện | Trạng thái |
|---|---|
| C0 | Không rung |
| C1 | Rung yếu, tiếp xúc gần liên tục |
| C2 | Rung trung bình |
| C3 | Rung mạnh, tiếp xúc gián đoạn |

Mỗi điều kiện chạy với năm cấu hình hóa học:

\[
4\ \text{conditions}\times5\ \text{seeds}
=
20\ \text{main simulations}.
\]

### 7.2. Phương án tối thiểu

Nếu tài nguyên tính toán hạn chế:

\[
3\ \text{conditions}\times4\ \text{seeds}
=
12\ \text{simulations}.
\]

Ba điều kiện gồm:

- C0: không rung.
- C1: rung yếu.
- C2: rung trung bình hoặc bắt đầu tiếp xúc gián đoạn.

Chỉ chạy một case không rung và một case có rung là chưa đủ để thiết lập xu hướng định lượng.

---

## 8. Kết quả 1: Scratching force và trạng thái tiếp xúc

Theo dõi cả:

\[
F_t(t),
\qquad
F_n(t).
\]

### 8.1. Lực trung bình

\[
\overline F_t,
\qquad
\overline F_n.
\]

### 8.2. Mức giảm lực

\[
\Delta F_t=
100\%
\frac{
\overline F_{t,0}-\overline F_{t,\mathrm{UV}}
}{
\overline F_{t,0}
}.
\]

### 8.3. Đỉnh lực

Báo cáo:

- Maximum force.
- 95th percentile.
- Peak force sau khi làm trơn hoặc phase averaging.

Không nên chỉ sử dụng một giá trị cực đại duy nhất vì nó rất nhạy với nhiễu nguyên tử.

### 8.4. Dao động lực

Raw force trong trường hợp có rung sẽ chứa thành phần dao động cưỡng bức. Cần loại thành phần tuần hoàn:

\[
F_t^{\mathrm{res}}(t)
=
F_t(t)-F_t^{\mathrm{phase-average}}(t).
\]

Sau đó mới tính:

\[
F_{\mathrm{RMS,res}}.
\]

### 8.5. Contact duty cycle

\[
D_c.
\]

### 8.6. Lực trung bình khi đang tiếp xúc

\[
\overline F_{t,\mathrm{contact}}
=
\frac{
\int F_tH(F_n-F_{\mathrm{th}})\,dt
}{
\int H(F_n-F_{\mathrm{th}})\,dt
}.
\]

Đây là đại lượng quan trọng nhất để phân biệt:

- Lực giảm vì thời gian tiếp xúc giảm.
- Lực giảm vì đáp ứng dẻo của vật liệu thay đổi.

---

## 9. Kết quả 2: Atomic strain và \(D^2_{\min}\)

Atomic Strain được tính so với cấu hình đã cân bằng của chính seed đó.

Không sử dụng mạng BCC lý tưởng làm reference vì lattice distortion tự nhiên của HEA có thể bị nhầm thành biến dạng do scratching.

### 9.1. Các trạng thái cần phân tích

1. Cùng quãng đường cào.
2. Cùng pha rung.
3. Ngay sau khi đầu cào đi qua.
4. Sau một khoảng relaxation.

Cần phân biệt:

- Instantaneous strain.
- Accumulated strain.
- Residual strain.
- Incremental strain giữa hai chu kỳ cùng pha.

### 9.2. Participation ratio

\[
P_\gamma=
\frac{
\left(\sum_i\gamma_i\right)^2
}{
N\sum_i\gamma_i^2
}.
\]

Ý nghĩa:

- \(P_\gamma\) cao: biến dạng phân bố trên nhiều nguyên tử.
- \(P_\gamma\) thấp: biến dạng tập trung tại một vùng hẹp.

### 9.3. Tỷ lệ nguyên tử biến dạng lớn

\[
f_{\gamma>\gamma_c}
=
\frac{N(\gamma_i>\gamma_c)}{N_{\mathrm{ROI}}}.
\]

### 9.4. Các đại lượng bổ sung

- Chiều rộng vùng biến dạng.
- Chiều sâu vùng biến dạng.
- Thể tích vùng biến dạng hoạt động.
- 95th percentile của shear strain.
- Phân bố \(D^2_{\min}\).
- Residual deformation sau relaxation.

Chỉ kết luận “strain localization giảm” khi có ít nhất hai chỉ số định lượng hỗ trợ.

---

## 10. Kết quả 3: Dislocation evolution

Sử dụng DXA với lattice type BCC nếu cấu trúc nền được nhận dạng ổn định.

### 10.1. Kiểm tra trước scratching

Báo cáo:

- Tỷ lệ nguyên tử được nhận dạng BCC.
- Tỷ lệ nguyên tử thuộc loại “other”.
- Tổng chiều dài lệch mạng ban đầu.
- Độ nhạy của kết quả với các tham số DXA.

### 10.2. Thời điểm nucleation

\[
x_{\mathrm{nuc}}.
\]

Đại lượng này thể hiện quãng đường cào khi khuyết tật ổn định đầu tiên xuất hiện.

### 10.3. Mật độ lệch mạng

\[
\rho_d=
\frac{L_{\mathrm{dislocation}}}
{V_{\mathrm{ROI}}}.
\]

### 10.4. Phân loại Burgers vector

Đối với BCC, cần quan tâm đến các lệch mạng:

\[
\frac{1}{2}\langle111\rangle.
\]

### 10.5. Các đại lượng bổ sung

- Total dislocation length.
- Chiều sâu cực đại của vùng lệch mạng.
- Số dislocation loop.
- Tốc độ phát sinh và triệt tiêu khuyết tật.
- Khuyết tật còn lại sau relaxation.
- Phân bố lệch mạng quanh rãnh cào.

DXA cần được kiểm tra chéo bằng:

- Atomic Strain.
- \(D^2_{\min}\).
- PTM hoặc CNA.
- Slip-vector analysis nếu có thể.

Nếu tỷ lệ BCC recognition quá thấp, DXA không nên là bằng chứng cơ chế chính.

---

## 11. Kết quả 4: Công cơ học và năng lượng

Không chỉ theo dõi average potential energy.

### 11.1. Công do chuyển động cào

\[
W_{\mathrm{scratch}}
=
\int F_t\,dx.
\]

### 11.2. Công do rung

Với rung pháp tuyến:

\[
W_{\mathrm{vibration}}
=
\int F_n\,dz_{\mathrm{vibration}}.
\]

### 11.3. Năng lượng thermostat

\[
Q_{\mathrm{thermostat}}.
\]

### 11.4. Excess potential energy

Do các nguyên tố trong HEA có mức năng lượng nền khác nhau, sử dụng:

\[
E_i^{\mathrm{excess}}
=
E_i-
\left\langle E_{s(i)}^0\right\rangle.
\]

Trong đó:

- \(s(i)\) là loại nguyên tố của atom \(i\).
- \(\left\langle E_{s(i)}^0\right\rangle\) là năng lượng nền của nguyên tố đó trước scratching.

### 11.5. Specific scratching energy

\[
u_s=
\frac{
W_{\mathrm{scratch}}+W_{\mathrm{vibration}}
}{
V_{\mathrm{removed}}
}.
\]

Đại lượng này có ý nghĩa hơn việc chỉ nhận xét potential energy tăng hoặc giảm.

### 11.6. Cân bằng năng lượng

\[
W_{\mathrm{scratch}}
+
W_{\mathrm{vibration}}
=
\Delta U
+
\Delta K
+
Q_{\mathrm{thermostat}}
+
E_{\mathrm{surface}}
+
E_{\mathrm{defect}}.
\]

Không nhất thiết phải tách chính xác toàn bộ các thành phần cuối, nhưng cần theo dõi đủ để tránh diễn giải sai potential energy.

---

## 12. Phân loại cơ chế từ kết quả

### 12.1. Trường hợp A: Lực giảm chủ yếu do tiếp xúc gián đoạn

Nếu:

\[
\overline F_t\downarrow,
\qquad
D_c\downarrow,
\]

nhưng:

\[
\overline F_{t,\mathrm{contact}}
\approx
\text{không đổi},
\]

thì kết luận:

> Lực cào trung bình giảm chủ yếu do đầu cào tiếp xúc với bề mặt trong thời gian ngắn hơn.

Không được kết luận vật liệu đã mềm hóa.

### 12.2. Trường hợp B: Rung làm thay đổi plasticity

Nếu:

\[
\overline F_{t,\mathrm{contact}}\downarrow,
\]

đồng thời:

\[
P_\gamma\uparrow,
\qquad
x_{\mathrm{nuc}}\downarrow,
\]

và \(D^2_{\min}\), \(\rho_d\) thay đổi nhất quán, có thể kết luận:

> Rung làm thay đổi sự khởi phát dẻo và giảm strain localization, từ đó làm giảm sức cản cào ngay cả khi đầu cào đang tiếp xúc.

### 12.3. Trường hợp C: Lực giảm nhưng hư hỏng tăng

Nếu:

\[
\overline F_t\downarrow,
\]

nhưng:

\[
\rho_d\uparrow,
\qquad
\text{damage depth}\uparrow,
\qquad
E_{\mathrm{excess}}\uparrow,
\]

thì kết luận:

> Rung giảm lực cào nhưng làm tăng mức tích lũy khuyết tật hoặc hư hỏng dưới bề mặt.

Đây vẫn là một kết quả khoa học có giá trị.

---

## 13. Phân tích thống kê

Không xem từng timestep là một mẫu thống kê độc lập.

Đơn vị thống kê là các cấu hình hóa học:

\[
S_1,\ldots,S_5.
\]

Với mỗi seed:

\[
\Delta F_j
=
\overline F_{t,j}^{0}
-
\overline F_{t,j}^{\mathrm{UV}}.
\]

Báo cáo:

- Mean paired difference.
- Standard deviation giữa các seed.
- Bootstrap 95% confidence interval.
- Effect size.
- Kết quả riêng của từng seed.

Hiệu ứng giảm lực được xem là đáng tin cậy khi:

\[
CI_{95\%}(\Delta F)>0.
\]

Có thể áp dụng cách phân tích tương tự cho:

- \(D_c\).
- \(\overline F_{t,\mathrm{contact}}\).
- \(P_\gamma\).
- \(\rho_d\).
- \(u_s\).

---

## 14. Cấu trúc bốn hình chính cho bài báo

### Figure 1 — Mô hình và lực cào

- Sơ đồ mô hình MD.
- Quỹ đạo chuyển động của đầu cào.
- \(F_t(x)\) và \(F_n(x)\).
- Cycle-averaged force.
- \(\Delta F\) theo biên độ rung.

### Figure 2 — Contact mechanics

- Contact duty cycle.
- Phase-averaged force.
- \(\overline F_{t,\mathrm{contact}}\).
- Chiều sâu tức thời trong một chu kỳ.
- Số nguyên tử tiếp xúc hoặc diện tích tiếp xúc gần đúng.

### Figure 3 — Atomic deformation

- Shear strain.
- \(D^2_{\min}\).
- Participation ratio.
- Chiều sâu và chiều rộng vùng biến dạng.
- Residual deformation sau khi đầu cào đi qua.

### Figure 4 — Dislocation và năng lượng

- Dislocation density theo quãng đường cào.
- Vị trí nucleation đầu tiên.
- Excess potential energy.
- Specific scratching energy.
- Quan hệ giữa \(\Delta F\), \(D_c\), \(P_\gamma\) và \(\rho_d\).

---

## 15. Giả thuyết nghiên cứu

### H1 — Lực tiếp tuyến trung bình thay đổi dưới rung

\[
\overline F_{t,\mathrm{UV}}
\neq
\overline F_{t,\mathrm{conventional}}.
\]

Nếu dữ liệu pilot hỗ trợ xu hướng giảm, có thể dùng giả thuyết định hướng:

\[
\overline F_{t,\mathrm{UV}}
<
\overline F_{t,\mathrm{conventional}}.
\]

### H2 — Rung làm thay đổi contact duty cycle

\[
D_{c,\mathrm{UV}}
\neq
D_{c,\mathrm{conventional}}.
\]

### H3 — Rung làm thay đổi lực khi đang tiếp xúc

\[
\overline F_{t,\mathrm{contact,UV}}
\neq
\overline F_{t,\mathrm{contact,conventional}}.
\]

### H4 — Rung làm thay đổi mức độ strain localization

\[
P_{\gamma,\mathrm{UV}}
\neq
P_{\gamma,\mathrm{conventional}}.
\]

### H5 — Rung làm thay đổi quá trình phát sinh lệch mạng

\[
x_{\mathrm{nuc,UV}}
\neq
x_{\mathrm{nuc,conventional}},
\]

\[
\rho_{d,\mathrm{UV}}
\neq
\rho_{d,\mathrm{conventional}}.
\]

---

## 16. Điểm mới đề xuất

Điểm mới không nên chỉ là:

> Ultrasonic vibration reduces scratching force.

Điểm mới mạnh hơn là:

> Phân tách đóng góp của contact intermittency và defect-mediated plasticity đối với sự thay đổi lực cào trong AlHfNbTaTiZr.

Thông điệp trung lập ban đầu:

> This study distinguishes contact-intermittency effects from defect-mediated plasticity during vibration-assisted nanoscratching of AlHfNbTaTiZr.

Các kết luận có thể lựa chọn sau khi có dữ liệu:

### Nếu plasticity là cơ chế chính

> Vibration reduces the contact-normalized scratching force by promoting earlier plastic activation and suppressing strain localization.

### Nếu tiếp xúc là cơ chế chính

> The reduction in mean scratching force is governed primarily by intermittent tool–workpiece contact rather than intrinsic atomic-scale softening.

### Nếu xuất hiện trade-off

> Vibration reduces scratching force at the expense of increased subsurface defect accumulation.

---

## 17. Tiêu đề đề xuất

> **Contact Intermittency and Defect-Mediated Plasticity in Vibration-Assisted Nanoscratching of AlHfNbTaTiZr**

---

## 18. Workflow tổng quát

\[
\boxed{
\begin{aligned}
&\text{Potential validation}\\
&\rightarrow \text{Baseline scratching}\\
&\rightarrow \text{Vibration pilot}\\
&\rightarrow \text{3--4 conditions}\times\text{4--5 chemical seeds}\\
&\rightarrow \text{Force and contact duty cycle}\\
&\rightarrow \text{Strain localization}\\
&\rightarrow \text{Dislocation evolution}\\
&\rightarrow \text{Energy balance}\\
&\rightarrow \text{Mechanism classification}.
\end{aligned}
}
\]

Điểm cốt lõi của nghiên cứu là không chỉ xác định lực cào có giảm hay không, mà phải trả lời:

> Lực giảm do đầu cào bớt tiếp xúc với vật liệu, hay do đáp ứng dẻo ở cấp nguyên tử của AlHfNbTaTiZr thực sự thay đổi?
