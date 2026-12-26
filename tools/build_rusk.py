"""Hero #4: Sergeant Rusk — Ravenwing Stealth Assault (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="rusk",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "rusk.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "rusk.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_rusk.png",
    bake_res=1536,
    palette_id="ravenwing",
    armor_class="veteran",
    helmet_variant="ravenwing_stealth",
    backpack_variant="jump_wing",
    weapon_variant="lightning_claws",
    anim_profile="dual_claws",
    has_hood=False, has_tabard=True, has_cape=True,
)
print("[RUSK] V2 BUILD COMPLETE.")
