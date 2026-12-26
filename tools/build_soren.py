"""Hero #5: Brother Soren — Greenwing Heavy Gunner (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="soren",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "soren.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "soren.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_soren.png",
    bake_res=1536,
    palette_id="greenwing",
    armor_class="heavy",
    helmet_variant="heavy_gravis",
    backpack_variant="heavy_ammo",
    weapon_variant="heavy_bolter",
    anim_profile="heavy_gun",
    gravis=True,
)
print("[SOREN] V2 BUILD COMPLETE.")
