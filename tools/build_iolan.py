"""Hero #2: Brother Iolan — Greenwing Tactical Plasma Specialist (V2 Master Prototype)"""
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_iolan_v2 as iolan_v2

QA_DIR = r"C:\Users\Admin\.gemini\antigravity\brain\f4f34b2f-8bc9-4728-a487-1e1dcefbf91f\qa_captures"

iolan_v2.build_iolan_v2(
    out_glb_path=os.path.join(PROJECT_ROOT, "assets", "models", "custom", "iolan.glb"),
    out_blend_path=os.path.join(PROJECT_ROOT, ".ohmygame", "backups", "v2_blends", "iolan_v2.blend"),
    qc_turnaround_png=os.path.join(QA_DIR, "iolan_v2_turnaround_4view.png"),
    qc_callouts_png=os.path.join(QA_DIR, "iolan_v2_detail_callouts.png"),
    bake_res=2048,
)
print("[IOLAN V2] BUILD COMPLETE.")
