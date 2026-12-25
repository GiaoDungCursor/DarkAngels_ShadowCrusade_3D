"""
Boss: Broodlord Patriarch — Portrait-faithful Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/broodlord.png & assets/images/portraits/boss_patriarch.png:
hulking 1.38x apex Tyranid, bulbous psychic brain-cranium w/ crackling Voronoi magenta-violet veins,
4 glowing psychic eyes, 18-fang gaping maw, towering 6-spike dorsal crest, jagged spiked pauldrons,
monstrous curved blood-stained Scything Talons & 4-finger Rending Hands!

Usage:
    blender --background --python tools/build_broodlord.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "broodlord.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_broodlord_turntable.png"
OUT_ACTIONS = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_broodlord_actions.png"


def make_curved_talon(name, origin, mid_dir, tip_dir, length, width, mat, bone, col, parts):
    """Brutal thick curved Tyranid sickle-scythe anchored cleanly inside wrist cuff."""
    bm = bmesh.new()
    segs = 9
    rings = []
    p0 = Vector(origin)
    d1 = Vector(mid_dir).normalized()
    d2 = Vector(tip_dir).normalized()
    for i in range(segs + 1):
        t = i / segs
        pos = p0 + d1 * (length * 0.46 * t) + d2 * (length * 0.62 * (t ** 1.72))
        w = width * (1.0 - 0.88 * (t ** 1.75))
        th = width * 0.42 * (1.0 - 0.72 * t)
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


def build_broodlord():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("broodlord")
    parts = []
    hooks = wl.MaterialHooks()
    S = 1.38  # Towering Boss scale!

    # TRUE LINEAR Hive Fleet Patriarch palette matching boss_patriarch.png & broodlord.png!
    chitin = wl.make_procedural_chitin(
        hooks, "bl_chitin",
        base_col=(0.068, 0.036, 0.118, 1.0),
        dark_col=(0.015, 0.008, 0.030, 1.0),
        edge_col=(0.24, 0.15, 0.30, 1.0), rough_base=0.38
    )
    flesh = wl.make_procedural_flesh(
        hooks, "bl_flesh",
        base_col=(0.155, 0.062, 0.112, 1.0),
        crease_col=(0.032, 0.010, 0.025, 1.0), rough_base=0.68
    )
    brain_vein = wl.make_procedural_psychic_brain(
        hooks, "bl_brain",
        flesh_col=(0.095, 0.032, 0.145, 1.0),
        vein_col=(0.76, 0.14, 0.96, 1.0), strength=1.42
    )
    claw_blood = wl.make_procedural_blood_claw(
        hooks, "bl_claw",
        bone_col=(0.42, 0.30, 0.18, 1.0),
        blood_col=(0.28, 0.014, 0.010, 1.0)
    )
    fang_mat = wl.make_procedural_ceramite(
        hooks, "bl_fang",
        base_col=(0.58, 0.46, 0.28, 1.0),
        grime_col=(0.18, 0.12, 0.06, 1.0),
        wear_col=(0.80, 0.72, 0.56, 1.0), rough_base=0.38, metallic=0.0
    )
    maw_mat = wl.make_procedural_flesh(hooks, "bl_maw", (0.22, 0.022, 0.036, 1.0), (0.05, 0.005, 0.008, 1.0), rough_base=0.25)
    eye_violet = wl.make_procedural_emissive(
        hooks, "bl_eye",
        core_col=(0.88, 0.16, 1.0, 1.0),
        vein_col=(1.0, 0.72, 1.0, 1.0), strength=2.2
    )

    # 1. Seamlessly Connected Crouched Digitigrade Boss Legs (ZERO hip or ankle air gaps!)
    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        hip_in = (side * 0.10, 0.08, 0.78)
        hip_out = (side * 0.28, 0.04, 0.76)
        knee = (side * 0.38, -0.24, 0.56)
        ankle = (side * 0.34, 0.10, 0.30)
        foot = (side * 0.34, -0.05, 0.035)
        wl.make_organic_limb(f"bl_leg_{bn}", [hip_in, hip_out, knee, ankle, foot],
                             [0.175, 0.185, 0.135, 0.102, 0.112], flesh, bn, col, parts, segs=12)
        wl.make_sphere(f"bl_hip_bulb_{bn}", 0.19, loc=hip_out, mat=flesh, bone=bn, col=col, parts=parts, segs=10, rings=7)
        wl.make_sphere(f"bl_ankle_bulb_{bn}", 0.11, loc=(foot[0], foot[1] + 0.02, 0.078), mat=chitin, bone=bn, col=col, parts=parts, segs=8, rings=6)
        # Flush overlapping armored thigh chitin plates + knee spur!
        wl.make_organic_limb(f"bl_thigh_p_{bn}", [
            (side * 0.24, 0.06, 0.80), (side * 0.34, -0.08, 0.70), (side * 0.39, -0.22, 0.58)
        ], [(0.16, 0.10), (0.15, 0.10), (0.13, 0.09)], chitin, bn, col, parts, segs=10)
        wl.make_cyl(f"bl_kspur_{bn}", 0.042, 0.008, 0.18, 6, loc=(side * 0.43, -0.17, 0.56),
                    rot_deg=(-142, 0, side * 14), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)
        for ang_deg, tlen in ((-28, 0.28), (0, 0.34), (28, 0.28)):
            ar = math.radians(ang_deg + side * 10)
            tx, ty = math.sin(ar) * tlen, -math.cos(ar) * tlen
            wl.make_organic_limb(f"bl_toe_{bn}_{ang_deg}", [
                (foot[0], foot[1], 0.072),
                (foot[0] + tx * 0.65, foot[1] + ty * 0.65, 0.050),
                (foot[0] + tx, foot[1] + ty, 0.026),
            ], [0.066, 0.050, 0.028], chitin, bn, col, parts, segs=8)
            wl.make_cyl(f"bl_tclaw_{bn}_{ang_deg}", 0.032, 0.005, 0.14, 6,
                        loc=(foot[0] + tx * 1.12, foot[1] + ty * 1.12, 0.026),
                        rot_deg=(106, 0, -(ang_deg + side * 10)), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)

    # 2. Hulking Ribbed Torso, Segmented Tail, Jagged Spiked Shoulders & 6 Towering Dorsal Spines
    wl.make_organic_limb("bl_spine_body", [
        (0, 0.10, 0.70), (0, 0.04, 0.94), (0, -0.06, 1.24), (0, -0.18, 1.50), (0, -0.24, 1.62)
    ], [(0.22, 0.19), (0.20, 0.18), (0.34, 0.27), (0.40, 0.30), (0.19, 0.18)], flesh, "torso", col, parts, segs=12)

    wl.make_organic_limb("bl_tail", [
        (0, 0.20, 0.72), (0, 0.50, 0.68), (0, 0.80, 0.78), (0, 1.04, 1.00), (0, 1.16, 1.24)
    ], [0.16, 0.13, 0.095, 0.060, 0.020], chitin, "pelvis", col, parts, segs=10)

    # Deeply sculpted raised ribcage + sternum plates
    for i in range(6):
        t = i / 5.0
        rz = 1.02 + t * 0.38
        ry = -0.10 - t * 0.15
        rw = 0.20 + 0.15 * math.sin(t * math.pi * 0.85)
        for sx in (-1.0, 1.0):
            wl.make_cable(f"bl_rib_{i}_{sx:.0f}", [
                (sx * 0.04, ry - 0.18, rz),
                (sx * rw * 0.80, ry - 0.17, rz + 0.02),
                (sx * rw, ry + 0.02, rz + 0.04),
            ], radius=0.028, mat=flesh, bone="torso", col=col, parts=parts, corrugated=False)
        wl.make_bevel_box(f"bl_stern_{i}", (0.14, 0.075, 0.066), loc=(0, ry - 0.195, rz),
                          rot_deg=(18, 0, 0), mat=chitin, bone="torso", col=col, parts=parts, bevel_w=0.015)

    # Massive Overlapping Dorsal Carapace + 6 Towering Jagged Bone-Tipped Spines!
    for i in range(6):
        t = i / 5.0
        cz = 1.04 + t * 0.58
        cy = 0.20 - t * 0.22
        cw = 0.36 + 0.24 * math.sin(t * math.pi * 0.85)
        wl.make_bevel_box(f"bl_cara_{i}", (cw, 0.26, 0.095), loc=(0, cy, cz),
                          rot_deg=(56 - t * 26, 0, 0), mat=chitin, bone="torso", col=col, parts=parts, bevel_w=0.024, taper_top=(0.82, 0.78))
        wl.make_cyl(f"bl_dspine_{i}", 0.056, 0.010, 0.30 + 0.12 * math.sin(t * math.pi), 6,
                    loc=(0, cy + 0.16, cz + 0.14), rot_deg=(-40, 0, 0), mat=claw_blood, bone="torso", col=col, parts=parts, bevel_w=0.0)

    # Broad Jagged Chitin Shoulder Pauldrons w/ Curved Bone Spikes!
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        wl.make_bevel_box(f"bl_sh_plate_{bn}", (0.32, 0.34, 0.16), loc=(side * 0.38, -0.06, 1.54),
                          rot_deg=(12, side * 26, 0), mat=chitin, bone=bn, col=col, parts=parts, bevel_w=0.028, taper_top=(0.80, 0.82))
        for si, sy, slen in ((0, -0.04, 0.24), (1, 0.08, 0.32)):
            wl.make_cyl(f"bl_sh_sp_{bn}_{si}", 0.048, 0.008, slen, 6,
                        loc=(side * (0.48 - si * 0.06), sy, 1.66 + si * 0.04),
                        rot_deg=(-18 * si, side * (38 - si * 14), 0), mat=fang_mat, bone=bn, col=col, parts=parts, bevel_w=0.0)

    # 3. Sinister Recessed Psychic Brain-Cranium (tucked lobes + wider carapace brow wrap!)
    wl.make_sphere("bl_brain_L", 0.175, loc=(0.115, -0.11, 1.72), scale=(0.82, 1.30, 0.78),
                   mat=brain_vein, bone="head", col=col, parts=parts, segs=16, rings=12)
    wl.make_sphere("bl_brain_R", 0.175, loc=(-0.115, -0.11, 1.72), scale=(0.82, 1.30, 0.78),
                   mat=brain_vein, bone="head", col=col, parts=parts, segs=16, rings=12)
    wl.make_sphere("bl_skull_core", 0.23, loc=(0, -0.20, 1.66), scale=(1.02, 1.28, 0.90),
                   mat=chitin, bone="head", col=col, parts=parts, segs=14, rings=10)
    # 6 Overlapping Jagged Midline Carapace Crest Plates crowning the psychic skull!
    for i in range(6):
        t = i / 5.0
        wl.make_bevel_box(f"bl_crest_{i}", (0.28 + 0.10 * math.sin(t * math.pi), 0.18, 0.095),
                          loc=(0, -0.44 + t * 0.56, 1.68 + t * 0.26),
                          rot_deg=(-28 + t * 18, 0, 0), mat=chitin, bone="head", col=col, parts=parts, bevel_w=0.020, taper_top=(0.68, 0.78))
    # 4 Glowing Magenta-Violet Psychic Eyes (2 main + 2 upper secondary!)
    for sx in (-1.0, 1.0):
        wl.make_sphere(f"bl_eye_m_{sx:.0f}", 0.036, loc=(sx * 0.125, -0.47, 1.63),
                       scale=(1.2, 0.85, 0.65), mat=eye_violet, bone="head", col=col, parts=parts, segs=8, rings=6)
        wl.make_sphere(f"bl_eye_s_{sx:.0f}", 0.024, loc=(sx * 0.115, -0.44, 1.73),
                       scale=(1.1, 0.8, 0.65), mat=eye_violet, bone="head", col=col, parts=parts, segs=8, rings=6)
    # Gaping Patriarch maw + 18 individual curved razor teeth + chin barbs!
    wl.make_bevel_box("bl_jaw_up", (0.26, 0.24, 0.105), loc=(0, -0.42, 1.54), rot_deg=(12, 0, 0),
                      mat=flesh, bone="head", col=col, parts=parts, bevel_w=0.020, taper_top=(0.82, 0.86))
    wl.make_bevel_box("bl_jaw_lo", (0.22, 0.22, 0.088), loc=(0, -0.39, 1.37), rot_deg=(-28, 0, 0),
                      mat=flesh, bone="head", col=col, parts=parts, bevel_w=0.018, taper_top=(0.76, 0.82))
    wl.make_sphere("bl_palate", 0.11, loc=(0, -0.38, 1.46), scale=(1.0, 1.2, 0.85),
                   mat=maw_mat, bone="head", col=col, parts=parts, segs=8, rings=6)
    for sx in (-0.06, 0.06):
        wl.make_cyl(f"bl_chin_{sx:.2f}", 0.022, 0.004, 0.095, 6, loc=(sx, -0.48, 1.32), rot_deg=(170, 0, 0),
                    mat=fang_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
    for i in range(10):
        ang = -1.02 + (i / 9.0) * 2.04
        wl.make_cyl(f"bl_utf_{i}", 0.015, 0.002, 0.088 if i in (1, 8) else 0.062, 6,
                    loc=(math.sin(ang) * 0.112, -0.42 - math.cos(ang) * 0.112, 1.48), rot_deg=(180, 0, 0),
                    mat=fang_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
    for i in range(8):
        ang = -0.90 + (i / 7.0) * 1.80
        wl.make_cyl(f"bl_ltf_{i}", 0.013, 0.002, 0.062, 6,
                    loc=(math.sin(ang) * 0.098, -0.40 - math.cos(ang) * 0.104, 1.42), rot_deg=(-18, 0, 0),
                    mat=fang_mat, bone="head", col=col, parts=parts, bevel_w=0.0)

    # 4. Monstrous Seamless 4-Arm Silhouette (Huge Raised Scything Talons + 4-Finger Rending Hands!)
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        u_sh = (side * 0.30, -0.08, 1.48)
        u_el = (side * 0.72, -0.06, 1.32)
        u_wr = (side * 0.80, -0.28, 1.62)
        wl.make_organic_limb(f"bl_uarm_{bn}", [u_sh, u_el, u_wr], [0.135, 0.108, 0.090], chitin, bn, col, parts, segs=10)
        # Tapered chitin wrist sheath curving smoothly from forearm into Scything Talon base!
        wl.make_organic_limb(f"bl_wguard_{bn}", [
            (u_wr[0] - side * 0.032, u_wr[1] + 0.10, u_wr[2] - 0.105),
            (u_wr[0], u_wr[1] + 0.01, u_wr[2] + 0.015),
            (u_wr[0] + side * 0.036, u_wr[1] - 0.105, u_wr[2] - 0.055),
        ], [(0.094, 0.072), (0.118, 0.088), (0.084, 0.056)], chitin, bn, col, parts, segs=10, subsurf=1)
        wl.make_bevel_box(f"bl_wcrest_{bn}", (0.088, 0.18, 0.050),
                          loc=(u_wr[0] + side * 0.012, u_wr[1] - 0.02, u_wr[2] + 0.072),
                          rot_deg=(28, 0, -side * 12), mat=chitin, bone=bn, col=col, parts=parts, bevel_w=0.014, taper_top=(0.72, 0.78))
        # Huge brutal curved crimson-blooded Monstrous Scything Talon!
        make_curved_talon(f"bl_talon_{bn}",
                          (u_wr[0], u_wr[1] + 0.04, u_wr[2] + 0.02),
                          (side * 0.14, -0.48, -0.32), (side * -0.10, -0.22, -0.92),
                          length=1.02, width=0.225, mat=claw_blood, bone=bn, col=col, parts=parts)
        wl.make_cyl(f"bl_uthumb_{bn}", 0.038, 0.006, 0.19, 6,
                    loc=(u_wr[0] - side * 0.03, u_wr[1] - 0.04, u_wr[2] + 0.08),
                    rot_deg=(48, 0, side * 28), mat=claw_blood, bone=bn, col=col, parts=parts, bevel_w=0.0)

        # Lower Muscular Forward-Reaching Rending Claw Arm!
        l_sh = (side * 0.26, -0.16, 1.22)
        l_el = (side * 0.56, -0.20, 1.02)
        l_wr = (side * 0.54, -0.52, 0.86)
        wl.make_organic_limb(f"bl_larm_{bn}", [l_sh, l_el, l_wr], [0.115, 0.090, 0.074], flesh, "torso", col, parts, segs=10)
        wl.make_sphere(f"bl_palm_{bn}", 0.090, loc=l_wr, mat=flesh, bone="torso", col=col, parts=parts, segs=10, rings=6)
        for fi, off_x in enumerate((-0.056, -0.018, 0.018, 0.056)):
            make_curved_talon(f"bl_rclaw_{bn}_{fi}",
                              (l_wr[0] + off_x * 0.72, l_wr[1] - 0.02, l_wr[2] - 0.01),
                              (off_x * 1.4, -0.72, -0.28),
                              (off_x * 0.4, -0.22, -0.88),
                              length=0.31, width=0.056, mat=claw_blood, bone="torso", col=col, parts=parts)

    # Scale towering Broodlord Patriarch cleanly
    for obj in parts:
        obj.location = obj.location * S
        obj.scale = obj.scale * S

    # Bake 2048x2048 Cycles RTX PBR maps + rig + export GLB + 2x2 turntable + action strip
    joined, arm_obj = wl.join_rig_bake_and_export(
        "broodlord", parts, col, hooks, pelvis_z=0.76 * S, out_glb_path=OUT_GLB,
        bake_res=2048, anim_profile="quad_melee_psyker", sh_x=0.30 * S, sh_z=1.48 * S, hip_x=0.28 * S
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.18 * S, radius=4.85, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.18 * S, radius=4.85, size=512, samples=16)
    print("[BROODLORD PATRIARCH] BUILD COMPLETE.")


if __name__ == "__main__":
    build_broodlord()
