"""
Elite Hero #3: Codicier Galen — Librarian of Interromancy
Portrait-faithful high-craft Blender 5.3 sculpt matching assets/sprites/units/galen.png
with Librarian cobalt-slate armor from game_data.gd.
Hooded cobalt-slate armor, aged bone skull-visor helm with glowing cyan eye sockets,
dark weathered robes/tabard/billowing war-cape, twin long parchment oath scrolls,
gold skull medallions on knees & chest, chained waist reliquaries, holstered bolt pistol,
tall ornate coaxial Runic Force Staff gripped in right hand, and open casting left gauntlet.

Bakes 1536x1536 Cycles RTX PBR maps, binds rigid Armature + 9 NLA clips (staff_psyker),
exports assets/models/custom/galen.glb, and renders turntable + action proof sheets.

Usage:
    blender --background --python tools/build_galen.py
"""

import math
import os
import sys
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_warhammer_lib as wl

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "galen.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_galen_turntable.png")
OUT_ACTIONS = os.path.join(QA_DIR, "preview_galen_actions.png")


def make_pauldron_sunburst_skull(name, center, side, gold_mat, bone_mat, parchment_mat, bone, col, parts):
    """Flush ornate Librarian skull-and-wings relief on domed pauldron."""
    cx, cy, cz = center
    tilt = 15.0 * side
    wl.make_skull(f"{name}_sk", (cx + side * 0.012, cy, cz + 0.015), 0.72, gold_mat, bone, col, parts)
    for dy in (-1.0, 1.0):
        for i in range(4):
            wl.make_bevel_box(f"{name}_ray_{dy:.0f}_{i}", (0.022, 0.095 - i * 0.014, 0.020),
                              loc=(cx + side * (0.004 + i * 0.003), cy + dy * (0.072 - i * 0.008), cz + 0.044 - i * 0.026),
                              rot_deg=(dy * (28.0 - i * 11.0), tilt, 0),
                              mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box(f"{name}_scroll", (0.022, 0.185, 0.042),
                      loc=(cx + side * 0.016, cy, cz - 0.088),
                      rot_deg=(0, tilt + side * 8.0, 0),
                      mat=parchment_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def make_oath_scroll_ribbon(name, pts, width, mat, bone, col, parts):
    """Smooth curling parchment oath scroll ribbon built along 3D spine points."""
    bm = bmesh.new()
    prev = None
    for i, pt in enumerate(pts):
        p = Vector(pt)
        t = i / max(1, len(pts) - 1)
        w = width * (1.0 - 0.12 * t)
        if i == 0:
            tang = (Vector(pts[1]) - p).normalized()
        elif i == len(pts) - 1:
            tang = (p - Vector(pts[i - 1])).normalized()
        else:
            tang = (Vector(pts[i + 1]) - Vector(pts[i - 1])).normalized()
        side = tang.cross(Vector((0.0, -1.0, 0.0)))
        if side.length < 1e-3:
            side = Vector((1.0, 0.0, 0.0))
        side.normalize()
        v0 = bm.verts.new(p - side * (w * 0.5))
        v1 = bm.verts.new(p + side * (w * 0.5))
        if prev is not None:
            bm.faces.new((prev[0], prev[1], v1, v0))
        prev = (v0, v1)
    wl.finalize_part(bm, name, (0, 0, 0), (0, 0, 0), mat, bone, col, parts,
                     smooth=True, solidify=0.014, subsurf=1)


def make_open_casting_gauntlet(name, palm_loc, cast_dir, armor_mat, dark_mat, gold_mat,
                               metal_mat, glow_mat, bone, col, parts):
    """Oriented open casting armored gauntlet with 4 slightly curled splayed fingers & psychic palm focus."""
    _, _, _, _, box_rot, _, wpt = wl.make_weapon_frame(palm_loc, cast_dir, up_hint=(0.0, 0.0, 1.0))
    wl.make_bevel_box(f"{name}_palm", (0.145, 0.135, 0.112),
                      loc=wpt(0.0, 0.0, 0.0), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.020)
    wl.make_bevel_box(f"{name}_knuckle", (0.152, 0.044, 0.046),
                      loc=wpt(0.056, 0.032, 0.0), rot_deg=box_rot,
                      mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)
    # 4 splayed slightly curled armored fingers projecting forward along cast_dir
    for i, (rx, flen, curl_up) in enumerate((
        (-0.054, 0.088, -0.008),
        (-0.018, 0.104, 0.006),
        (0.018, 0.098, 0.004),
        (0.054, 0.082, -0.010),
    )):
        wl.make_bevel_box(f"{name}_fg{i}", (0.026, flen, 0.028),
                          loc=wpt(0.082 + flen * 0.25, 0.012 + curl_up, rx * 1.15),
                          rot_deg=box_rot, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
        wl.make_bevel_box(f"{name}_fgt{i}", (0.022, 0.052, 0.024),
                          loc=wpt(0.118 + flen * 0.35, -0.010 + curl_up, rx * 1.28),
                          rot_deg=box_rot, mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    # Splayed opposing thumb angled downward-inward
    wl.make_bevel_box(f"{name}_thumb", (0.032, 0.086, 0.034),
                      loc=wpt(0.045, -0.046, -0.072), rot_deg=box_rot,
                      mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    # Embedded cyan rune focus stud in center of palm
    wl.make_sphere(f"{name}_focus", 0.024, loc=wpt(0.055, -0.046, 0.0),
                   mat=glow_mat, bone=bone, col=col, parts=parts, segs=8, rings=6)


def build_galen():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("galen")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB grimdark Librarian cobalt-slate palette
    armor = wl.make_procedural_ceramite(
        hooks, "gl_cobalt",
        base_col=(0.032, 0.062, 0.135, 1.0),
        grime_col=(0.008, 0.016, 0.038, 1.0),
        wear_col=(0.14, 0.24, 0.42, 1.0),
        rough_base=0.48, metallic=0.14, chip_scale=20.0,
    )
    dark_slate = wl.make_procedural_ceramite(
        hooks, "gl_dark_slate",
        base_col=(0.014, 0.028, 0.068, 1.0),
        grime_col=(0.004, 0.008, 0.022, 1.0),
        wear_col=(0.08, 0.14, 0.28, 1.0),
        rough_base=0.56, metallic=0.16, chip_scale=20.0,
    )
    gold = wl.make_procedural_gold(
        hooks, "gl_gold",
        base_col=(0.56, 0.36, 0.09, 1.0),
        tarnish_col=(0.11, 0.065, 0.018, 1.0), rough_base=0.34,
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "gl_gunmetal",
        base_col=(0.065, 0.070, 0.082, 1.0),
        dark_col=(0.014, 0.016, 0.022, 1.0), rough_base=0.44,
    )
    undersuit = wl.make_procedural_steel(
        hooks, "gl_undersuit",
        base_col=(0.020, 0.022, 0.028, 1.0),
        dark_col=(0.006, 0.006, 0.008, 1.0), rough_base=0.68,
    )
    cloth = wl.make_procedural_cloth(
        hooks, "gl_cloth",
        base_col=(0.032, 0.034, 0.044, 1.0),
        fold_dark=(0.008, 0.009, 0.014, 1.0),
        hem_grime=(0.090, 0.068, 0.046, 1.0),
    )
    bone_mat = wl.make_procedural_ceramite(
        hooks, "gl_bone",
        base_col=(0.38, 0.32, 0.22, 1.0),
        grime_col=(0.10, 0.075, 0.045, 1.0),
        wear_col=(0.58, 0.50, 0.36, 1.0),
        rough_base=0.56, metallic=0.04, chip_scale=24.0,
    )
    parchment = wl.make_procedural_cloth(
        hooks, "gl_parchment",
        base_col=(0.44, 0.36, 0.22, 1.0),
        fold_dark=(0.15, 0.11, 0.055, 1.0),
        hem_grime=(0.22, 0.16, 0.09, 1.0),
    )
    wood = wl.make_procedural_leather(
        hooks, "gl_wood",
        base_col=(0.095, 0.048, 0.022, 1.0),
        dark_col=(0.028, 0.014, 0.006, 1.0),
    )
    leather = wl.make_procedural_leather(
        hooks, "gl_leather",
        base_col=(0.12, 0.055, 0.024, 1.0),
        dark_col=(0.035, 0.015, 0.007, 1.0),
    )
    psychic_cyan = wl.make_procedural_emissive(
        hooks, "gl_psychic_cyan",
        core_col=(0.08, 0.72, 1.0, 1.0),
        vein_col=(0.64, 0.94, 1.0, 1.0), strength=2.15,
    )

    body = wl.make_marine_base_body(
        "galen", armor, dark_slate, gold, undersuit, gunmetal, leather, cloth, psychic_cyan,
        col, parts, scale_m=1.0, has_hood=True, has_cape=True, has_tabard=True,
        skull_helm=True, bone_mat=bone_mat,
    )
    sh_x = body["sh_x"]
    sh_z = body["sh_z"]
    hip_x = body["hip_x"]
    pelvis_z = body["pelvis_z"]

    # Dark recessed inner cowl sphere behind the skull visor so zero light leaks through hood sides
    wl.make_sphere("galen_helm_core", 0.145, loc=(0.0, 0.01, 1.65),
                   scale=(0.98, 0.96, 1.08), mat=undersuit, bone="head", col=col, parts=parts, segs=12, rings=8)

    # Chest centerpiece reliquary pendant & brass chain draping across chest under Aquila
    wl.make_bevel_box("galen_aq_rel", (0.086, 0.052, 0.155),
                      loc=(0.0, -0.308, 1.29), mat=gold, bone="torso", col=col, parts=parts,
                      bevel_w=0.010, taper_top=(0.74, 0.86))
    wl.make_bevel_box("galen_aq_inset", (0.048, 0.058, 0.105),
                      loc=(0.0, -0.312, 1.288), mat=dark_slate, bone="torso", col=col, parts=parts,
                      bevel_w=0.004, taper_top=(0.74, 0.86))
    wl.make_cable("galen_chest_chain", [
        (-0.22, -0.25, 1.44), (-0.11, -0.31, 1.36), (0.0, -0.325, 1.345),
        (0.11, -0.31, 1.36), (0.22, -0.25, 1.44),
    ], radius=0.0085, mat=gold, bone="torso", col=col, parts=parts, corrugated=True)

    # Gold skull medallions on chest clasps + twin long parchment oath scrolls draping down front/back!
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"galen_clasp_{sx:.0f}", (0.105, 0.068, 0.118),
                          loc=(sx * 0.255, -0.255, 1.425), rot_deg=(8, sx * 8, sx * -16),
                          mat=gold, bone="torso", col=col, parts=parts, bevel_w=0.012)
        wl.make_skull(f"galen_cskull_{sx:.0f}", (sx * 0.255, -0.292, 1.428), 0.56,
                      bone_mat, "torso", col, parts)
        # Front sweeping long oath scrolls hanging past waist
        make_oath_scroll_ribbon(f"galen_scroll_f_{sx:.0f}", [
            (sx * 0.255, -0.265, 1.39),
            (sx * 0.28, -0.29, 1.18),
            (sx * 0.315, -0.28, 0.96),
            (sx * 0.37, -0.24, 0.72),
            (sx * 0.44, -0.18, 0.54),
        ], width=0.088, mat=parchment, bone="torso", col=col, parts=parts)
        # Rear flowing oath scrolls clearing the back of the billowing war-cape cleanly
        make_oath_scroll_ribbon(f"galen_scroll_b_{sx:.0f}", [
            (sx * 0.30, 0.32, 1.48),
            (sx * 0.38, 0.44, 1.25),
            (sx * 0.46, 0.54, 1.02),
        ], width=0.072, mat=parchment, bone="cape", col=col, parts=parts)

    # Gold skull medallions on both knee poleyns (matching galen.png!)
    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        lx = side * hip_x
        wl.make_skull(f"galen_kskull_{bn}", (lx, -0.235, 0.55), 0.68, bone_mat, bn, col, parts)
        for ang_d in (-55, -20, 20, 55):
            ar = math.radians(ang_d)
            wl.make_cyl(f"galen_kstud_{bn}_{ang_d}", 0.014, 0.004, 0.036, 6,
                        loc=(lx + math.sin(ar) * 0.132, -0.155, 0.55 + math.cos(ar) * 0.132),
                        rot_deg=(0, ang_d, 0), mat=gold, bone=bn, col=col, parts=parts, bevel_w=0.0)

    # Chained gothic reliquaries hanging from belt + holstered bolt pistol on left hip
    for side, ox, rz in ((-1.0, -0.13, 0.68), (1.0, 0.11, 0.65)):
        wl.make_cable(f"galen_wchain_{side:.0f}", [
            (ox * 1.15, -0.21, 0.89), (ox * 1.05, -0.24, 0.80), (ox, -0.245, rz + 0.08)
        ], radius=0.0085, mat=gunmetal, bone="pelvis", col=col, parts=parts, corrugated=True)
        wl.make_bevel_box(f"galen_wrel_{side:.0f}", (0.095, 0.056, 0.165),
                          loc=(ox, -0.245, rz), rot_deg=(6, side * 5, 0),
                          mat=gold, bone="pelvis", col=col, parts=parts, bevel_w=0.010, taper_top=(0.76, 0.86))
        wl.make_skull(f"galen_wrsk_{side:.0f}", (ox, -0.278, rz + 0.01), 0.36, bone_mat, "pelvis", col, parts)
    wl.make_bevel_box("galen_holster", (0.105, 0.18, 0.24),
                      loc=(0.33, -0.06, 0.82), rot_deg=(18, -14, 16),
                      mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("galen_pistol_butt", (0.068, 0.11, 0.095),
                      loc=(0.34, -0.11, 0.94), rot_deg=(18, -14, 16),
                      mat=gold, bone="pelvis", col=col, parts=parts, bevel_w=0.010)

    # Ornate Librarian pauldron crests
    make_pauldron_sunburst_skull("galen_pR_crest", (-sh_x - 0.285, 0.0, sh_z + 0.06), -1.0,
                                 gold, bone_mat, parchment, "arm_R", col, parts)
    make_pauldron_sunburst_skull("galen_pL_crest", (sh_x + 0.285, 0.0, sh_z + 0.06), 1.0,
                                 gold, bone_mat, parchment, "arm_L", col, parts)

    # -----------------------------------------------------------------------
    # Right Arm (arm_R) reaching hand_r=(-0.54, -0.28, 1.12) + Coaxial Runic Force Staff
    # -----------------------------------------------------------------------
    hand_r = (-0.54, -0.28, 1.12)
    elb_r = Vector((-0.55, -0.06, 1.15))
    wl.make_organic_limb("galen_arm_R", [
        tuple(Vector(body["sh_R"]) + Vector((-0.02, 0.0, -0.02))),
        tuple(elb_r),
        tuple(elb_r.lerp(Vector(hand_r), 0.55)),
        hand_r,
    ], [0.118, 0.106, 0.122, 0.108], armor, "arm_R", col, parts, segs=12, subsurf=1)
    wl.make_sphere("galen_elb_R", 0.108, loc=tuple(elb_r), mat=undersuit, bone="arm_R", col=col, parts=parts, segs=10, rings=7)

    orig, x_ax, y_ax, z_ax, staff_rot = wl.make_staff_in_hand(
        "force_staff",
        hand_loc=hand_r,
        staff_dir=(-0.06, -0.06, 0.996),
        shaft_len=2.12,
        wood_mat=wood,
        gold_mat=gold,
        metal_mat=gunmetal,
        glow_mat=psychic_cyan,
        armor_mat=armor,
        bone="arm_R",
        col=col,
        parts=parts,
        side=-1.0,
    )

    # Signature Librarian twin curved conduit loops flanking staff neck right under the skull wings
    z_top = -0.82 + 2.12
    for sx in (-1.0, 1.0):
        loop_pts = [
            tuple(orig + x_ax * (sx * 0.042) + z_ax * (z_top - 0.18)),
            tuple(orig + x_ax * (sx * 0.125) + z_ax * (z_top - 0.13)),
            tuple(orig + x_ax * (sx * 0.118) + z_ax * (z_top - 0.04)),
            tuple(orig + x_ax * (sx * 0.042) + z_ax * (z_top - 0.01)),
        ]
        wl.make_cable(f"force_staff_loop_{sx:.0f}", loop_pts, radius=0.015, mat=gunmetal,
                      bone="arm_R", col=col, parts=parts, corrugated=True)
    # Diamond-wrapped brass grip bands below & above hand
    for cz in (-0.42, -0.28, 0.34, 0.56):
        wl.make_cyl(f"force_staff_ring_{cz:.2f}", 0.042, 0.042, 0.028, 10,
                    loc=tuple(orig + z_ax * cz), rot_deg=staff_rot,
                    mat=gold, bone="arm_R", col=col, parts=parts, bevel_w=0.004)

    # -----------------------------------------------------------------------
    # Left Arm (arm_L) reaching forward-up with open casting armored gauntlet
    # -----------------------------------------------------------------------
    hand_l = Vector((0.44, -0.34, 1.24))
    elb_l = Vector((0.55, -0.08, 1.16))
    wl.make_organic_limb("galen_arm_L", [
        tuple(Vector(body["sh_L"]) + Vector((0.02, 0.0, -0.02))),
        tuple(elb_l),
        tuple(elb_l.lerp(hand_l, 0.55)),
        tuple(hand_l),
    ], [0.118, 0.106, 0.122, 0.106], armor, "arm_L", col, parts, segs=12, subsurf=1)
    wl.make_sphere("galen_elb_L", 0.108, loc=tuple(elb_l), mat=undersuit, bone="arm_L", col=col, parts=parts, segs=10, rings=7)
    wl.make_skull("galen_vam_skull_L", tuple(elb_l.lerp(hand_l, 0.65) + Vector((0.085, -0.01, 0.02))),
                  0.46, bone_mat, "arm_L", col, parts)
    cast_dir = (hand_l - elb_l + Vector((-0.08, -0.22, 0.10))).normalized()
    make_open_casting_gauntlet(
        "hand_L_cast", hand_l, cast_dir,
        armor_mat=armor, dark_mat=dark_slate, gold_mat=gold,
        metal_mat=gunmetal, glow_mat=psychic_cyan,
        bone="arm_L", col=col, parts=parts,
    )

    _, arm_obj = wl.join_rig_bake_and_export(
        unit_id="galen",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=pelvis_z,
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="staff_psyker",
        sh_x=sh_x,
        sh_z=sh_z,
        hip_x=hip_x,
    )

    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.34, radius=4.95, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.34, radius=4.95, size=512, samples=16)
    print("[CODICIER GALEN] BUILD COMPLETE.")


if __name__ == "__main__":
    build_galen()
