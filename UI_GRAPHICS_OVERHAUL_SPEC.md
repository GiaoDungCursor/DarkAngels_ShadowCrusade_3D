# Đặc tả Nâng cấp Giao diện & Đồ họa 3D — Chuẩn *Chaos Gate: Daemonhunters*

> **Mục tiêu:** Chuyển đổi toàn diện giao diện (HUD/UI), hệ thống chỉ dẫn chiến thuật trên mặt đất (Diegetic Tactical Overlays) và chất lượng đồ họa 3D của **Dark Angels: Shadow Crusade 3D** (`Godot 4.4.1 Forward+`) theo ngôn ngữ thiết kế của ***Warhammer 40,000: Chaos Gate – Daemonhunters*** (Complex Games / Frontier Foundry) — **đẹp, sắc nét, dễ đọc, thoáng tầm nhìn**.

---

## 1. Tổng quan & Triết lý thiết kế tham chiếu

Từ ảnh tham chiếu người dùng cung cấp và phân tích thiết kế UI/Art Direction của *Chaos Gate – Daemonhunters*, vẻ đẹp "nhìn vào thấy mê và dễ đọc ngay" đến từ **3 nguyên tắc cốt lõi**:

1. **Quy tắc 85%+ Sân đấu mở (Open Battlefield Rule):**
   - Toàn bộ HUD được **ép sát viền màn hình** thành các dải mỏng, góc vát công nghiệp–gothic (chamfered corners).
   - Loại bỏ hoàn toàn các bảng chữ lớn (như khung *Auspex Scan* + *Vox Combat Log* cố định bên phải trong `scripts/ui/battle_hud.gd`), đẩy nhật ký chiến đấu vào nút bấm bật/tắt `[i]`.
2. **Tách nền – chủ thể nghiêm ngặt (Strict Figure-Ground & Color Coding):**
   - **Sàn đấu & kiến trúc:** tông trung tính trầm ấm (đá xám ấm, cát bụi, gạch cổ, kim loại đồng gỉ) → giúp mắt nghỉ ngơi và làm nền.
   - **Phe ta (Dark Angels):** giáp kim loại có độ phản xạ satin + viền sáng xanh băng / ngọc lục bảo (`#39CFFF` / `#2FD6C4`).
   - **Phe địch & Nguy hiểm:** xanh độc hại (`#8CE628`), hổ phách–cam (`#FF8C24`), đỏ thẫm (`#E83B30`) và tím Warp (`#B64BFF`) → liếc 0.5 giây là phân biệt được ai là ai, mục tiêu ở đâu.
3. **Thông tin chiến thuật gắn trực tiếp lên thế giới 3D (Diegetic Overlays):**
   - Thay vì tô đặc 40 ô vuông xanh/vàng/đỏ làm bẩn mặt đất PBR, dùng **đường viền bao mảnh phát sáng (perimeter contour)**, **đường đi cong phát sáng (path spline)**, **khiên che chắn 3D** và **biểu tượng có dây neo** nổi trên vật thể tương tác.

---

## 2. Phân tích bố cục HUD chuẩn *Chaos Gate* (Wireframe & 7 cụm thành phần)

### 2.1 Sơ đồ bố cục màn hình (16:9 Desktop)

