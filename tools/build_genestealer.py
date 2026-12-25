"""
Tyranid Genestealer — Portrait-faithful Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/genestealer.png: crouched 4-armed digitigrade predator,
slate-indigo chitin plates, raised alien ribcage, elongated sweeping crested skull,
gaping maw w/ 14 razor fangs, curved armored tail, blood-tipped Scything Talons & Rending Claws!

Usage:
    blender --background --python tools/build_genestealer.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_warhammer_lib as wl

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "genestealer.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_genestealer_turntable.png"


def make_curved_talon(name, origin, mid_dir, tip_dir, length, width, mat, bone, col, parts):
    """Thick curved sickle-shaped Tyranid scything talon anchored solidly inside wrist cuff."""
    bm = bmesh.new()
    segs = 9
    rings = []
    p0 = Vector(origin)
    d1 = Vector(mid_dir).normalized()
    d2 = Vector(tip_dir).normalized()
    for i in range(segs + 1):
        t = i / segs
        pos = p0 + d1 * (length * 0.48 * t) + d2 * (length * 0.60 * (t ** 1.72))
        w = width * (1.0 - 0.88 * (t ** 1.75))
        th = width * 0.44 * (1.0 - 0.72 * t)
        rings.append((
            bm.verts.new(pos + Vector((-th, 0.0, 0.0))),
            bm.verts.new(pos + Vector((0.0, -w * 0.56, 0.0))),
            bm.verts.new(pos + Vector((th, 0.0, 0.0))),
            bm.verts.new(pos + Vector((0.0, w * 0.44, 0.0))),
        ))
    for i in range(segs):
        c, n = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((c[k], c[kn], n[kn], n[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return wl.finalize_part(bm, name, (0, 0, 0), (0, 0, 0), mat, bone, col, parts, smooth=True, subsurf=1)


def build_genestealer():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("genestealer")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR slate-indigo Hive Fleet chitin & pale violet-pink sinew matching genestealer.png!
    chitin = wl.make_procedural_chitin(
        hooks, "gs_chitin",
        base_col=(0.048, 0.052, 0.115, 1.0),
        dark_col=(0.012, 0.012, 0.032, 1.0),
        edge_col=(0.16, 0.18, 0.30, 1.0), rough_base=0.38
    )
    flesh = wl.make_procedural_flesh(
        hooks, "gs_flesh",
        base_col=(0.135, 0.068, 0.105, 1.0),
        crease_col=(0.030, 0.012, 0.024, 1.0), rough_base=0.68
    )
    claw_blood = wl.make_procedural_blood_claw(
        hooks, "gs_claw",
        bone_col=(0.46, 0.36, 0.22, 1.0),
        blood_col=(0.24, 0.016, 0.012, 1.0)
    )
    fang_mat = wl.make_procedural_ceramite(
        hooks, "gs_fang",
        base_col=(0.56, 0.46, 0.30, 1.0),
        grime_col=(0.18, 0.12, 0.07, 1.0),
        wear_col=(0.78, 0.70, 0.56, 1.0), rough_base=0.38, metallic=0.0
    )
    maw_mat = wl.make_procedural_flesh(hooks, "gs_maw", (0.20, 0.026, 0.036, 1.0), (0.05, 0.006, 0.008, 1.0), rough_base=0.28)
    eye_orange = wl.make_procedural_emissive(
        hooks, "gs_eye",
        core_col=(0.98, 0.24, 0.04, 1.0),
        vein_col=(1.0, 0.72, 0.18, 1.0), strength=2.0
    )

    # 1. Seamlessly Connected Crouched Digitigrade Hind Legs (ZERO hip or ankle gaps!)
    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        hip_in = (side * 0.08, 0.08, 0.74)  # Embedded deep inside pelvis!
        hip_out = (side * 0.24, 0.04, 0.72)
        knee = (side * 0.32, -0.22, 0.54)
        ankle = (side * 0.28, 0.08, 0.28)
        foot = (side * 0.28, -0.04, 0.03)  # Sunk straight into toe pad!
        wl.make_organic_limb(f"gs_leg_{bn}", [hip_in, hip_out, knee, ankle, foot],
                             [0.145, 0.155, 0.115, 0.088, 0.095], flesh, bn, col, parts, segs=10)
        wl.make_sphere(f"gs_hip_bulb_{bn}", 0.16, loc=hip_out, mat=flesh, bone=bn, col=col, parts=parts, segs=10, rings=7)
        wl.make_organic_limb(f"gs_knee_cap_{bn}", [
            (knee[0], knee[1] + 0.02, knee[2] + 0.08),
            (knee[0], knee[1] - 0.085, knee[2] + 0.01),
            (knee[0], knee[1] - 0.045, knee[2] - 0.095),
        ], [(0.092, 0.042), (0.104, 0.046), (0.072, 0.036)], chitin, bn, col, parts, segs=10, subsurf=1)
        wl.make_sphere(f"gs_ankle_bulb_{bn}", 0.092, loc=(foot[0], foot[1] + 0.02, 0.068), mat=chitin, bone=bn, col=col, parts=parts, segs=8, rings=6)
        # Flush curved chitin thigh armor hugging upper leg
        wl.make_organic_limb(f"gs_thigh_p_{bn}", [
            (side * 0.21, 0.06, 0.76), (side * 0.29, -0.08, 0.67), (side * 0.33, -0.20, 0.58)
        ], [(0.13, 0.08), (0.125, 0.08), (0.105, 0.075)], chitin, bn, col, parts, segs=10)
        # 3-toed webbed foot planted solidly at z=0 + rear dewclaw!
        for ang_deg, tlen in ((-26, 0.24), (0, 0.29), (26, 0.24)):
            ar = math.radians(ang_deg + side * 10)
            tx, ty = math.sin(ar) * tlen, -math.cos(ar) * tlen
            wl.make_organic_limb(f"gs_toe_{bn}_{ang_deg}", [
                (foot[0], foot[1], 0.062),
                (foot[0] + tx * 0.65, foot[1] + ty * 0.65, 0.042),
                (foot[0] + tx, foot[1] + ty, 0.022),
            ], [0.056, 0.042, 0.026], chitin, bn, col, parts, segs=8)
            wl.make_cyl(f"gs_tclaw_{bn}_{ang_deg}", 0.028, 0.004, 0.11, 6,
                        loc=(foot[0] + tx * 1.12, foot[1] + ty * 1.12, 0.022),
                        rot_deg=(106, 0, -(ang_deg + side * 10)), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)
        wl.make_cyl(f"gs_dew_{bn}", 0.024, 0.005, 0.11, 6, loc=(foot[0], foot[1] + 0.13, 0.05),
                    rot_deg=(-112, 0, 0), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)

    # 2. Narrow Sinewy Waist, Pelvis, Curved Armored Tail & Hunched Ribbed Torso
    wl.make_organic_limb("gs_spine_body", [
        (0, 0.10, 0.66), (0, 0.06, 0.88), (0, -0.04, 1.14), (0, -0.18, 1.38), (0, -0.26, 1.48)
    ], [(0.19, 0.17), (0.16, 0.15), (0.28, 0.23), (0.31, 0.24), (0.14, 0.13)], flesh, "torso", col, parts, segs=12)

    # Segmented curved armored alien tail (+Y)
    wl.make_organic_limb("gs_tail", [
        (0, 0.18, 0.68), (0, 0.44, 0.64), (0, 0.72, 0.72), (0, 0.94, 0.90), (0, 1.06, 1.10)
    ], [0.13, 0.105, 0.075, 0.045, 0.015], chitin, "pelvis", col, parts, segs=10)

    # 6 Raised Curved Rib Arches wrapping across chest + central segmented sternum plate!
    for i in range(6):
        t = i / 5.0
        rz = 0.96 + t * 0.34
        ry = -0.08 - t * 0.14
        rw = 0.16 + 0.11 * math.sin(t * math.pi * 0.85)
        for sx in (-1.0, 1.0):
            wl.make_cable(f"gs_rib_{i}_{sx:.0f}", [
                (sx * 0.03, ry - 0.15, rz),
                (sx * rw * 0.78, ry - 0.14, rz + 0.015),
                (sx * rw, ry + 0.02, rz + 0.03),
            ], radius=0.022, mat=flesh, bone="torso", col=col, parts=parts, corrugated=False)
        wl.make_bevel_box(f"gs_stern_{i}", (0.11, 0.06, 0.055), loc=(0, ry - 0.165, rz),
                          rot_deg=(18, 0, 0), mat=chitin, bone="torso", col=col, parts=parts, bevel_w=0.012)

    # Heavy Overlapping Dorsal Carapace Plates & Spine Crest!
    for i in range(5):
        t = i / 4.0
        cz = 0.98 + t * 0.48
        cy = 0.18 - t * 0.22
        cw = 0.30 + 0.18 * math.sin(t * math.pi * 0.85)
        wl.make_bevel_box(f"gs_cara_{i}", (cw, 0.22, 0.08), loc=(0, cy, cz),
                          rot_deg=(58 - t * 24, 0, 0), mat=chitin, bone="torso", col=col, parts=parts, bevel_w=0.022, taper_top=(0.82, 0.78))
        wl.make_cyl(f"gs_dspine_{i}", 0.038, 0.008, 0.16, 6, loc=(0, cy + 0.11, cz + 0.06),
                    rot_deg=(-38, 0, 0), mat=chitin, bone="torso", col=col, parts=parts, bevel_w=0.0)

    # 3. Iconic Elongated Sweeping Genestealer Skull + 6 Crest Plates + Gaping 14-Fang Maw!
    # Main sweeping braincase curving cleanly up-backward (+Y, +Z)
    wl.make_organic_limb("gs_cranium", [
        (0, -0.34, 1.48), (0, -0.38, 1.56), (0, -0.24, 1.66), (0, 0.02, 1.76), (0, 0.26, 1.82)
    ], [(0.14, 0.12), (0.16, 0.14), (0.19, 0.16), (0.17, 0.15), (0.10, 0.09)], chitin, "head", col, parts, segs=12)
    # 6 Overlapping Ridged Dorsal Crest Plates along elongated skull!
    for i in range(6):
        t = i / 5.0
        wl.make_bevel_box(f"gs_crest_{i}", (0.20 + 0.08 * math.sin(t * math.pi), 0.14, 0.068),
                          loc=(0, -0.36 + t * 0.56, 1.62 + t * 0.26),
                          rot_deg=(-24 + t * 14, 0, 0), mat=chitin, bone="head", col=col, parts=parts, bevel_w=0.016, taper_top=(0.72, 0.78))
    # Heavy brow ridge & fierce glowing orange-crimson eyes
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"gs_brow_{sx:.0f}", (0.095, 0.085, 0.036), loc=(sx * 0.09, -0.46, 1.56),
                          rot_deg=(12, -sx * 20, -sx * 22), mat=chitin, bone="head", col=col, parts=parts, bevel_w=0.008)
        wl.make_sphere(f"gs_eye_{sx:.0f}", 0.030, loc=(sx * 0.092, -0.48, 1.525),
                       scale=(1.1, 0.85, 0.70), mat=eye_orange, bone="head", col=col, parts=parts, segs=8, rings=6)
    # Gaping snarling upper & lower jaws + fleshy interior palate + 14 individual razor fangs!
    wl.make_bevel_box("gs_jaw_up", (0.21, 0.20, 0.085), loc=(0, -0.44, 1.46), rot_deg=(12, 0, 0),
                      mat=flesh, bone="head", col=col, parts=parts, bevel_w=0.018, taper_top=(0.82, 0.85))
    wl.make_bevel_box("gs_jaw_lo", (0.18, 0.20, 0.072), loc=(0, -0.41, 1.32), rot_deg=(-26, 0, 0),
                      mat=flesh, bone="head", col=col, parts=parts, bevel_w=0.016, taper_top=(0.76, 0.82))
    wl.make_sphere("gs_palate", 0.085, loc=(0, -0.40, 1.39), scale=(1.0, 1.2, 0.82),
                   mat=maw_mat, bone="head", col=col, parts=parts, segs=8, rings=6)
    # 8 Upper razor fangs + 6 Lower fangs
    for i in range(8):
        ang = -0.95 + (i / 7.0) * 1.90
        tx = math.sin(ang) * 0.088
        ty = -0.44 - math.cos(ang) * 0.095
        wl.make_cyl(f"gs_utf_{i}", 0.012, 0.002, 0.068 if i in (1, 6) else 0.048, 6,
                    loc=(tx, ty, 1.41), rot_deg=(180, 0, 0), mat=fang_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
    for i in range(6):
        ang = -0.82 + (i / 5.0) * 1.64
        tx = math.sin(ang) * 0.076
        ty = -0.42 - math.cos(ang) * 0.088
        wl.make_cyl(f"gs_ltf_{i}", 0.010, 0.002, 0.048, 6,
                    loc=(tx, ty, 1.36), rot_deg=(-18, 0, 0), mat=fang_mat, bone="head", col=col, parts=parts, bevel_w=0.0)

    # 4. FOUR Seamless Jointed Alien Limbs (Upper Scything Talons + Lower Rending Claws!)
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        # Upper armored shoulder cap sprouting seamlessly from dorsal carapace
        wl.make_bevel_box(f"gs_sh_{bn}", (0.18, 0.22, 0.14), loc=(side * 0.30, -0.06, 1.38),
                          rot_deg=(14, side * 26, 0), mat=chitin, bone=bn, col=col, parts=parts, bevel_w=0.022)
        # Upper Arm: shoulder -> outward elbow -> forward-down wrist
        u_sh = (side * 0.24, -0.08, 1.34)
        u_el = (side * 0.56, -0.10, 1.18)
        u_wr = (side * 0.62, -0.36, 1.06)
        wl.make_organic_limb(f"gs_uarm_{bn}", [u_sh, u_el, u_wr], [0.098, 0.078, 0.064], chitin, bn, col, parts, segs=10)
        # Organically sculpted oval chitin wrist cuff/sheath flowing into Scything Talon base!
        wl.make_organic_limb(f"gs_wguard_{bn}", [
            (u_wr[0] - side * 0.03, u_wr[1] + 0.11, u_wr[2] + 0.05),
            (u_wr[0], u_wr[1] + 0.02, u_wr[2] + 0.015),
            (u_wr[0] + side * 0.022, u_wr[1] - 0.065, u_wr[2] - 0.018),
        ], [(0.072, 0.054), (0.088, 0.066), (0.068, 0.046)], chitin, bn, col, parts, segs=10, subsurf=1)
        wl.make_bevel_box(f"gs_wcrest_{bn}", (0.064, 0.15, 0.038),
                          loc=(u_wr[0] + side * 0.006, u_wr[1] + 0.02, u_wr[2] + 0.056),
                          rot_deg=(24, 0, -side * 10), mat=chitin, bone=bn, col=col, parts=parts, bevel_w=0.010, taper_top=(0.72, 0.80))
        # Broad curved sickle Scything Talon rooted inside wrist cuff!
        make_curved_talon(f"gs_talon_{bn}",
                          (u_wr[0], u_wr[1] + 0.04, u_wr[2] + 0.02),
                          (side * 0.12, -0.58, -0.22), (side * -0.18, -0.22, -0.88),
                          length=0.74, width=0.145, mat=claw_blood, bone=bn, col=col, parts=parts)
        wl.make_cyl(f"gs_uthumb_{bn}", 0.028, 0.005, 0.14, 6,
                    loc=(u_wr[0] - side * 0.03, u_wr[1] - 0.04, u_wr[2] + 0.06),
                    rot_deg=(52, 0, side * 26), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)

        # Lower Sinewy Rending-Claw Arm sprouting from lower ribcage!
        l_sh = (side * 0.22, -0.14, 1.12)
        l_el = (side * 0.44, -0.18, 0.94)
        l_wr = (side * 0.42, -0.44, 0.78)
        wl.make_organic_limb(f"gs_larm_{bn}", [l_sh, l_el, l_wr], [0.086, 0.068, 0.056], flesh, "torso", col, parts, segs=10)
        # 3-fingered rending claw hand!
        wl.make_sphere(f"gs_palm_{bn}", 0.060, loc=l_wr, mat=flesh, bone="torso", col=col, parts=parts, segs=8, rings=6)
        for fi, off_x in enumerate((-0.038, 0.0, 0.038)):
            make_curved_talon(f"gs_rclaw_{bn}_{fi}",
                              (l_wr[0] + off_x, l_wr[1] - 0.02, l_wr[2]),
                              (off_x * 1.4, -0.65, -0.35),
                              (off_x * 0.4, -0.25, -0.82),
                              length=0.22, width=0.034, mat=claw_blood, bone="torso", col=col, parts=parts)

    # Bake 1536x1536 Cycles RTX PBR maps + rig + export GLB + 2x2 turntable
    wl.join_rig_bake_and_export(
        "genestealer", parts, col, hooks, pelvis_z=0.72, out_glb_path=OUT_GLB,
        bake_res=1536, anim_profile="quad_melee", sh_x=0.24, sh_z=1.34, hip_x=0.24
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.02, radius=3.65, size=640, samples=24)
    print("[GENESTEALER] BUILD COMPLETE.")


if __name__ == "__main__":
    build_genestealer()
