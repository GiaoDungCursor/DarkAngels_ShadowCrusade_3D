"""Boss: Fallen Lord Malakor — Corrupted First Legion Champion (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="fallen_lord",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "fallen_lord.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "fallen_lord.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_fallen_lord.png",
    bake_res=2048,
    palette_id="fallen",
    armor_class="commander",
    helmet_variant="fallen_lord",
    backpack_variant="commander",
    weapon_variant="warp_sword_combi",
    anim_profile="sword_and_gun",
    has_hood=True, has_tabard=True, has_cape=True, spiked_pauldrons=True, gravis=True,
)
print("[FALLEN LORD] V2 BUILD COMPLETE.")