```text
+---------------------------------------------------------------------------------------------------+
| [1] Objective Ribbon        (  15%  ) Warp Surge          [i][Grid][<][>][Pods][Cfg][ END TURN ] |
|  (1) Seek & Destroy 0/1 [v]  Medallion (Tím Warp)          Utility Icon Bar + Nút END TURN        |
|                                                                                                   |
| [Hero 1] (3) ██████ 15                                                                            |
| [Hero 2] (3) ██████ 15                    [ Target Preview Card ]                                 |
| [Hero 3] (3) █████  13                    (3) [███|▒|] 7  [Y]                                     |
| [Hero 4] (3) ██████ 14                             ▼                                              |
|  ^ Mid-Left Squad Rail              VÙNG SÂN ĐẤU 3D (>85% DIỆN TÍCH)                              |
|                                                                                                   |
|                                   [Path spline + Diamond cursor + (1)]        [BOSS] (1) ████████ |
|                                                                               [E1]  [x] █████   5 |
|  ___                                                                          [E2]  [x] ██      2 |
| /   \__                                                                       [E3]  [x] █████   5 |
| |Hero |  HERO NAME                 [       SELECT TARGET       ]              [E4]  [x] ██████  7 |
| |Bust |  CLASS TITLE               [ Mô tả ngắn 1-2 dòng • 2 AP ]             [E5]  (3) ██████ 11 |
| +-----+ [HP][CP][AP 3/3][Ammo]     [  [⌖]  [◉]  [🛡]  [⚔]  [💣]  ]             ^ Bottom-Right      |
|  Bottom-Left Heroic Card             Bottom-Center Command Dock                 Enemy Roster Rail |
+---------------------------------------------------------------------------------------------------+
```

### 2.2 Chi tiết 7 cụm HUD

| # | Cụm UI | Vị trí | Nội dung & hành vi | Ghi chú thẩm mỹ |
|---|---|---|---|---|
| **1** | **Objective Ribbon** | Trên – trái | Huy hiệu bước tròn `(1)`, 1 dòng mục tiêu ngắn gọn, icon sọ + bộ đếm (`0/1`), mũi tên thu gọn `[v]`. | Dải xanh đen mờ `alpha 0.84`, viền vát sáng cyan/vàng kim. Không kéo dài hết chiều ngang. |
| **2** | **Warp Surge / Threat Medallion** | Trên – giữa | Đồng hồ tròn nhô xuống hiển thị `%` Warp Surge / biến động chiến trường (hoặc đếm lượt đợt viện binh). | Viền tím Warp (`#9B4DFF`) nổi bật hẳn khỏi tông xanh của quân ta → tạo điểm nhấn thị giác & áp lực chiến thuật. |
| **3** | **Utility Icon Bar + `END TURN`** | Trên – phải | Hàng icon nhỏ gọn: `[i]` (Codex/Combat Log gộp chung), bật/tắt lưới/độ cao, xoay cam `Q`/`E`, gọi Drop Pod dự bị, Cài đặt. Kết thúc bằng nút **`END TURN`** màu xanh sáng rõ nhất góc trên phải. | Tách hoàn toàn khỏi đáy màn hình để tránh bấm nhầm khi chọn kỹ năng! |
| **4** | **Compact Squad Rail** | Giữa – trái | 4 thẻ ngang mỏng xếp dọc: dải chân dung cắt cận mắt/mũ, vòng tròn `AP` bên phải (`3`), thanh `HP` xanh sáng + số `HP`. Hover/chọn có viền sáng + thanh dọc báo hiệu; click để focus camera. | Cao mỗi thẻ chỉ `~44–50px`, rộng `~168px` → gần như không che sàn đấu. |
| **5** | **Active Hero Heroic Card** | Dưới – trái | Chân dung lớn **tràn viền trên khung (portrait silhouette overflow)** tạo chiều sâu 2.5D; Tên & Class in hoa; hàng dưới 4 chỉ số bằng icon: `HP 15/15`, `CP/WP 7/7`, vòng tròn **`AP 3/3`** nổi bật nhất, icon vũ khí/đạn. | Đây là mỏ neo nhận diện nhân vật. Khi đổi tướng, chân dung fade/slide nhẹ `0.15s`. |
| **6** | **Contextual Command Dock** | Dưới – giữa | Gồm 3 tầng gọn gàng: (a) Thanh tiêu đề ngữ cảnh (`SELECT TARGET` / `CONFIRM MOVE` / tên skill); (b) 1–2 dòng mô tả súc tích kèm hiệu ứng + số `AP`/`CP`; (c) Hàng nút **icon lớn, tương phản cao** (Bắn, Cận chiến, Skill tướng, Aegis Shield, Force Strike, Melta/Lựu đạn), có nút `+`/`-` thu gọn hoặc hotkey badge. | Chiều cao gọn ở đáy, không che unit trung tâm; trạng thái active có hào quang xanh sáng quanh ô icon. |
| **7** | **Enemy Roster Rail** | Dưới – phải | Stack dọc đối xứng bên trái nhưng dùng **tông xanh độc hại / đỏ** để phân phe tức thì: thẻ đầu tiên là Boss/Mục tiêu chính (icon tròn + tên), bên dưới là danh sách kẻ địch thấy được gồm icon tầm nhìn/LOS, icon vũ khí, khiên giáp, thanh `HP` xanh lá/vàng + số. | **Thay thế hoàn toàn** khung Auspex & Vox Combat Log chiếm ~25% màn hình bên phải hiện tại. |

