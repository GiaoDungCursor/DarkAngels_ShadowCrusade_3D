"""
Warboss Grimjaw (Evil Sunz Crimson Mega-Armor + 6-Barrel Kustom Shoota + Hydraulic Power Klaw)
Portrait-faithful flagship Ork Boss build matching assets/sprites/units/ork_warboss.png.
Bakes 2048x2048 Cycles RTX PBR maps, exports assets/models/custom/ork_warboss.glb, and renders
both 2x2 Cycles Studio Turntable and 2x2 Action Strip proofs!

Usage:
    blender --background --python tools/build_ork_warboss.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "ork_warboss.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_ork_warboss_turntable.png")
OUT_ACTIONS = os.path.join(QA_DIR, "preview_ork_warboss_actions.png")


def _make_kustom_shoota_6(name, hand_loc, brass_mat, barrel_mat, collar_mat, steel_mat,
                          dark_mat, skin_mat, bone, col, parts, scale=1.42):
    """Colossal coaxial 6-barrel Brass Kustom Shoota rotary gatling + 22-round brass bullet belt."""
    s = scale
    h_vec = Vector(hand_loc)
    gun_orig = (h_vec.x, h_vec.y, h_vec.z + 0.095 * s)
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=gun_orig, forward_dir=(0.0, -1.0, -0.02), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)

    # Clenched bare green Ork fist gripping trigger handle squarely at hand_loc!
    wl.make_bevel_box(f"{name}_fist_palm", (0.148 * s, 0.132 * s, 0.120 * s),
                      loc=pt(-0.02 * s, -0.095 * s, 0.0), rot_deg=box_rot,
                      mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.022 * s)
    for fi, fz in enumerate((-0.036, -0.012, 0.012, 0.036)):
        wl.make_bevel_box(f"{name}_fist_fg{fi}", (0.096 * s, 0.045 * s, 0.025 * s),
                          loc=pt(0.026 * s, -0.095 * s, fz * s), rot_deg=box_rot,
                          mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.006 * s)
    wl.make_bevel_box(f"{name}_grip", (0.075 * s, 0.120 * s, 0.195 * s),
                      loc=pt(-0.03 * s, -0.08 * s, 0.0),
                      rot_deg=(box_rot[0] + 14.0, box_rot[1], box_rot[2]),
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)
    wl.make_bevel_box(f"{name}_stock", (0.175 * s, 0.30 * s, 0.21 * s),
                      loc=pt(-0.23 * s, 0.02 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.018 * s)

    # Massive weathered brass receiver housing + bolted ammo drum chute + 10-tooth gear cog
    wl.make_bevel_box(f"{name}_recv", (0.245 * s, 0.46 * s, 0.265 * s),
                      loc=pt(0.02 * s, 0.075 * s, 0.0), rot_deg=box_rot,
                      mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.020 * s)
    wl.make_bevel_box(f"{name}_eject", (0.042 * s, 0.21 * s, 0.095 * s),
                      loc=pt(0.04 * s, 0.088 * s, -0.125 * s), rot_deg=box_rot,
                      mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_bevel_box(f"{name}_lower_box", (0.195 * s, 0.27 * s, 0.125 * s),
                      loc=pt(0.15 * s, -0.075 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)
    cog_loc = pt(-0.02 * s, 0.078 * s, -0.140 * s)
    wl.make_cyl(f"{name}_cog", 0.088 * s, 0.088 * s, 0.048 * s, 14, loc=cog_loc,
                rot_deg=side_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    for ti in range(10):
        ang = (ti / 10.0) * math.tau
        wl.make_bevel_box(f"{name}_tooth_{ti}", (0.036 * s, 0.028 * s, 0.030 * s),
                          loc=pt((-0.02 + math.cos(ang) * 0.092) * s,
                                 (0.078 + math.sin(ang) * 0.092) * s, -0.140 * s),
                          rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Top heavy carry handle + twin sight rails!
    for sf in (-0.08, 0.14):
        wl.make_bevel_box(f"{name}_hp_{sf:.2f}", (0.10 * s, 0.042 * s, 0.105 * s),
                          loc=pt(sf * s, 0.235 * s, 0.0), rot_deg=box_rot,
                          mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006 * s)
    wl.make_cyl(f"{name}_handle", 0.024 * s, 0.024 * s, 0.25 * s, 10,
                loc=pt(0.03 * s, 0.270 * s, 0.0), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
    for sr in (-0.075, 0.075):
        wl.make_bevel_box(f"{name}_srail_{sr:.2f}", (0.022 * s, 0.36 * s, 0.028 * s),
                          loc=pt(0.04 * s, 0.218 * s, sr * s), rot_deg=box_rot,
                          mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Brass front hub disc bridging receiver -> colossal 6-barrel cluster
    wl.make_cyl(f"{name}_hub", 0.165 * s, 0.158 * s, 0.092 * s, 18,
                loc=pt(0.265 * s, 0.068 * s, 0.0), rot_deg=cyl_rot,
                mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.009 * s)

    # 6 thick dark gunmetal coaxial rotary barrels + hollow bore plugs + drive spindle
    ring_r = 0.086 * s
    b_len = 0.66 * s
    b_start = 0.28 * s
    b_mid = b_start + b_len * 0.5
    b_tip = b_start + b_len
    wl.make_cyl(f"{name}_spindle", 0.025 * s, 0.023 * s, b_len * 1.03, 10,
                loc=pt(b_mid, 0.068 * s, 0.0), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
    for bi in range(6):
        ang = (bi / 6.0) * math.tau + math.pi / 6.0
        su = (0.068 * s) + math.cos(ang) * ring_r
        sr = math.sin(ang) * ring_r
        wl.make_cyl(f"{name}_bbl_{bi}", 0.026 * s, 0.025 * s, b_len, 12,
                    loc=pt(b_mid, su, sr), rot_deg=cyl_rot,
                    mat=barrel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_muzl_{bi}", 0.031 * s, 0.029 * s, 0.056 * s, 12,
                    loc=pt(b_tip - 0.018 * s, su, sr), rot_deg=cyl_rot,
                    mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.003 * s)
        wl.make_cyl(f"{name}_bore_{bi}", 0.016 * s, 0.016 * s, 0.016 * s, 8,
                    loc=pt(b_tip + 0.010 * s, su, sr), rot_deg=cyl_rot,
                    mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)

    # 2 thick bolted brass clamp collars + front sight blade
    for ci, cf in enumerate((0.55 * s, 0.86 * s)):
        wl.make_cyl(f"{name}_col_{ci}", 0.146 * s, 0.146 * s, 0.072 * s, 18,
                    loc=pt(cf, 0.068 * s, 0.0), rot_deg=cyl_rot,
                    mat=collar_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)
        for si in range(6):
            sa = (si / 6.0) * math.tau
            wl.make_sphere(f"{name}_cbolt_{ci}_{si}", 0.015 * s,
                           loc=pt(cf, 0.068 * s + math.cos(sa) * 0.148 * s, math.sin(sa) * 0.148 * s),
                           mat=steel_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)
    wl.make_bevel_box(f"{name}_fsight", (0.028 * s, 0.052 * s, 0.105 * s),
                      loc=pt(0.86 * s, 0.24 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Dramatic drooping 22-round brass bullet belt looping beneath receiver!
    belt_pts = [
        pt(0.12 * s, 0.02 * s, -0.115 * s),
        pt(0.36 * s, -0.10 * s, -0.14 * s),
        pt(0.42 * s, -0.37 * s, -0.12 * s),
        pt(0.20 * s, -0.49 * s, -0.075 * s),
        pt(0.01 * s, -0.32 * s, -0.02 * s),
        pt(-0.10 * s, -0.02 * s, 0.02 * s),
    ]
    wl.make_bevel_box(f"{name}_feed_chute", (0.078 * s, 0.125 * s, 0.11 * s),
                      loc=pt(0.12 * s, 0.02 * s, -0.12 * s), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.009 * s)
    wl.make_cable(f"{name}_belt_spine", belt_pts, radius=0.020 * s, mat=dark_mat,
                  bone=bone, col=col, parts=parts, corrugated=False)
    n_bullets = 22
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
        wl.make_cyl(f"{name}_rnd_{bi}", 0.020 * s, 0.016 * s, 0.104 * s, 8,
                    loc=tuple(pos), rot_deg=b_rot, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
        wl.make_cyl(f"{name}_tip_{bi}", 0.016 * s, 0.004 * s, 0.040 * s, 8,
                    loc=tuple(pos + x_ax * (0.068 * s)), rot_deg=b_rot,
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def _make_pincer_blade(name, pt_fn, sign_up, stations, mat, bone, col, parts, add_teeth=True):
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
    if add_teeth:
        for ti in (1, 2):
            sf0, su0, _, hw0 = stations[ti - 1]
            sf1, su1, _, _ = stations[ti]
            t_bm = bmesh.new()
            sm = (sf0 + sf1) * 0.5
            um = (su0 + su1) * 0.5
            tip_u = um - sign_up * hw0 * 1.15
            b0 = t_bm.verts.new(pt_fn(sm - 0.036, um + sign_up * 0.01, -hw0 * 0.35))
            b1 = t_bm.verts.new(pt_fn(sm + 0.036, um + sign_up * 0.01, -hw0 * 0.35))
            b2 = t_bm.verts.new(pt_fn(sm + 0.036, um + sign_up * 0.01, hw0 * 0.35))
            b3 = t_bm.verts.new(pt_fn(sm - 0.036, um + sign_up * 0.01, hw0 * 0.35))
            vt = t_bm.verts.new(pt_fn(sm + 0.012, tip_u, 0.0))
            t_bm.faces.new((b3, b2, b1, b0))
            t_bm.faces.new((b0, b1, vt))
            t_bm.faces.new((b1, b2, vt))
            t_bm.faces.new((b2, b3, vt))
            t_bm.faces.new((b3, b0, vt))
            wl.finalize_part(t_bm, f"{name}_tooth_{ti}", (0, 0, 0), (0, 0, 0),
                             mat, bone, col, parts, smooth=False)


def _make_warboss_power_klaw(name, wrist_loc, pack_loc, crimson_mat, hazard_mat, steel_mat,
                             brass_mat, glow_mat, dark_mat, bone, col, parts, scale=1.42):
    """Monstrous crimson-iron hydraulic Power Klaw w/ glowing orange-red conduit & jagged pincers."""
    s = scale
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=wrist_loc, forward_dir=(0.12, -0.96, -0.25), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)

    # Massive riveted crimson-iron armored gauntlet housing
    wl.make_bevel_box(f"{name}_cuff", (0.31 * s, 0.38 * s, 0.32 * s),
                      loc=pt(-0.02 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=crimson_mat, bone=bone, col=col, parts=parts, bevel_w=0.026 * s, taper_top=(0.94, 0.96))
    wl.make_bevel_box(f"{name}_haz_trim", (0.335 * s, 0.088 * s, 0.34 * s),
                      loc=pt(-0.15 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=hazard_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * s)
    wl.make_bevel_box(f"{name}_cheek_out", (0.072 * s, 0.33 * s, 0.27 * s),
                      loc=pt(0.015 * s, 0.01 * s, 0.158 * s), rot_deg=box_rot,
                      mat=crimson_mat, bone=bone, col=col, parts=parts, bevel_w=0.016 * s)
    wl.make_bevel_box(f"{name}_knuckle_strap", (0.33 * s, 0.070 * s, 0.30 * s),
                      loc=pt(0.11 * s, 0.01 * s, 0.0), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.010 * s)
    for rf in (-0.10, 0.02, 0.12):
        for ru in (-0.10, 0.10):
            wl.make_sphere(f"{name}_riv_{rf:.2f}_{ru:.2f}", 0.019 * s,
                           loc=pt(rf * s, ru * s, 0.195 * s), mat=brass_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)

    # Glowing orange-red power conduit seated tightly along upper outer gauntlet spine!
    wl.make_cyl(f"{name}_glow_pipe", 0.026 * s, 0.026 * s, 0.28 * s, 10,
                loc=pt(0.01 * s, 0.185 * s, 0.095 * s), rot_deg=cyl_rot,
                mat=glow_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
    for cf in (-0.12 * s, 0.14 * s):
        wl.make_cyl(f"{name}_glow_cap_{cf:.2f}", 0.036 * s, 0.036 * s, 0.045 * s, 10,
                    loc=pt(cf, 0.185 * s, 0.095 * s), rot_deg=cyl_rot,
                    mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)

    # Heavy hydraulic rear cylinder & piston rod connecting forearm -> jaw hinge
    wl.make_cyl(f"{name}_hyd_cyl", 0.050 * s, 0.050 * s, 0.25 * s, 12,
                loc=pt(-0.07 * s, 0.115 * s, 0.195 * s), rot_deg=cyl_rot,
                mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.005 * s)
    wl.make_cyl(f"{name}_hyd_rod", 0.023 * s, 0.023 * s, 0.28 * s, 10,
                loc=pt(0.09 * s, 0.115 * s, 0.195 * s), rot_deg=cyl_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.002 * s)
    wl.make_bevel_box(f"{name}_hyd_mount", (0.116 * s, 0.080 * s, 0.105 * s),
                      loc=pt(0.190 * s, 0.105 * s, 0.160 * s), rot_deg=box_rot,
                      mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * s)

    # Massive circular jaw hinge drum + crimson-stained heavy jagged upper & lower pincers!
    wl.make_cyl(f"{name}_hinge", 0.102 * s, 0.102 * s, 0.29 * s, 16,
                loc=pt(0.175 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.010 * s)
    wl.make_cyl(f"{name}_axle", 0.046 * s, 0.046 * s, 0.34 * s, 10,
                loc=pt(0.175 * s, 0.0, 0.0), rot_deg=side_rot,
                mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.004 * s)
    upper_st = [
        (0.165 * s, 0.060 * s, 0.118 * s, 0.060 * s),
        (0.33 * s, 0.140 * s, 0.112 * s, 0.050 * s),
        (0.50 * s, 0.118 * s, 0.092 * s, 0.040 * s),
        (0.64 * s, 0.025 * s, 0.042 * s, 0.018 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_up", pt, 1.0, upper_st, crimson_mat, bone, col, parts, add_teeth=True)
    lower_st = [
        (0.165 * s, -0.060 * s, 0.118 * s, 0.062 * s),
        (0.34 * s, -0.158 * s, 0.108 * s, 0.052 * s),
        (0.53 * s, -0.130 * s, 0.088 * s, 0.040 * s),
        (0.67 * s, -0.032 * s, 0.038 * s, 0.018 * s),
    ]
    _make_pincer_blade(f"{name}_jaw_lo", pt, -1.0, lower_st, steel_mat, bone, col, parts, add_teeth=True)

    # Corrugated power feed cable looping cleanly directly into dorsal ammo crate side
    p0 = Vector(pt(-0.15 * s, 0.12 * s, 0.15 * s))
    p_end = Vector(pack_loc) + Vector((0.02 * s, -0.02 * s, 0.05 * s))
    wl.make_cable(f"{name}_hose", [
        tuple(p0),
        (p0.x + 0.14 * s, p0.y + 0.24 * s, p0.z + 0.12 * s),
        (p_end.x + 0.15 * s, p_end.y + 0.02 * s, p_end.z - 0.10 * s),
        tuple(p_end),
    ], radius=0.026 * s, mat=dark_mat, bone=bone, col=col, parts=parts, corrugated=True)


def build_ork_warboss():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("ork_warboss")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB blood-stained Evil Sunz Mega-Armor matching ork_warboss.png
    ork_skin = wl.make_procedural_flesh(
        hooks, "wb_skin",
        base_col=(0.085, 0.165, 0.042, 1.0),
        crease_col=(0.016, 0.038, 0.009, 1.0),
        rough_base=0.68
    )
    crimson_mega = wl.make_procedural_ceramite(
        hooks, "wb_crimson_mega",
        base_col=(0.170, 0.028, 0.022, 1.0),
        grime_col=(0.048, 0.009, 0.007, 1.0),
        wear_col=(0.240, 0.215, 0.195, 1.0),
        rough_base=0.52, metallic=0.46, chip_scale=16.0
    )
    hazard = wl.make_procedural_hazard(
        hooks, "wb_hazard",
        yellow_col=(0.38, 0.23, 0.024, 1.0),
        black_col=(0.018, 0.018, 0.018, 1.0),
        grime_col=(0.065, 0.015, 0.010, 1.0),
        stripe_scale=9.0, rough_base=0.62, metallic=0.18
    )
    aged_brass = wl.make_procedural_gold(
        hooks, "wb_brass",
        base_col=(0.36, 0.22, 0.060, 1.0),
        tarnish_col=(0.080, 0.045, 0.013, 1.0),
        rough_base=0.42
    )
    dark_steel = wl.make_procedural_steel(
        hooks, "wb_steel",
        base_col=(0.088, 0.084, 0.082, 1.0),
        dark_col=(0.018, 0.016, 0.015, 1.0),
        rough_base=0.44
    )
    leather = wl.make_procedural_leather(
        hooks, "wb_leather",
        base_col=(0.115, 0.052, 0.022, 1.0),
        dark_col=(0.028, 0.012, 0.005, 1.0)
    )
    war_rag = wl.make_procedural_cloth(
        hooks, "wb_war_rag",
        base_col=(0.145, 0.022, 0.018, 1.0),
        fold_dark=(0.036, 0.006, 0.005, 1.0),
        hem_grime=(0.065, 0.042, 0.024, 1.0)
    )
    ivory = wl.make_procedural_ceramite(
        hooks, "wb_ivory",
        base_col=(0.30, 0.23, 0.13, 1.0),
        grime_col=(0.072, 0.045, 0.022, 1.0),
        wear_col=(0.38, 0.30, 0.19, 1.0),
        rough_base=0.64, metallic=0.0, chip_scale=18.0
    )
    eye_red = wl.make_procedural_emissive(
        hooks, "wb_eye_red",
        core_col=(0.92, 0.06, 0.02, 1.0),
        vein_col=(1.0, 0.30, 0.06, 1.0),
        strength=2.35
    )
    klaw_glow = wl.make_procedural_emissive(
        hooks, "wb_klaw_glow",
        core_col=(0.95, 0.18, 0.02, 1.0),
        vein_col=(1.0, 0.58, 0.14, 1.0),
        strength=2.25
    )

    s = 1.42
    j = wl.make_ork_base_body(
        "wb", ork_skin, crimson_mega, hazard, dark_steel, leather, ivory, eye_red,
        col, parts, scale_m=s, armored_legs=True, iron_helm=True,
        bosspole=True, ammo_pack=True, chest_straps=False, brass_mat=aged_brass
    )

    # Extra Warboss Grimjaw flagship silhouette accents!
    # 1. Hazard corner stripe on right pauldron + extra brass boss spikes
    wl.make_bevel_box("wb_rp_haz", (0.13 * s, 0.235 * s, 0.074 * s),
                      loc=(-(j["sh_x"] + 0.26 * s), -0.04 * s, j["sh_z"] + 0.24 * s),
                      rot_deg=(0, -34, 0), mat=hazard, bone="arm_R", col=col, parts=parts, bevel_w=0.010 * s)
    # 2. Trophy skull belt buckle centerpiece + tattered crimson war-tabard behind armored fauld
    wl.make_skull("wb_belt_skull", (0.0, -0.29 * s, 0.84 * s), 1.05 * s, aged_brass, "pelvis", col, parts)
    wl.make_draped_cape("wb_loin", 0.28 * s, 0.38 * s, 0.44 * s, -0.05 * s,
                        loc=(0.0, -0.25 * s, 0.62 * s), rot_deg=(0, 0, 0),
                        mat=war_rag, bone="pelvis", col=col, parts=parts, folds=4, tattered=True)
    # 3. Reinforced iron-tooth jawplate spikes + triple helm crest spikes
    for tx in (-0.11, -0.04, 0.04, 0.11):
        wl.make_cyl(f"wb_jtooth_{tx:.2f}", 0.022 * s, 0.005 * s, 0.085 * s, 6,
                    loc=(tx * s, -0.45 * s, 1.54 * s), rot_deg=(12, 0, 0),
                    mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.0)
    for sx in (-0.10, 0.0, 0.10):
        wl.make_cyl(f"wb_hsp_{sx:.2f}", 0.030 * s, 0.006 * s, 0.155 * s, 6,
                    loc=(sx * s, -0.24 * s, 1.81 * s), rot_deg=(-8, sx * 65, 0),
                    mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.0)
    # 4. Bosspole crossbar war-rag pennants hanging beneath the 3 trophy skulls!
    for px in (-0.20, 0.20):
        wl.make_draped_cape(f"wb_bp_rag_{px:.2f}", 0.14 * s, 0.18 * s, 0.42 * s, 0.08 * s,
                            loc=(px * s, 0.35 * s, 2.00 * s), rot_deg=(6, 0, 0),
                            mat=war_rag, bone="torso", col=col, parts=parts, folds=3, tattered=True)
    wl.make_cyl("wb_bp_center_pole", 0.038 * s, 0.028 * s, 0.62 * s, 8,
                loc=(0.0, 0.32 * s, 1.82 * s), rot_deg=(10, 0, 0),
                mat=dark_steel, bone="torso", col=col, parts=parts, bevel_w=0.004 * s)

    # Right arm (arm_R): armored crimson cuff + colossal 6-barrel Brass Kustom Shoota!
    hand_r = (-0.54 * s, -0.44 * s, 0.94 * s)
    wl.make_organic_limb("wb_arm_R", [
        j["sh_R"],
        (-0.68 * s, -0.06 * s, 1.24 * s),
        (-0.74 * s, -0.14 * s, 1.00 * s),
        hand_r,
    ], [0.17 * s, 0.18 * s, 0.142 * s, 0.112 * s], ork_skin, "arm_R", col, parts, segs=12)
    wl.make_organic_limb("wb_cuff_R", [
        (-0.70 * s, -0.18 * s, 0.99 * s), (-0.58 * s, -0.37 * s, 0.955 * s)
    ], [0.146 * s, 0.126 * s], crimson_mega, "arm_R", col, parts, segs=10)
    _make_kustom_shoota_6(
        "wb_kustom_shoota", hand_r,
        brass_mat=aged_brass, barrel_mat=dark_steel, collar_mat=aged_brass,
        steel_mat=dark_steel, dark_mat=leather, skin_mat=ork_skin,
        bone="arm_R", col=col, parts=parts, scale=s
    )

    # Left arm (arm_L): monstrous crimson-iron hydraulic Power Klaw w/ glowing orange-red conduit!
    wrist_l = (0.64 * s, -0.26 * s, 0.95 * s)
    wl.make_organic_limb("wb_arm_L", [
        j["sh_L"],
        (0.68 * s, -0.06 * s, 1.24 * s),
        (0.76 * s, -0.12 * s, 1.00 * s),
        wrist_l,
    ], [0.17 * s, 0.185 * s, 0.148 * s, 0.122 * s], ork_skin, "arm_L", col, parts, segs=12)
    _make_warboss_power_klaw(
        "wb_power_klaw", wrist_l, j["pack_L"],
        crimson_mat=crimson_mega, hazard_mat=hazard, steel_mat=dark_steel,
        brass_mat=aged_brass, glow_mat=klaw_glow, dark_mat=leather,
        bone="arm_L", col=col, parts=parts, scale=s
    )

    joined, arm_obj = wl.join_rig_bake_and_export(
        "ork_warboss", parts, col, hooks,
        pelvis_z=j["pelvis_z"], out_glb_path=OUT_GLB, bake_res=2048,
        anim_profile="heavy_right_gun_left_klaw",
        sh_x=j["sh_x"], sh_z=j["sh_z"], hip_x=j["hip_x"]
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.56, radius=5.8, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.56, radius=5.8, size=512, samples=16)
    print("[ORK_WARBOSS] BUILD COMPLETE.")


if __name__ == "__main__":
    build_ork_warboss()
