"""Hero #6: Codicier Galen — Inner Circle Librarian (V2 Master Marine)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_marine as mm

mm.build_master_marine(
    unit_id="galen",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "galen.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "galen.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_galen.png",
    bake_res=1536,
    palette_id="librarian",
    armor_class="veteran",
    helmet_variant="librarian_psychic",
    backpack_variant="standard",
    weapon_variant="force_staff",
    anim_profile="staff_caster",
    has_hood=True, has_tabard=True, has_cape=True,
)
print("[GALEN] V2 BUILD COMPLETE.")