### 2.3 Thanh máu tối giản & Floating Target Preview Card

- **Trạng thái bình thường (Idle):**
  - Quân ta: chỉ 1 thanh `HP` xanh cyan mảnh (`~48×5px`), viền tối sắc nét.
  - Kẻ địch: 1 thanh `HP` xanh lá/vàng + huy hiệu tròn nhỏ màu đỏ góc trái ghi số **Giáp/Stun** (không hiện chữ rườm rà trên đầu hàng loạt quái).
- **Khi hover / ngắm bắn kẻ địch (Target Preview):**
  - Nổi 1 **khung ngoặc góc (bracketed card)** ngay trên đầu mục tiêu:
    - Biểu tượng sọ/giáp bên trái + thanh `HP` có **đoạn sát thương dự kiến nhấp nháy màu đỏ (projected damage chunk)** + số `HP` còn lại bên phải.
    - Icon báo Crit / Execute / Phá giáp (Stun break) + gợi ý nút inspect (`[Y]`/`Chuột phải`).
- **Hiệu ứng khi tung đòn Cinematic (Execution / Boss kill):**
  - Toàn bộ HUD tự động **fade opacity xuống `0.0–0.15`** trong `0.25s` để khoe trọn góc máy cận cảnh.

---

## 3. Hệ thống Tactical Overlay 3D (Đẹp & Không làm rối sàn đấu)

Đây là yếu tố lớn nhất giúp ảnh tham chiếu nhìn "sạch và đắt tiền" hơn hẳn kiểu ô vuông tô màu truyền thống:

1. **Đường viền bao vùng di chuyển (Perimeter Contour Outline):**
   - **Hiện tại** (`scripts/3d/tactical_overlay_3d.gd`): tạo hàng chục `PlaneMesh` tô đặc alpha (`0.22–0.28`) khiến mặt đất bị lốm đốm như bàn cờ caro rẻ tiền.
   - **Mục tiêu:** Duyệt tập `reachable_tiles`; chỉ vẽ **cạnh biên (boundary edge)** nơi ô bên cạnh không nằm trong tập reachable. Render thành 1 `ArrayMesh`/ribbon phát sáng mảnh (`width 0.08–0.12`, HDR `emission 1.6`, nét đứt tinh tế hoặc nét liền mờ dần ở giữa).
   - Bên trong vùng reachable: giữ mặt đất **trong suốt hoàn toàn** (hoặc tint tối đa `alpha 0.04`).
2. **Đường đi cong phát sáng (Glowing Path Spline) + Con trỏ ô đích:**
   - Từ chân tướng đến ô hover: vẽ đường dẫn mượt (`Catmull-Rom` hoặc bo góc tại các điểm rẽ trên `tactical_pathfinder.gd`) bằng `energy_beam.gdshader` có hạt sáng chạy dọc theo hướng đi.
   - Tại ô đích: hiện **khung hình thoi/vuông vát góc phát sáng** + icon hành động nổi (`kiếm` / `tâm ngắm` / `bước chân`) + vòng tròn nhỏ ghi chi phí **`(1)` AP**.
