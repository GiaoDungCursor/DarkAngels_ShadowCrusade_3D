# DARK ANGELS: SHADOW CRUSADE 3D
## CHARACTER ART DIRECTION & BLENDER PRODUCTION STANDARD

### 1. ART DIRECTION

The project uses a Grimdark Stylized 3D visual direction inspired by Warhammer 40,000: Chaos Gate – Daemonhunters.

The objective is to create visually impressive, readable and optimized tactical 3D characters.

Avoid:
- Chibi proportions.
- Toy-like armor.
- Excessively rounded armor shapes.
- Flat plastic-looking materials.
- Excessive micro-details.
- Inconsistent proportions between units.

Prioritize:
- Heavy power armor.
- Strong character silhouettes.
- Layered armor construction.
- Hard-surface geometry.
- Stylized PBR materials.
- Subtle battle damage.
- Readability at isometric camera distance.

### 2. CHARACTER PROPORTIONS

- Standard Space Marine height: approximately 2.3 meters.
- Body proportions: approximately 7–7.5 heads.
- Broad shoulders.
- Thick torso.
- Large armored arms and legs.
- Heavy boots.
- Clearly recognizable backpack.

### 3. MODELING REQUIREMENTS

Every standard Space Marine should include:
- Helmet.
- Chest armor.
- Shoulder pads.
- Upper arm armor.
- Forearm armor.
- Armored gloves.
- Thigh armor.
- Knee pads.
- Greaves.
- Armored boots.
- Backpack.
- Weapon.

Use modular hard-surface modeling.

Use bevels and weighted normals to create readable armor edges.

Do not use excessive subdivision.

### 4. POLYGON BUDGET

Target triangle counts:
- Standard Marine: 15k–25k.
- Veteran: 20k–30k.
- Heavy Marine: 20k–35k.
- Hero: 30k–45k.

Prioritize geometry on visible silhouette-defining parts.

### 5. MATERIALS

Primary Dark Angels palette:
- Dark Forest Green: #173C2B
- Black Green: #101A16
- Aged Bone: #B9AA7A
- Old Gold: #9B793D
- Blood Red: #702C27
- Gunmetal: #555B59

Use PBR materials.

Differentiate painted armor, exposed metal, cloth, rubber and gold trim.

Add controlled edge wear, dirt, scratches and battle damage.

### 6. NAMING CONVENTION

Use:
- ARM_ for armor.
- WPN_ for weapons.
- DEC_ for decorations.
- MAT_ for materials.
- RIG_ for bones and armature.
- FX_ for visual effects.

Never leave default Blender object names in final assets.

### 7. RIGGING AND EXPORT

Use a reusable humanoid skeleton.

Required animations:
- Idle
- Walk
- Run
- Aim
- Shoot
- Melee
- Hit
- Death

Export using glTF Binary (.glb).

Ensure correct scale, orientation, origin, materials and animation compatibility with Godot 4.4.

### 8. QUALITY CONTROL

Every character must be inspected:
1. In Blender viewport.
2. In Blender rendered preview.
3. In Godot gameplay camera.
4. At close, medium and distant zoom levels.

Do not mass-produce character variants until the Master Character passes quality control.

### 9. AI AGENT RULES

Before editing any existing model:
- Inspect the current asset.
- Preserve existing working animations where possible.
- Identify dependencies in Godot.
- Do not overwrite production assets without a backup.
- Do not modify all character models simultaneously.
- Deliver one validated prototype first.

The final character must feel like a heavily armored grimdark sci-fi warrior, not a toy or cartoon miniature.
