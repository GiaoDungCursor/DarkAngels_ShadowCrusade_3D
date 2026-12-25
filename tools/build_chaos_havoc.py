"""
Chaos Havoc (Heavy Crimson-Burgundy & Gold Traitor w/ Twin-Barrel Heavy Autocannon/Lascannon)
Portrait-faithful Blender 5.3 + Cycles RTX PBR build matching assets/sprites/units/chaos_havoc.png.

Usage:
    blender --background --python tools/build_chaos_havoc.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "chaos_havoc.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_chaos_havoc_turntable.png"


def make_havoc_gauntlet(name, loc, x_right, fwd, z_up, armor_mat, metal_mat, gold_mat,
                        bone, col, parts, mode="pistol_R"):
    """Grip-aligned armored gauntlet for Heavy Weapon rear pistol grip or top carry handle."""
    orig = Vector(loc)
    xr = Vector(x_right).normalized()
    fw = Vector(fwd).normalized()
    zu = Vector(z_up).normalized()
    rot_deg = wl.make_basis_rot_deg(xr, -fw, zu)

    def wpt(lx, ly, lz):
        return tuple(orig + xr * lx + (-fw) * ly + zu * lz)

    if mode == "pistol_R":
        wl.make_bevel_box(f"{name}_palm", (0.132, 0.122, 0.118), loc=wpt(-0.028, 0.030, 0.0),
                          rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.018)
        wl.make_bevel_box(f"{name}_knuckle", (0.044, 0.044, 0.122), loc=wpt(-0.076, -0.022, 0.005),
                          rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)
        for i, fz in enumerate((-0.042, -0.014, 0.014, 0.042)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.094, 0.040, 0.026), loc=wpt(-0.010, -0.040, fz),
                              rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"{name}_thumb", (0.042, 0.072, 0.036), loc=wpt(0.042, -0.020, 0.038),
                          rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    else:
        # Left hand grasping TOP carry handle bar (palm rests on top, fingers curl down far side -xr)
        wl.make_bevel_box(f"{name}_palm", (0.132, 0.132, 0.068), loc=wpt(0.0, 0.0, 0.036),
                          rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.016)
        wl.make_bevel_box(f"{name}_knuckle", (0.044, 0.136, 0.040), loc=wpt(-0.044, 0.0, 0.026),
                          rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
        for i, fy in enumerate((-0.044, -0.015, 0.015, 0.044)):
            wl.make_bevel_box(f"{name}_fg{i}", (0.030, 0.026, 0.094), loc=wpt(-0.044, fy, -0.018),
                              rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"{name}_thumb", (0.032, 0.044, 0.076), loc=wpt(0.044, 0.010, -0.010),
                          rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)


def make_ammo_feed_belt(name, ctrl_pts, num_links, brass_mat, steel_mat, copper_mat, bone, col, parts):
    """Curved linked brass cartridge feed belt anchored cleanly on torso (16 individual cartridges)."""
    pts = [Vector(p) for p in ctrl_pts]

    def sample_curve(t):
        # Smooth cubic-ish piecewise Catmull-like blend using Bernstein polynomial for 4 or 5 pts
        n = len(pts) - 1
        acc = Vector((0.0, 0.0, 0.0))
        for i, p in enumerate(pts):
            coeff = math.comb(n, i) * ((1.0 - t) ** (n - i)) * (t ** i)
            acc += p * coeff
        return acc

    for i in range(num_links):
        t = i / max(1, num_links - 1)
        pos = sample_curve(t)
        p_prev = sample_curve(max(0.0, t - 0.03))
        p_next = sample_curve(min(1.0, t + 0.03))
        tang = (p_next - p_prev).normalized()
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.90 else Vector((0.0, 1.0, 0.0))
        # Bullet axis perpendicular to feed curve and mostly horizontal outward!
        cart_z = tang.cross(up_ref).normalized()
        cart_y = cart_z.cross(tang).normalized()
        rot_deg = wl.make_basis_rot_deg(tang, cart_y, cart_z)
        # Black/steel belt link clip
        wl.make_bevel_box(f"{name}_lnk_{i}", (0.044, 0.044, 0.072), loc=tuple(pos),
                          rot_deg=rot_deg, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
        # Brass cartridge casing
        wl.make_cyl(f"{name}_cas_{i}", 0.024, 0.022, 0.105, 8, loc=tuple(pos - cart_z * 0.008),
                    rot_deg=rot_deg, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
        # Copper-bronze warhead tip pointing outward
        wl.make_cyl(f"{name}_tip_{i}", 0.021, 0.005, 0.046, 8, loc=tuple(pos + cart_z * 0.062),
                    rot_deg=rot_deg, mat=copper_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def make_pauldron_badge(name, loc, side, mat, bone, col, parts):
    cx, cy, cz = loc
    wl.make_bevel_box(f"{name}_sw", (0.024, 0.024, 0.18), loc=(cx, cy, cz),
                      rot_deg=(0, 20 * side, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    for dy in (-1.0, 1.0):
        for i in range(3):
            wl.make_bevel_box(f"{name}_w_{dy:.0f}_{i}", (0.022, 0.092 - i * 0.016, 0.020),
                              loc=(cx + side * 0.004, cy + dy * (0.065 - i * 0.008), cz + 0.026 - i * 0.028),
                              rot_deg=(dy * (20 - i * 10), 20 * side, 0),
                              mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.003)


def build_chaos_havoc():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("chaos_havoc")
    parts = []
    hooks = wl.MaterialHooks()
    S = 1.06

    # TRUE LINEAR grimdark Chaos Havoc crimson-burgundy & burnished gold (chaos_havoc.png)
    crimson_armor = wl.make_procedural_ceramite(
        hooks, "ch_crimson",
        base_col=(0.150, 0.020, 0.024, 1.0),
        grime_col=(0.042, 0.018, 0.012, 1.0),
        wear_col=(0.36, 0.25, 0.16, 1.0),
        rough_base=0.56, metallic=0.14, chip_scale=22.0
    )
    dark_burgundy = wl.make_procedural_ceramite(
        hooks, "ch_burgundy_dark",
        base_col=(0.052, 0.008, 0.010, 1.0),
        grime_col=(0.016, 0.004, 0.005, 1.0),
        wear_col=(0.22, 0.14, 0.10, 1.0),
        rough_base=0.66, metallic=0.16
    )
    burnished_gold = wl.make_procedural_gold(
        hooks, "ch_gold",
        base_col=(0.60, 0.38, 0.085, 1.0),
        tarnish_col=(0.14, 0.08, 0.018, 1.0), rough_base=0.35
    )
    brass_ammo = wl.make_procedural_gold(
        hooks, "ch_brass",
        base_col=(0.56, 0.39, 0.11, 1.0),
        tarnish_col=(0.12, 0.08, 0.02, 1.0), rough_base=0.30
    )
    copper_tip = wl.make_procedural_gold(
        hooks, "ch_copper",
        base_col=(0.44, 0.19, 0.075, 1.0),
        tarnish_col=(0.10, 0.04, 0.015, 1.0), rough_base=0.34
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "ch_gunmetal",
        base_col=(0.088, 0.092, 0.102, 1.0),
        dark_col=(0.018, 0.019, 0.022, 1.0), rough_base=0.45
    )
    barrel_bronze = wl.make_procedural_steel(
        hooks, "ch_barrel_bronze",
        base_col=(0.18, 0.11, 0.068, 1.0),
        dark_col=(0.045, 0.025, 0.014, 1.0), rough_base=0.42
    )
    undersuit = wl.make_procedural_steel(
        hooks, "ch_undersuit",
        base_col=(0.025, 0.026, 0.030, 1.0),
        dark_col=(0.007, 0.007, 0.009, 1.0), rough_base=0.68
    )
    leather = wl.make_procedural_leather(
        hooks, "ch_leather",
        base_col=(0.14, 0.062, 0.026, 1.0),
        dark_col=(0.04, 0.016, 0.008, 1.0)
    )
    cloth_dummy = wl.make_procedural_cloth(
        hooks, "ch_parchment",
        base_col=(0.40, 0.32, 0.20, 1.0),
        fold_dark=(0.14, 0.10, 0.05, 1.0),
        hem_grime=(0.20, 0.14, 0.08, 1.0)
    )
    wax_red = wl.make_procedural_ceramite(
        hooks, "ch_wax_red",
        base_col=(0.28, 0.022, 0.020, 1.0),
        grime_col=(0.08, 0.008, 0.006, 1.0),
        wear_col=(0.46, 0.08, 0.06, 1.0), rough_base=0.52, metallic=0.04
    )
    emblem_bone = wl.make_procedural_ceramite(
        hooks, "ch_emblem",
        base_col=(0.38, 0.35, 0.29, 1.0),
        grime_col=(0.10, 0.09, 0.07, 1.0),
        wear_col=(0.56, 0.52, 0.44, 1.0), rough_base=0.60, metallic=0.10
    )
    eye_red = wl.make_procedural_emissive(
        hooks, "ch_eye_red",
        core_col=(1.0, 0.08, 0.04, 1.0),
        vein_col=(1.0, 0.38, 0.12, 1.0), strength=2.2
    )
    muzzle_glow = wl.make_procedural_emissive(
        hooks, "ch_muzzle_glow",
        core_col=(0.98, 0.18, 0.36, 1.0),
        vein_col=(1.0, 0.56, 0.12, 1.0), strength=2.25
    )

    # 1. Heavy Gravis Crimson-Burgundy & Gold Body (bare crested traitor helmet!)
    body = wl.make_marine_base_body(
        "ch", crimson_armor, dark_burgundy, burnished_gold, undersuit, gunmetal,
        leather, cloth_dummy, eye_red, col, parts,
        scale_m=S, has_hood=False, has_cape=False, has_tabard=False,
        has_mantle=False, spiked_pauldrons=True, gravis=True
    )

    # Tall Dorsal Twin Ammo-Hopper Pack atop Power Backpack (matching chaos_havoc.png!)
    for sx in (-0.115 * S, 0.115 * S):
        wl.make_bevel_box(f"ch_hopper_{sx:.2f}", (0.21 * S, 0.28 * S, 0.28 * S),
                          loc=(sx, 0.34 * S, 1.72 * S), rot_deg=(-8, 0, 0),
                          mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.022)
        wl.make_bevel_box(f"ch_hband_{sx:.2f}", (0.22 * S, 0.05 * S, 0.29 * S),
                          loc=(sx, 0.34 * S, 1.72 * S), rot_deg=(-8, 0, 0),
                          mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.008)
        wl.make_sphere(f"ch_hriv_{sx:.2f}", 0.018 * S, loc=(sx, 0.48 * S, 1.76 * S),
                       mat=burnished_gold, bone="torso", col=col, parts=parts, segs=6, rings=5)
    # Right ammo feed exit chute on lower pack
    wl.make_bevel_box("ch_pack_chute", (0.14 * S, 0.16 * S, 0.16 * S),
                      loc=(-0.27 * S, 0.28 * S, 1.24 * S), rot_deg=(0, 14, 0),
                      mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.014)

    # Right pauldron purity seal & chapter badges
    wl.make_purity_seal("ch_rseal", (-body["sh_x"] - 0.22, -0.22, body["sh_z"] - 0.04), (0, 0, -18),
                        wax_red, cloth_dummy, "arm_R", col, parts, scale=0.86)
    make_pauldron_badge("ch_badge_R", (-body["sh_x"] - 0.335, 0.0, body["sh_z"] + 0.04), -1.0, emblem_bone, "arm_R", col, parts)
    make_pauldron_badge("ch_badge_L", (body["sh_x"] + 0.335, 0.0, body["sh_z"] + 0.04), 1.0, emblem_bone, "arm_L", col, parts)

    # 2. Coaxial Two-Handed Twin-Barrel Heavy Chaos Autocannon/Lascannon (aim_yaw=+14 matching heavy_gun torso yaw -14!)
    aim_yaw_deg = 14.0
    aim_rad = math.radians(aim_yaw_deg)
    fwd_dir = (math.sin(aim_rad), -math.cos(aim_rad), -0.04)
    _, x_right, fwd, z_up, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=(-0.06, -0.44, 1.14), forward_dir=fwd_dir
    )

    # Massive chunky riveted gunmetal chassis (rigid on "arm_R")
    wl.make_bevel_box("ch_hc_recv", (0.185, 0.56, 0.245), loc=pt(0.15, 0.02, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.024)
    wl.make_bevel_box("ch_hc_side_rail", (0.215, 0.22, 0.068), loc=pt(0.14, 0.04, 0.0),
                      rot_deg=box_rot, mat=dark_burgundy, bone="arm_R", col=col, parts=parts, bevel_w=0.010)
    wl.make_bevel_box("ch_hc_eject", (0.205, 0.14, 0.056), loc=pt(0.14, 0.04, 0.0),
                      rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    # Lower vented heat-sink housing + ammo feed block
    wl.make_bevel_box("ch_hc_ventblk", (0.155, 0.30, 0.125), loc=pt(0.28, -0.10, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    for vi in range(5):
        wl.make_bevel_box(f"ch_hc_slit_{vi}", (0.168, 0.026, 0.062), loc=pt(0.18 + vi * 0.050, -0.10, 0.0),
                          rot_deg=box_rot, mat=undersuit, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    wl.make_bevel_box("ch_hc_feedchute", (0.125, 0.14, 0.115), loc=pt(0.13, -0.14, -0.02),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.012)
    # Rear pistol grip
    wl.make_bevel_box("ch_hc_grip", (0.062, 0.078, 0.165), loc=pt(-0.04, -0.10, 0.0),
                      rot_deg=box_rot, mat=dark_burgundy, bone="arm_R", col=col, parts=parts, bevel_w=0.009)
    # Side rivets
    for rs in (-0.092, 0.092):
        for sf, su in ((-0.08, 0.09), (-0.08, -0.06), (0.36, 0.09), (0.36, -0.06)):
            wl.make_sphere(f"ch_hc_riv_{rs:.2f}_{sf:.2f}_{su:.2f}", 0.014, loc=pt(sf, su, rs),
                           mat=burnished_gold, bone="arm_R", col=col, parts=parts, segs=6, rings=5)

    # Top Carry Handle Arch (left gauntlet grips crossbar at s_fwd=0.18, s_up=0.24!)
    wl.make_bevel_box("ch_hc_post_r", (0.068, 0.064, 0.115), loc=pt(0.05, 0.19, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("ch_hc_post_f", (0.068, 0.064, 0.125), loc=pt(0.32, 0.195, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("ch_hc_handle", (0.054, 0.30, 0.044), loc=pt(0.18, 0.24, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("ch_hc_fsight", (0.032, 0.038, 0.068), loc=pt(0.39, 0.175, 0.0),
                      rot_deg=box_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)

    # Over-Under Twin Heavy Barrels w/ Bronze Shrouds + Glowing Magenta-Orange Muzzle Vents!
    for bi, z_off in enumerate((0.058, -0.058)):
        wl.make_cyl(f"ch_hc_bbase_{bi}", 0.052, 0.052, 0.10, 12, loc=pt(0.47, z_off, 0.0),
                    rot_deg=cyl_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.005)
        wl.make_cyl(f"ch_hc_shroud_{bi}", 0.056, 0.054, 0.26, 12, loc=pt(0.64, z_off, 0.0),
                    rot_deg=cyl_rot, mat=barrel_bronze, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
        # Glowing magenta-orange cooling vent collars along muzzle shroud!
        for vs in (0.57, 0.64, 0.71):
            wl.make_cyl(f"ch_hc_mvent_{bi}_{vs:.2f}", 0.060, 0.060, 0.020, 12, loc=pt(vs, z_off, 0.0),
                        rot_deg=cyl_rot, mat=muzzle_glow, bone="arm_R", col=col, parts=parts, bevel_w=0.002)
        wl.make_cyl(f"ch_hc_tip_{bi}", 0.044, 0.042, 0.055, 12, loc=pt(0.79, z_off, 0.0),
                    rot_deg=cyl_rot, mat=gunmetal, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
        wl.make_cyl(f"ch_hc_bore_{bi}", 0.028, 0.028, 0.032, 10, loc=pt(0.815, z_off, 0.0),
                    rot_deg=cyl_rot, mat=muzzle_glow, bone="arm_R", col=col, parts=parts, bevel_w=0.0)

    # Curved 16-Link Brass Bullet Feed Belt looping under right hip from backpack chute -> weapon receiver ("torso")
    belt_pts = [
        (-0.30 * S, 0.28 * S, 1.24 * S),
        (-0.62 * S, 0.14 * S, 0.86 * S),
        (-0.48 * S, -0.28 * S, 0.58 * S),
        (-0.18 * S, -0.46 * S, 0.72 * S),
        pt(0.13, -0.175, -0.02),
    ]
    make_ammo_feed_belt("ch_belt", belt_pts, 16, brass_ammo, gunmetal, copper_tip, "torso", col, parts)

    # 3. Seamless Arms Connected From sh_R / sh_L -> Rear Grip & Top Carry Handle!
    def _cuff_rot(p_start, p_end):
        tang = (Vector(p_end) - Vector(p_start)).normalized()
        up_h = Vector((0.0, 0.0, 1.0)) if abs(tang.z) < 0.92 else Vector((1.0, 0.0, 0.0))
        cx = tang.cross(up_h).normalized()
        cy = tang.cross(cx).normalized()
        return wl.make_basis_rot_deg(cx, cy, tang)

    grip_r = pt(-0.04, -0.10, 0.0)
    el_r = (-0.44, -0.18, 1.15)
    wl.make_organic_limb("ch_arm_R_chain", [body["sh_R"], el_r, grip_r],
                         [0.132, 0.120, 0.112], crimson_armor, "arm_R", col, parts, segs=12, subsurf=1)
    wl.make_sphere("ch_elbow_R", 0.112, loc=el_r, mat=undersuit, bone="arm_R", col=col, parts=parts, segs=10, rings=7)
    wl.make_cyl("ch_cuff_R", 0.118, 0.122, 0.046, 12,
                loc=tuple(Vector(el_r).lerp(Vector(grip_r), 0.78)),
                rot_deg=_cuff_rot(el_r, grip_r),
                mat=burnished_gold, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    make_havoc_gauntlet("ch_hand_R", grip_r, x_right, fwd, z_up,
                        crimson_armor, gunmetal, burnished_gold, "arm_R", col, parts, mode="pistol_R")

    grip_l = pt(0.18, 0.24, 0.0)
    el_l = (0.34, -0.38, 1.28)
    wl.make_organic_limb("ch_arm_L_chain", [body["sh_L"], el_l, grip_l],
                         [0.132, 0.120, 0.112], crimson_armor, "arm_L", col, parts, segs=12, subsurf=1)
    wl.make_sphere("ch_elbow_L", 0.112, loc=el_l, mat=undersuit, bone="arm_L", col=col, parts=parts, segs=10, rings=7)
    wl.make_cyl("ch_cuff_L", 0.118, 0.122, 0.046, 12,
                loc=tuple(Vector(el_l).lerp(Vector(grip_l), 0.78)),
                rot_deg=_cuff_rot(el_l, grip_l),
                mat=burnished_gold, bone="arm_L", col=col, parts=parts, bevel_w=0.006)
    make_havoc_gauntlet("ch_hand_L", grip_l, x_right, fwd, z_up,
                        crimson_armor, gunmetal, burnished_gold, "arm_L", col, parts, mode="carry_L")

    wl.join_rig_bake_and_export(
        unit_id="chaos_havoc",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=body["pelvis_z"],
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="heavy_gun",
        sh_x=body["sh_x"],
        sh_z=body["sh_z"],
        hip_x=body["hip_x"],
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.12, radius=4.15, size=640, samples=24)
    print("[CHAOS HAVOC] BUILD COMPLETE.")


if __name__ == "__main__":
    build_chaos_havoc()