3. **Vòng tròn chân đế (Ornate Unit Ground Rings):**
   - Quân địch: vòng mảnh xanh lá/đỏ ôm sát chân đế.
   - Quân ta thường: vòng kép trắng–cyan mảnh.
   - Quân ta đang chọn: **la bàn 2 vòng đồng tâm với 4 gạch hướng (compass ticks)** xoay rất chậm để mắt bắt ngay vị trí hero đang điều khiển.
4. **Biểu tượng Cover & Vật thể tương tác (Diegetic Callouts):**
   - Hover gần tường thấp / cột phá hủy: hiện biểu tượng **khiên nửa (Half Cover)** / **khiên đầy (Full Cover)** ngay trên bề mặt vật cản, kèm ký hiệu bị *Flank* (mất cover) nếu đường bắn vòng qua.
   - Các điểm chiến thuật (lò lửa nổ, bom Melta, objective, trụ sập được): gắn **icon tròn nền xanh-trắng nối dây chéo mảnh (tethered leader line)** chỉ đúng vào vật thể giống icon quả bom/kiếm bên phải ảnh tham chiếu.

---

## 4. Hệ thống màu sắc, Typography & Gothic Frame (Design Tokens)

Để vừa giữ bản sắc **Dark Angels** (lục bảo đậm, vàng cổ, đen đá obsidian) vừa đạt độ sáng rõ như **Chaos Gate**, khuyến nghị dùng bảng màu **Dark Angels × Ice-Cyan Tactical Hybrid**:

| Token | *Chaos Gate* gốc | Khuyến nghị Dark Angels | Ứng dụng |
|---|---|---|---|
| `UI_BG_SLATE` | `#0A141D` (`a=0.84`) | `#071114` (`a=0.84`) | Nền panel HUD mờ bán trong suốt |
| `UI_BORDER_PRIMARY` | `#29B6F6` | `#2CD8E6` | Viền chính khung HUD, highlight nút đang chọn |
| `UI_BORDER_GLOW` | `#72E4FF` | `#7EF2F8` | Viền sáng bên trong & HDR outer glow nhẹ |
| `UI_ACCENT_GOLD` | `#C8A85C` | `#D9B24C` | Đinh tán, huy hiệu gothic, chữ tên tướng/chiến dịch |
| `UI_EMERALD_ALLY` | `#257D9E` | `#1E8A5C` | Thanh nhấn phe Dark Angels, trạng thái sẵn sàng |
| `ENEMY_TOXIC` | `#84D928` | `#8DE02A` | Khung danh sách địch, vòng chân, HP quái thường |
| `DANGER_CRIMSON` | `#E03A2E` | `#E63C32` | Khiên giáp địch, sát thương dự kiến, cảnh báo nguy hiểm |
| `WARP_SURGE` | `#9E44FF` | `#A94EFF` | Đồng hồ tròn trên giữa (Warp Surge / Threat) |
| `TEXT_PRIMARY` | `#EAF6FF` | `#F0F5EE` | Chữ số & nội dung chính (tương phản cao) |
| `TEXT_MUTED` | `#96B0C2` | `#9AB0A8` | Nhãn phụ, chú thích nhỏ |

### Typography
- **Tiêu đề / Tên tướng / Banner hành động:** Font serif gothic/chữ hoa có giãn cách (`Cinzel Bold`, tracking `+0.08em`).
- **Số liệu chiến thuật (`HP`, `AP`, `CP`, `DMG`, `%`):** Sans-serif đậm, **tabular numerals** (`Segoe UI Semibold` / `Rajdhani` / `Barlow Condensed`) để các con số không nhảy bề ngang khi thay đổi.

