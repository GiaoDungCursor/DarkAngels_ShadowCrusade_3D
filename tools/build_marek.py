"""
Hero #3: Apothecary Brother Marek — Dark Angels Combat Medic
Portrait-faithful Blender 5.3 + Cycles RTX PBR build matching assets/sprites/units/marek.png.
Weathered Deathwing Bone-Sage Mk.X armor, dark frayed hood & shoulder mantle, emerald eye lenses,
dorsal Apothecary surgical servo-arm w/ glowing emerald gene-seed vial canister, backpack medical
canister, and coaxial Emerald-Coil Plasma/Reliquary Carbine!

Usage:
    blender --background --python tools/build_marek.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "marek.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_marek_turntable.png"


def _pitch_rot(x_axis, y_axis, z_axis, pitch_deg):
    a = math.radians(pitch_deg)
    ca, sa = math.cos(a), math.sin(a)
    yp = y_axis * ca + z_axis * sa
    zp = -y_axis * sa + z_axis * ca
    return wl.make_basis_rot_deg(x_axis, yp, zp)


def _make_pauldron_emblem(name, cx, cy, cz, side, emblem_mat, bone, col, parts):
    wl.make_bevel_box(f"{name}_sw", (0.022, 0.024, 0.165), loc=(cx, cy, cz - 0.01),
                      rot_deg=(0, 18 * side, 0), mat=emblem_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box(f"{name}_gd", (0.022, 0.075, 0.020), loc=(cx, cy, cz + 0.03),
                      rot_deg=(0, 18 * side, 0), mat=emblem_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
    for dy in (-1, 1):
        for i in range(3):
            wl.make_bevel_box(f"{name}_wg_{dy}_{i}", (0.018, 0.082 - i * 0.014, 0.020),
                              loc=(cx + side * 0.004, cy + dy * (0.062 - i * 0.008), cz + 0.022 - i * 0.026),
                              rot_deg=(dy * (20 - i * 8), 18 * side, 0),
                              mat=emblem_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)


def _make_aligned_gauntlet(name, palm_loc, box_rot, x_axis, y_axis, z_axis,
                           armor_mat, metal_mat, trim_mat, bone, col, parts, cradle=False):
    orig = Vector(palm_loc)

    def wpt(lx, ly, lz):
        return tuple(orig + x_axis * lx + y_axis * ly + z_axis * lz)

    wl.make_bevel_box(f"{name}_palm", (0.118, 0.112, 0.095), loc=wpt(0.0, 0.0, 0.0),
                      rot_deg=box_rot, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.018)
    wl.make_bevel_box(f"{name}_knuckle", (0.124, 0.042, 0.038),
                      loc=wpt(0.0, -0.045 if not cradle else 0.012, 0.030 if not cradle else -0.040),
                      rot_deg=box_rot, mat=trim_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)
    if cradle:
        for i, fy in enumerate((-0.042, -0.014, 0.014, 0.042)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.030, 0.024, 0.072),
                              loc=wpt(-0.042, fy, 0.042),
                              rot_deg=_pitch_rot(x_axis, y_axis, z_axis, -12.0),
                              mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
        wl.make_bevel_box(f"{name}_thumb", (0.032, 0.030, 0.068),
                          loc=wpt(0.056, -0.010, 0.036),
                          rot_deg=box_rot, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    else:
        for i, fz in enumerate((-0.034, -0.011, 0.011, 0.034)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.082, 0.036, 0.022),
                              loc=wpt(0.0, -0.036, fz),
                              rot_deg=box_rot, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"{name}_thumb", (0.034, 0.042, 0.068),
                          loc=wpt(0.054, -0.020, 0.028),
                          rot_deg=box_rot, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def build_marek():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("marek")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR grimdark Apothecary Deathwing Bone-Sage palette matching marek.png
    bone_sage = wl.make_procedural_ceramite(
        hooks, "marek_sage",
        base_col=(0.23, 0.22, 0.16, 1.0),
        grime_col=(0.045, 0.042, 0.028, 1.0),
        wear_col=(0.45, 0.44, 0.34, 1.0),
        rough_base=0.62, metallic=0.08, chip_scale=24.0,
    )
    sage_dark = wl.make_procedural_ceramite(
        hooks, "marek_sage_dark",
        base_col=(0.10, 0.10, 0.07, 1.0),
        grime_col=(0.022, 0.020, 0.014, 1.0),
        wear_col=(0.25, 0.25, 0.19, 1.0),
        rough_base=0.68, metallic=0.10,
    )
    antique_brass = wl.make_procedural_gold(
        hooks, "marek_brass",
        base_col=(0.50, 0.35, 0.11, 1.0),
        tarnish_col=(0.11, 0.072, 0.022, 1.0),
        rough_base=0.38,
    )
    dark_mantle = wl.make_procedural_cloth(
        hooks, "marek_mantle",
        base_col=(0.036, 0.040, 0.028, 1.0),
        fold_dark=(0.010, 0.011, 0.008, 1.0),
        hem_grime=(0.068, 0.055, 0.035, 1.0),
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "marek_gunmetal",
        base_col=(0.062, 0.066, 0.070, 1.0),
        dark_col=(0.014, 0.015, 0.016, 1.0),
        rough_base=0.44,
    )
    undersuit = wl.make_procedural_steel(
        hooks, "marek_undersuit",
        base_col=(0.024, 0.026, 0.028, 1.0),
        dark_col=(0.006, 0.007, 0.008, 1.0),
        rough_base=0.68,
    )
    leather = wl.make_procedural_leather(
        hooks, "marek_leather",
        base_col=(0.145, 0.068, 0.026, 1.0),
        dark_col=(0.040, 0.018, 0.007, 1.0),
    )
    emblem_bone = wl.make_procedural_ceramite(
        hooks, "marek_emblem_bone",
        base_col=(0.38, 0.36, 0.28, 1.0),
        grime_col=(0.10, 0.09, 0.065, 1.0),
        wear_col=(0.58, 0.56, 0.46, 1.0),
        rough_base=0.60, metallic=0.04,
    )
    wax_red = wl.make_procedural_ceramite(
        hooks, "marek_wax",
        base_col=(0.28, 0.024, 0.020, 1.0),
        grime_col=(0.08, 0.008, 0.006, 1.0),
        wear_col=(0.48, 0.09, 0.06, 1.0),
        rough_base=0.52, metallic=0.04,
    )
    parchment = wl.make_procedural_cloth(
        hooks, "marek_parchment",
        base_col=(0.44, 0.37, 0.24, 1.0),
        fold_dark=(0.15, 0.11, 0.055, 1.0),
        hem_grime=(0.22, 0.16, 0.09, 1.0),
    )
    emerald_glow = wl.make_procedural_emissive(
        hooks, "marek_emerald_glow",
        core_col=(0.06, 0.88, 0.28, 1.0),
        vein_col=(0.48, 1.0, 0.64, 1.0),
        strength=2.0,
    )
    pip_red = wl.make_procedural_emissive(
        hooks, "marek_pip_red",
        core_col=(0.88, 0.08, 0.05, 1.0),
        vein_col=(1.0, 0.36, 0.18, 1.0),
        strength=1.5,
    )

    # 1. Heroic Mk.X Space Marine Body w/ Hood, Tattered Mantle & Tabard
    body = wl.make_marine_base_body(
        "marek",
        armor_mat=bone_sage,
        dark_mat=sage_dark,
        trim_mat=antique_brass,
        under_mat=undersuit,
        metal_mat=gunmetal,
        leather_mat=leather,
        cloth_mat=dark_mantle,
        eye_mat=emerald_glow,
        col=col,
        parts=parts,
        scale_m=1.0,
        has_hood=True,
        has_cape=False,
        has_tabard=True,
        has_mantle=True,
        spiked_pauldrons=False,
        gravis=False,
    )

    sh_R = body["sh_R"]
    sh_L = body["sh_L"]
    pack_R = body["pack_R"]

    # Apothecary details: right belt medical pouches, chapter emblems & purity seal
    for px, py in ((-0.15, -0.20), (-0.26, -0.17)):
        wl.make_bevel_box(f"marek_rpouch_{px:.2f}", (0.095, 0.095, 0.128), loc=(px, py, 0.87),
                          rot_deg=(6, -12, 0), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.014)
        wl.make_bevel_box(f"marek_rpflap_{px:.2f}", (0.098, 0.042, 0.048), loc=(px, py - 0.036, 0.91),
                          rot_deg=(6, -12, 0), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.008)
        wl.make_sphere(f"marek_rpstud_{px:.2f}", 0.010, loc=(px, py - 0.056, 0.895),
                       mat=antique_brass, bone="pelvis", col=col, parts=parts, segs=6, rings=5)

    _make_pauldron_emblem("marek_emb_R", -0.702, 0.0, sh_R[2] + 0.03, -1.0, emblem_bone, "arm_R", col, parts)
    _make_pauldron_emblem("marek_emb_L", 0.702, 0.0, sh_L[2] + 0.03, 1.0, emblem_bone, "arm_L", col, parts)
    wl.make_purity_seal("marek_leg_seal", (0.35, -0.15, 0.62), (0, -18, 22), wax_red, parchment, "leg_L", col, parts, scale=0.72)

    # 2. Signature Apothecary Dorsal Surgical Servo-Arm over Right Shoulder + Backpack Medical Canister!
    # Anchored rigidly on torso bone
    wl.make_bevel_box("apoth_mount", (0.14, 0.16, 0.18), loc=(-0.20, 0.28, 1.56),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.016)
    wl.make_organic_limb("apoth_arm_lower", [
        (-0.20, 0.28, 1.58),
        (-0.32, 0.24, 1.78),
        (-0.38, 0.08, 1.96),
    ], [0.042, 0.036, 0.030], gunmetal, "torso", col, parts, segs=10)
    wl.make_sphere("apoth_joint_1", 0.052, loc=(-0.32, 0.24, 1.78), mat=antique_brass, bone="torso", col=col, parts=parts, segs=10, rings=7)
    wl.make_sphere("apoth_joint_2", 0.048, loc=(-0.38, 0.08, 1.96), mat=antique_brass, bone="torso", col=col, parts=parts, segs=10, rings=7)
    wl.make_organic_limb("apoth_arm_upper", [
        (-0.38, 0.08, 1.96),
        (-0.42, -0.14, 1.92),
        (-0.43, -0.22, 1.84),
    ], [0.030, 0.026, 0.024], gunmetal, "torso", col, parts, segs=10)
    wl.make_cable("apoth_hose", [
        (-0.18, 0.30, 1.52), (-0.36, 0.26, 1.78), (-0.42, 0.06, 1.94), (-0.43, -0.18, 1.88)
    ], radius=0.012, mat=undersuit, bone="torso", col=col, parts=parts, corrugated=True)

    # Apothecary Clamp + Glowing Emerald Gene-Seed Vial Canister!
    vial_loc = (-0.43, -0.22, 1.76)
    wl.make_bevel_box("apoth_clamp_bar", (0.11, 0.09, 0.032), loc=(vial_loc[0], vial_loc[1], vial_loc[2] + 0.088),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.005)
    wl.make_cyl("apoth_vial_cap_t", 0.044, 0.040, 0.034, 12, loc=(vial_loc[0], vial_loc[1], vial_loc[2] + 0.068),
                mat=antique_brass, bone="torso", col=col, parts=parts, bevel_w=0.004)
    wl.make_cyl("apoth_vial_core", 0.034, 0.034, 0.115, 12, loc=vial_loc,
                mat=emerald_glow, bone="torso", col=col, parts=parts, bevel_w=0.002)
    wl.make_cyl("apoth_vial_cap_b", 0.042, 0.036, 0.032, 12, loc=(vial_loc[0], vial_loc[1], vial_loc[2] - 0.068),
                mat=antique_brass, bone="torso", col=col, parts=parts, bevel_w=0.004)
    for cx in (-0.042, 0.042):
        wl.make_bevel_box(f"apoth_cage_{cx:.2f}", (0.014, 0.014, 0.135),
                          loc=(vial_loc[0] + cx, vial_loc[1], vial_loc[2]),
                          mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.002)

    # Small side medical canister mounted cleanly on left side of backpack!
    med_loc = (0.31, 0.31, 1.35)
    wl.make_bevel_box("apoth_med_bracket", (0.10, 0.10, 0.04), loc=(0.24, 0.31, 1.35),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.006)
    wl.make_cyl("apoth_med_glass", 0.044, 0.044, 0.18, 12, loc=med_loc,
                mat=emerald_glow, bone="torso", col=col, parts=parts, bevel_w=0.002)
    for mz in (-0.095, 0.0, 0.095):
        wl.make_cyl(f"apoth_med_ring_{mz:.2f}", 0.052, 0.052, 0.028 if mz == 0.0 else 0.034, 12,
                    loc=(med_loc[0], med_loc[1], med_loc[2] + mz),
                    mat=antique_brass, bone="torso", col=col, parts=parts, bevel_w=0.004)
    # Cross badge on backpack rear core
    wl.make_bevel_box("apoth_cross_v", (0.036, 0.026, 0.14), loc=(0.0, 0.495, 1.36),
                      mat=wax_red, bone="torso", col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box("apoth_cross_h", (0.14, 0.026, 0.036), loc=(0.0, 0.495, 1.36),
                      mat=wax_red, bone="torso", col=col, parts=parts, bevel_w=0.004)

    # 3. Coaxial Emerald-Coil Plasma/Reliquary Carbine (aim_yaw_deg = 16.0)
    aim_yaw_deg = 16.0
    aim_yaw = math.radians(aim_yaw_deg)
    gun_fwd = (math.sin(aim_yaw), -math.cos(aim_yaw), -0.02)
    _, x_axis, fwd_vec, z_up, box_rot, cyl_rot, pt_fn = wl.make_weapon_frame((0.02, -0.46, 1.15), gun_fwd)

    wl.make_bevel_box("mc_recv_main", (0.125, 0.30, 0.175), loc=pt_fn(-0.02, 0.01, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.018)
    wl.make_bevel_box("mc_recv_back", (0.118, 0.10, 0.138), loc=pt_fn(-0.15, 0.02, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.016)
    wl.make_bevel_box("mc_reliquary_trim", (0.020, 0.12, 0.092), loc=pt_fn(-0.04, 0.01, -0.064),
                      rot_deg=box_rot, mat=antique_brass, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box("mc_top_rail", (0.068, 0.28, 0.056), loc=pt_fn(-0.01, 0.12, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.010, taper_top=(0.88, 0.85))
    for ri in range(6):
        wl.make_bevel_box(f"mc_rail_t_{ri}", (0.056, 0.022, 0.018),
                          loc=pt_fn(-0.10 + ri * 0.036, 0.152, 0.0),
                          rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.002)
    wl.make_cyl("mc_side_drum", 0.058, 0.058, 0.145, 12, loc=pt_fn(0.05, 0.015, 0.0),
                rot_deg=wl.make_basis_rot_deg(z_up, fwd_vec, x_axis),
                mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.006)

    grip_rot = _pitch_rot(x_axis, -fwd_vec, z_up, 20.0)
    wl.make_bevel_box("mc_grip", (0.050, 0.078, 0.155), loc=pt_fn(-0.14, -0.095, 0.0),
                      rot_deg=grip_rot, mat=sage_dark, bone="arm_R", col=col, parts=parts, bevel_w=0.009)
    wl.make_bevel_box("mc_triggerguard", (0.032, 0.070, 0.022), loc=pt_fn(-0.07, -0.095, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    wl.make_cyl("mc_feed_drum", 0.046, 0.042, 0.12, 10, loc=pt_fn(0.06, -0.105, 0.0),
                rot_deg=_pitch_rot(x_axis, -fwd_vec, z_up, -12.0),
                mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    port_pos = pt_fn(-0.03, -0.125, -0.025)
    wl.make_cyl("mc_cable_port", 0.040, 0.034, 0.10, 10, loc=port_pos,
                rot_deg=_pitch_rot(x_axis, -fwd_vec, z_up, 28.0),
                mat=antique_brass, bone="arm_R", col=col, parts=parts, bevel_w=0.005)

    wl.make_bevel_box("mc_barrel_body", (0.112, 0.44, 0.115), loc=pt_fn(0.30, -0.015, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("mc_foregrip", (0.096, 0.24, 0.066), loc=pt_fn(0.24, -0.075, 0.0),
                      rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.009)
    for fi in range(6):
        wl.make_bevel_box(f"mc_frib_{fi}", (0.106, 0.018, 0.038),
                          loc=pt_fn(0.145 + fi * 0.034, -0.062, 0.0),
                          rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.003)

    # Bright Emerald Ribbed Coil Chamber (8 glowing emerald coil ribs!)
    wl.make_cyl("mc_coil_core", 0.044, 0.044, 0.28, 12, loc=pt_fn(0.30, 0.048, 0.0),
                rot_deg=cyl_rot, mat=emerald_glow, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    for ci in range(8):
        s = 0.175 + ci * 0.035
        wl.make_cyl(f"mc_coil_rib_{ci}", 0.056, 0.056, 0.020, 14, loc=pt_fn(s, 0.048, 0.0),
                    rot_deg=cyl_rot, mat=emerald_glow, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    for sz in (-0.058, 0.058):
        wl.make_bevel_box(f"mc_rail_side_{sz:.2f}", (0.020, 0.30, 0.032),
                          loc=pt_fn(0.30, 0.026, sz), rot_deg=box_rot,
                          mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.003)

    wl.make_bevel_box("mc_front_shroud", (0.118, 0.145, 0.155), loc=pt_fn(0.51, 0.008, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.016, taper_top=(0.88, 0.90))
    for vi in range(3):
        for side_s in (-0.062, 0.062):
            wl.make_bevel_box(f"mc_vent_{vi}_{side_s:.2f}", (0.014, 0.016, 0.068),
                              loc=pt_fn(0.475 + vi * 0.028, 0.015, side_s),
                              rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.002)
    wl.make_cyl("mc_muzzle", 0.044, 0.040, 0.085, 12, loc=pt_fn(0.60, 0.005, 0.0),
                rot_deg=cyl_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
    wl.make_cyl("mc_bore", 0.026, 0.026, 0.036, 10, loc=pt_fn(0.632, 0.005, 0.0),
                rot_deg=cyl_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.0)
    wl.make_bevel_box("mc_fsight", (0.024, 0.036, 0.046), loc=pt_fn(0.46, 0.098, 0.0),
                      rot_deg=box_rot, mat=antique_brass, bone="arm_R", col=col, parts=parts, bevel_w=0.004)

    # Corrugated feed hose looping cleanly from backpack into receiver intake
    wl.make_cable("mc_feed_hose", [
        pack_R,
        (-0.37, 0.14, 0.98),
        (-0.34, -0.14, 0.78),
        (-0.18, -0.32, 0.80),
        port_pos,
    ], radius=0.024, mat=gunmetal, bone="arm_R", col=col, parts=parts, corrugated=True)

    # 4. Seamless Right & Left Arms locked to Shoulders & Weapon Grips!
    hand_r_loc = pt_fn(-0.14, -0.095, 0.0)
    elbow_r_loc = (-0.48, -0.08, 1.09)
    wl.make_organic_limb("marek_uarm_R", [sh_R, (-0.46, -0.04, 1.24), elbow_r_loc],
                         [0.118, 0.110, 0.102], sage_dark, "arm_R", col, parts, segs=12)
    wl.make_sphere("marek_elbow_R", 0.100, loc=elbow_r_loc, mat=undersuit, bone="arm_R", col=col, parts=parts)
    wl.make_organic_limb("marek_farm_R", [elbow_r_loc, (-0.28, -0.22, 1.06), hand_r_loc],
                         [0.100, 0.112, 0.096], bone_sage, "arm_R", col, parts, segs=12)
    wl.make_sphere("marek_pip_g", 0.013, loc=(-0.30, -0.30, 1.09), mat=emerald_glow, bone="arm_R", col=col, parts=parts, segs=6, rings=5)
    wl.make_sphere("marek_pip_r", 0.013, loc=(-0.25, -0.32, 1.08), mat=pip_red, bone="arm_R", col=col, parts=parts, segs=6, rings=5)
    _make_aligned_gauntlet("marek_hand_R", hand_r_loc, box_rot, x_axis, -fwd_vec, z_up,
                           bone_sage, gunmetal, antique_brass, "arm_R", col, parts, cradle=False)

    hand_l_loc = pt_fn(0.24, -0.118, 0.0)
    elbow_l_loc = (0.44, -0.28, 1.09)
    wl.make_organic_limb("marek_uarm_L", [sh_L, (0.45, -0.14, 1.24), elbow_l_loc],
                         [0.118, 0.110, 0.102], sage_dark, "arm_L", col, parts, segs=12)
    wl.make_sphere("marek_elbow_L", 0.100, loc=elbow_l_loc, mat=undersuit, bone="arm_L", col=col, parts=parts)
    wl.make_organic_limb("marek_farm_L", [elbow_l_loc, (0.26, -0.49, 1.06), hand_l_loc],
                         [0.100, 0.110, 0.094], bone_sage, "arm_L", col, parts, segs=12)
    _make_aligned_gauntlet("marek_hand_L", hand_l_loc, box_rot, x_axis, -fwd_vec, z_up,
                           bone_sage, gunmetal, antique_brass, "arm_L", col, parts, cradle=True)

    # 5. Bake 1536x1536 Cycles RTX PBR -> Rig -> Export GLB + Turntable
    wl.join_rig_bake_and_export(
        "marek",
        parts,
        col,
        hooks,
        pelvis_z=body["pelvis_z"],
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="two_handed_rifle",
        sh_x=body["sh_x"],
        sh_z=body["sh_z"],
        hip_x=body["hip_x"],
    )

    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.15, radius=4.10, size=640, samples=26)
    print("[MAREK] BUILD COMPLETE.")


if __name__ == "__main__":
    build_marek()
