# Dark Angels: Shadow Crusade 3D

![Dark Angels: Shadow Crusade 3D](assets/images/backgrounds/bg_main_menu.png)

A full-3D grimdark tactical turn-based squad strategy game inspired by *Chaos Gate: Daemonhunters*, built with **Godot 4.4.1** (Forward+ Vulkan PBR desktop & GL Compatibility WebGL2) and **Blender 5.3** procedural PBR rigged miniatures.

## Gameplay Preview

![Dark Angels: Shadow Crusade 3D — Combat Showcase (Target Lock, Plasma Volley & Orbital Lance)](docs/media/gameplay_showcase.gif)

## Screenshots

| Main Menu | Strike Cruiser War Room |
|---|---|
| ![Main Menu](docs/media/01_main_menu.jpg) | ![War Room](docs/media/02_war_room.jpg) |
| **3D Relic Armory (Turntable Preview)** | **Op I: Ashen Landing — Tactical HUD** |
| ![Relic Armory 3D](docs/media/03_relic_armory_3d.jpg) | ![Ashen Landing Tactical](docs/media/04_battle_tactical.jpg) |
| **Ork Base Target Lock & Preview Card** | **Real-Time 3D Intro Cutscene** |
| ![Base Targeting](docs/media/05_base_targeting.jpg) | ![Boss Cutscene](docs/media/06_cutscene_boss.jpg) |
| **Op II: Hive Catacombs** | **Op IV: Warp Sanctum** |
| ![Hive Catacombs](docs/media/07_hive_catacombs.jpg) | ![Warp Sanctum](docs/media/08_warp_sanctum.jpg) |

## Highlights
- **16 Blender-Sculpted PBR Miniatures (`.glb`):** 6 Dark Angels heroes and 10 enemies — including the upgraded **V2 Space Marine Roster** (heroes & Chaos Marines) — with Armature rigs, vertex-AO shading, ceramite normal maps, Fresnel rim highlights, and **9+ skeletal animations** (`idle`, `walk`, `shoot`, `melee`, `cast`, `hit`, `stun`, `execute`, `death`).
- **Live 3D Planetary War Room & Relic Armory Alcove:** Rotating 3D shader globes with planetary rings and orbiting *Swordfall* cruiser in the Sector Map, dynamic narrow/wide framing, and an obsidian gothic stone alcove with warm braziers in the 3D Relic Armory.
- **Interactive Tutorial Coach & Expanded Story Suite:** 5-step guided onboarding tutorial, clearer dock labels with hotkeys & costs (highlighting `CANNON [R] 3CP`), **18 story scenes** (14 main + 4 defeat) with Story Theater, mid-battle story beats, and spoiler-locked Codex chronicles.
- **Chaos Gate-Inspired UI & Forward+ Lighting:** ACES tonemapping, SSAO/SSIL, volumetric fog, clean glowing perimeter movement contours, smooth cyan path splines, 7-zone edge-hugged tactical HUD, overhead red-chunk Target Preview Card, and live 3D rotating Relic Armory.
- **Real-Time 3D Cutscenes & Zero-Freeze Transitions:** Async threaded loading screen (`SceneTransition`), batched actor spawning (2/frame), and 3-shot Intro + Victory/Defeat Outro cutscenes across all 4 Operations with `SKIP [SPACE]` and Settings toggle.
- **Accessible, Empowering 3 AP Tactical Combat:** 100% deterministic player hits (cover reduces damage instead of causing frustrating misses), **Pod Activation AP refills** (3/3), **Stun -> Melee Execution** (+1 Squad AP & +1 CP), **Aegis Shield**, **Force Strike**, **Melta Bombs**, and **Orbital Drop Beacons**.
- **6 Heroes & 13 Signature Skills:** Command Azrael Varro, Brother Iolan, Brother Marek, Sergeant Rusk, Brother Soren, and Codicier Galen across Deathwing, Greenwing, Ravenwing, and Inner Circle roles.
- **4 Elevated Gothic Diorama Operations:** *Ashen Landing*, *Hive Catacombs*, *Gothic Basilica*, and *Warp Sanctum*, across **3 difficulty tiers** (*Scout*, *Veteran*, *Deathwing*).

## Download & Play
Download prebuilt packages from the [Releases](../../releases) page:

- **Windows x64 (`DarkAngels3D-v1.0.2-Windows-x64.zip`):** Extract the entire archive and run `DarkAngels3D.exe` (keep `.exe` and `.pck` in the same folder).
- **Web HTML5 (`DarkAngels3D-v1.0.2-Web-HTML5.zip`):** Extract and serve the folder over HTTP (for example, `python -m http.server 8000` inside that folder, then open `http://localhost:8000`), or host it on any static web host (itch.io, GitHub Pages, Netlify).

## Controls
| Input | Action |
|---|---|
| `WASD` / Arrow Keys | Pan camera |
| `Z` / `X` or Right-Drag | Rotate camera |
| Mouse Wheel | Zoom camera |
| `1` - `4` / `Tab` | Select / cycle deployed hero |
| Left-Click | Move / attack / target |
| `M` / `F` | Move mode / Attack mode |
| `Q` / `E` / `R` | Cast hero signature skills |
| `T` | Aegis Shield |
| `K` | Force Strike toggle |
| `O` | Overwatch |
| `G` | Universal Field Med-Stim |
| `U` | Undo last move |
| `B` | Melta Bomb |
| `V` | Orbital Drop Beacon |
| `C` / `Home` | Reset camera overview |
| `Space` | End Squad Turn / Skip Cutscene |
| `H` | Controls Help overlay |
| `Esc` | Pause menu |

## Build, Test & Regenerate Models
- **Run in Editor:** Open the project with **Godot 4.4.1** (or run `Open_In_Godot_Editor.bat` / `Play_DarkAngels_3D.bat` when Godot is at `../godot_4_4/`).
- **Headless Test Suite (`261 PASSED, 0 FAILED`):**
  ```powershell
  Godot_v4.4.1-stable_win64_console.exe --headless --path . --script res://tests/run_tests.gd
  ```
- **Regenerate 3D `.glb` Miniatures (Blender 5.3+):**
  ```powershell
  blender --background --python tools/build_all_models.py
  ```

For full design details, unit stats, and mechanics, see [DESIGN.md](DESIGN.md).