### Kỹ thuật khung vát gothic (Thay `StyleBoxFlat` bo tròn đơn điệu)
Trong `scripts/ui/gothic_style.gd`, chuyển từ `corner_radius = 4` của `StyleBoxFlat` sang **1 trong 2 cách**:
1. **`StyleBoxTexture` (9-patch PNG SVG):** Vẽ sẵn bộ khung vát góc 45°, có rãnh rivet, đường sáng mảnh bên trong (inner bevel specular) và vầng glow ngoài `2–4px`. Nhanh, đẹp tuyệt đối và chạy mượt cả Desktop lẫn Web.
2. **Custom `CanvasItem` Shader (`shaders/hud_bevel_glow.gdshader`):** Cắt góc vát bằng SDF + chạy gradient ánh sáng nhẹ ở cạnh trên + scanline cực mờ (`alpha 0.03`) tạo cảm giác màn hình chiến thuật *Auspex/Cogitator* công nghệ cổ.

---

## 5. Nâng cấp Đồ họa 3D, Ánh sáng & Môi trường (`Godot 4.4 Forward+`)

### 5.1 Góc máy & Tỷ lệ nhân vật (`scripts/3d/tactical_camera.gd`)
Hiện tại `target_distance = 38.0` khiến mô hình lính bị nhỏ và xa, mất độ "đã" của đồ họa chi tiết.

| Thông số | Hiện tại | Khuyến nghị chuẩn *Chaos Gate* | Lý do |
|---|---|---|---|
| `fov` | `38.0°` | `36.0° – 40.0°` | Giữ đúng chất isometric có chiều sâu mà không méo lưới |
| `target_pitch` | `-44.0°` | `-40.0° – -44.0°` | Hơi hạ góc nhìn để thấy rõ mặt tường, bậc thang và giáp vai lính |
| `target_distance` | `38.0` | **`22.0 – 25.0`** | Nhân vật to gấp ~1.6×, thấy rõ từng chi tiết PBR & vũ khí |
| `MIN_DIST` / `MAX_DIST` | `12.0` / `48.0` | `10.5` / `40.0` | Cho phép soi sát khi cận chiến và kéo ra bao quát khi cần |
| **Execution Cam** | Chưa có | Zoom mượt xuống `10.5–12.0`, pitch `-20°` | Tạo khoảnh khắc điện ảnh khi kết liễu *Execute* hoặc hạ Boss |

### 5.2 Công thức Ánh sáng & `WorldEnvironment` (Godot 4.4 Forward+)

Đây là bước mang lại **nhảy vọt lớn nhất về độ đẹp** giống ảnh tham chiếu (vừa có sương khói huyền bí, vừa có điểm sáng ấm – lạnh tương phản rõ):

| Nhóm | Tham số Godot 4.4 | Giá trị đề xuất | Tác dụng thị giác |
|---|---|---|---|
| **Tonemap** | `tonemap_mode` | `ACES` (hoặc `AgX` để đèn neon không bị cháy màu) | Bóng sâu điện ảnh, vùng sáng chuyển mượt |
| | `tonemap_exposure` / `white` | `1.05` / `6.5` | Giữ chi tiết ở cả vùng tối và vùng lửa |
| **SSAO** | `ssao_enabled` | `true` | Tạo **bóng tiếp xúc (contact shadow)** dưới chân lính, thùng hàng, chân tường → hết cảm giác mô hình "lơ lửng" |
| | `ssao_radius` / `intensity` | `1.2` / `2.2` | Bóng kẽ đá và chân đồ vật đậm rõ, có khối |
| **SSIL** | `ssil_enabled` | `true` (Desktop) | Phản xạ ánh sáng màu cục bộ (lửa cam hắt lên gạch, bào tử xanh hắt lên đá) |
| **GI** | `sdfgi_enabled` hoặc `VoxelGI` | `true` (Desktop RTX 3060) | Ánh sáng nảy tự nhiên giữa các vách tường gothic |
| **Volumetric Fog** | `volumetric_fog_enabled` | `true` (Desktop) | Sương mù thể tích có chiều sâu không gian + tia sáng |
| | `volumetric_fog_density` | `0.015 – 0.025` | Đủ tạo không khí nhưng **không làm mờ lưới chiến thuật** |
| | `volumetric_fog_emission` | Màu rất tối (`0.04, 0.05, 0.03`) | Chống vùng bóng đổ bị đen kịt 100% |
| **FogVolume** | Cục bộ tại hố sâu / khu dịch bệnh | Density `0.06 – 0.12` | Làm nổi vùng vực thẳm và sào huyệt quái |
| **Glow / Bloom** | `glow_enabled` | `true` | Chỉ làm phát sáng các vật có năng lượng cao |
| | `glow_hdr_threshold` | `1.15` | **Chìa khóa!** Đá/đất thường không bị nhòe, chỉ lửa, plasma, đường viền HUD 3D và u độc mới bloom |
| | `glow_intensity` / `bloom` | `0.65` / `0.18` | Hào quang tinh tế, không chói mắt |
| **DoF (tùy chọn)** | `dof_blur_far_enabled` | Nhẹ (`distance ~42`, `amount ~0.04`) | Tạo chất "sa bàn miniature cao cấp" ở hậu cảnh |

