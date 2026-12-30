# Dark Angels: Shadow Crusade 3D

[![Release v1.0.2](https://img.shields.io/badge/Release-v1.0.2-c2984a?style=for-the-badge)](https://github.com/GiaoDungCursor/DarkAngels_ShadowCrusade_3D/releases/tag/v1.0.2)
[![Godot 4.4.1](https://img.shields.io/badge/Engine-Godot%204.4.1-478cbf?style=for-the-badge&logo=godot-engine&logoColor=white)](https://godotengine.org/)
[![Blender 5.3](https://img.shields.io/badge/3D%20Pipeline-Blender%205.3-e87d0d?style=for-the-badge&logo=blender&logoColor=white)](https://www.blender.org/)
[![Tests 261 Passed](https://img.shields.io/badge/Tests-261%20Passed-2ea44f?style=for-the-badge)](#development-testing--3d-pipeline)
[![Platforms](https://img.shields.io/badge/Platforms-Windows%20x64%20%7C%20WebGL2-1e523a?style=for-the-badge)](#download--play)

![Dark Angels: Shadow Crusade 3D](assets/images/backgrounds/bg_main_menu.png)

A full-3D grimdark tactical turn-based squad strategy game inspired by *Chaos Gate: Daemonhunters*, built with **Godot 4.4.1** (Forward+ Vulkan PBR desktop & GL Compatibility WebGL2) and **Blender 5.3** rigged PBR miniatures.

Command a strike force of six Dark Angels across four elevated gothic diorama operations — shatter Ork forward bases, purge Tyranid catacombs, recover forbidden relics, and banish Fallen Lord Malakor.

---

## Gameplay Preview

![Dark Angels: Shadow Crusade 3D — Combat Showcase (Target Lock, Plasma Volley & Orbital Cannon)](docs/media/gameplay_showcase.gif)

## Screenshots (`v1.0.2`)

| Main Menu | Strike Cruiser War Room — 3D Planetary Map |
|---|---|
| ![Main Menu](docs/media/01_main_menu.jpg) | ![War Room 3D Planets](docs/media/02_war_room.jpg) |
| **Relic Armory — 3D Obsidian Alcove** | **Op I: Ashen Landing — V2 Squad & HUD** |
| ![Relic Armory 3D](docs/media/03_relic_armory_3d.jpg) | ![Ashen Landing Tactical](docs/media/04_battle_tactical.jpg) |
| **Target Lock & Damage Preview Card** | **Real-Time 3D Intro Cutscene** |
| ![Target Preview Card](docs/media/05_base_targeting.jpg) | ![Boss Cutscene](docs/media/06_cutscene_boss.jpg) |
| **Op II: Hive Catacombs** | **Op IV: Warp Sanctum** |
| ![Hive Catacombs](docs/media/07_hive_catacombs.jpg) | ![Warp Sanctum](docs/media/08_warp_sanctum.jpg) |

### 3D Model-Matched Character Portraits

<p align="center">
  <img src="docs/media/09_portraits_3d.jpg" alt="All 9 Hero & Boss Portraits rendered directly from the shipped 3D .glb models" width="540" />
</p>

---

## What's New in `v1.0.2`

- **3D Model-Matched Character Portraits:** All 9 hero and boss portraits (`assets/images/portraits/*.png`) are rendered directly from the shipped 3D `.glb` miniatures in Blender 5.3 Cycles (`tools/render_portraits_from_glb.py`) so every HUD, War Room, Armory, and Cutscene card matches its live 3D model.
- **Upgraded V2 3D Character Roster:** Redesigned Space Marine heroes (`azrael_varro`, `iolan`, `marek`, `rusk`, `soren`, `galen`), Chaos Marines (`heretic_astartes`, `chaos_havoc`, `fallen_lord`), and Ork units with sculpted hard-surface armor, calibrated anti-crush PBR materials, distinct `Walk`/`Run` clips, and upgraded combat animations.
- **Live 3D Planetary War Room:** Replaced flat radar markers with rotating 3D procedural planet shaders (`shaders/planet_surface.gdshader`), planetary rings, orbiting *Swordfall* strike cruiser, responsive wide/narrow framing, Drop Zone legend, hero role tags, and difficulty-scaled Boss HP previews.
- **3D Obsidian Relic Armory:** Dark obsidian gothic stone alcove with warm braziers and a **Signature Skills** dossier card paired with the interactive 360° miniature turntable.
- **5-Step Interactive Tutorial Coach & Clearer HUD:** Built-in onboarding tutorial (`REPLAY TUTORIAL` in Help), readable action dock labels with hotkeys & costs (highlighting `CANNON [R] 3CP`), fixed `FORCE STRIKE ARMED` banner sticking, 2-click full-HP `STIM [G]` guard, `THREAT` medallion header, `PODS:2` indicator, and scrollable Zone 7 roster.
- **18-Scene Story Suite & Cutscene Theater:** Full campaign script (`STORY_SCRIPT.md`), 14 main + 4 defeat scenes, mid-battle story beats, spoiler-locked Codex chronicles, and `SKIP [SPACE]` input fix.
- **Zero-Freeze Regression Hardening:** Fixed enemy-wipe & mission-end edge cases (including Op III sole-survivor extraction and final-boss execution victory outros), verified by **`261 PASSED, 0 FAILED`** automated tests.

---

## Core Features

- **16 Blender-Sculpted PBR Miniatures (`.glb`):** 6 Dark Angels heroes and 10 enemies/bosses with Armature rigs, vertex-AO shading, ceramite normal maps, Fresnel rim highlights, and **9+ skeletal animations** (`idle`, `walk`, `run`, `shoot`, `melee`, `cast`, `hit`, `stun`, `execute`, `death`).
- **Forward+ Lighting & Grimdark Tactical UI:** ACES tonemapping, SSAO/SSIL, volumetric fog, glowing perimeter movement contours, smooth cyan path splines, 7-zone edge-hugged tactical HUD, and overhead crimson Target Preview Cards.
- **Empowering 3 AP Tactical Combat:** 100% deterministic player hits (directional cover reduces damage instead of frustrating misses), **Pod Activation AP refills** (`3/3`), **Stun -> Melee Execution** (`+1 Squad AP` & `+1 CP`), **Aegis Shield**, **Force Strike**, **Melta Bombs**, and **Orbital Drop Beacons**.
- **Async Zero-Freeze Transitions & Cutscenes:** Threaded scene loader (`SceneTransition`), batched actor spawning, and real-time 3D Intro / Victory / Defeat cutscenes across all 4 Operations with Settings toggle.
- **Campaign Progression & Relics:** Persistent save/load (`CampaignManager`), RP economy, 12 unlockable Weapon/Armor/Wargear relics, Hero Ranks, and 3 difficulty tiers (**Scout**, **Veteran**, **Deathwing**).

---

## Dark Angels Strike Force

| Hero | Wing | Role | Signature Skills |
|---|---|---|---|
| **Azrael Varro** | Deathwing | Master of the Strike Force | `Plasma Volley [Q]` · `Lion's Litany [E]` · `Orbital Cannon [R]` |
| **Brother Iolan** | Greenwing | Hellblaster Purifier | `Overcharge Blast [Q]` · `Thermal Vent [E]` |
| **Brother Marek** | Deathwing | Apothecary of the Inner Circle | `Narthecium Mend [Q]` · `Stimm Surge [E]` |
| **Sergeant Rusk** | Ravenwing | Ravenwing Shadowblade | `Shadow Leap [Q]` · `Shroud Grenade [E]` |
| **Brother Soren** | Greenwing | Heavy Intercessor Bastion | `Suppressing Barrage [Q]` · `Fortified Overwatch [E]` |
| **Codicier Galen** | Inner Circle | Librarian of Interromancy | `Mind Worm [Q]` · `Aversion Hex [E]` |

## Campaign Operations

| Operation | Biome | Primary Objective | Boss Target |
|---|---|---|---|
| **I. Ashen Landing** | Magma Ridge & Citadel | Destroy 3 Ork Bases & Slay Boss | Warboss Grimjaw |
| **II. Hive Catacombs** | Acid Chasms & Catwalks | Destroy Synaptic Beacon & Slay Boss | Broodlord Patriarch |
| **III. Gothic Basilica** | Ruined Cathedral | Recover Relic Cipher & Extract | — |
| **IV. Warp Sanctum** | Shattered Rift Archipelago | Destroy 2 Warp Relays & Slay Boss | Fallen Lord Malakor |

---

## Download & Play

Download the latest **`v1.0.2`** builds from the [**GitHub Releases**](https://github.com/GiaoDungCursor/DarkAngels_ShadowCrusade_3D/releases/tag/v1.0.2) page:

| Package | Size | How to Run |
|---|---|---|
| **`DarkAngels3D-v1.0.2-Windows-x64.zip`** | `274 MB` | Extract the entire archive and run `DarkAngels3D.exe` (keep `.exe` and `.pck` in the same folder). |
| **`DarkAngels3D-v1.0.2-Web-HTML5.zip`** | `251 MB` | Extract and serve over HTTP (e.g. `python -m http.server 8000`, then open `http://localhost:8000`), or host on itch.io / GitHub Pages / Netlify. |

---

## Controls

| Input | Action |
|---|---|
| `WASD` / Arrow Keys | Pan camera |
| `Z` / `X` or Right-Drag | Rotate camera |
| Mouse Wheel | Zoom camera |
| `1` – `4` / `Tab` | Select / cycle deployed hero |
| Left-Click | Move / attack / select target |
| `M` / `F` | Move mode / Attack mode |
| `Q` / `E` / `R` | Cast hero signature skills (`[R]` Orbital Cannon) |
| `T` | Aegis Shield |
| `K` | Force Strike toggle |
| `O` | Overwatch |
| `G` | Universal Field Med-Stim |
| `U` | Undo last move |
| `B` | Melta Bomb |
| `V` | Orbital Drop Beacon |
| `C` / `Home` | Reset camera overview |
| `Space` | End Squad Turn / Skip Cutscene |
| `H` | Controls Help & Replay Tutorial |
| `Esc` | Pause menu |

---

## Development, Testing & 3D Pipeline

- **Open / Run in Godot 4.4.1:** Open `project.godot` in Godot 4.4.1 (or use `Open_In_Godot_Editor.bat` / `Play_DarkAngels_3D.bat` when Godot is at `../godot_4_4/`).
- **Headless Automated Test Suite (`261 PASSED, 0 FAILED`):**
  ```powershell
  Godot_v4.4.1-stable_win64_console.exe --headless --path . --script res://tests/run_tests.gd
  ```
- **WebGL2 Export (via OhMyGame CLI):**
  ```powershell
  omg godot export
  ```
- **Regenerate 3D `.glb` Miniatures (Blender 5.3+):**
  ```powershell
  # Full baseline roster
  blender --background --python tools/build_all_models.py

  # Standalone V2 Brother Iolan prototype
  blender --background --python tools/build_iolan.py

  # Upgraded Space Marine roster builder
  blender --background --python tools/build_space_marine_roster.py

  # Re-render all 9 hero & boss portraits directly from shipped .glb models
  blender --background --python tools/render_portraits_from_glb.py
  ```

---

## Documentation

- [DESIGN.md](DESIGN.md) — Core gameplay systems, unit stats, balance & map specs
- [STORY_SCRIPT.md](STORY_SCRIPT.md) — Full 18-scene campaign script & Theater dialogue
- [CUTSCENE_SCRIPTS.md](CUTSCENE_SCRIPTS.md) — 3D cutscene camera & beat choreography
- [CHARACTER_ART_STANDARD.md](CHARACTER_ART_STANDARD.md) — Naming rules, rigging & PBR asset standards
- [UI_GRAPHICS_OVERHAUL_SPEC.md](UI_GRAPHICS_OVERHAUL_SPEC.md) — Visual direction & tactical HUD architecture
