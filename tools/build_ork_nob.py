"""
Ork Nob (Dark Iron Mega-Plate + Brass Shoota + Power Klaw) — Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/ork_nob.png: larger armored Ork Nob in dark battered iron-steel
mega-plate, yellow-black hazard-striped left pauldron, horned iron jaw-helm, dorsal ammo crate,
coaxial 5-barrel Brass Shoota rotary gatling (arm_R) + riveted steel Power Klaw w/ hazard trim (arm_L).

Usage:
    blender --background --python tools/build_ork_nob.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "ork_nob.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_ork_nob_turntable.png")


def _make_rotary_shoota(name, hand_loc, brass_mat, barrel_mat, collar_mat, steel_mat,
                        dark_mat, skin_mat, bone, col, parts, scale=1.16, n_barrels=5):
    """Coaxial 5-barrel Brass Shoota rotary gatling with cogs, sights & drooping bullet belt."""
    s = scale
    h_vec = Vector(hand_loc)
    gun_orig = (h_vec.x, h_vec.y, h_vec.z + 0.095 * s)
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=gun_orig, forward_dir=(0.0, -1.0, -0.02), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)

    wl.make_bevel_box(f"{name}_fist_palm", (0.145 * s, 0.130 * s, 0.118 * s),
                      loc=pt(-0.02 * s, -0.095 * s, 0.0), rot_deg=box_rot,
                      mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.022 * s)
    for fi, fz in enumerate((-0.036, -0.012, 0.012, 0.036)):
        wl.make_bevel_box(f"{name}_fist_fg{fi}", (0.095 * s, 0.044 * s, 0.024 * s),
                          loc=pt(0.026 * s, -0.095 * s, fz * s), rot_deg=box_rot,
                          mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.006 * s)
    wl.make_bevel_box(f"{name}_grip", (0.072 * s, 0.115 * s, 0.19 * s),
                      loc=pt(-0.03 * s, -0.08 * s, 0.0),
                      rot_deg=(box_rot[0] + 14.0, box_rot[1], box_rot[2]),
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)
    wl.make_bevel_box(f"{name}_stock", (0.16 * s, 0.28 * s, 0.195 * s),
                      loc=pt(-0.22 * s, 0.02 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.016 * s)

    # Aged brass rotary receiver housing + side gear wheel + carry handle
    wl.make_bevel_box(f"{name}_recv", (0.22 * s, 0.43 * s, 0.245 * s),
                      loc=pt(0.02 * s, 0.07 * s, 0.0), rot_deg=box_rot,
                      mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.018 * s)
    wl.make_bevel_box(f"{name}_eject", (0.036 * s, 0.19 * s, 0.088 * s),
                      loc=pt(0.04 * s, 0.085 * s, -0.114 * s), rot_deg=box_rot,
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_bevel_box(f"{name}_lower_box", (0.18 * s, 0.25 * s, 0.115 * s),
                      loc=pt(0.14 * s, -0.07 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)
    cog_loc = pt(-0.02 * s, 0.075 * s, -0.128 * s)
    wl.make_cyl(f"{name}_cog", 0.078 * s, 0.078 * s, 0.044 * s, 12, loc=cog_loc,
                rot_deg=side_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    for ti in range(8):
        ang = (ti / 8.0) * math.tau
        wl.make_bevel_box(f"{name}_tooth_{ti}", (0.038 * s, 0.028 * s, 0.028 * s),
                          loc=pt((-0.02 + math.cos(ang) * 0.082) * s,
                                 (0.075 + math.sin(ang) * 0.082) * s, -0.128 * s),
                          rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)
    for sf in (-0.06, 0.12):
        wl.make_bevel_box(f"{name}_hp_{sf:.2f}", (0.088 * s, 0.040 * s, 0.095 * s),
                          loc=pt(sf * s, 0.22 * s, 0.0), rot_deg=box_rot,
                          mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006 * s)
    wl.make_cyl(f"{name}_handle", 0.023 * s, 0.023 * s, 0.215 * s, 10,
                loc=pt(0.03 * s, 0.252 * s, 0.0), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)

    # Brass front hub disc -> 5 thick coaxial gunmetal rotary barrels + brass clamp collars
    wl.make_cyl(f"{name}_hub", 0.148 * s, 0.142 * s, 0.084 * s, 16,
                loc=pt(0.25 * s, 0.065 * s, 0.0), rot_deg=cyl_rot,
                mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)
    ring_r = 0.076 * s
    b_len = 0.58 * s
    b_start = 0.265 * s
    b_mid = b_start + b_len * 0.5
    b_tip = b_start + b_len
    wl.make_cyl(f"{name}_spindle", 0.023 * s, 0.021 * s, b_len * 1.03, 10,
                loc=pt(b_mid, 0.065 * s, 0.0), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
    for bi in range(n_barrels):
        ang = (bi / n_barrels) * math.tau + 0.15
        su = (0.065 * s) + math.cos(ang) * ring_r
        sr = math.sin(ang) * ring_r
        wl.make_cyl(f"{name}_bbl_{bi}", 0.026 * s, 0.025 * s, b_len, 10,
                    loc=pt(b_mid, su, sr), rot_deg=cyl_rot,
                    mat=barrel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_muzl_{bi}", 0.030 * s, 0.028 * s, 0.050 * s, 10,
                    loc=pt(b_tip - 0.016 * s, su, sr), rot_deg=cyl_rot,
                    mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_bore_{bi}", 0.016 * s, 0.016 * s, 0.016 * s, 8,
                    loc=pt(b_tip + 0.010 * s, su, sr), rot_deg=cyl_rot,
                    mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)
    for ci, cf in enumerate((0.50 * s, 0.77 * s)):
        wl.make_cyl(f"{name}_col_{ci}", 0.130 * s, 0.130 * s, 0.066 * s, 16,
                    loc=pt(cf, 0.065 * s, 0.0), rot_deg=cyl_rot,
                    mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.007 * s)
        for si in range(6):
            sa = (si / 6.0) * math.tau
            wl.make_sphere(f"{name}_cbolt_{ci}_{si}", 0.014 * s,
                           loc=pt(cf, 0.065 * s + math.cos(sa) * 0.132 * s, math.sin(sa) * 0.132 * s),
                           mat=steel_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)
    wl.make_bevel_box(f"{name}_fsight", (0.026 * s, 0.048 * s, 0.090 * s),
                      loc=pt(0.77 * s, 0.22 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Drooping brass bullet ammo belt (18 rounds)
    belt_pts = [
        pt(0.11 * s, 0.02 * s, -0.105 * s),
        pt(0.33 * s, -0.10 * s, -0.125 * s),
        pt(0.37 * s, -0.35 * s, -0.11 * s),
        pt(0.18 * s, -0.45 * s, -0.07 * s),
        pt(0.02 * s, -0.30 * s, -0.02 * s),
        pt(-0.08 * s, -0.02 * s, 0.02 * s),
    ]
    wl.make_bevel_box(f"{name}_feed_chute", (0.072 * s, 0.115 * s, 0.10 * s),
                      loc=pt(0.11 * s, 0.02 * s, -0.11 * s), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)
    wl.make_cable(f"{name}_belt_spine", belt_pts, radius=0.018 * s, mat=dark_mat,
                  bone=bone, col=col, parts=parts, corrugated=False)
    n_bullets = 18
    for bi in range(n_bullets):
        t = bi / (n_bullets - 1)
        idx = min(len(belt_pts) - 2, int(t * (len(belt_pts) - 1)))
        lt = t * (len(belt_pts) - 1) - idx
        p0, p1 = Vector(belt_pts[idx]), Vector(belt_pts[idx + 1])
        pos = p0.lerp(p1, lt)
        tang = (p1 - p0).normalized()
        up_b = x_ax.cross(tang)
        up_b = up_b.normalized() if up_b.length > 1e-4 else z_ax
        tang_o = up_b.cross(x_ax).normalized()
        b_rot = wl.make_basis_rot_deg(tang_o, up_b, x_ax)
        wl.make_cyl(f"{name}_rnd_{bi}", 0.019 * s, 0.016 * s, 0.098 * s, 8,
                    loc=tuple(pos), rot_deg=b_rot, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
        wl.make_cyl(f"{name}_tip_{bi}", 0.016 * s, 0.004 * s, 0.036 * s, 8,
                    loc=tuple(pos + x_ax * (0.064 * s)), rot_deg=b_rot,
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def _make_pincer_blade(name, pt_fn, sign_up, stations, mat, bone, col, parts):
    bm = bmesh.new()
    rings = []
    for sf, su, h_up, hw in stations:
        rings.append([
            bm.verts.new(pt_fn(sf, su, 0.0)),
            bm.verts.new(pt_fn(sf, su + sign_up * h_up * 0.25, hw * 0.85)),
            bm.verts.new(pt_fn(sf, su + sign_up * h_up, hw * 0.72)),
            bm.verts.new(pt_fn(sf, su + sign_up * h_up, -hw * 0.72)),
            bm.verts.new(pt_fn(sf, su + sign_up * h_up * 0.25, -hw * 0.85)),
        ])
    for i in range(len(rings) - 1):
        c, n = rings[i], rings[i + 1]
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new((c[k], c[kn], n[kn], n[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    wl.finalize_part(bm, name, (0, 0, 0), (0, 0, 0), mat, bone, col, parts,
                     smooth=False, bevel_w=0.006, bevel_segs=1)


def _make_power_klaw(name, wrist_loc, pack_loc, armor_mat, hazard_mat, steel_mat, dark_mat,
                     bone, col, parts, scale=1.16):
    """Heavy riveted dark-steel Power Klaw with hazard-striped cuff trim & hydraulic piston rod."""
    s = scale
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=wrist_loc, forward_dir=(0.12, -0.96, -0.25), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)

    wl.make_bevel_box(f"{name}_cuff", (0.29 * s, 0.35 * s, 0.30 * s),
                      loc=pt(-0.02 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.024 * s, taper_top=(0.94, 0.96))
    wl.make_bevel_box(f"{name}_haz_trim", (0.315 * s, 0.085 * s, 0.32 * s),
                      loc=pt(-0.14 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=hazard_mat, bone=bone, col=col, parts=parts, bevel_w=0.010 * s)
    wl.make_bevel_box(f"{name}_cheek_out", (0.068 * s, 0.31 * s, 0.255 * s),
                      loc=pt(0.01 * s, 0.01 * s, 0.148 * s), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.014 * s)
    for rf in (-0.09, 0.02, 0.12):
        for ru in (-0.095, 0.095):
            wl.make_sphere(f"{name}_riv_{rf:.2f}_{ru:.2f}", 0.018 * s,
                           loc=pt(rf * s, ru * s, 0.184 * s), mat=steel_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)

    # Hydraulic piston assembly driving the claw hinge
    wl.make_cyl(f"{name}_hyd_cyl", 0.046 * s, 0.046 * s, 0.23 * s, 10,
                loc=pt(-0.06 * s, 0.115 * s, 0.180 * s), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_cyl(f"{name}_hyd_rod", 0.021 * s, 0.021 * s, 0.25 * s, 8,
                loc=pt(0.085 * s, 0.115 * s, 0.180 * s), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
    wl.make_bevel_box(f"{name}_hyd_mount", (0.108 * s, 0.074 * s, 0.098 * s),
                      loc=pt(0.180 * s, 0.105 * s, 0.150 * s), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)

    # Jaw hinge drum + twin thick curved steel pincers
    wl.make_cyl(f"{name}_hinge", 0.094 * s, 0.094 * s, 0.27 * s, 14,
                loc=pt(0.165 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.009 * s)
    wl.make_cyl(f"{name}_axle", 0.042 * s, 0.042 * s, 0.31 * s, 10,
                loc=pt(0.165 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)
    upper_st = [
        (0.155 * s, 0.056 * s, 0.110 * s, 0.055 * s),
        (0.31 * s, 0.130 * s, 0.105 * s, 0.046 * s),
        (0.47 * s, 0.110 * s, 0.085 * s, 0.038 * s),
        (0.59 * s, 0.025 * s, 0.038 * s, 0.017 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_up", pt, 1.0, upper_st, steel_mat, bone, col, parts)
    lower_st = [
        (0.155 * s, -0.056 * s, 0.110 * s, 0.056 * s),
        (0.32 * s, -0.145 * s, 0.100 * s, 0.048 * s),
        (0.49 * s, -0.120 * s, 0.080 * s, 0.038 * s),
        (0.62 * s, -0.030 * s, 0.036 * s, 0.017 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_lo", pt, -1.0, lower_st, steel_mat, bone, col, parts)

    p0 = Vector(pt(-0.14 * s, 0.11 * s, 0.14 * s))
    p_end = Vector(pack_loc) + Vector((0.02 * s, -0.02 * s, 0.05 * s))
    wl.make_cable(f"{name}_hose", [
        tuple(p0),
        (p0.x + 0.12 * s, p0.y + 0.22 * s, p0.z + 0.12 * s),
        (p_end.x + 0.14 * s, p_end.y + 0.02 * s, p_end.z - 0.10 * s),
        tuple(p_end),
    ], radius=0.024 * s, mat=dark_mat, bone=bone, col=col, parts=parts, corrugated=True)


def build_ork_nob():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("ork_nob")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB dark battered iron-steel mega-plate matching ork_nob.png
    ork_skin = wl.make_procedural_flesh(
        hooks, "nob_skin",
        base_col=(0.085, 0.165, 0.042, 1.0),
        crease_col=(0.018, 0.042, 0.010, 1.0),
        rough_base=0.68
    )
    iron_mega_plate = wl.make_procedural_ceramite(
        hooks, "nob_iron_plate",
        base_col=(0.075, 0.072, 0.068, 1.0),
        grime_col=(0.115, 0.036, 0.015, 1.0),
        wear_col=(0.275, 0.265, 0.255, 1.0),
        rough_base=0.52, metallic=0.64, chip_scale=18.0
    )
    hazard = wl.make_procedural_hazard(
        hooks, "nob_hazard",
        yellow_col=(0.36, 0.22, 0.022, 1.0),
        black_col=(0.018, 0.018, 0.018, 1.0),
        grime_col=(0.085, 0.035, 0.015, 1.0),
        stripe_scale=9.0, rough_base=0.62, metallic=0.18
    )
    aged_brass = wl.make_procedural_gold(
        hooks, "nob_brass",
        base_col=(0.35, 0.215, 0.058, 1.0),
        tarnish_col=(0.078, 0.044, 0.012, 1.0),
        rough_base=0.42
    )
    dark_steel = wl.make_procedural_steel(
        hooks, "nob_steel",
        base_col=(0.100, 0.096, 0.092, 1.0),
        dark_col=(0.020, 0.018, 0.016, 1.0),
        rough_base=0.44
    )
    leather = wl.make_procedural_leather(
        hooks, "nob_leather",
        base_col=(0.115, 0.052, 0.022, 1.0),
        dark_col=(0.028, 0.012, 0.005, 1.0)
    )
    ivory = wl.make_procedural_ceramite(
        hooks, "nob_ivory",
        base_col=(0.30, 0.23, 0.13, 1.0),
        grime_col=(0.072, 0.045, 0.022, 1.0),
        wear_col=(0.38, 0.30, 0.19, 1.0),
        rough_base=0.64, metallic=0.0, chip_scale=18.0
    )
    eye_red = wl.make_procedural_emissive(
        hooks, "nob_eye_red",
        core_col=(0.90, 0.06, 0.02, 1.0),
        vein_col=(1.0, 0.30, 0.06, 1.0),
        strength=2.2
    )

    s = 1.16
    j = wl.make_ork_base_body(
        "nob", ork_skin, iron_mega_plate, hazard, dark_steel, leather, ivory, eye_red,
        col, parts, scale_m=s, armored_legs=True, iron_helm=True,
        bosspole=False, ammo_pack=True, chest_straps=False, brass_mat=aged_brass
    )

    # Extra Nob armor accents: hazard strip on right pauldron, twin helm brow spikes, tattered loincloth
    wl.make_bevel_box("nob_rp_haz", (0.125 * s, 0.23 * s, 0.070 * s),
                      loc=(-(j["sh_x"] + 0.26 * s), -0.04 * s, j["sh_z"] + 0.24 * s),
                      rot_deg=(0, -34, 0), mat=hazard, bone="arm_R", col=col, parts=parts, bevel_w=0.010 * s)
    for sx in (-0.09, 0.0, 0.09):
        wl.make_cyl(f"nob_hsp_{sx:.2f}", 0.026 * s, 0.005 * s, 0.12 * s, 6,
                    loc=(sx * s, -0.24 * s, 1.79 * s), rot_deg=(-8, sx * 60, 0),
                    mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.0)
    wl.make_draped_cape("nob_loin", 0.25 * s, 0.34 * s, 0.40 * s, -0.04 * s,
                        loc=(0.0, -0.25 * s, 0.62 * s), rot_deg=(0, 0, 0),
                        mat=leather, bone="pelvis", col=col, parts=parts, folds=3, tattered=True)

    # Right arm (arm_R): coaxial 5-barrel Brass Shoota rotary gatling
    hand_r = (-0.54 * s, -0.44 * s, 0.94 * s)
    wl.make_organic_limb("nob_arm_R", [
        j["sh_R"],
        (-0.68 * s, -0.06 * s, 1.24 * s),
        (-0.74 * s, -0.14 * s, 1.00 * s),
        hand_r,
    ], [0.165 * s, 0.175 * s, 0.138 * s, 0.108 * s], ork_skin, "arm_R", col, parts, segs=12)
    wl.make_organic_limb("nob_cuff_R", [
        (-0.70 * s, -0.18 * s, 0.99 * s), (-0.58 * s, -0.37 * s, 0.955 * s)
    ], [0.142 * s, 0.122 * s], iron_mega_plate, "arm_R", col, parts, segs=10)
    _make_rotary_shoota(
        "nob_shoota", hand_r,
        brass_mat=aged_brass, barrel_mat=dark_steel, collar_mat=aged_brass,
        steel_mat=iron_mega_plate, dark_mat=leather, skin_mat=ork_skin,
        bone="arm_R", col=col, parts=parts, scale=s, n_barrels=5
    )

    # Left arm (arm_L): heavy riveted steel Power Klaw with hazard trim & hydraulic piston
    wrist_l = (0.64 * s, -0.26 * s, 0.95 * s)
    wl.make_organic_limb("nob_arm_L", [
        j["sh_L"],
        (0.68 * s, -0.06 * s, 1.24 * s),
        (0.76 * s, -0.12 * s, 1.00 * s),
        wrist_l,
    ], [0.165 * s, 0.180 * s, 0.142 * s, 0.118 * s], ork_skin, "arm_L", col, parts, segs=12)
    _make_power_klaw(
        "nob_klaw", wrist_l, j["pack_L"],
        armor_mat=iron_mega_plate, hazard_mat=hazard, steel_mat=dark_steel, dark_mat=leather,
        bone="arm_L", col=col, parts=parts, scale=s
    )

    wl.join_rig_bake_and_export(
        "ork_nob", parts, col, hooks,
        pelvis_z=j["pelvis_z"], out_glb_path=OUT_GLB, bake_res=1536,
        anim_profile="heavy_right_gun_left_klaw",
        sh_x=j["sh_x"], sh_z=j["sh_z"], hip_x=j["hip_x"]
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.18, radius=4.65, size=640, samples=24)
    print("[ORK_NOB] BUILD COMPLETE.")


if __name__ == "__main__":
    build_ork_nob()
