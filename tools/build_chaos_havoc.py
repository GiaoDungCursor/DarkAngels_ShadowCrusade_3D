"""Enemy: Chaos Havoc — Heavy Autocannon Specialist (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="chaos_havoc",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "chaos_havoc.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "chaos_havoc.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_chaos_havoc.png",
    bake_res=1536,
    palette_id="chaos_crimson",
    armor_class="heavy",
    helmet_variant="chaos_horned",
    backpack_variant="heavy_ammo",
    weapon_variant="autocannon",
    anim_profile="heavy_gun",
    spiked_pauldrons=True, gravis=True,
)
print("[CHAOS HAVOC] V2 BUILD COMPLETE.")