**Bố trí đèn 3 lớp (Three-Layer Lighting) giống ảnh tham chiếu:**
1. **Key Light (`DirectionalLight3D`):** nắng xiên ấm (`#FFE0B2`, energy `1.4–1.6`), đổ bóng mềm (`shadow_blur ~1.2`) theo hướng chéo tạo đường bóng dài rõ trên gạch.
2. **Cool Sky Ambient:** môi trường trời lạnh nhẹ xanh–xám (`#546D84`) giúp mặt khuất sáng vẫn rõ khối mà tách biệt nhiệt độ màu với ánh nắng ấm.
3. **Practical Local Lights (`OmniLight3D`):** đặt đèn lửa cam–vàng nhấp nháy tại **lò lửa (braziers)** (`range 7–9`, `energy 2.4`), và đèn xanh độc/tím tại **mục tiêu Boss / ô Warp** → chính sự tương phản **nóng (cam lửa) vs lạnh (xanh ngọc/đá xám)** tạo nên chiều sâu như ảnh *Chaos Gate*.

### 5.3 Nâng cấp Kiến trúc & Kể chuyện môi trường (`scripts/3d/diorama_builder.gd`)

- **Cầu thang bậc 3D thật (Stepped Staircases):** Thay các dốc phẳng đơn điệu bằng cầu thang đá nhiều bậc có lan can vát và đinh tán đồng (giống cụm cầu thang bên trái ảnh tham chiếu).
- **Barricade & Tường che kiểu Gothic có khe sáng:** Các tấm chắn low-cover được trang trí khung đồng gỉ, sọc công nghiệp và khe thông gió phát sáng mờ từ bên trong.
- **Cụm Prop storytelling quanh điểm nóng:** Lò lửa đá có `GPUParticles3D` (ngọn lửa + tàn lửa bay lên), hòm đạn/vật tư quân sự, bao cát xếp lớp, xác máy móc, và ổ dịch/biến dị phát quang ở mục tiêu chính (tương ứng *Bloomspawn* trong ảnh).
- **Lớp `Decal` phá lưới caro (Grid-Breaking Decals):** Trải thêm các `Decal` vết cháy xém, hố bom, gạch vỡ, vết dầu/bào tử loang ngang qua ranh giới các ô để triệt tiêu cảm giác "ô vuông lặp lại máy móc".
- **Mở rộng viền bản đồ (Perimeter World Skirt):** Đừng để map 18×14 kết thúc đột ngột như một tảng bánh lơ lửng; thêm tường vách, cột đổ, bụi rậm/máy móc mờ dần vào sương mù thể tích ở 4 phía ngoài vùng chơi.

### 5.4 Độ tương phản vật liệu & Viền sáng nhân vật (`scripts/3d/unit_actor_3d.gd`)

