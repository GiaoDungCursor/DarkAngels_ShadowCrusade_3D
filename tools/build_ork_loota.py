"""
Ork Loota (Deathskulls Deffgun + Power Klaw) — Portrait-faithful Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/ork_loota.png: weathered blue-steel rusted scrap mega-plate,
yellow-black hazard pauldron, horned iron war-helm & jawplate, dorsal ammo crate,
coaxial 5-barrel Cyan-Tinted Deffgun rotary gatling (arm_R) + hydraulic Power Klaw (arm_L).

Usage:
    blender --background --python tools/build_ork_loota.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "ork_loota.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_ork_loota_turntable.png")


def _make_rotary_deffgun(name, hand_loc, brass_mat, barrel_mat, collar_mat, steel_mat,
                         dark_mat, skin_mat, bone, col, parts, scale=1.06, n_barrels=5):
    """Coaxial multi-barrel Ork rotary Deffgun with brass receiver, cogs, sights & drooping bullet belt."""
    s = scale
    h_vec = Vector(hand_loc)
    gun_orig = (h_vec.x, h_vec.y, h_vec.z + 0.095 * s)
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=gun_orig, forward_dir=(0.0, -1.0, -0.02), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)  # local +Z -> x_ax

    # Clenched bare green Ork fist gripping trigger handle squarely at hand_loc!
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

    # Rear stock arm brace tucked solidly back toward forearm cuff
    wl.make_bevel_box(f"{name}_stock", (0.155 * s, 0.28 * s, 0.19 * s),
                      loc=pt(-0.22 * s, 0.02 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.016 * s)

    # Chunky aged brass receiver housing + lower ammo drum block + side vents
    wl.make_bevel_box(f"{name}_recv", (0.215 * s, 0.42 * s, 0.24 * s),
                      loc=pt(0.02 * s, 0.07 * s, 0.0), rot_deg=box_rot,
                      mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.018 * s)
    wl.make_bevel_box(f"{name}_eject", (0.036 * s, 0.18 * s, 0.085 * s),
                      loc=pt(0.04 * s, 0.085 * s, -0.112 * s), rot_deg=box_rot,
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_bevel_box(f"{name}_lower_box", (0.175 * s, 0.24 * s, 0.11 * s),
                      loc=pt(0.14 * s, -0.07 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)

    # Side cog gear wheel (outer right side -x_axis) + top carry handle & twin arch sights
    cog_loc = pt(-0.02 * s, 0.075 * s, -0.125 * s)
    wl.make_cyl(f"{name}_cog", 0.076 * s, 0.076 * s, 0.042 * s, 12, loc=cog_loc,
                rot_deg=side_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    for ti in range(8):
        ang = (ti / 8.0) * math.tau
        wl.make_bevel_box(f"{name}_tooth_{ti}", (0.036 * s, 0.028 * s, 0.028 * s),
                          loc=pt((-0.02 + math.cos(ang) * 0.080) * s,
                                 (0.075 + math.sin(ang) * 0.080) * s, -0.125 * s),
                          rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)
    # Top tubular carry handle + sight arches
    for sf in (-0.06, 0.12):
        wl.make_bevel_box(f"{name}_hp_{sf:.2f}", (0.085 * s, 0.038 * s, 0.092 * s),
                          loc=pt(sf * s, 0.215 * s, 0.0), rot_deg=box_rot,
                          mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006 * s)
    wl.make_cyl(f"{name}_handle", 0.022 * s, 0.022 * s, 0.21 * s, 10,
                loc=pt(0.03 * s, 0.248 * s, 0.0), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)

    # Front rotary hub disc bridging brass receiver -> barrel bundle cleanly
    wl.make_cyl(f"{name}_hub", 0.145 * s, 0.140 * s, 0.082 * s, 16,
                loc=pt(0.245 * s, 0.065 * s, 0.0), rot_deg=cyl_rot,
                mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)

    # Coaxial N-barrel rotary gatling cluster + hollow bores + drive spindle + 2 clamp collars
    ring_r = 0.074 * s
    b_len = 0.56 * s
    b_start = 0.26 * s
    b_mid = b_start + b_len * 0.5
    b_tip = b_start + b_len
    wl.make_cyl(f"{name}_spindle", 0.022 * s, 0.020 * s, b_len * 1.03, 10,
                loc=pt(b_mid, 0.065 * s, 0.0), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
    for bi in range(n_barrels):
        ang = (bi / n_barrels) * math.tau + 0.2
        su = (0.065 * s) + math.cos(ang) * ring_r
        sr = math.sin(ang) * ring_r
        wl.make_cyl(f"{name}_bbl_{bi}", 0.025 * s, 0.024 * s, b_len, 10,
                    loc=pt(b_mid, su, sr), rot_deg=cyl_rot,
                    mat=barrel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_muzl_{bi}", 0.029 * s, 0.027 * s, 0.048 * s, 10,
                    loc=pt(b_tip - 0.015 * s, su, sr), rot_deg=cyl_rot,
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_bore_{bi}", 0.015 * s, 0.015 * s, 0.016 * s, 8,
                    loc=pt(b_tip + 0.010 * s, su, sr), rot_deg=cyl_rot,
                    mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)

    # Stepped mid & muzzle barrel clamp collars with outer bolt studs + front iron sight blade
    for ci, cf in enumerate((0.49 * s, 0.75 * s)):
        wl.make_cyl(f"{name}_col_{ci}", 0.126 * s, 0.126 * s, 0.062 * s, 16,
                    loc=pt(cf, 0.065 * s, 0.0), rot_deg=cyl_rot,
                    mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.007 * s)
        for si in range(6):
            sa = (si / 6.0) * math.tau
            wl.make_sphere(f"{name}_cbolt_{ci}_{si}", 0.013 * s,
                           loc=pt(cf, 0.065 * s + math.cos(sa) * 0.128 * s, math.sin(sa) * 0.128 * s),
                           mat=steel_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)
    wl.make_bevel_box(f"{name}_fsight", (0.026 * s, 0.046 * s, 0.088 * s),
                      loc=pt(0.75 * s, 0.215 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Dramatic drooping brass bullet ammo belt (U-loop beneath receiver/barrels!)
    belt_pts = [
        pt(0.11 * s, 0.02 * s, -0.10 * s),
        pt(0.32 * s, -0.10 * s, -0.12 * s),
        pt(0.36 * s, -0.34 * s, -0.11 * s),
        pt(0.18 * s, -0.44 * s, -0.07 * s),
        pt(0.02 * s, -0.30 * s, -0.02 * s),
        pt(-0.08 * s, -0.02 * s, 0.02 * s),
    ]
    wl.make_bevel_box(f"{name}_feed_chute", (0.068 * s, 0.11 * s, 0.095 * s),
                      loc=pt(0.11 * s, 0.02 * s, -0.105 * s), rot_deg=box_rot,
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
        # Right-handed basis: tang_o x up_b = x_ax (bullet axis along +x_ax!)
        b_rot = wl.make_basis_rot_deg(tang_o, up_b, x_ax)
        wl.make_cyl(f"{name}_rnd_{bi}", 0.018 * s, 0.015 * s, 0.095 * s, 8,
                    loc=tuple(pos), rot_deg=b_rot, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
        wl.make_cyl(f"{name}_tip_{bi}", 0.015 * s, 0.004 * s, 0.036 * s, 8,
                    loc=tuple(pos + x_ax * (0.062 * s)), rot_deg=b_rot,
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def _make_pincer_blade(name, pt_fn, sign_up, stations, mat, bone, col, parts):
    """Closed beveled curved steel scissor pincer lofted in the weapon frame."""
    bm = bmesh.new()
    rings = []
    for sf, su, h_up, hw in stations:
        # 6-point chamfered industrial blade profile: sharp inner jaw edge, thick outer spine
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


def _make_power_klaw(name, wrist_loc, pack_loc, armor_mat, steel_mat, dark_mat, bone, col, parts, scale=1.06):
    """Massive hydraulic riveted Ork Power Klaw with twin curved pincers & rear piston rod."""
    s = scale
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=wrist_loc, forward_dir=(0.12, -0.96, -0.25), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)

    # Heavy riveted armored gauntlet cuff enclosing forearm end squarely
    wl.make_bevel_box(f"{name}_cuff", (0.28 * s, 0.34 * s, 0.29 * s),
                      loc=pt(-0.02 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.024 * s, taper_top=(0.94, 0.96))
    wl.make_bevel_box(f"{name}_cheek_out", (0.065 * s, 0.30 * s, 0.25 * s),
                      loc=pt(0.01 * s, 0.01 * s, 0.145 * s), rot_deg=box_rot,
                      mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.014 * s)
    wl.make_bevel_box(f"{name}_strap", (0.31 * s, 0.075 * s, 0.31 * s),
                      loc=pt(-0.14 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.010 * s)
    # Chunky rivets along outer armored plate
    for rf in (-0.10, 0.01, 0.11):
        for ru in (-0.09, 0.09):
            wl.make_sphere(f"{name}_riv_{rf:.2f}_{ru:.2f}", 0.017 * s,
                           loc=pt(rf * s, ru * s, 0.180 * s), mat=steel_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)

    # Outer side hydraulic cylinder + gleaming piston rod driving the jaw hinge!
    wl.make_cyl(f"{name}_hyd_cyl", 0.044 * s, 0.044 * s, 0.22 * s, 10,
                loc=pt(-0.06 * s, 0.11 * s, 0.175 * s), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_cyl(f"{name}_hyd_rod", 0.020 * s, 0.020 * s, 0.24 * s, 8,
                loc=pt(0.08 * s, 0.11 * s, 0.175 * s), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
    wl.make_bevel_box(f"{name}_hyd_mount", (0.105 * s, 0.072 * s, 0.095 * s),
                      loc=pt(0.175 * s, 0.10 * s, 0.145 * s), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)

    # Heavy circular jaw hinge drum
    wl.make_cyl(f"{name}_hinge", 0.090 * s, 0.090 * s, 0.26 * s, 14,
                loc=pt(0.16 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.009 * s)
    wl.make_cyl(f"{name}_axle", 0.040 * s, 0.040 * s, 0.30 * s, 10,
                loc=pt(0.16 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Upper curved jagged scissor pincer
    upper_st = [
        (0.15 * s, 0.055 * s, 0.105 * s, 0.052 * s),
        (0.30 * s, 0.125 * s, 0.100 * s, 0.044 * s),
        (0.45 * s, 0.105 * s, 0.082 * s, 0.036 * s),
        (0.57 * s, 0.025 * s, 0.036 * s, 0.016 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_up", pt, 1.0, upper_st, steel_mat, bone, col, parts)
    # Lower curved jagged scissor pincer
    lower_st = [
        (0.15 * s, -0.055 * s, 0.105 * s, 0.054 * s),
        (0.31 * s, -0.140 * s, 0.096 * s, 0.046 * s),
        (0.48 * s, -0.115 * s, 0.078 * s, 0.036 * s),
        (0.60 * s, -0.030 * s, 0.034 * s, 0.016 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_lo", pt, -1.0, lower_st, steel_mat, bone, col, parts)

    # Corrugated hydraulic hose looping cleanly along shoulder/back directly into apack side
    p0 = Vector(pt(-0.14 * s, 0.11 * s, 0.14 * s))
    p_end = Vector(pack_loc) + Vector((0.02 * s, -0.02 * s, 0.05 * s))
    wl.make_cable(f"{name}_hose", [
        tuple(p0),
        (p0.x + 0.12 * s, p0.y + 0.22 * s, p0.z + 0.12 * s),
        (p_end.x + 0.14 * s, p_end.y + 0.02 * s, p_end.z - 0.10 * s),
        tuple(p_end),
    ], radius=0.024 * s, mat=dark_mat, bone=bone, col=col, parts=parts, corrugated=True)


def build_ork_loota():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("ork_loota")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB Deathskulls palette matching ork_loota.png
    ork_skin = wl.make_procedural_flesh(
        hooks, "loota_skin",
        base_col=(0.085, 0.165, 0.042, 1.0),
        crease_col=(0.018, 0.042, 0.010, 1.0),
        rough_base=0.68
    )
    blue_steel_armor = wl.make_procedural_ceramite(
        hooks, "loota_blue_armor",
        base_col=(0.055, 0.095, 0.155, 1.0),
        grime_col=(0.115, 0.036, 0.014, 1.0),
        wear_col=(0.24, 0.28, 0.32, 1.0),
        rough_base=0.54, metallic=0.52, chip_scale=18.0
    )
    hazard = wl.make_procedural_hazard(
        hooks, "loota_hazard",
        yellow_col=(0.36, 0.22, 0.022, 1.0),
        black_col=(0.018, 0.018, 0.018, 1.0),
        grime_col=(0.085, 0.035, 0.014, 1.0),
        stripe_scale=9.0, rough_base=0.62, metallic=0.18
    )
    cyan_barrel = wl.make_procedural_ceramite(
        hooks, "loota_cyan_barrel",
        base_col=(0.045, 0.175, 0.185, 1.0),
        grime_col=(0.085, 0.036, 0.016, 1.0),
        wear_col=(0.18, 0.31, 0.32, 1.0),
        rough_base=0.42, metallic=0.72, chip_scale=22.0
    )
    aged_brass = wl.make_procedural_gold(
        hooks, "loota_brass",
        base_col=(0.34, 0.21, 0.058, 1.0),
        tarnish_col=(0.075, 0.042, 0.012, 1.0),
        rough_base=0.42
    )
    dark_steel = wl.make_procedural_steel(
        hooks, "loota_steel",
        base_col=(0.105, 0.110, 0.118, 1.0),
        dark_col=(0.022, 0.022, 0.024, 1.0),
        rough_base=0.46
    )
    leather = wl.make_procedural_leather(
        hooks, "loota_leather",
        base_col=(0.115, 0.052, 0.022, 1.0),
        dark_col=(0.028, 0.012, 0.005, 1.0)
    )
    ivory = wl.make_procedural_ceramite(
        hooks, "loota_ivory",
        base_col=(0.29, 0.22, 0.125, 1.0),
        grime_col=(0.072, 0.045, 0.022, 1.0),
        wear_col=(0.38, 0.30, 0.18, 1.0),
        rough_base=0.64, metallic=0.0, chip_scale=18.0
    )
    eye_red = wl.make_procedural_emissive(
        hooks, "loota_eye_red",
        core_col=(0.88, 0.06, 0.02, 1.0),
        vein_col=(1.0, 0.30, 0.06, 1.0),
        strength=2.2
    )

    s = 1.06
    j = wl.make_ork_base_body(
        "loota", ork_skin, blue_steel_armor, hazard, dark_steel, leather, ivory, eye_red,
        col, parts, scale_m=s, armored_legs=True, iron_helm=True,
        bosspole=False, ammo_pack=True, chest_straps=False, brass_mat=aged_brass
    )

    # Extra portrait details: hazard corner trim on right pauldron, helm crest spike & tattered sub-loincloth
    wl.make_bevel_box("loota_rp_haz", (0.12 * s, 0.22 * s, 0.068 * s),
                      loc=(-(j["sh_x"] + 0.26 * s), -0.04 * s, j["sh_z"] + 0.24 * s),
                      rot_deg=(0, -34, 0), mat=hazard, bone="arm_R", col=col, parts=parts, bevel_w=0.010 * s)
    wl.make_cyl("loota_helm_spike", 0.032 * s, 0.006 * s, 0.15 * s, 6,
                loc=(0.0, -0.24 * s, 1.80 * s), rot_deg=(-8, 0, 0),
                mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.0)
    wl.make_draped_cape("loota_loin", 0.24 * s, 0.32 * s, 0.38 * s, -0.04 * s,
                        loc=(0.0, -0.25 * s, 0.62 * s), rot_deg=(0, 0, 0),
                        mat=leather, bone="pelvis", col=col, parts=parts, folds=3, tattered=True)

    # Right arm (arm_R): armored scrap cuff + coaxial 5-barrel Cyan-Tinted Deffgun rotary gatling
    hand_r = (-0.54 * s, -0.44 * s, 0.94 * s)
    wl.make_organic_limb("loota_arm_R", [
        j["sh_R"],
        (-0.68 * s, -0.06 * s, 1.24 * s),
        (-0.74 * s, -0.14 * s, 1.00 * s),
        hand_r,
    ], [0.16 * s, 0.17 * s, 0.135 * s, 0.105 * s], ork_skin, "arm_R", col, parts, segs=12)
    wl.make_organic_limb("loota_cuff_R", [
        (-0.70 * s, -0.18 * s, 0.99 * s), (-0.58 * s, -0.37 * s, 0.955 * s)
    ], [0.138 * s, 0.118 * s], blue_steel_armor, "arm_R", col, parts, segs=10)
    _make_rotary_deffgun(
        "loota_deffgun", hand_r,
        brass_mat=aged_brass, barrel_mat=cyan_barrel, collar_mat=cyan_barrel,
        steel_mat=dark_steel, dark_mat=leather, skin_mat=ork_skin,
        bone="arm_R", col=col, parts=parts, scale=s, n_barrels=5
    )

    # Left arm (arm_L): muscular green upper arm + massive riveted blue-steel hydraulic Power Klaw
    wrist_l = (0.64 * s, -0.26 * s, 0.95 * s)
    wl.make_organic_limb("loota_arm_L", [
        j["sh_L"],
        (0.68 * s, -0.06 * s, 1.24 * s),
        (0.76 * s, -0.12 * s, 1.00 * s),
        wrist_l,
    ], [0.16 * s, 0.175 * s, 0.14 * s, 0.115 * s], ork_skin, "arm_L", col, parts, segs=12)
    _make_power_klaw(
        "loota_klaw", wrist_l, j["pack_L"],
        armor_mat=blue_steel_armor, steel_mat=dark_steel, dark_mat=leather,
        bone="arm_L", col=col, parts=parts, scale=s
    )

    wl.join_rig_bake_and_export(
        "ork_loota", parts, col, hooks,
        pelvis_z=j["pelvis_z"], out_glb_path=OUT_GLB, bake_res=1536,
        anim_profile="heavy_right_gun_left_klaw",
        sh_x=j["sh_x"], sh_z=j["sh_z"], hip_x=j["hip_x"]
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.08, radius=4.25, size=640, samples=24)
    print("[ORK_LOOTA] BUILD COMPLETE.")


if __name__ == "__main__":
    build_ork_loota()
