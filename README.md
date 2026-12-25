# Dark Angels: Shadow Crusade 3D

![Dark Angels: Shadow Crusade 3D](assets/images/backgrounds/bg_main_menu.png)

A full-3D grimdark tactical turn-based squad strategy game inspired by *Chaos Gate: Daemonhunters*, built with **Godot 4.4.1** (Forward+ Vulkan PBR desktop & GL Compatibility WebGL2) and **Blender 5.3** procedural PBR rigged miniatures.

## Highlights
- **16 Blender-Sculpted PBR Miniatures (`.glb`):** 6 Dark Angels heroes and 10 enemies with Armature rigs, vertex-AO shading, ceramite normal maps, and **9 skeletal animations** (`idle`, `walk`, `shoot`, `melee`, `cast`, `hit`, `stun`, `execute`, `death`).
- **Accessible, Empowering 3 AP Tactical Combat:** 100% deterministic player hits (cover reduces damage instead of causing frustrating misses), **Pod Activation AP refills** (3/3), **Stun -> Melee Execution** (instant-kills normal enemies / heavy true damage on Bosses, grants **+1 AP** to the whole squad and **+1 CP**), **Aegis Shield**, **Force Strike**, **Melta Bombs**, and **Orbital Drop Beacons**.
- **6 Heroes & 13 Signature Skills:** Command Azrael Varro, Brother Iolan, Brother Marek, Sergeant Rusk, Brother Soren, and Codicier Galen across Deathwing, Greenwing, Ravenwing, and Inner Circle roles.
- **4 Elevated Gothic Diorama Operations:** *Ashen Landing*, *Hive Catacombs*, *Gothic Basilica*, and *Warp Sanctum*, across **3 difficulty tiers** (*Scout*, *Veteran*, *Deathwing*).

## Download & Play
Download prebuilt packages from the [Releases](../../releases) page:

- **Windows x64 (`DarkAngels3D-v1.0.0-Windows-x64.zip`):** Extract the entire archive and run `DarkAngels3D.exe` (keep `.exe` and `.pck` in the same folder).
- **Web HTML5 (`DarkAngels3D-v1.0.0-Web-HTML5.zip`):** Extract and serve the `DarkAngels3D-Web/` folder over HTTP (for example, `python -m http.server 8000` inside that folder, then open `http://localhost:8000`), or host it on any static web host (itch.io, GitHub Pages, Netlify).

## Controls
| Input | Action |
|---|---|
| `WASD` / Arrow Keys | Pan camera |
| `Q` / `E` | Rotate camera |
| Mouse Wheel | Zoom camera |
| `1` - `4` | Select deployed hero |
| Left-Click | Move / attack / target |
| Skill Bar Buttons | Cast hero signature skills |
| `T` | Aegis Shield |
| `K` | Force Strike toggle |
| `G` | Universal Field Med-Stim |
| `U` | Undo last move |
| `B` | Melta Bomb |
| `V` | Orbital Drop Beacon |
| `H` | Controls Help overlay |
| `Esc` | Pause menu |

## Build, Test & Regenerate Models
- **Run in Editor:** Open the project with **Godot 4.4.1** (or run `Open_In_Godot_Editor.bat` / `Play_DarkAngels_3D.bat` when Godot is at `../godot_4_4/`).
- **Headless Test Suite:**
  ```powershell
  Godot_v4.4.1-stable_win64_console.exe --headless --path . --script res://tests/run_tests.gd
  ```
- **Regenerate 3D `.glb` Miniatures (Blender 5.3+):**
  ```powershell
  blender --background --python tools/build_all_models.py
  ```

For full design details, unit stats, and mechanics, see [DESIGN.md](DESIGN.md).
