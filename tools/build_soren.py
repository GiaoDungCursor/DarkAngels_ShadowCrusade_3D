"""
Elite Hero #2: Brother Soren — Gravis Heavy Intercessor
Portrait-faithful high-craft Blender 5.3 sculpt matching assets/sprites/units/soren.png.
Chunky Caliban green Gravis armor, rich brass trim, bare Mk.X Gravis helmet with ridge crest
and glowing crimson lenses, purity seals on right pauldron & left greave, tall twin-box
armored dorsal ammo-hopper crate atop twin-orb backpack, massive coaxial two-handed
Twin-Barrel Heavy Bolter (aim_yaw=14 deg matching heavy_gun torso yaw -14 deg),
and a curved 16-cartridge brass bullet feed belt looping from dorsal ammo-hopper to receiver.

Bakes 1536x1536 Cycles RTX PBR maps, binds rigid Armature + 9 NLA clips (heavy_gun),
exports assets/models/custom/soren.glb, and renders turntable + action proof sheets.

Usage:
    blender --background --python tools/build_soren.py
"""

import math
import os
import sys
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_warhammer_lib as wl

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "soren.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_soren_turntable.png")
OUT_ACTIONS = os.path.join(QA_DIR, "preview_soren_actions.png")


def make_pauldron_emblem(name, center, side, mat, parchment_mat, bone, col, parts, include_sword=True):
    """Flush domed Gravis pauldron chapter relief + motto scroll banner."""
    cx, cy, cz = center
    tilt = 15.0 * side
    if include_sword:
        wl.make_bevel_box(f"{name}_sword", (0.028, 0.028, 0.22),
                          loc=(cx, cy, cz + 0.01), rot_deg=(0, tilt, 0),
                          mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
        wl.make_bevel_box(f"{name}_guard", (0.030, 0.095, 0.024),
                          loc=(cx, cy, cz + 0.06), rot_deg=(0, tilt, 0),
                          mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    for dy in (-1.0, 1.0):
        for i in range(4):
            wl.make_bevel_box(f"{name}_w_{dy:.0f}_{i}", (0.024, 0.11 - i * 0.016, 0.022),
                              loc=(cx + side * (0.004 + i * 0.004), cy + dy * (0.076 - i * 0.008), cz + 0.050 - i * 0.028),
                              rot_deg=(dy * (24.0 - i * 10.0), tilt, 0),
                              mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box(f"{name}_scroll", (0.022, 0.21, 0.044),
                      loc=(cx + side * 0.020, cy, cz - 0.095),
                      rot_deg=(0, tilt + side * 8.0, 0),
                      mat=parchment_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def make_oriented_gauntlet(name, grip_loc, fwd_dir, up_hint, side,
                           armor_mat, dark_mat, brass_mat, steel_mat, bone, col, parts):
    """Cohesive armored Gravis gauntlet built strictly in grip orthonormal frame."""
    _, _, _, _, box_rot, _, wpt = wl.make_weapon_frame(grip_loc, fwd_dir, up_hint=up_hint)
    wl.make_bevel_box(f"{name}_palm", (0.155, 0.145, 0.125),
                      loc=wpt(0.0, 0.0, 0.0), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.022)
    wl.make_bevel_box(f"{name}_knuckle", (0.162, 0.052, 0.052),
                      loc=wpt(0.068, 0.022, 0.0), rot_deg=box_rot,
                      mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)
    for i, rx in enumerate((-0.050, -0.017, 0.017, 0.050)):
        wl.make_bevel_box(f"{name}_fg{i}", (0.032, 0.095, 0.038),
                          loc=wpt(0.072, -0.028, rx), rot_deg=box_rot,
                          mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    wl.make_bevel_box(f"{name}_thumb", (0.044, 0.098, 0.048),
                      loc=wpt(0.025, -0.038, -side * 0.082), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)


def _catmull_point(pts, t):
    """Evaluate smooth Catmull-Rom spline position & tangent at global t in [0, 1]."""
    n = len(pts) - 1
    scaled = max(0.0, min(float(n) - 1e-6, t * n))
    i = int(scaled)
    u = scaled - i
    p0 = pts[max(0, i - 1)]
    p1 = pts[i]
    p2 = pts[min(n, i + 1)]
    p3 = pts[min(n, i + 2)]
    u2, u3 = u * u, u * u * u
    pos = 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * u
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u3
    )
    tang = 0.5 * (
        (-p0 + p2)
        + 2.0 * (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * u
        + 3.0 * (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * u2
    )
    if tang.length < 1e-5:
        tang = (p2 - p1)
    return pos, tang.normalized()


def make_ammo_feed_belt(name, ctrl_pts, count, brass_mat, copper_mat, link_mat, bone, col, parts):
    """Curved linked brass cartridge feed belt (16 rounds) from dorsal hopper into receiver chute."""
    pts = [Vector(p) for p in ctrl_pts]
    # Spine link carrier strips running along outer curve edges
    rail_samples = []
    for i in range(count):
        t = i / max(1, count - 1)
        pos, _ = _catmull_point(pts, t)
        rail_samples.append(tuple(pos))
    wl.make_cable(f"{name}_spine", rail_samples, radius=0.015, mat=link_mat,
                  bone=bone, col=col, parts=parts, corrugated=False)

    for i in range(count):
        t = i / max(1, count - 1)
        pos, tang = _catmull_point(pts, t)
        # Shells orient radially outward across torso/hip curve, perpendicular to belt tangent
        rad_out = Vector((pos.x, pos.y, 0.0))
        if rad_out.length < 1e-3:
            rad_out = Vector((0.0, -1.0, 0.0))
        rad_out.normalize()
        bullet_dir = rad_out - tang * rad_out.dot(tang)
        if bullet_dir.length < 1e-3:
            bullet_dir = Vector((0.0, -1.0, 0.0))
        bullet_dir.normalize()
        side_dir = bullet_dir.cross(tang).normalized()
        cyl_rot = wl.make_basis_rot_deg(tang, side_dir, bullet_dir)

        # Dark metal belt clasp collar
        wl.make_cyl(f"{name}_lnk_{i}", 0.025, 0.025, 0.044, 8,
                    loc=tuple(pos), rot_deg=cyl_rot,
                    mat=link_mat, bone=bone, col=col, parts=parts, bevel_w=0.002)
        # Brass cartridge casing
        wl.make_cyl(f"{name}_cas_{i}", 0.021, 0.020, 0.092, 10,
                    loc=tuple(pos + bullet_dir * 0.008), rot_deg=cyl_rot,
                    mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
        # Tapered copper heavy-bolter projectile nose
        wl.make_cyl(f"{name}_tip_{i}", 0.019, 0.006, 0.044, 8,
                    loc=tuple(pos + bullet_dir * 0.072), rot_deg=cyl_rot,
                    mat=copper_mat, bone=bone, col=col, parts=parts, bevel_w=0.002)


def build_soren():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("soren")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB grimdark Caliban Green + aged brass palette
    armor = wl.make_procedural_ceramite(
        hooks, "sn_caliban",
        base_col=(0.026, 0.090, 0.038, 1.0),
        grime_col=(0.006, 0.024, 0.010, 1.0),
        wear_col=(0.14, 0.25, 0.13, 1.0),
        rough_base=0.52, metallic=0.10, chip_scale=22.0,
    )
    armor_dark = wl.make_procedural_ceramite(
        hooks, "sn_caliban_dark",
        base_col=(0.014, 0.048, 0.020, 1.0),
        grime_col=(0.004, 0.014, 0.006, 1.0),
        wear_col=(0.08, 0.17, 0.09, 1.0),
        rough_base=0.60, metallic=0.12, chip_scale=20.0,
    )
    brass = wl.make_procedural_gold(
        hooks, "sn_brass",
        base_col=(0.54, 0.35, 0.08, 1.0),
        tarnish_col=(0.11, 0.06, 0.015, 1.0), rough_base=0.35,
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "sn_gunmetal",
        base_col=(0.072, 0.076, 0.082, 1.0),
        dark_col=(0.015, 0.016, 0.018, 1.0), rough_base=0.45,
    )
    barrel_heat = wl.make_procedural_steel(
        hooks, "sn_barrel_heat",
        base_col=(0.16, 0.105, 0.058, 1.0),
        dark_col=(0.032, 0.020, 0.014, 1.0), rough_base=0.44,
    )
    ammo_brass = wl.make_procedural_gold(
        hooks, "sn_ammo_brass",
        base_col=(0.62, 0.43, 0.10, 1.0),
        tarnish_col=(0.15, 0.09, 0.022, 1.0), rough_base=0.32,
    )
    copper_tip = wl.make_procedural_gold(
        hooks, "sn_copper_tip",
        base_col=(0.48, 0.22, 0.07, 1.0),
        tarnish_col=(0.12, 0.05, 0.015, 1.0), rough_base=0.36,
    )
    undersuit = wl.make_procedural_steel(
        hooks, "sn_undersuit",
        base_col=(0.020, 0.022, 0.024, 1.0),
        dark_col=(0.006, 0.006, 0.008, 1.0), rough_base=0.68,
    )
    leather = wl.make_procedural_leather(
        hooks, "sn_leather",
        base_col=(0.12, 0.052, 0.020, 1.0),
        dark_col=(0.035, 0.015, 0.006, 1.0),
    )
    wax_red = wl.make_procedural_ceramite(
        hooks, "sn_wax_red",
        base_col=(0.30, 0.025, 0.020, 1.0),
        grime_col=(0.09, 0.008, 0.006, 1.0),
        wear_col=(0.48, 0.09, 0.06, 1.0), rough_base=0.52, metallic=0.04,
    )
    parchment = wl.make_procedural_cloth(
        hooks, "sn_parchment",
        base_col=(0.44, 0.36, 0.22, 1.0),
        fold_dark=(0.15, 0.10, 0.05, 1.0),
        hem_grime=(0.22, 0.16, 0.09, 1.0),
    )
    bone_icon = wl.make_procedural_ceramite(
        hooks, "sn_bone_icon",
        base_col=(0.36, 0.33, 0.26, 1.0),
        grime_col=(0.10, 0.085, 0.065, 1.0),
        wear_col=(0.56, 0.52, 0.43, 1.0), rough_base=0.54, metallic=0.14,
    )
    eye_crimson = wl.make_procedural_emissive(
        hooks, "sn_eye_crimson",
        core_col=(0.95, 0.08, 0.04, 1.0),
        vein_col=(1.0, 0.32, 0.16, 1.0), strength=2.05,
    )

    s = 1.06
    body = wl.make_marine_base_body(
        "soren", armor, armor_dark, brass, undersuit, gunmetal, leather, armor_dark, eye_crimson,
        col, parts, scale_m=s, has_hood=False, has_tabard=False, has_cape=False, gravis=True,
    )
    sh_x = body["sh_x"]
    sh_z = body["sh_z"]
    hip_x = body["hip_x"]
    pelvis_z = body["pelvis_z"]

    # Iconic Gravis armored side-collar cheek guards framing the bare Mk.X helmet
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"soren_gravis_hood_{sx:.0f}", (0.10, 0.28, 0.19),
                          loc=(sx * 0.23 * s, 0.05 * s, 1.56 * s), rot_deg=(6, sx * 10, 0),
                          mat=armor, bone="torso", col=col, parts=parts, bevel_w=0.020)
        wl.make_bevel_box(f"soren_gravis_trim_{sx:.0f}", (0.042, 0.26, 0.036),
                          loc=(sx * 0.21 * s, 0.05 * s, 1.66 * s), rot_deg=(6, sx * 10, 0),
                          mat=brass, bone="torso", col=col, parts=parts, bevel_w=0.008)

    # Tall twin-compartment armored dorsal ammo-hopper crate atop the twin-orb backpack
    hopper_z = 1.72 * s
    wl.make_bevel_box("soren_hopper_base", (0.48 * s, 0.30 * s, 0.14 * s),
                      loc=(0.0, 0.34 * s, hopper_z - 0.13 * s),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.018)
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"soren_hopper_box_{sx:.0f}", (0.215 * s, 0.28 * s, 0.28 * s),
                          loc=(sx * 0.118 * s, 0.34 * s, hopper_z + 0.02 * s),
                          mat=gunmetal, bone="torso", col=col, parts=parts,
                          bevel_w=0.022, taper_top=(0.90, 0.90))
        wl.make_bevel_box(f"soren_hopper_lid_{sx:.0f}", (0.175 * s, 0.22 * s, 0.045 * s),
                          loc=(sx * 0.118 * s, 0.34 * s, hopper_z + 0.165 * s),
                          mat=armor_dark, bone="torso", col=col, parts=parts, bevel_w=0.008)
        wl.make_bevel_box(f"soren_hopper_slot_{sx:.0f}", (0.11 * s, 0.040 * s, 0.032 * s),
                          loc=(sx * 0.118 * s, 0.205 * s, hopper_z + 0.05 * s),
                          mat=undersuit, bone="torso", col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"soren_hopper_strap_{sx:.0f}", (0.032 * s, 0.30 * s, 0.29 * s),
                          loc=(sx * 0.118 * s, 0.34 * s, hopper_z + 0.02 * s),
                          mat=brass, bone="torso", col=col, parts=parts, bevel_w=0.004)
    # Right-side hopper feed chute nozzle where bullet belt exits cleanly
    wl.make_bevel_box("soren_hopper_chute", (0.105 * s, 0.14 * s, 0.16 * s),
                      loc=(-0.275 * s, 0.32 * s, 1.56 * s), rot_deg=(0, 18, 0),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.012)

    # Pauldron emblems & purity seals (right pauldron + left greave matching soren.png!)
    make_pauldron_emblem("soren_pR_emblem", (-sh_x - 0.31, 0.0, sh_z + 0.055), -1.0,
                         bone_icon, parchment, "arm_R", col, parts, include_sword=True)
    make_pauldron_emblem("soren_pL_emblem", (sh_x + 0.31, 0.0, sh_z + 0.055), 1.0,
                         bone_icon, parchment, "arm_L", col, parts, include_sword=False)
    wl.make_purity_seal("soren_seal_pR", (-sh_x - 0.24, -0.19, sh_z - 0.04), (0, 0, -52),
                        wax_red, parchment, "arm_R", col, parts, scale=0.92)
    wl.make_purity_seal("soren_seal_legL", (hip_x * 1.12 + 0.14, -0.05, 0.44), (0, 18, 72),
                        wax_red, parchment, "leg_L", col, parts, scale=0.88)

    # -----------------------------------------------------------------------
    # Coaxial Two-Handed Twin-Barrel Heavy Bolter (aim_yaw = 14 deg -> dead ahead under heavy_gun -14 deg torso yaw!)
    # -----------------------------------------------------------------------
    aim_yaw = math.radians(14.0)
    _, x_ax, fwd, z_up, box_rot, cyl_rot, wpt = wl.make_weapon_frame(
        (0.02, -0.36, 1.12),
        (math.sin(aim_yaw), -math.cos(aim_yaw), -0.02),
    )

    # Chunky steel receiver block seated ahead of cuirass (zero chest clipping!)
    wl.make_bevel_box("hb_receiver", (0.185, 0.50, 0.245),
                      loc=wpt(0.21, 0.02, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.020)
    wl.make_bevel_box("hb_rear_cap", (0.175, 0.14, 0.21),
                      loc=wpt(-0.04, 0.01, 0.0), rot_deg=box_rot,
                      mat=armor_dark, bone="arm_R", col=col, parts=parts, bevel_w=0.016)
    wl.make_bevel_box("hb_top_rail", (0.115, 0.44, 0.042),
                      loc=wpt(0.21, 0.155, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    # Recessed side ejection port & rivet detail plates
    for sr in (-1.0, 1.0):
        wl.make_bevel_box(f"hb_eject_{sr:.0f}", (0.024, 0.17, 0.056),
                          loc=wpt(0.21, 0.055, sr * 0.092), rot_deg=box_rot,
                          mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
        for rz in (-0.04, 0.04):
            wl.make_sphere(f"hb_riv_{sr:.0f}_{rz:.2f}", 0.015,
                           loc=wpt(0.05, rz, sr * 0.095), mat=brass,
                           bone="arm_R", col=col, parts=parts, segs=6, rings=5)

    # Top iron carry handle arch & rear/front sights
    wl.make_bevel_box("hb_sight_rear", (0.068, 0.060, 0.088),
                      loc=wpt(0.03, 0.20, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.007)
    wl.make_bevel_box("hb_sight_front", (0.046, 0.064, 0.095),
                      loc=wpt(0.41, 0.205, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006, taper_top=(0.60, 0.45))
    wl.make_bevel_box("hb_handle_post_b", (0.046, 0.048, 0.095),
                      loc=wpt(0.08, 0.205, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    wl.make_bevel_box("hb_handle_post_f", (0.046, 0.048, 0.095),
                      loc=wpt(0.30, 0.205, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    wl.make_cyl("hb_carry_handle", 0.024, 0.024, 0.25, 10,
                loc=wpt(0.19, 0.242, 0.0), rot_deg=cyl_rot,
                mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)

    # Ribbed under-receiver heat shroud + box magazine feed chute underneath
    wl.make_bevel_box("hb_under_shroud", (0.165, 0.30, 0.13),
                      loc=wpt(0.31, -0.105, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    for fi in range(5):
        sf = 0.20 + fi * 0.052
        wl.make_bevel_box(f"hb_fin_{fi}", (0.182, 0.022, 0.098),
                          loc=wpt(sf, -0.108, 0.0), rot_deg=box_rot,
                          mat=armor_dark, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    wl.make_bevel_box("hb_mag_box", (0.135, 0.175, 0.165),
                      loc=wpt(0.11, -0.165, 0.0), rot_deg=box_rot,
                      mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("hb_mag_lip", (0.150, 0.190, 0.030),
                      loc=wpt(0.11, -0.242, 0.0), rot_deg=box_rot,
                      mat=brass, bone="arm_R", col=col, parts=parts, bevel_w=0.005)

    # Rear pistol grip
    wl.make_bevel_box("hb_pistol_grip", (0.068, 0.092, 0.155),
                      loc=wpt(-0.02, -0.135, 0.0), rot_deg=box_rot,
                      mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.010)

    # Twin vertically stacked perforated heavy muzzle barrels with dark recessed bores (matching soren.png!)
    for bi, b_up in enumerate((0.055, -0.088)):
        wl.make_cyl(f"hb_tube_{bi}", 0.044, 0.044, 0.24, 12,
                    loc=wpt(0.50, b_up, 0.0), rot_deg=cyl_rot,
                    mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
        # Bronze heat-stained perforated muzzle jacket
        wl.make_cyl(f"hb_shroud_{bi}", 0.062, 0.060, 0.22, 12,
                    loc=wpt(0.56, b_up, 0.0), rot_deg=cyl_rot,
                    mat=barrel_heat, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
        for sf_off in (0.51, 0.60):
            for pa in (0.0, math.pi / 3, 2 * math.pi / 3, math.pi, 4 * math.pi / 3, 5 * math.pi / 3):
                p_up = b_up + math.sin(pa) * 0.058
                p_rt = math.cos(pa) * 0.058
                wl.make_sphere(f"hb_perf_{bi}_{sf_off:.2f}_{pa:.1f}", 0.014,
                               loc=wpt(sf_off, p_up, p_rt), mat=undersuit,
                               bone="arm_R", col=col, parts=parts, segs=6, rings=5)
        # Muzzle flange & dark recessed bore
        wl.make_cyl(f"hb_muzzle_{bi}", 0.056, 0.054, 0.052, 12,
                    loc=wpt(0.695, b_up, 0.0), rot_deg=cyl_rot,
                    mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
        wl.make_cyl(f"hb_bore_{bi}", 0.033, 0.033, 0.026, 10,
                    loc=wpt(0.718, b_up, 0.0), rot_deg=cyl_rot,
                    mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.0)

    # -----------------------------------------------------------------------
    # Articulated Heavy Gravis Arms Gripping Rear Pistol Grip & Top Carry Handle
    # -----------------------------------------------------------------------
    grip_r = Vector(wpt(-0.02, -0.115, -0.025))
    elb_r = Vector((-0.56, -0.06, 1.14))
    wl.make_organic_limb("soren_arm_R", [
        tuple(Vector(body["sh_R"]) + Vector((-0.02, 0.0, -0.02))),
        tuple(elb_r),
        tuple(elb_r.lerp(grip_r, 0.55)),
        tuple(grip_r),
    ], [0.132, 0.118, 0.136, 0.118], armor, "arm_R", col, parts, segs=12, subsurf=1)
    wl.make_sphere("soren_elb_R", 0.118, loc=tuple(elb_r), mat=undersuit, bone="arm_R", col=col, parts=parts, segs=10, rings=7)
    # Indicator stud cluster on right forearm cuff (matching soren.png!)
    wl.make_sphere("soren_ind_red", 0.015, loc=tuple(elb_r.lerp(grip_r, 0.60) + Vector((-0.11, -0.03, 0.05))),
                   mat=wax_red, bone="arm_R", col=col, parts=parts, segs=6, rings=5)
    wl.make_sphere("soren_ind_brass", 0.015, loc=tuple(elb_r.lerp(grip_r, 0.65) + Vector((-0.11, -0.03, 0.03))),
                   mat=brass, bone="arm_R", col=col, parts=parts, segs=6, rings=5)
    make_oriented_gauntlet("hand_R", grip_r, fwd, z_up, -1.0,
                           armor, armor_dark, brass, gunmetal, "arm_R", col, parts)

    grip_l = Vector(wpt(0.19, 0.256, 0.015))
    elb_l = Vector((0.50, -0.22, 1.26))
    wl.make_organic_limb("soren_arm_L", [
        tuple(Vector(body["sh_L"]) + Vector((0.02, 0.0, -0.02))),
        tuple(elb_l),
        tuple(elb_l.lerp(grip_l, 0.55)),
        tuple(grip_l),
    ], [0.132, 0.118, 0.132, 0.114], armor, "arm_L", col, parts, segs=12, subsurf=1)
    wl.make_sphere("soren_elb_L", 0.118, loc=tuple(elb_l), mat=undersuit, bone="arm_L", col=col, parts=parts, segs=10, rings=7)
    make_oriented_gauntlet("hand_L", grip_l, fwd, z_up, 1.0,
                           armor, armor_dark, brass, gunmetal, "arm_L", col, parts)

    # -----------------------------------------------------------------------
    # Curved 16-Cartridge Brass Bullet Feed Belt (anchored cleanly to torso!)
    # -----------------------------------------------------------------------
    chute_entry = wpt(0.11, -0.225, -0.035)
    belt_curve = [
        (-0.275 * s, 0.30 * s, 1.48 * s),
        (-0.46, 0.24, 1.22),
        (-0.54, 0.04, 0.94),
        (-0.48, -0.26, 0.64),
        (-0.28, -0.44, 0.48),
        (-0.09, -0.48, 0.60),
        chute_entry,
    ]
    make_ammo_feed_belt(
        "soren_belt", belt_curve, count=16,
        brass_mat=ammo_brass, copper_mat=copper_tip, link_mat=gunmetal,
        bone="torso", col=col, parts=parts,
    )

    _, arm_obj = wl.join_rig_bake_and_export(
        unit_id="soren",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=pelvis_z,
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="heavy_gun",
        sh_x=sh_x,
        sh_z=sh_z,
        hip_x=hip_x,
    )

    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.15, radius=4.65, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.15, radius=4.65, size=512, samples=16)
    print("[BROTHER SOREN] BUILD COMPLETE.")


if __name__ == "__main__":
    build_soren()
