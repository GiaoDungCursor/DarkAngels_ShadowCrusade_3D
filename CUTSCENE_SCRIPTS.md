# Kịch bản Cutscene 3D — *Dark Angels: Shadow Crusade 3D*

Tài liệu thiết kế toàn bộ hệ thống **Cutscene điện ảnh 3D thời gian thực (In-Engine Real-Time Cutscenes)** chạy trực tiếp trên sa bàn Godot 4.4 Forward+ khi **vào màn (Intro)** và **kết thúc màn (Victory / Defeat Outro)**, kết hợp **màn hình Loading bất đồng bộ (`SceneTransition`)** giúp hết hẳn tình trạng đứng game khi chuyển cảnh.

---

## 1. Kiến trúc Cutscene & Nguyên tắc UX

- **Real-time 3D Choreography:** Không dùng video nặng file — camera lướt trực tiếp trên chính sa bàn PBR vừa nạp, diễn hoạt hoạt ảnh `.glb` thật (`cast`, `melee`, `shoot`, `stun`), kích hoạt VFX (`drop_pod`, `explosion`, `psychic_wave`, `heal_beam`) và SFX qua `AudioManager`.
- **Trình bày chuẩn *Chaos Gate*:**
  - 2 dải đen **Letterbox** trên/dưới (`84px`) viền chỉ sáng Ice-Cyan / Gold mảnh.
  - **Title Card** mờ xuất hiện ở Shot 1 (*Operation Title + Sector*).
  - Thanh hội thoại dưới gồm: **Chân dung tướng/Boss (`66×66`)**, Tên & Vai trò (font `Cinzel`), Phụ đề hiện chữ mượt (typewriter `visible_ratio`).
- **Luôn Skip an toàn:** Nút **`SKIP [SPACE]`** luôn hiện góc dưới-phải; hỗ trợ phím `SPACE`, `ESC`, `ENTER`. Mọi `await` đều kiểm tra mã `_play_serial` → **không bao giờ kẹt/treo game** kể cả khi bấm Skip liên tục.
- **Tối đa thời lượng:** Intro `~8–9 giây` (3 shot súc tích), Victory/Defeat Outro `~3.8–4.5 giây` (1–2 shot cao trào) rồi mở thẳng màn `ResultOverlay`.

---

## 2. Kịch bản chi tiết 4 Chiến dịch (Intro / Victory / Defeat)

### Operation I — *Ashen Landing* (`op1_ashen_landing`)
**Bối cảnh:** Rặng đá tro tàn tây, cầu sắt bắc qua khe magma rực đỏ, 3 pháo đài Ork.

#### Intro (3 Shots — ~8.5s)
1. **Shot 1 — Toàn cảnh chiến trường (`2.8s`)**
   - *Camera:* Quét rộng từ trên cao dọc theo khe magma & 3 pháo đài Ork (`yaw 36° → 18°`, `pitch -38°`, `dist 28 → 25`).
   - *VFX / SFX:* Tiếng kèn báo trận (`play_turn_horn`), tia lửa bay.
   - *Title Card:* `OPERATION I • ASHEN LANDING` / `CALIBAN ECHO SECTOR`
   - *Người nói:* **Captain Azrael Varro** *(Strike Force Master)*
   - *Thoại:* `"Three Ork bastions fortify the magma ridge. Breach the bridges and break their line."`
2. **Shot 2 — Lộ diện Boss (`3.0s`)**
   - *Camera:* Zoom cận **Warboss Grimjaw** (`pitch -22°`, `dist 13.5`).
   - *Diễn hoạt / VFX:* Grimjaw vung rìu (`play_melee_anim`) + chấn động nổ cam (`spawn_explosion`).
   - *Người nói:* **Warboss Grimjaw** *(Ork Warlord)*
   - *Thoại:* `"WAAAGH! Tin-cans dropped right into da furnace! Crump 'em all, boyz!"`
