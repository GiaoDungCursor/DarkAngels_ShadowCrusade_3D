# Dark Angels: Shadow Crusade 3D

**Engine:** Godot 4.4.1 (Forward+ Vulkan PBR) • **Studio:** OhMyGame Integrated  
**Genre:** Grimdark Tactical Turn-Based Squad Strategy (*Chaos Gate: Daemonhunters*-inspired Full-3D Diorama)  
**Resolution:** `1440×900` Desktop widescreen (expandable)

---

## Core Vision
Command a 4-member strike team (plus 2 Orbital Drop Reserve Marines) of the **Dark Angels First Legion** across elevated 3D gothic dioramas in the **Caliban Echo Sector**. All heroes, enemies, Drop Pods, and Ork Bastions are rendered as **full-3D sculpted, articulated PBR miniatures** (`MeshSculptor` + `UnitMeshBuilder` with procedural idle/walk/attack/kneeling-stun/execute/death animations and full 360° camera orbit). Built around an empowering, accessible ***Chaos Gate: Daemonhunters*** tactical loop: **3 AP per hero**, **100% deterministic hits**, **Pod Activation AP refills**, **Stun → Execution (+1 Squad AP)**, **Aegis Shield**, and **Force Strike**.

## Squad Roster (6 Heroes, 13 Signature Skills)
| Hero | Wing | HP / ARM / MOV / RNG / DMG | Passive | Skills (`Q` / `E` / `R`) |
|------|------|----------------------------|---------|--------------------------|
| **Azrael Varro** | Deathwing | `140 / 6 / 4 / 5 / 26` | *Lion's Aura* (+10% Crit nearby) | `Plasma Volley` • `Lion's Litany` (+25% DMG, +1 AP, +15 Shield) • `Orbital Lance` (1 AP, 3 CP, 65 DMG cross3) |
| **Brother Iolan** | Greenwing | `110 / 4 / 4 / 6 / 28` | *Volatile Coils* (+2 AP pierce) | `Overcharge Blast` (38 DMG + Burn 10/t) • `Thermal Vent` (26 DMG + knockback +20 Shield) |
| **Brother Marek** | Deathwing | `115 / 5 / 5 / 5 / 22` | *Gene-Seed Vigil* (+12 HP self & allies r2) | `Narthecium Mend` (55 Heal +15 Shield + Cleanse) • `Stimm Surge` (1 CP, +1 AP, +2 MOV, +20% Crit) |
| **Sergeant Rusk** | Ravenwing | `110 / 4 / 6 / 4 / 30` | *Flanking Predator* (+20% flank) | `Shadow Leap` (Rng 5, +20 Shield, 48 DMG) • `Shroud Grenade` (3×3 smoke, -45% ranged dmg) |
| **Brother Soren** | Greenwing | `130 / 6 / 4 / 6 / 26` | *Unbreakable Wall* (-2 dmg in cover) | `Suppressing Barrage` (28 DMG line3 + Suppress) • `Fortified Overwatch` (2×26 DMG +15 Shield) |
| **Codicier Galen** | Inner Circle | `105 / 4 / 4 / 7 / 24` | *Warp Sight* (no smoke/dist penalty) | `Mind Worm` (36 True DMG + Stun cancels Boss Slam) • `Aversion Hex` (16 DMG + Hexed 2t) |

## Chaos Gate Tactical Systems & Difficulty Balance
- **Difficulty Tiers (Clickable in Top Bar):**
  - **Scout (Easy) — Default:** Enemy HP `60%` / DMG `45%` • Hero HP **`+35%`** • Start **`8 CP`** • **`0 CP` Free Aegis Shield**
  - **Veteran:** Enemy HP `80%` / DMG `68%` • Hero HP **`+20%`** • Start **`6 CP`**
  - **Deathwing:** Enemy HP `110%` / DMG `100%` • Hero HP `100%` • **`+35% RP`**
- **3 AP Economy & Undo (`U`):** Every deployed hero (including Reserve Drop Pods) acts with **3 AP** per turn. Move, Dash, Attack, Cast, Guard, or undo your last accidental move before acting.
- **100% Deterministic Hits:** Player shots **never whiff** — cover mitigates incoming damage (`-40%`) instead of causing frustrating RNG misses.
- **Pod Activation AP Refill:** Engaging an unengaged enemy pod (via proximity or damage) alerts its podmates and **refills every living hero's AP back to 3/3** (once per pod).
- **Enemy Stun Meter & Melee Execution:**
  - Every enemy carries amber-gold Stun pips (`2` light / `3` elite / `5` boss). Attacks reduce Stun (`+1` normal, `+1` crit, `+2` Force Strike, `+2` heavy skills, full stun on `Mind Worm`).
  - Stunned enemies **kneel with a spinning golden Stun Halo** and a pulsing **`☠ EXECUTE!`** badge (Boss charged slams cancel automatically!).
  - One-click execute dashes in for `1 AP`: **instant-kills normal enemies** (or deals **`80` true DMG** to Bosses), grants **`+1 AP` (capped at `4`) to every living deployed hero**, and grants **`+1 CP`**!
- **Aegis Shield (`T`):** `1 AP`, CD `1t` (`0 CP` on Scout, `1 CP` on Veteran/Deathwing) — grants **`+35 Shield`** to Deathwing heroes or **`+25 Shield`** to others.
- **Force Strike (`K`):** Toggle (`1 CP`) — next basic shot deals **`+12 DMG` & `+2 Stun`**.
- **Command Points (Willpower):** Max **`10 CP`**, regenerates **`+3 CP/turn`**, plus `+1 CP` per kill (`+2 CP` Boss).
- **Universal Field Med-Stim (`G`):** `1 AP / 1 CP` (CD 2t) — **`+35 HP`, `+15 Shield` & Cleanse**.
- **Astartes Resolve (Second Wind):** Once per mission per hero, taking lethal damage from `≥20% HP` saves them at **`15 HP + 20 Shield`**.
- **3D High Ground, Cover, Smoke & Overwatch:** Higher elevation grants **`+15% DMG`, `+10% CRIT`, `+1 Range`**. Cover `-40%` dmg; Shroud Smoke `-45%` dmg; Overwatch grants **`+15 Shield`**.
- **Melta Bombs (`B`) & Free Drop Beacons (`V`):** Melta `1t` fuse (`120 DMG`); Beacon `0 AP`, 1/turn, range `6`, opens radius-`3` Drop Zone.

## Campaign Operations (4 Elevated 18×14 Dioramas)
1. **OP I — Ashen Landing (`ashen_landing`):** Destroy 3 3D Ork Bastions (`60 HP`) + Slay **Warboss Grimjaw** (`150 HP`).
2. **OP II — Hive Catacombs (`hive_catacombs`):** Destroy Synaptic Beacon (`55 HP`) + Slay **Broodlord Patriarch** (`150 HP`).
3. **OP III — Gothic Basilica (`gothic_basilica`):** Recover Fallen Cipher + Extract 2 Battle-Brothers.
4. **OP IV — Warp Sanctum (`warp_sanctum`):** Destroy 2 Warp Relays (`55 HP`) + Slay **Fallen Lord Malakor** (`185 HP`).

## Full-3D Blender-Sculpted Miniatures & Custom `.glb` Pipeline
- **Primary (`assets/models/custom/<id>.glb`):** All 16 units (6 Dark Angels heroes + 10 enemies) are **Blender 5.3-sculpted, beveled, Subsurf-smoothed, vertex-AO shaded, Armature-rigged PBR `.glb` miniatures** with 6 embedded skeletal animations (`idle`, `walk`, `attack`, `stun`, `execute`, `death`) and ceramite normal-map detail. Regenerate anytime via:
  `blender --background --python tools/blender_generate_models.py`
- **Fallback (`MeshSculptor` + `UnitMeshBuilder`):** Procedural articulated PBR miniatures remain as backup if any `.glb` file is removed.
- **Custom Drop-In:** Replace any file in `assets/models/custom/<hero_or_enemy_id>.glb` (e.g., from **Blender / Tripo 3D / Meshy.ai**) and the engine automatically normalizes, grounds, shadows, and binds its `AnimationPlayer` clips!

## Running & Editing
- **Play:** `Play_DarkAngels_3D.bat`
- **Edit in Godot 4.4.1:** `Open_In_Godot_Editor.bat`
- **Run Headless Tests:** `Godot_v4.4.1-stable_win64_console.exe --headless --path . --script res://tests/run_tests.gd`
