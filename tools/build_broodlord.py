"""Boss: Broodlord Patriarch (V2 Hard-Surface 4-Arm Apex Predator)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_xenos as mx

mx.build_tyranid_v2(
    is_broodlord=True,
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "broodlord.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "broodlord.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_broodlord.png",
    bake_res=2048,
)
print("[BROODLORD] V2 BUILD COMPLETE.")
