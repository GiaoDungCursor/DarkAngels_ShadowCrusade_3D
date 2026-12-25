"""
Sequential GPU-safe Cycles RTX batch builder for all 16 Warhammer 40K unit GLBs.
Runs one Blender 5.3 process at a time to prevent RTX 3060 VRAM contention.

Usage:
    python tools/build_all_models.py
    python tools/build_all_models.py --only azrael_varro,iolan,cultist
"""

import argparse
import os
import subprocess
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
GLB_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "custom")

DEFAULT_BLENDER = r"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe"

UNITS = [
    ("azrael_varro", "build_azrael_varro.py"),
    ("iolan", "build_iolan.py"),
    ("marek", "build_marek.py"),
    ("rusk", "build_rusk.py"),
    ("soren", "build_soren.py"),
    ("galen", "build_galen.py"),
    ("cultist", "build_cultist.py"),
    ("genestealer", "build_genestealer.py"),
    ("broodlord", "build_broodlord.py"),
    ("ork_boy", "build_ork_boy.py"),
    ("ork_loota", "build_ork_loota.py"),
    ("ork_nob", "build_ork_nob.py"),
    ("ork_warboss", "build_ork_warboss.py"),
    ("heretic_astartes", "build_heretic_astartes.py"),
    ("chaos_havoc", "build_chaos_havoc.py"),
    ("fallen_lord", "build_fallen_lord.py"),
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", type=str, default="", help="Comma-separated unit IDs to build")
    parser.add_argument("--blender", type=str, default=DEFAULT_BLENDER, help="Path to blender.exe")
    args = parser.parse_args()

    if not os.path.exists(args.blender):
        print(f"[ERROR] Blender binary not found: {args.blender}", file=sys.stderr)
        sys.exit(2)

    wanted = None
    if args.only.strip():
        wanted = {u.strip() for u in args.only.split(",") if u.strip()}

    targets = [(uid, fname) for uid, fname in UNITS if wanted is None or uid in wanted]
    if not targets:
        print(f"[ERROR] No matching units for --only {args.only}", file=sys.stderr)
        sys.exit(2)

    print(f"[BATCH] Building {len(targets)} unit(s) sequentially with {args.blender}")
    t_all = time.time()
    failures = []
    results = []

    for idx, (uid, fname) in enumerate(targets, 1):
        script_path = os.path.join(SCRIPT_DIR, fname)
        if not os.path.exists(script_path):
            print(f"  [{idx}/{len(targets)}] MISSING SCRIPT: {script_path}", file=sys.stderr)
            failures.append((uid, "missing script"))
            continue

        print(f"\n=== [{idx}/{len(targets)}] Building {uid} ({fname}) ===")
        t0 = time.time()
        proc = subprocess.run(
            [args.blender, "--background", "--python-exit-code", "1", "--python", script_path],
            cwd=PROJECT_ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        dt = time.time() - t0
        out_lines = [ln for ln in (proc.stdout or "").splitlines() if any(k in ln for k in ("[CYCLES]", "[BAKED]", "[EXPORTED]", "[TURNTABLE]", "[ACTION_STRIP]", "COMPLETE", "Traceback", "Error", "ERROR"))]
        for ln in out_lines[-16:]:
            print("  " + ln)

        glb_path = os.path.join(GLB_DIR, f"{uid}.glb")
        size_mb = os.path.getsize(glb_path) / (1024.0 * 1024.0) if os.path.exists(glb_path) else 0.0
        if proc.returncode != 0 or size_mb < 0.5:
            failures.append((uid, f"rc={proc.returncode}, size={size_mb:.2f}MB"))
            print(f"  [FAIL] {uid} in {dt:.1f}s (rc={proc.returncode}, size={size_mb:.2f} MB)")
        else:
            results.append((uid, size_mb, dt))
            print(f"  [OK] {uid}: {size_mb:.2f} MB in {dt:.1f}s")

    total_dt = time.time() - t_all
    print("\n================ BATCH SUMMARY ================")
    for uid, sz, dt in results:
        print(f"  OK   {uid:<20} {sz:6.2f} MB   {dt:5.1f}s")
    for uid, why in failures:
        print(f"  FAIL {uid:<20} {why}")
    print(f"Total: {len(results)} OK, {len(failures)} FAILED in {total_dt:.1f}s")
    sys.exit(0 if not failures else 1)


if __name__ == "__main__":
    main()
