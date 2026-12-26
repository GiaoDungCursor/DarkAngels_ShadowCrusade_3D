"""Hero #1: Azrael Varro — Deathwing Commander (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="azrael_varro",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "azrael_varro.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "azrael_varro.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_azrael_varro.png",
    bake_res=2048,
    palette_id="deathwing",
    armor_class="commander",
    helmet_variant="lion_winged",
    backpack_variant="commander",
    weapon_variant="sword_and_combi",
    anim_profile="sword_and_gun",
    has_hood=True, has_tabard=True, has_cape=True,
)
print("[AZRAEL VARRO] V2 BUILD COMPLETE.")