- **Tách Roughness/Metallic rõ ràng giữa 3 nhóm vật liệu:**
  - *Đá / cát / gỗ:* `roughness 0.85–0.96`, `metallic 0.0–0.05` (lì, không bóng giả).
  - *Giáp Space Marine / kim loại đồng:* `metallic 0.55–0.78`, `roughness 0.30–0.44` (bắt sáng viền cạnh).
  - *Sinh học / Xenos / bùn độc:* `roughness 0.14–0.28` + `clearcoat` (ướt, nhầy, phản chiếu đốm sáng lửa cực đẹp).
- **Fresnel Rim Light nhẹ trên mô hình `.glb` tướng:** Áp thêm lớp shader `next_pass` hoặc chỉnh fresnel cyan/trắng ấm cường độ thấp (`0.18–0.28`) để giáp tối màu của *Dark Angels* luôn bật dáng rõ ràng dù đứng trong bóng râm.

---

## 6. Gap Analysis — Ánh xạ trực tiếp vào mã nguồn hiện tại

| Thành phần cần nâng cấp | File hiện có | Hiện trạng | Cần thay đổi |
|---|---|---|---|
| **Theme & Khung Gothic** | `scripts/ui/gothic_style.gd` | `StyleBoxFlat` bo góc đơn giản, tông vàng–đen cổ điển | Thêm bảng màu hybrid Cyan/Gold, `StyleBoxTexture` 9-patch vát 45° + glow nhẹ + font tabular numbers |
| **Bố cục HUD 7 cụm** | `scripts/ui/battle_hud.gd` *(1,257 dòng)* | Thanh trên dài + khung *Auspex/Combat Log* lớn bên phải chiếm tầm nhìn | Gỡ side panel phải; dựng 7 cụm bám viền: Objective ribbon, Warp medallion tròn, `END TURN` góc trên phải, Squad rail trái, Hero card tràn viền dưới-trái, Command dock icon dưới-giữa, Enemy roster rail dưới-phải |
| **Thanh HP & Target Preview** | `scripts/ui/unit_markers_overlay.gd` *(564 dòng)* | Vẽ marker nổi + tag chữ | Tối giản thanh HP khi idle; làm Floating Target Preview Card có **đoạn sát thương dự kiến màu đỏ**, huy hiệu giáp tròn, dây neo icon vật thể tương tác |
| **Overlay mặt đất** | `scripts/3d/tactical_overlay_3d.gd` *(327 dòng)* + `shaders/tactical_tile.gdshader` | Rải từng ô vuông `PlaneMesh` alpha đặc | Thay bằng **Perimeter Contour Outline** + **Path Spline phát sáng** + con trỏ thoi `(1)` + vòng chân la bàn 2 lớp |
| **Camera & Execute Cam** | `scripts/3d/tactical_camera.gd` *(165 dòng)* | `distance = 38.0` quá xa | Hạ default xuống `22–25`, nâng `MIN_DIST` linh hoạt, thêm API `play_execution_cam()` kết hợp fade HUD |
| **Ánh sáng, Sương & Diorama** | `scripts/3d/diorama_builder.gd` *(1,841 dòng)* | Có texture PBR + magma/acid + sương cơ bản | Bật & tinh chỉnh `ACES`/`SSAO`/`SSIL`/`Volumetric Fog`/`HDR Glow threshold 1.15`; thêm cầu thang 3D, barricade đồng gỉ, `Decal` hố bom/rác, `OmniLight3D` lò lửa, mở rộng perimeter skirt |
| **Vật liệu & Rim nhân vật** | `scripts/3d/unit_actor_3d.gd` *(573 dòng)* | Đã load 16 `.glb` Rigged PBR | Gắn Fresnel rim-light nhẹ cho hero `.glb`, cân chỉnh roughness/clearcoat phân biệt rõ 3 nhóm vật liệu |
| **Shader mới cần thêm** | `shaders/` | Có 4 shader (`energy_beam`, `hazard_fluid`, `miniature_sprite`, `tactical_tile`) | Thêm `perimeter_line.gdshader` (viền vùng đi + dashed glow), `hud_bevel_glow.gdshader` (tùy chọn cho khung UI) |

