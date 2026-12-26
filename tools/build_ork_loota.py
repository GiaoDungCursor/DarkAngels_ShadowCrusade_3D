"""Enemy: Ork Loota (V2 Hard-Surface)"""
import os, sys
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path: sys.path.insert(0, SCRIPT_DIR)
import blender_master_xenos as mx

mx.build_ork_v2(
    variant="ork_loota",
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "ork_loota.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "ork_loota.blend"),
    qc_render_png=r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_v2_full\tt_ork_loota.png",
    bake_res=1536,
)
print("[ORK LOOTA] V2 BUILD COMPLETE.")
