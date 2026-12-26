"""Enemy: Heretic Astartes — Chaos Tactical Marine (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="heretic_astartes",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "heretic_astartes.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "heretic_astartes.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_heretic_astartes.png",
    bake_res=1536,
    palette_id="chaos_crimson",
    armor_class="tactical",
    helmet_variant="chaos_horned",
    backpack_variant="standard",
    weapon_variant="chaos_bolter",
    anim_profile="two_handed_rifle",
    spiked_pauldrons=True,
)
print("[HERETIC ASTARTES] V2 BUILD COMPLETE.")