3. **Shot 3 — Tập kết đội hình (`2.7s`)**
   - *Camera:* Chuyển về góc 3/4 phía trước tiểu đội Dark Angels (`pitch -26°`, `dist 13.0`).
   - *Diễn hoạt / VFX:* Drop Pod chấn động (`spawn_drop_pod`) + `play_orbital_drop`.
   - *Người nói:* **Captain Azrael Varro** *(Strike Force Master)*
   - *Thoại:* `"Sons of the Lion — advance and purge. No mercy, no retreat!"`

#### Victory Outro (~4.0s)
- *Camera:* Zoom chiến thắng vào Azrael Varro (`pitch -22°`, `dist 12.0`).
- *Diễn hoạt / VFX:* Azrael nâng vũ khí (`play_cast_anim`) + cột sáng hồi phục vàng/lục (`spawn_heal_beam`).
- *Người nói:* **Captain Azrael Varro**
- *Thoại:* `"The ash ridge is ours. Return to Swordfall — the crusade presses onward!"`

#### Defeat Outro (~3.8s)
- *Camera:* Kéo chậm lùi xa khỏi vị trí đội hình (`pitch -46°`, `dist 29.0`).
- *Người nói:* **Warboss Grimjaw**
- *Thoại:* `"Ha! Too slow, beakies! Da ridge burns red for da WAAAGH!"`

---

### Operation II — *Hive Catacombs* (`op2_hive_catacombs`)
**Bối cảnh:** Hành lang thép rỉ bắc qua hố acid xanh lục độc hại dưới lòng Hive.

#### Intro (3 Shots — ~8.5s)
1. **Shot 1 — Hố Acid & Synaptic Beacon (`2.8s`)**
   - *Camera:* Quét dọc cầu sắt qua làn sương xanh độc.
   - *Title Card:* `OPERATION II • HIVE CATACOMBS` / `SUB-SECTOR IX`
   - *Người nói:* **Brother Iolan** *(Hellblaster Purifier)*
   - *Thoại:* `"Acid vents below, xenos biofilm ahead. Watch the catwalks — they ambush from the dark."`
2. **Shot 2 — Lộ diện Broodlord Patriarch (`3.0s`)**
   - *Camera:* Zoom cận **Broodlord Patriarch** bên cạnh Synaptic Beacon.
   - *Diễn hoạt / VFX:* Sóng tâm linh xanh ngọc (`spawn_psychic_wave`) + `play_psychic`.
   - *Người nói:* **Broodlord Patriarch** *(Hive Apex)*
   - *Thoại:* `"...The Hive Mind feels your footsteps. Feed the brood, sons of steel..."`
3. **Shot 3 — Sẵn sàng khai hỏa (`2.7s`)**
   - *Camera:* Cận đội hình Dark Angels ở đầu cầu.
   - *Diễn hoạt / VFX:* Tia plasma nạp đạn (`spawn_heal_beam` cyan).
   - *Người nói:* **Brother Iolan** *(Hellblaster Purifier)*
   - *Thoại:* `"Shatter the Synaptic Beacon and burn the Patriarch. Plasma coils hot!"`

#### Victory Outro (~4.0s)
- *Người nói:* **Brother Iolan** — `"The brood-link is severed. These catacombs will burn clean."`

#### Defeat Outro (~3.8s)
- *Người nói:* **Broodlord Patriarch** — `"...Biomass reclaimed. The catacombs belong to the Hive..."`

---

### Operation III — *Gothic Basilica* (`op3_gothic_basilica`)
**Bối cảnh:** Đại thánh đường đá cẩm thạch nhiều bậc, cột đá có thể phá hủy.

#### Intro (3 Shots — ~8.5s)
1. **Shot 1 — Chính điện đổ nát (`2.8s`)**
   - *Camera:* Bay chậm dọc hàng cột đá cẩm thạch dưới ánh vàng cổ.
   - *Title Card:* `OPERATION III • GOTHIC BASILICA` / `SANCTUM NAVE`
   - *Người nói:* **Apothecary Marek** *(Inner Circle)*
   - *Thoại:* `"The Fallen Cipher lies inside the nave. Take the high ground and guard every flank."`
