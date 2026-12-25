"""
Elite Hero #1: Sergeant Rusk — Ravenwing Shadowblade
Portrait-faithful high-craft Blender 5.3 sculpt matching assets/sprites/units/rusk.png.
Obsidian-black Ravenwing armor, tattered charcoal hood/tabard/billowing cape,
glowing crimson eye lenses, gold chest Aquila with reliquary centerpiece,
winged-sword pauldron relief, waist gothic reliquary, ribbed forearm cables,
and dual articulated gauntlets with 3 strictly parallel coaxial Lightning Claw blades each.

Bakes 1536x1536 Cycles RTX PBR maps, binds rigid Armature + 9 NLA clips (dual_melee),
exports assets/models/custom/rusk.glb, and renders turntable + action proof sheets.

Usage:
    blender --background --python tools/build_rusk.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "rusk.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_rusk_turntable.png")
OUT_ACTIONS = os.path.join(QA_DIR, "preview_rusk_actions.png")


def make_pauldron_winged_sword(name, center, side, mat, parchment_mat, bone, col, parts, include_sword=True):
    """Flush domed pauldron relief matching rusk.png (gold winged sword on right, silver wing on left)."""
    cx, cy, cz = center
    tilt = 16.0 * side
    if include_sword:
        wl.make_bevel_box(f"{name}_blade", (0.026, 0.026, 0.21),
                          loc=(cx, cy, cz + 0.005), rot_deg=(0, tilt, 0),
                          mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
        wl.make_bevel_box(f"{name}_guard", (0.028, 0.095, 0.022),
                          loc=(cx, cy, cz + 0.055), rot_deg=(0, tilt, 0),
                          mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_sphere(f"{name}_pommel", 0.017, loc=(cx - side * 0.020, cy, cz + 0.112),
                       mat=mat, bone=bone, col=col, parts=parts, segs=8, rings=6)
    for dy in (-1.0, 1.0):
        for i in range(4):
            fz = cz + 0.046 - i * 0.028
            fy = cy + dy * (0.072 - i * 0.008)
            fx = cx + side * (0.005 + i * 0.004)
            wl.make_bevel_box(f"{name}_wf_{dy:.0f}_{i}", (0.024, 0.105 - i * 0.016, 0.022),
                              loc=(fx, fy, fz),
                              rot_deg=(dy * (24.0 - i * 10.0), tilt, 0),
                              mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    if parchment_mat is not None:
        wl.make_bevel_box(f"{name}_scroll", (0.022, 0.19, 0.042),
                          loc=(cx + side * 0.016, cy, cz - 0.092),
                          rot_deg=(0, tilt + side * 8.0, 0),
                          mat=parchment_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def make_lightning_claw_blade(name, base_pt, fwd_dir, up_dir, right_dir, rot_deg,
                              length, blade_w, thickness, steel_mat, glow_mat, bone, col, parts):
    """
    Strictly coaxial razor-tapered Lightning Claw blade rooted cleanly in a knuckle housing.
    Every blade sits in parallel vertical planes (right_dir) with zero splayed sideways cones.
    """
    bm = bmesh.new()
    segs = 8
    rings = []
    for i in range(segs + 1):
        t = i / segs
        s_fwd = t * length
        # Very subtle hawk-claw downward rake near the tip while remaining strictly parallel in X
        s_up = -0.026 * (t ** 2.1)
        h = blade_w * (1.0 - 0.88 * (t ** 1.9))
        th = max(0.006, thickness * (1.0 - 0.65 * t))
        # Sharp diamond-wedge blade profile: thick spine on top, glowing razor edge underneath & front tip
        v_top = bm.verts.new((0.0, -s_fwd, s_up + h * 0.42))
        v_r = bm.verts.new((th * 0.5, -s_fwd, s_up + h * 0.06))
        v_bot = bm.verts.new((0.0, -s_fwd, s_up - h * 0.58))
        v_l = bm.verts.new((-th * 0.5, -s_fwd, s_up + h * 0.06))
        rings.append((v_top, v_r, v_bot, v_l))
    for i in range(segs):
        c, n = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((c[k], c[kn], n[kn], n[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    wl.finalize_part(bm, f"{name}_core", loc=tuple(base_pt), rot_deg=rot_deg,
                     mat=glow_mat, bone=bone, col=col, parts=parts, smooth=False, bevel_w=0.001)

    # Solid steel reinforcement spine seated along the blade root
    spine_pt = Vector(base_pt) + fwd_dir * (length * 0.16) + up_dir * (blade_w * 0.30)
    wl.make_bevel_box(f"{name}_spine", (thickness * 1.15, length * 0.34, blade_w * 0.34),
                      loc=tuple(spine_pt), rot_deg=rot_deg,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.002)


def make_lightning_claw_arm(name, side, sh_loc, elb_loc, wrist_loc, pack_anchor,
                            armor_mat, dark_mat, gold_mat, steel_mat, undersuit_mat, glow_mat,
                            bone, col, parts):
    """Articulated Ravenwing arm ending in a heavy armored gauntlet with 3 strictly parallel coaxial claws."""
    sh_v = Vector(sh_loc)
    elb_v = Vector(elb_loc)
    wri_v = Vector(wrist_loc)

    # Continuous armored upper arm -> elbow -> heavy flared forearm
    wl.make_organic_limb(f"{name}_limb", [
        tuple(sh_v + Vector((side * 0.02, 0.0, -0.02))),
        tuple(elb_v),
        tuple(elb_v.lerp(wri_v, 0.52)),
        tuple(wri_v),
    ], [0.118, 0.106, 0.128, 0.124], armor_mat, bone, col, parts, segs=12, subsurf=1)
    wl.make_sphere(f"{name}_elbow_j", 0.108, loc=tuple(elb_v), mat=undersuit_mat,
                   bone=bone, col=col, parts=parts, segs=10, rings=7)

    # Elbow armor cop plate
    fa_dir = (wri_v - elb_v).normalized()
    _, x_fa, fwd_fa, z_fa, box_fa, cyl_fa, fa_pt = wl.make_weapon_frame(
        elb_v.lerp(wri_v, 0.54), fa_dir, up_hint=(0.0, 0.0, 1.0)
    )
    wl.make_bevel_box(f"{name}_cop", (0.145, 0.115, 0.115),
                      loc=tuple(elb_v + Vector((side * 0.055, 0.055, -0.01))),
                      rot_deg=box_fa, mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.018)

    # Heavy Ravenwing vambrace cuff wrapping forearm coaxially + power unit + gold winged-skull crest
    wl.make_bevel_box(f"{name}_vambrace", (0.215, 0.285, 0.195),
                      loc=fa_pt(0.02, 0.01, 0.0), rot_deg=box_fa,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.026, taper_top=(0.94, 0.94))
    wl.make_bevel_box(f"{name}_cuff_trim", (0.228, 0.042, 0.208),
                      loc=fa_pt(-0.11, 0.01, 0.0), rot_deg=box_fa,
                      mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box(f"{name}_powerbox", (0.135, 0.18, 0.088),
                      loc=fa_pt(-0.02, -0.095, side * 0.05), rot_deg=box_fa,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.012)

    # Gold winged-skull crest embossed on outer top of gauntlet housing
    crest_c = Vector(fa_pt(0.04, 0.112, side * 0.01))
    wl.make_skull(f"{name}_cskull", tuple(crest_c), 0.56, gold_mat, bone, col, parts)
    for ws in (-1.0, 1.0):
        wl.make_bevel_box(f"{name}_cwing_{ws:.0f}", (0.088, 0.046, 0.018),
                          loc=tuple(crest_c + x_fa * (ws * 0.052) + fwd_fa * 0.01),
                          rot_deg=box_fa, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)

    # Ribbed forearm power cable running from pack/armpit along outer elbow into gauntlet powerbox
    cable_pts = [
        pack_anchor,
        (elb_v.x + side * 0.12, elb_v.y + 0.15, elb_v.z + 0.04),
        (elb_v.x + side * 0.14, elb_v.y + 0.02, elb_v.z - 0.11),
        tuple(fa_pt(-0.08, -0.075, side * 0.085)),
    ]
    wl.make_cable(f"{name}_cable", cable_pts, radius=0.018, mat=steel_mat,
                  bone=bone, col=col, parts=parts, corrugated=True)

    # Coaxial hand & claw frame — angled menacingly forward-downward straight along forearm axis
    claw_fwd = (fa_dir + Vector((-side * 0.04, -0.16, -0.14))).normalized()
    hand_orig = wri_v + fa_dir * 0.06
    _, x_ax, fwd, z_up, box_rot, cyl_rot, wpt = wl.make_weapon_frame(
        hand_orig, claw_fwd, up_hint=(0.0, 0.0, 1.0)
    )

    # Cohesive clenched armored gauntlet built strictly in weapon frame (zero floating fingers!)
    wl.make_bevel_box(f"{name}_palm", (0.175, 0.165, 0.145),
                      loc=wpt(0.02, 0.0, 0.0), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.024)
    wl.make_bevel_box(f"{name}_backplate", (0.185, 0.16, 0.062),
                      loc=wpt(0.03, 0.066, 0.0), rot_deg=box_rot,
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.014)
    # 4 curled armored fingers clenched under front knuckles
    for i, rx in enumerate((-0.058, -0.019, 0.019, 0.058)):
        wl.make_bevel_box(f"{name}_fg{i}", (0.034, 0.095, 0.044),
                          loc=wpt(0.098, -0.030, rx), rot_deg=box_rot,
                          mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
        wl.make_bevel_box(f"{name}_fgt{i}", (0.032, 0.048, 0.068),
                          loc=wpt(0.088, -0.072, rx), rot_deg=box_rot,
                          mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    # Opposing thumb tucked firmly inward
    wl.make_bevel_box(f"{name}_thumb", (0.048, 0.115, 0.052),
                      loc=wpt(0.045, -0.042, -side * 0.092), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)

    # Reinforced knuckle housing rail anchoring all 3 parallel blade sockets solidly!
    wl.make_bevel_box(f"{name}_knuckle_rail", (0.195, 0.105, 0.066),
                      loc=wpt(0.092, 0.046, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.010)
    wl.make_bevel_box(f"{name}_knuckle_trim", (0.200, 0.036, 0.070),
                      loc=wpt(0.055, 0.050, 0.0), rot_deg=box_rot,
                      mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)

    # 3 STRICTLY PARALLEL coaxial Lightning Claw knuckle housings & razor blades!
    blade_offsets = [(-0.062, 0.50), (0.0, 0.56), (0.062, 0.50)]
    for bi, (s_right, b_len) in enumerate(blade_offsets):
        sock_loc = wpt(0.118, 0.044, s_right)
        wl.make_cyl(f"{name}_sock_{bi}", 0.025, 0.023, 0.125, 10,
                    loc=sock_loc, rot_deg=cyl_rot,
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_cyl(f"{name}_collar_{bi}", 0.028, 0.026, 0.024, 10,
                    loc=wpt(0.172, 0.044, s_right), rot_deg=cyl_rot,
                    mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
        make_lightning_claw_blade(
            f"{name}_claw_{bi}",
            base_pt=wpt(0.155, 0.044, s_right),
            fwd_dir=fwd, up_dir=z_up, right_dir=x_ax, rot_deg=box_rot,
            length=b_len, blade_w=0.056, thickness=0.018,
            steel_mat=steel_mat, glow_mat=glow_mat, bone=bone, col=col, parts=parts,
        )

    # Delicate parallel energy arc filaments crackling across the middle of the blades
    for ai, s_f in enumerate((0.28, 0.44)):
        arc_pts = [
            wpt(s_f, 0.044, -0.062),
            wpt(s_f + 0.025, 0.062 if ai == 0 else 0.028, 0.0),
            wpt(s_f - 0.015, 0.040, 0.062),
        ]
        wl.make_cable(f"{name}_arc_{ai}", arc_pts, radius=0.0045, mat=glow_mat,
                      bone=bone, col=col, parts=parts, corrugated=False)


def build_rusk():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("rusk")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB grimdark Ravenwing palette
    armor = wl.make_procedural_ceramite(
        hooks, "rw_obsidian",
        base_col=(0.025, 0.028, 0.036, 1.0),
        grime_col=(0.006, 0.007, 0.010, 1.0),
        wear_col=(0.14, 0.16, 0.21, 1.0),
        rough_base=0.46, metallic=0.22, chip_scale=22.0,
    )
    dark_steel = wl.make_procedural_ceramite(
        hooks, "rw_dark_steel",
        base_col=(0.010, 0.012, 0.016, 1.0),
        grime_col=(0.004, 0.005, 0.007, 1.0),
        wear_col=(0.09, 0.10, 0.13, 1.0),
        rough_base=0.52, metallic=0.42, chip_scale=20.0,
    )
    gold = wl.make_procedural_gold(
        hooks, "rw_gold",
        base_col=(0.56, 0.34, 0.08, 1.0),
        tarnish_col=(0.11, 0.06, 0.015, 1.0), rough_base=0.34,
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "rw_gunmetal",
        base_col=(0.072, 0.078, 0.092, 1.0),
        dark_col=(0.016, 0.018, 0.024, 1.0), rough_base=0.42,
    )
    undersuit = wl.make_procedural_steel(
        hooks, "rw_undersuit",
        base_col=(0.020, 0.022, 0.026, 1.0),
        dark_col=(0.005, 0.006, 0.008, 1.0), rough_base=0.68,
    )
    silver_icon = wl.make_procedural_ceramite(
        hooks, "rw_silver_wing",
        base_col=(0.36, 0.38, 0.42, 1.0),
        grime_col=(0.09, 0.10, 0.12, 1.0),
        wear_col=(0.64, 0.67, 0.72, 1.0),
        rough_base=0.46, metallic=0.55,
    )
    cloth = wl.make_procedural_cloth(
        hooks, "rw_cloth",
        base_col=(0.024, 0.026, 0.032, 1.0),
        fold_dark=(0.006, 0.007, 0.009, 1.0),
        hem_grime=(0.072, 0.054, 0.036, 1.0),
    )
    leather = wl.make_procedural_leather(
        hooks, "rw_leather",
        base_col=(0.11, 0.048, 0.020, 1.0),
        dark_col=(0.032, 0.014, 0.006, 1.0),
    )
    parchment = wl.make_procedural_cloth(
        hooks, "rw_parchment",
        base_col=(0.40, 0.33, 0.20, 1.0),
        fold_dark=(0.14, 0.10, 0.05, 1.0),
        hem_grime=(0.20, 0.15, 0.08, 1.0),
    )
    eye_crimson = wl.make_procedural_emissive(
        hooks, "rw_eye_crimson",
        core_col=(0.95, 0.08, 0.04, 1.0),
        vein_col=(1.0, 0.32, 0.18, 1.0), strength=2.1,
    )
    claw_ice = wl.make_procedural_emissive(
        hooks, "rw_claw_ice",
        core_col=(0.34, 0.76, 0.98, 1.0),
        vein_col=(0.86, 0.97, 1.0, 1.0), strength=1.55,
    )

    body = wl.make_marine_base_body(
        "rusk", armor, dark_steel, gold, undersuit, gunmetal, leather, cloth, eye_crimson,
        col, parts, scale_m=1.0, has_hood=True, has_cape=True, has_tabard=True, gravis=False,
    )
    sh_x = body["sh_x"]
    sh_z = body["sh_z"]
    hip_x = body["hip_x"]
    pelvis_z = body["pelvis_z"]

    # Chest gothic reliquary centerpiece embedded inside the Aquila (matching rusk.png)
    wl.make_bevel_box("rusk_aq_frame", (0.092, 0.052, 0.155),
                      loc=(0.0, -0.305, 1.32), mat=gold, bone="torso", col=col, parts=parts,
                      bevel_w=0.010, taper_top=(0.72, 0.85))
    wl.make_bevel_box("rusk_aq_inset", (0.052, 0.060, 0.105),
                      loc=(0.0, -0.308, 1.318), mat=dark_steel, bone="torso", col=col, parts=parts,
                      bevel_w=0.004, taper_top=(0.70, 0.85))
    wl.make_skull("rusk_aq_skull", (0.0, -0.328, 1.322), 0.44, gold, "torso", col, parts)

    # Tattered cowl chest drapes framing the Aquila sides
    for sx in (-1.0, 1.0):
        wl.make_draped_cape(f"rusk_cowl_side_{sx:.0f}", 0.14, 0.18, 0.34, -0.04,
                            loc=(sx * 0.24, -0.22, 1.48), rot_deg=(8, sx * 8, sx * 12),
                            mat=cloth, bone="torso", col=col, parts=parts, folds=3, tattered=True)

    # Winged-sword relief on right pauldron (gold) + winged crest on left pauldron (silver-white)
    make_pauldron_winged_sword("rusk_pR_emblem", (-sh_x - 0.285, 0.0, sh_z + 0.06), -1.0,
                               gold, parchment, "arm_R", col, parts, include_sword=True)
    make_pauldron_winged_sword("rusk_pL_emblem", (sh_x + 0.285, 0.0, sh_z + 0.06), 1.0,
                               silver_icon, None, "arm_L", col, parts, include_sword=False)

    # Gold knee trim plates / studs matching rusk.png greaves
    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        lx = side * hip_x
        wl.make_bevel_box(f"rusk_knee_bar_{bn}", (0.145, 0.036, 0.032),
                          loc=(lx * 1.06, -0.175, 0.44), rot_deg=(6, 0, side * 12),
                          mat=gold, bone=bn, col=col, parts=parts, bevel_w=0.006)
        for sx in (-0.065, 0.065):
            wl.make_sphere(f"rusk_griv_{bn}_{sx:.2f}", 0.014,
                           loc=(lx * 1.08 + sx, -0.165, 0.22), mat=gold,
                           bone=bn, col=col, parts=parts, segs=6, rings=5)

    # Hanging gothic reliquary at waist (left-front hip, chained cleanly to belt!)
    wl.make_cable("rusk_rel_chain", [
        (0.11, -0.21, 0.89), (0.12, -0.23, 0.81), (0.135, -0.235, 0.75)
    ], radius=0.009, mat=gold, bone="pelvis", col=col, parts=parts, corrugated=True)
    wl.make_bevel_box("rusk_rel_box", (0.105, 0.062, 0.195),
                      loc=(0.135, -0.235, 0.65), rot_deg=(6, -4, 12),
                      mat=gold, bone="pelvis", col=col, parts=parts, bevel_w=0.011, taper_top=(0.76, 0.86))
    wl.make_bevel_box("rusk_rel_inset", (0.064, 0.070, 0.135),
                      loc=(0.135, -0.238, 0.648), rot_deg=(6, -4, 12),
                      mat=dark_steel, bone="pelvis", col=col, parts=parts, bevel_w=0.005, taper_top=(0.76, 0.86))
    wl.make_skull("rusk_rel_skull", (0.138, -0.268, 0.675), 0.42, gold, "pelvis", col, parts)

    # Dual articulated armored arms ending in strictly parallel coaxial Lightning Claws!
    make_lightning_claw_arm(
        "claw_R", -1.0,
        sh_loc=body["sh_R"], elb_loc=(-0.54, 0.02, 1.12), wrist_loc=(-0.50, -0.32, 0.96),
        pack_anchor=body["pack_R"],
        armor_mat=armor, dark_mat=dark_steel, gold_mat=gold,
        steel_mat=gunmetal, undersuit_mat=undersuit, glow_mat=claw_ice,
        bone="arm_R", col=col, parts=parts,
    )
    make_lightning_claw_arm(
        "claw_L", 1.0,
        sh_loc=body["sh_L"], elb_loc=(0.54, 0.02, 1.12), wrist_loc=(0.52, -0.30, 0.97),
        pack_anchor=body["pack_L"],
        armor_mat=armor, dark_mat=dark_steel, gold_mat=gold,
        steel_mat=gunmetal, undersuit_mat=undersuit, glow_mat=claw_ice,
        bone="arm_L", col=col, parts=parts,
    )

    _, arm_obj = wl.join_rig_bake_and_export(
        unit_id="rusk",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=pelvis_z,
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="dual_melee",
        sh_x=sh_x,
        sh_z=sh_z,
        hip_x=hip_x,
    )

    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.06, radius=4.15, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.06, radius=4.15, size=512, samples=16)
    print("[SERGEANT RUSK] BUILD COMPLETE.")


if __name__ == "__main__":
    build_rusk()