---

## 7. Lộ trình triển khai theo giai đoạn & Hiệu năng

### Lộ trình 3 Phase (Ưu tiên hiệu quả thị giác nhanh nhất)

- **Phase 1 — "Nhảy vọt thị giác tức thì" (Quick Wins):**
  1. Kéo default camera gần lại (`target_distance = 23.0`, `pitch = -42°`).
  2. Tinh chỉnh `WorldEnvironment` (ACES, SSAO đậm rõ, Volumetric Fog density thấp + `FogVolume`, HDR Glow `threshold = 1.15`).
  3. Đặt `OmniLight3D` lửa cam nhấp nháy tại lò lửa & đèn tương phản ở objective.
  4. Nâng cấp `tactical_overlay_3d.gd` sang **đường viền bao mảnh (perimeter contour)** + **path spline phát sáng** + vòng chân la bàn.
- **Phase 2 — Tái thiết kế HUD chuẩn *Chaos Gate* (Đẹp & Dễ nhìn):**
  1. Vẽ bộ asset 9-patch góc vát cyan/gothic + cập nhật `gothic_style.gd`.
  2. Làm lại `battle_hud.gd` theo bố cục 7 cụm gọn sát viền; đưa *Vox Combat Log* vào popup/drawer bật từ nút `[i]`.
  3. Hoàn thiện *Floating Target Preview Card* (preview sát thương nhấp nháy đỏ) & dọn gọn thanh HP trên đầu.
- **Phase 3 — Nâng cấp Sa bàn AAA & Chất điện ảnh:**
  1. Cầu thang đá 3D thật, barricade đồng gỉ, cụm prop storytelling, `Decal` hố bom/rác/dịch lan, mở rộng viền bản đồ hòa vào sương mù.
  2. Fresnel rim-light trên mô hình `.glb` tướng + phân tách PBR rõ nét.
  3. Góc máy cận cảnh *Execution Camera* tự động fade HUD khi kết liễu *Execute* hoặc hạ Boss.

### Lưu ý Hiệu năng & Tương thích (Desktop Forward+ vs Web HTML5)
- **Desktop Windows (Forward+, ví dụ RTX 3060):** Bật đầy đủ `SSAO`, `SSIL`, `SDFGI`, `Volumetric Fog`, `Glow` và `OmniLight3D` động — chạy mượt 60 FPS+.
- **Web HTML5 (GL Compatibility):** Tự động kiểm tra renderer (`RenderingServer.get_current_rendering_method() == "gl_compatibility"`) để tắt các tính năng chỉ hỗ trợ trên Forward+ (`Volumetric Fog`, `SDFGI`, `SSIL`), thay bằng sương mù khoảng cách (`fog_enabled`) + fake light halo billboard + 9-patch HUD và perimeter contour vẫn đẹp rực rỡ!
- **Tùy chọn trong Settings:** Thêm preset đồ họa `Low / Medium / High (Ultra Diorama)` để người chơi máy yếu tự giảm `SSAO` / `Volumetric Fog` nếu cần.

---

## Tài liệu tham chiếu đã khảo sát
- *Warhammer 40,000: Chaos Gate – Daemonhunters* — Official Site & UI/Art Direction notes (Complex Games / Frontier Foundry)
- Phân tích UI/UX HUD: tách biệt Warp Surge meter, Squad Cards, Enemy Sidebar, Deterministic combat preview & diegetic tactical overlays
- Godot 4.4 Official Documentation: *Environment & Post-Processing (ACES/AgX, SSAO, SSIL, SDFGI, Volumetric Fog, Glow HDR Threshold)* cho game chiến thuật 3D Isometric (Forward+)