2. **Shot 2 — Khu thánh tích & Địch phục kích (`3.0s`)**
   - *Camera:* Zoom về điểm Cipher / Extraction.
   - *Diễn hoạt / VFX:* Ánh sáng thánh tích vàng (`spawn_heal_beam`).
   - *Người nói:* **Sergeant Rusk** *(Ravenwing Shadowblade)*
   - *Thoại:* `"Heretic pickets ahead. Get the Cipher out — two brothers to extraction seals it."`
3. **Shot 3 — Lời thề Inner Circle (`2.7s`)**
   - *Camera:* Quay lại đội hình xuất phát.
   - *Người nói:* **Captain Azrael Varro**
   - *Thoại:* `"None shall read our secrets. Move swiftly, brothers!"`

#### Victory Outro (~4.0s)
- *Người nói:* **Apothecary Marek** — `"Cipher secured. The Chapter's honour remains unbroken."`

#### Defeat Outro (~3.8s)
- *Người nói:* **Sergeant Rusk** — `"Fallback... the nave is overrun. We will return with fire."`

---

### Operation IV — *Warp Sanctum* (`op4_warp_sanctum`)
**Bối cảnh:** Đá obsidian đen huyền treo lơ lửng trên vực tím Warp, 2 Warp Relays.

#### Intro (3 Shots — ~8.5s)
1. **Shot 1 — Thánh điện Warp (`2.8s`)**
   - *Camera:* Quét rộng trên sàn obsidian nứt sáng tím.
   - *Title Card:* `OPERATION IV • WARP SANCTUM` / `THE RIFT HEART`
   - *Người nói:* **Codicier Galen** *(Librarian of Interromancy)*
   - *Thoại:* `"The veil is tearing apart! Shatter both Warp Relays before the rift consumes this world."`
2. **Shot 2 — Lộ diện Fallen Lord Malakor (`3.0s`)**
   - *Camera:* Zoom cận **Fallen Lord Malakor** giữa ánh tím rực.
   - *Diễn hoạt / VFX:* Sóng Warp tím (`spawn_psychic_wave`) + `play_cast_anim`.
   - *Người nói:* **Fallen Lord Malakor** *(Lord of Betrayal)*
   - *Thoại:* `"At last, my 'brothers' come to kneel! Caliban's ashes shall swallow you whole!"`
3. **Shot 3 — Quyết chiến cuối cùng (`2.7s`)**
   - *Camera:* Zoom anh hùng vào đội hình Dark Angels.
   - *Người nói:* **Captain Azrael Varro**
   - *Thoại:* `"Your treachery ends tonight, Malakor. For the Lion — EXECUTE!"`

#### Victory Outro (~4.0s)
- *Người nói:* **Captain Azrael Varro** — `"The rift collapses. Justice is delivered — sector purged!"`

#### Defeat Outro (~3.8s)
- *Người nói:* **Fallen Lord Malakor** — `"The Lion sleeps... and the Warp claims his sons!"`

---

## 3. Liên kết mã nguồn triển khai

- `scripts/autoload/scene_transition.gd` — Màn hình Loading bất đồng bộ (`load_threaded_request`) chống đứng khi vào/ra màn.
- `scripts/ui/cutscene_overlay.gd` — Letterbox điện ảnh, Title Card, Portrait + Typewriter Subtitle, nút `SKIP [SPACE]`.
- `scripts/3d/cutscene_director_3d.gd` — Bộ điều phối 3-shot Intro + Victory/Defeat Outro cho cả 4 Operations.
- `scripts/3d/battle_scene_3d.gd` — Khởi tạo sa bàn & spawn `.glb` theo batch mỗi frame (`_init_battle_async()`), khóa chống kích hoạt trùng `mission_ended`, chạy Outro trước khi hiện `ResultOverlay`.
- `scripts/ui/result_overlay.gd` — Giao diện vát góc *Chaos Gate*, khóa double-click nút điều hướng, fade-in mượt.
