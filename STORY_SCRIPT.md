# DARK ANGELS: SHADOW CRUSADE 3D
## Campaign Story Script — *"The Echo of Caliban"*

> **Thể loại:** Grimdark Tactical Sci-Fi (*Warhammer 40,000: Chaos Gate – Daemonhunters*-inspired)  
> **Cấu trúc:** Prologue + 4 Hồi Chiến dịch (Mỗi hồi gồm Intro, Mid-Battle Beat, Victory/Defeat Outro) + Grand Epilogue (**14 cảnh cốt truyện chính** + **4 cảnh Defeat Outro** = **18 Scene IDs**)  
> **Dữ liệu runtime:** [story_script.gd](file:///C:/Users/Admin/.gemini/antigravity/scratch/dark_angels_3d_godot/scripts/core/story_script.gd)

---

## 1. Tóm tắt tổng thể (Vietnamese Overview)

Từ chiến hạm **Strike Cruiser *Swordfall***, Captain **Azrael Varro** dẫn dắt đội đặc nhiệm liên quân Deathwing–Greenwing–Ravenwing tiến vào **Caliban Echo Sector** — vùng không gian rách nát vang vọng mật mã cổ của Quân đoàn Thứ Nhất (*First Legion*). Những tưởng chỉ là chiến dịch dẹp loạn Ork tại **Ashen Landing**, đội đặc nhiệm lần theo dấu vết công nghệ cổ bị bán đứng, phát hiện một **Synaptic Beacon** được khắc phù hiệu Calibanite giữa lòng **Hive Catacombs** đầy Tyranid, đoạt lại **Fallen Cipher** trong thánh đường **Gothic Basilica**, và cuối cùng đối đầu **Fallen Lord Malakor** ngay tại trái tim khe nứt **Warp Sanctum**.

| Hồi | Địa điểm | Kẻ thù chính | Bước ngoặt cốt truyện (Mid-Battle) |
| --- | --- | --- | --- |
| **Prologue** | *Strike Cruiser Swordfall* | Mật mã *Unforgiven* bí ẩn | Bắt được tín hiệu cổ từ Caliban Echo Sector — mệnh lệnh *Inner Circle* được kích hoạt. |
| **Act I** | **I. Ashen Landing** | **Warboss Grimjaw** & 3 Ork Bastions | Phá 3 căn cứ hoặc hạ Grimjaw ≤60% HP → Grimjaw lỡ miệng tiết lộ kẻ "giáp đen" đã mua chuộc hắn. |
| **Act II** | **II. Hive Catacombs** | **Broodlord Patriarch** & Synaptic Beacon | Phá Beacon hoặc hạ Patriarch ≤60% HP → Galen phát hiện rune Calibanite cài bên trong Beacon. |
| **Act III** | **III. Gothic Basilica** | Heretic Astartes, Chaos Havocs | Nhặt **Fallen Cipher** → giải mã ra cái tên **Malakor**, kẻ phản bội của Caliban cũ. |
| **Act IV** | **IV. Warp Sanctum** | **Fallen Lord Malakor** & 2 Warp Relays | Phá 2 Relay hoặc hạ Malakor ≤60% HP → đối thoại sinh tử về sự im lặng của The Lion & phán quyết. |
| **Epilogue** | *Strike Cruiser Swordfall* | — | Phong ấn Cipher vào hầm kín của The Rock; *Swordfall* tiếp tục cuộc săn trong Imperium Nihilus. |

---

## 2. Character Voice Bible (Nhân vật & Giọng thoại)

| Nhân vật | Vai trò / Cánh | Giọng điệu đặc trưng | Accent |
| --- | --- | --- | --- |
| **Azrael Varro** | Master of the Strike Force (Deathwing) | Trầm tĩnh, mệnh lệnh thép, nặng gánh bí mật Inner Circle. | Gold `#F2C957` |
| **Brother Iolan** | Hellblaster Purifier (Greenwing) | Nhiệt huyết, cuồng hỏa lực plasma, thẳng thắn chiến trường. | Ice Cyan `#5AE8FF` |
| **Apothecary Marek** | Apothecary (Deathwing) | Kỷ luật, bảo toàn Gene-Seed và danh dự Quân đoàn, điềm tĩnh. | Emerald `#52F09A` |
| **Sergeant Rusk** | Ravenwing Shadowblade (Ravenwing) | Sắc bén, thực dụng, trinh sát nhanh, cảnh báo sườn và phục kích. | Cyan `#64DCFF` |
| **Brother Soren** | Heavy Intercessor (Greenwing) | Kiên cố như tường thành, giọng trầm nặng, giữ trận địa. | Sage `#8EE8B0` |
| **Codicier Galen** | Librarian of Interromancy (Inner Circle) | Huyền bí, nhạy cảm trước Warp, hay nhắc đến bóng ma Caliban. | Violet `#C088FF` |
| **Warboss Grimjaw** | Ork Warlord (Op I) | Ồn ào, thô bạo, *Ork speak* (`da`, `crump`, `beakies`, `WAAAGH!`). | Ember `#FF8029` |
| **Broodlord Patriarch** | Hive Apex (Op II) | Thì thầm tâm linh lạnh lẽo, tập thể *Hive Mind*. | Toxic Green `#52F56B` |
| **Fallen Lord Malakor** | Lord of Betrayal (Op IV) | Cay đắng, kiêu hãnh, ám ảnh ngày Caliban tan vỡ. | Warp Violet `#EC50E8` |

---

## 3. Detailed Shot-by-Shot Screenplay (14 Main Cutscenes + 4 Defeat Outros)

### Scene 01 — `prologue` (Storyboard • 5 Shots)
*Tóm tắt: Trên cầu chỉ huy chiến hạm Swordfall, đội đặc nhiệm bắt được mật mã cổ của First Legion từ rìa tinh khu Caliban Echo.*

| Shot | Backdrop | Speaker | VFX / SFX | Dialogue (In-Game EN) |
| ---: | --- | --- | --- | --- |
| 1 | `bg_war_room.png` | Azrael Varro | `play_turn_horn` | *"Caliban Echo Sector — dead border space, yet its astropathic choir screams our oldest cipher. Every brother seals his vox."* |
| 2 | `bg_war_room.png` | Codicier Galen | `play_psychic` | *"I feel iron and ash behind that signal, Captain. A First Legion oath-key, twisted by warp-static and blood."* |
| 3 | `bg_main_menu.png` | Apothecary Marek | `""` | *"If even one traitor wears the dark plate of Caliban, the Chapter's secrets bleed into the dark. We answer alone."* |
| 4 | `bg_main_menu.png` | Sergeant Rusk | `""` | *"Ork scrap-fleets already swarm the outer ridge at Ashen Landing. They're digging too deep for green-skins."* |
| 5 | `bg_war_room.png` | Brother Soren | `play_orbital_drop` | *"Then let our heavy bolters clear the gate. Drop pods are armed, Captain — say the word and Swordfall strikes."* |

---

### Act I — Operation I: Ashen Landing (`mission_idx = 0`)

#### Scene 02 — `op1_intro` (3D • 5 Shots)
*Tóm tắt: Đổ bộ xuống sườn núi dung nham Ashen Landing; đối diện 3 pháo đài Ork và Warboss Grimjaw.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `overview` | Azrael Varro | `play_turn_horn` | *"Ashen Landing confirmed. Three fortified Ork bastions choke the magma ridge — breach the bridges and shatter their line."* |
| 2 | `hero:iolan` | Brother Iolan | `plasma_shot` / `play_plasma` | *"Heat signatures spiking across the chasm. Plasma coils singing green — say when, Captain, and I'll melt their scrap!"* |
| 3 | `boss` | Warboss Grimjaw | `explosion` / `play_explosion` + `melee` | *"WAAAGH! Shiny beakies dropped straight into da furnace! Da black-armored git paid good teef for dis ridge — crump 'em all!"* |
| 4 | `landmark` | Sergeant Rusk | `bolter_burst` / `play_bolter` | *"Did you hear him? 'Black-armored git.' Focus those fuel bastions first — break their supply and cut Grimjaw off!"* |
| 5 | `squad` | Azrael Varro | `drop_pod` / `play_orbital_drop` | *"Sons of the Lion — hold discipline and take the high ground. No mercy, no retreat!"* |

#### Scene 03 — `op1_mid_bases` (3D Mid-Battle • 3 Shots)
*Trigger: Phá cả 3 Ork Bases HOẶC Grimjaw ≤60% HP (khi trận đấu vẫn đang tiếp diễn).*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `boss` | Warboss Grimjaw | `explosion` / `play_explosion` + `melee` | *"Grr! My proppa burna-forts! Dat sneaky hood-boy promised his dark-steel shiny shootas would fry yer tin-cans!"* |
| 2 | `hero:marek` | Apothecary Marek | `heal` / `play_heal` | *"Hooded... dark steel. Captain, that is no rogue merchant. An agent of the Fallen supplied this WAAAGH!"* |
| 3 | `hero:azrael_varro` | Azrael Varro | `""` / `play_turn_horn` | *"Then silence the brute before another word slips into open vox. Break Grimjaw and seize his ridge!"* |

#### Scene 04 — `op1_victory` (3D • 2 Shots)
| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `squad` | Azrael Varro | `heal` / `play_victory` + `cast` | *"Grimjaw is dust and the ash ridge burns under our banner. Swordfall confirms the surface perimeter clear."* |
| 2 | `hero:iolan` | Brother Iolan | `""` / `play_psychic` | *"Bad news beneath the grates, Captain — cold xenos clicks rising from Sub-Sector IX. We're dropping into the Hive Catacombs."* |

#### Defeat Variant — `op1_defeat` (3D • 1 Shot)
- **Warboss Grimjaw:** *"Ha! Too slow, beakies! Da magma ridge stays red for da WAAAGH!"*

---

### Act II — Operation II: Hive Catacombs (`mission_idx = 1`)

#### Scene 05 — `op2_intro` (3D • 5 Shots)
*Tóm tắt: Luồn qua các cầu dẫn axit của Hive Catacombs; phá Synaptic Beacon và thanh trừng Broodlord Patriarch.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `overview` | Brother Iolan | `play_turn_horn` | *"Acid vents boiling beneath the catwalks, bio-slime thick on the steel. Stay tight — these shadows hunt in packs."* |
| 2 | `hero:marek` | Apothecary Marek | `heal` / `play_heal` | *"My narthecium flags Imperial promethium mixed inside the spore haze. This infestation didn't arrive by accident."* |
| 3 | `boss` | Broodlord Patriarch | `psychic` / `play_psychic` + `cast` | *"...Old iron, fresh gene-seed... The master in black promised us a feast beneath the vaulted dark..."* |
| 4 | `hero:rusk` | Sergeant Rusk | `bolter_burst` / `play_bolter` | *"Brood-kin flanking every narrow span. Guard your corners and keep sightlines down the grates."* |
| 5 | `squad` | Brother Iolan | `thermal_vent` / `play_plasma` | *"Shatter that Synaptic Beacon and roast the Patriarch. Coils hot — purge the hive clean!"* |

#### Scene 06 — `op2_mid_beacon` (3D Mid-Battle • 3 Shots)
*Trigger: Phá Synaptic Beacon HOẶC Broodlord ≤60% HP.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `landmark` | Apothecary Marek | `psychic` / `play_psychic` | *"By the Lion — the Synaptic Beacon core is wired with pre-Heresy Calibanite runes! A human hand built this lure!"* |
| 2 | `boss` | Broodlord Patriarch | `psychic` / `play_psychic` + `cast` | *"...The leash snaps! Tear their bone-white armor from their backs!"* |
| 3 | `hero:azrael_varro` | Azrael Varro | `""` / `play_turn_horn` | *"It was a living shield protecting the Basilica above. Sever the Patriarch now and take the upper stairs!"* |

#### Scene 07 — `op2_victory` (3D • 2 Shots)
| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `squad` | Brother Iolan | `thermal_vent` / `play_victory` | *"The brood-link shatters and the shriek goes quiet. These catacombs will burn sterile by dawn."* |
| 2 | `hero:marek` | Apothecary Marek | `heal` / `play_turn_horn` | *"Carrier wave isolated — the rune-signal terminates directly inside the Gothic Basilica's high altar."* |

#### Defeat Variant — `op2_defeat` (3D • 1 Shot)
- **Broodlord Patriarch:** *"...Biomass reclaimed. The catacombs belong to the Hive..."*

---

### Act III — Operation III: Gothic Basilica (`mission_idx = 2`)

#### Scene 08 — `op3_intro` (3D • 5 Shots)
*Tóm tắt: Tiến vào thánh đường Gothic Basilica, đối đầu Heretic Astartes và đoạt lại Fallen Cipher trên bàn thờ cao.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `overview` | Apothecary Marek | `play_turn_horn` | *"The Grand Nave. Dust, shattered saints, and the Fallen Cipher waiting upon the high altar above those stairs."* |
| 2 | `hero:rusk` | Sergeant Rusk | `bolter_burst` / `play_bolter` | *"Heretic Astartes entrenched across both flanks — Havocs watching the center aisle. Smoke and speed keep us breathing."* |
| 3 | `hero:soren` | Brother Soren | `""` / `play_bolter` | *"Give me the marble colonnades and I'll anchor the nave. Nothing crosses my firing lane alive."* |
| 4 | `landmark` | Azrael Varro | `psychic` / `play_psychic` | *"Whoever left that reliquary wants our brothers to read it. Stay sharp — it smells like a trap woven from regret."* |
| 5 | `squad` | Azrael Varro | `""` / `play_orbital_drop` | *"Take the Cipher and fight straight to the extraction pads. Two brothers clear seals our prize!"* |

#### Scene 09 — `op3_mid_cipher` (3D Mid-Battle • 3 Shots)
*Trigger: Ngay khi 1 Hero nhặt được Fallen Cipher trên bàn thờ.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `hero:marek` | Apothecary Marek | `heal` / `play_psychic` | *"Cipher unlocked! Read that name, Captain... Malakor. Veteran Sergeant of the old Order on Caliban."* |
| 2 | `hero:azrael_varro` | Azrael Varro | `""` / `play_turn_horn` | *"Malakor survived the breaking... and built the Warp Sanctum to broadcast our shame across the sector."* |
| 3 | `hero:rusk` | Sergeant Rusk | `bolter_burst` / `play_bolter` | *"Save the eulogy for Swordfall! Heretics closing from the arches — sprint to the extraction pad now!"* |

#### Scene 10 — `op3_victory` (3D • 2 Shots)
| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `squad` | Apothecary Marek | `heal` / `play_victory` | *"Cipher sealed in triple-warded lead. The Chapter's honor leaves this basilica unbroken."* |
| 2 | `hero:azrael_varro` | Azrael Varro | `""` / `play_turn_horn` | *"Coordinates decoded — the Warp Sanctum awaits. Swordfall, plot final orbital insertion over the Rift Heart."* |

#### Defeat Variant — `op3_defeat` (3D • 1 Shot)
- **Sergeant Rusk:** *"Fall back... the nave is overrun. Seal the crypt — we return with orbital fire."*

---

### Act IV — Operation IV: Warp Sanctum (`mission_idx = 3`)

#### Scene 11 — `op4_intro` (3D • 5 Shots)
*Tóm tắt: Trận chiến quyết định trên cầu đá obsidian giữa khe nứt Warp — đối đầu trực diện Fallen Lord Malakor.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `overview` | Codicier Galen | `play_turn_horn` | *"The veil is ripping open above the obsidian spans! Shatter both Warp Relays before the Rift swallows this world."* |
| 2 | `boss` | Fallen Lord Malakor | `psychic` / `play_psychic` + `cast` | *"At last, my 'brothers' climb out of the dark to kneel. Do you still guard the lie they carved on Caliban?"* |
| 3 | `hero:azrael_varro` | Azrael Varro | `orbital_lance` / `play_orbital_drop` | *"The only lie here is your treason, Malakor. Ten thousand years of hiding end upon this bridge."* |
| 4 | `hero:soren` | Brother Soren | `bolter_burst` / `play_bolter` | *"Both Relay pylons locked in crossfire range. Feed the plasma, break his shields, hold the stones!"* |
| 5 | `squad` | Azrael Varro | `""` / `play_turn_horn` | *"For the Lion and the Unforgiven — purge the relays, and EXECUTE THE BETRAYER!"* |

#### Scene 12 — `op4_mid_relays` (3D Mid-Battle • 3 Shots)
*Trigger: Phá cả 2 Warp Relays HOẶC Malakor ≤60% HP.*

| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `boss` | Fallen Lord Malakor | `psychic` / `play_psychic` + `melee` | *"Enough! Our world shattered while your golden Lion slept! Why do you forgive silence and condemn truth?"* |
| 2 | `hero:galen` | Codicier Galen | `psychic` / `play_psychic` + `cast` | *"Because truth without duty is merely poison! Feel the weight of Interromancy, traitor!"* |
| 3 | `hero:azrael_varro` | Azrael Varro | `""` / `play_melee` | *"Your judgment is not absolution, Malakor. It is steel. Finish him, brothers!"* |

#### Scene 13 — `op4_victory` (3D • 2 Shots)
| Shot | Focus | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `squad` | Azrael Varro | `orbital_lance` / `play_victory` + `execute` | *"Malakor falls silent and the screaming rift collapses inward. Every echo of treason is extinguished."* |
| 2 | `hero:galen` | Codicier Galen | `heal` / `play_heal` | *"The warp storm clears over the bridges. Swordfall awaits above the ash — take us home, Captain."* |

#### Defeat Variant — `op4_defeat` (3D • 1 Shot)
- **Fallen Lord Malakor:** *"The Lion sleeps... and the screaming Warp claims his blind sons!"*

---

### Scene 14 — `epilogue` (Storyboard • 4 Shots)
*Tóm tắt: Trở về Strike Cruiser Swordfall sau chiến thắng Op IV — phong ấn bí mật, tưởng niệm chiến hữu và tiến sâu vào Imperium Nihilus.*

| Shot | Backdrop | Speaker | VFX / SFX | Dialogue |
| ---: | --- | --- | --- | --- |
| 1 | `bg_war_room.png` | Azrael Varro | `play_victory` | *"The Caliban Echo Sector falls quiet once more. No Imperial chart shall record what burned upon those obsidian bridges."* |
| 2 | `bg_war_room.png` | Apothecary Marek | `""` | *"Malakor's Cipher enters the Rock's vaults tonight. The gene-seed of every fallen brother returns whole to the Inner Circle."* |
| 3 | `bg_main_menu.png` | Codicier Galen | `play_psychic` | *"Yet I hear other chimes beyond the Great Rift — faint, fractured, waiting for dark green armor to answer."* |
| 4 | `bg_main_menu.png` | Brother Iolan | `play_turn_horn` | *"Let them wait in the dark. Repent — for tomorrow you die. Swordfall, break orbit. The Lion's crusade never ends."* |

---

## 4. Cách xem & kích hoạt trong game
- **Tự động khi chơi:** Prologue (trong War Room → nút **CINEMATICS**), Intro đầu mỗi Operation, Mid-Battle Beat tự động chạy khi đạt bước ngoặt (hoặc Boss ≤60% HP), Victory/Defeat Outro cuối trận, và **Epilogue** tự nối sau khi chiến thắng Operation IV!
- **Xem lại bất kỳ lúc nào (Cutscene Theater):** Mở **War Room → `CINEMATICS`** (hoặc **Codex → `CUTSCENES`**) → bấm **`WATCH`** (Storyboard) hoặc **`WATCH 3D`** (xem live trong màn 3D thật, tự quay lại War Room/Menu khi xem xong hoặc bấm `SKIP [SPACE]`).
- **Điều khiển khi xem cutscene:** `Enter` / click khung thoại để hiện hết chữ hoặc sang shot tiếp theo; `Space` / `Esc` / nút `SKIP [SPACE]` để bỏ qua toàn bộ cutscene tức thì.
