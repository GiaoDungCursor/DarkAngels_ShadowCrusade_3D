"""Hero #3: Brother Marek — Deathwing Apothecary (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="marek",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "marek.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "marek.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_marek.png",
    bake_res=1536,
    palette_id="deathwing_medic",
    armor_class="veteran",
    helmet_variant="apothecary_visor",
    backpack_variant="apothecary",
    weapon_variant="narthecium_plasma",
    anim_profile="pistol_medic",
    has_hood=True, has_tabard=True, has_cape=False,
)
print("[MAREK] V2 BUILD COMPLETE.")
