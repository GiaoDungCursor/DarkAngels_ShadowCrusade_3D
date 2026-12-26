"""Hero #2: Brother Iolan — Greenwing Tactical Plasma Specialist (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="iolan",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "iolan.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "iolan.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_iolan.png",
    bake_res=2048,
    palette_id="greenwing",
    armor_class="tactical",
    helmet_variant="tactical_mkx",
    backpack_variant="standard",
    weapon_variant="plasma_incinerator",
    anim_profile="two_handed_rifle",
)
print("[IOLAN] V2 BUILD COMPLETE.")
