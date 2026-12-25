"""
Heretic Astartes (Crimson Traitor Mk.X w/ Molten-Orange Corrupted Plasma Rifle)
Portrait-faithful Blender 5.3 + Cycles RTX PBR build matching assets/sprites/units/heretic_astartes.png.

Usage:
    blender --background --python tools/build_heretic_astartes.py
"""

import math
import os
import sys
import bpy
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_warhammer_lib as wl

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "heretic_astartes.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_heretic_astartes_turntable.png"


def make_gauntlet_aligned(name, loc, x_right, fwd, z_up, armor_mat, metal_mat, gold_mat,
                          bone, col, parts, mode="pistol_R"):
    """
    Grip-aligned armored Space Marine gauntlet built directly inside the weapon's orthonormal frame.
      - mode='pistol_R': right hand gripping vertical pistol grip (palm rear/right, fingers wrap forward).
      - mode='foregrip_L': left hand cradling under plasma shroud (palm below, fingers curl up far side).
    """
    orig = Vector(loc)
    xr = Vector(x_right).normalized()
    fw = Vector(fwd).normalized()
    zu = Vector(z_up).normalized()

    if mode == "pistol_R":
        # Local X = outward right (-xr), Local Y = backward (-fw), Local Z = up (zu)
        rot_deg = wl.make_basis_rot_deg(xr, -fw, zu)

        def wpt(lx, ly, lz):
            return tuple(orig + xr * lx + (-fw) * ly + zu * lz)

        wl.make_bevel_box(f"{name}_palm", (0.125, 0.115, 0.110), loc=wpt(-0.025, 0.028, 0.0),
                          rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.018)
        wl.make_bevel_box(f"{name}_knuckle", (0.042, 0.042, 0.115), loc=wpt(-0.072, -0.020, 0.005),
                          rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)
        for i, fz in enumerate((-0.039, -0.013, 0.013, 0.039)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.088, 0.038, 0.024), loc=wpt(-0.010, -0.038, fz),
                              rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"{name}_thumb", (0.040, 0.068, 0.034), loc=wpt(0.040, -0.018, 0.036),
                          rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    else:
        # Foregrip cradle from below-left: fingers wrap up along weapon's right side (-xr)
        rot_deg = wl.make_basis_rot_deg(xr, -fw, zu)

        def wpt(lx, ly, lz):
            return tuple(orig + xr * lx + (-fw) * ly + zu * lz)

        wl.make_bevel_box(f"{name}_palm", (0.145, 0.115, 0.064), loc=wpt(0.010, 0.0, -0.032),
                          rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.016)
        wl.make_bevel_box(f"{name}_knuckle", (0.044, 0.118, 0.038), loc=wpt(-0.068, 0.0, -0.020),
                          rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
        for i, fy in enumerate((-0.039, -0.013, 0.013, 0.039)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.030, 0.024, 0.092), loc=wpt(-0.092, fy, 0.024),
                              rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"{name}_thumb", (0.032, 0.042, 0.076), loc=wpt(0.068, 0.010, 0.016),
                          rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def make_pauldron_winged_sword(name, loc, side, mat, bone, col, parts):
    """Subtle weathered bone-silver winged sword emblem seated flush on outer pauldron dome."""
    cx, cy, cz = loc
    wl.make_bevel_box(f"{name}_sw", (0.022, 0.022, 0.175), loc=(cx, cy, cz),
                      rot_deg=(0, 20 * side, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box(f"{name}_gd", (0.022, 0.082, 0.018), loc=(cx, cy, cz + 0.032),
                      rot_deg=(0, 20 * side, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
    for dy in (-1.0, 1.0):
        for i in range(3):
            wl.make_bevel_box(f"{name}_w_{dy:.0f}_{i}", (0.020, 0.086 - i * 0.016, 0.018),
                              loc=(cx + side * 0.004, cy + dy * (0.062 - i * 0.008), cz + 0.022 - i * 0.026),
                              rot_deg=(dy * (20 - i * 10), 20 * side, 0),
                              mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.003)


def build_heretic_astartes():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("heretic_astartes")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR grimdark weathered crimson-burgundy traitor Mk.X palette (heretic_astartes.png)
    crimson_armor = wl.make_procedural_ceramite(
        hooks, "ha_crimson",
        base_col=(0.155, 0.022, 0.026, 1.0),
        grime_col=(0.042, 0.018, 0.014, 1.0),
        wear_col=(0.34, 0.24, 0.17, 1.0),
        rough_base=0.58, metallic=0.14, chip_scale=22.0
    )
    dark_burgundy = wl.make_procedural_ceramite(
        hooks, "ha_burgundy_dark",
        base_col=(0.055, 0.008, 0.010, 1.0),
        grime_col=(0.018, 0.005, 0.006, 1.0),
        wear_col=(0.22, 0.14, 0.11, 1.0),
        rough_base=0.68, metallic=0.16, chip_scale=20.0
    )
    antique_gold = wl.make_procedural_gold(
        hooks, "ha_antique_gold",
        base_col=(0.50, 0.36, 0.14, 1.0),
        tarnish_col=(0.12, 0.08, 0.03, 1.0), rough_base=0.42
    )
    charcoal_cloth = wl.make_procedural_cloth(
        hooks, "ha_charcoal_cloth",
        base_col=(0.055, 0.058, 0.048, 1.0),
        fold_dark=(0.014, 0.016, 0.013, 1.0),
        hem_grime=(0.105, 0.086, 0.058, 1.0)
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "ha_gunmetal",
        base_col=(0.092, 0.098, 0.110, 1.0),
        dark_col=(0.018, 0.020, 0.024, 1.0), rough_base=0.44
    )
    undersuit = wl.make_procedural_steel(
        hooks, "ha_undersuit",
        base_col=(0.026, 0.028, 0.032, 1.0),
        dark_col=(0.007, 0.007, 0.009, 1.0), rough_base=0.68
    )
    leather = wl.make_procedural_leather(
        hooks, "ha_leather",
        base_col=(0.16, 0.082, 0.034, 1.0),
        dark_col=(0.045, 0.020, 0.008, 1.0)
    )
    emblem_bone = wl.make_procedural_ceramite(
        hooks, "ha_emblem",
        base_col=(0.34, 0.32, 0.27, 1.0),
        grime_col=(0.09, 0.08, 0.06, 1.0),
        wear_col=(0.50, 0.48, 0.42, 1.0), rough_base=0.62, metallic=0.10
    )
    eye_orange = wl.make_procedural_emissive(
        hooks, "ha_eye_orange",
        core_col=(1.0, 0.16, 0.04, 1.0),
        vein_col=(1.0, 0.50, 0.12, 1.0), strength=2.2
    )
    plasma_orange = wl.make_procedural_emissive(
        hooks, "ha_plasma_coil",
        core_col=(1.0, 0.18, 0.02, 1.0),
        vein_col=(1.0, 0.62, 0.10, 1.0), strength=2.35
    )

    # 1. Base Mk.X Traitor Space Marine Body w/ Hood, Tattered Mantle, Tabard & Spiked Pauldrons
    body = wl.make_marine_base_body(
        "ha", crimson_armor, dark_burgundy, antique_gold, undersuit, gunmetal,
        leather, charcoal_cloth, eye_orange, col, parts,
        scale_m=1.0, has_hood=True, has_cape=False, has_tabard=True,
        has_mantle=True, spiked_pauldrons=True, gravis=False
    )

    # Extra belt ammo pouches on right hip + subtle scratched chapter emblems on pauldrons
    for px in (-0.30, -0.17):
        wl.make_bevel_box(f"ha_rpouch_{px:.2f}", (0.10, 0.095, 0.13), loc=(px, -0.185, 0.89),
                          rot_deg=(4, 0, -14), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.012)
    make_pauldron_winged_sword("ha_emb_R", (-body["sh_x"] - 0.285, 0.0, body["sh_z"] + 0.03), -1.0, emblem_bone, "arm_R", col, parts)
    make_pauldron_winged_sword("ha_emb_L", (body["sh_x"] + 0.285, 0.0, body["sh_z"] + 0.03), 1.0, emblem_bone, "arm_L", col, parts)

    # 2. Coaxial Two-Handed Molten-Orange Corrupted Plasma Rifle (aim_yaw_deg=+16 matching torso yaw -16!)
    aim_yaw_deg = 16.0
    aim_rad = math.radians(aim_yaw_deg)
    fwd_dir = (math.sin(aim_rad), -math.cos(aim_rad), -0.04)
    wf_orig, x_right, fwd, z_up, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=(-0.10, -0.40, 1.16), forward_dir=fwd_dir
    )

    # Main riveted receiver chassis (weapon parts rigid on "arm_R")
    wl.make_bevel_box("ha_pr_recv", (0.135, 0.36, 0.185), loc=pt(0.08, 0.02, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.020)
    wl.make_bevel_box("ha_pr_rear", (0.115, 0.10, 0.155), loc=pt(-0.08, 0.01, 0.0),
                      rot_deg=box_rot, mat=dark_burgundy, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    # Top notched carry rail + front iron sight post
    wl.make_bevel_box("ha_pr_rail", (0.068, 0.32, 0.042), loc=pt(0.09, 0.135, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    for ri in range(6):
        wl.make_bevel_box(f"ha_pr_notch_{ri}", (0.078, 0.024, 0.018), loc=pt(-0.03 + ri * 0.048, 0.158, 0.0),
                          rot_deg=box_rot, mat=antique_gold, bone="arm_R", col=col, parts=parts, bevel_w=0.002)
    # Rotary side drum cylinder right behind plasma coil (right-handed orthonormal basis mapping +Z -> x_right!)
    side_cyl_rot = wl.make_basis_rot_deg(z_up, fwd, x_right)
    wl.make_cyl("ha_pr_drum", 0.072, 0.072, 0.165, 14, loc=pt(0.11, 0.03, 0.0),
                rot_deg=side_cyl_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_cyl("ha_pr_drum_cap", 0.052, 0.048, 0.180, 10, loc=pt(0.11, 0.03, 0.0),
                rot_deg=side_cyl_rot, mat=antique_gold, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    # Angled receiver grip + ventral power canister sockets
    wl.make_bevel_box("ha_pr_grip", (0.056, 0.072, 0.155), loc=pt(-0.02, -0.10, 0.0),
                      rot_deg=box_rot, mat=dark_burgundy, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    for s_can, tilt_up in ((0.09, -0.13), (0.16, -0.12)):
        wl.make_cyl(f"ha_pr_can_{s_can:.2f}", 0.042, 0.038, 0.095, 10, loc=pt(s_can, tilt_up, -0.015),
                    rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
    # Small side bronze rivets
    for rs in (-0.068, 0.068):
        for sf in (0.0, 0.18):
            wl.make_sphere(f"ha_pr_riv_{rs:.2f}_{sf:.2f}", 0.012, loc=pt(sf, 0.06, rs),
                           mat=antique_gold, bone="arm_R", col=col, parts=parts, segs=6, rings=5)

    # Front Plasma Coil Shroud + Molten-Orange Glowing Ribbed Coils!
    wl.make_bevel_box("ha_pr_shroud", (0.145, 0.38, 0.110), loc=pt(0.41, -0.025, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("ha_pr_underrail", (0.090, 0.34, 0.042), loc=pt(0.40, -0.090, 0.0),
                      rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    for i in range(6):
        wl.make_bevel_box(f"ha_pr_heat_{i}", (0.156, 0.020, 0.056), loc=pt(0.27 + i * 0.046, -0.035, 0.0),
                          rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    # Molten-orange plasma core + 11 gleaming raised plasma ribs!
    wl.make_bevel_box("ha_pr_coil_core", (0.104, 0.31, 0.072), loc=pt(0.41, 0.048, 0.0),
                      rot_deg=box_rot, mat=plasma_orange, bone="arm_R", col=col, parts=parts, bevel_w=0.012)
    for i in range(11):
        sf = 0.27 + i * 0.028
        wl.make_cyl(f"ha_pr_rib_{i}", 0.056, 0.056, 0.019, 12, loc=pt(sf, 0.054, 0.0),
                    rot_deg=cyl_rot, mat=plasma_orange, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    # Armored front collar + recessed muzzle bore + front sight blade
    wl.make_bevel_box("ha_pr_muzzle_blk", (0.135, 0.10, 0.135), loc=pt(0.60, 0.012, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.012)
    wl.make_bevel_box("ha_pr_fsight", (0.028, 0.032, 0.048), loc=pt(0.58, 0.095, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    wl.make_cyl("ha_pr_barrel", 0.044, 0.044, 0.085, 12, loc=pt(0.66, 0.012, 0.0),
                rot_deg=cyl_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
    wl.make_cyl("ha_pr_bore", 0.028, 0.028, 0.035, 10, loc=pt(0.695, 0.012, 0.0),
                rot_deg=cyl_rot, mat=plasma_orange, bone="arm_R", col=col, parts=parts, bevel_w=0.0)

    # Corrupted ribbed power cable looping cleanly from pack_R under right hip into ventral receiver socket (on "torso")
    wl.make_cable("ha_power_cable", [
        body["pack_R"],
        (-0.45, 0.16, 0.90),
        (-0.41, -0.22, 0.78),
        (-0.22, -0.44, 0.87),
        pt(0.09, -0.175, -0.015),
    ], radius=0.023, mat=gunmetal, bone="torso", col=col, parts=parts, corrugated=True)

    # 3. Seamless Arms Connected From sh_R / sh_L Directly Into Grip-Aligned Gauntlets!
    def _cuff_rot(p_start, p_end):
        tang = (Vector(p_end) - Vector(p_start)).normalized()
        up_h = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        cx = tang.cross(up_h).normalized()
        cy = tang.cross(cx).normalized()
        return wl.make_basis_rot_deg(cx, cy, tang)

    grip_r = pt(-0.02, -0.10, 0.0)
    el_r = (-0.42, -0.16, 1.13)
    wl.make_organic_limb("ha_arm_R_chain", [body["sh_R"], el_r, grip_r],
                         [0.118, 0.108, 0.102], crimson_armor, "arm_R", col, parts, segs=12, subsurf=1)
    wl.make_sphere("ha_elbow_R", 0.102, loc=el_r, mat=undersuit, bone="arm_R", col=col, parts=parts, segs=10, rings=7)
    wl.make_cyl("ha_cuff_R", 0.108, 0.112, 0.042, 12,
                loc=tuple(Vector(el_r).lerp(Vector(grip_r), 0.78)),
                rot_deg=_cuff_rot(el_r, grip_r),
                mat=antique_gold, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    make_gauntlet_aligned("ha_hand_R", grip_r, x_right, fwd, z_up,
                          crimson_armor, gunmetal, antique_gold, "arm_R", col, parts, mode="pistol_R")

    grip_l = pt(0.24, -0.095, 0.02)
    el_l = (0.35, -0.30, 1.13)
    wl.make_organic_limb("ha_arm_L_chain", [body["sh_L"], el_l, grip_l],
                         [0.118, 0.108, 0.100], crimson_armor, "arm_L", col, parts, segs=12, subsurf=1)
    wl.make_sphere("ha_elbow_L", 0.102, loc=el_l, mat=undersuit, bone="arm_L", col=col, parts=parts, segs=10, rings=7)
    wl.make_cyl("ha_cuff_L", 0.106, 0.110, 0.042, 12,
                loc=tuple(Vector(el_l).lerp(Vector(grip_l), 0.78)),
                rot_deg=_cuff_rot(el_l, grip_l),
                mat=antique_gold, bone="arm_L", col=col, parts=parts, bevel_w=0.006)
    make_gauntlet_aligned("ha_hand_L", grip_l, x_right, fwd, z_up,
                          crimson_armor, gunmetal, antique_gold, "arm_L", col, parts, mode="foregrip_L")

    wl.join_rig_bake_and_export(
        unit_id="heretic_astartes",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=body["pelvis_z"],
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="two_handed_rifle",
        sh_x=body["sh_x"],
        sh_z=body["sh_z"],
        hip_x=body["hip_x"],
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.08, radius=3.95, size=640, samples=24)
    print("[HERETIC ASTARTES] BUILD COMPLETE.")


if __name__ == "__main__":
    build_heretic_astartes()
