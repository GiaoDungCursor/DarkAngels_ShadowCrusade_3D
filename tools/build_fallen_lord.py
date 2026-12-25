"""
Boss: Fallen Lord Malakor — Obsidian-Black & Burnished Gold Indomitus Terminator
Portrait-faithful Blender 5.3 + Cycles RTX PBR build matching assets/sprites/units/fallen_lord.png.
Coaxial Warp Greatsword in right gauntlet + wrist-mounted twin-barrel Storm Bolter on left wrist!

Usage:
    blender --background --python tools/build_fallen_lord.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "fallen_lord.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_fallen_lord_turntable.png"
OUT_ACTIONS = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_fallen_lord_actions.png"


def make_terminator_pauldron(name, side, loc, armor_mat, gold_mat, under_mat, bone, col, parts):
    """Heavy curved Indomitus Terminator shoulder pad w/ stepped riveted burnished gold rim."""
    bm = bmesh.new()
    u_segs, v_segs = 12, 8
    r = 0.285
    grid = []
    for v in range(v_segs + 1):
        fv = v / v_segs
        phi = (fv - 0.5) * math.radians(156.0)
        cp = math.cos(phi)
        y = math.sin(phi) * 0.24
        row = []
        for u in range(u_segs + 1):
            fu = u / u_segs
            ang = (-0.24 + fu * 0.86) * math.pi * side
            rr = r * (0.42 + 0.58 * max(0.0, cp))
            row.append(bm.verts.new((math.sin(ang) * rr, y, math.cos(ang) * rr)))
        grid.append(row)
    for v in range(v_segs):
        for u in range(u_segs):
            if side > 0:
                bm.faces.new((grid[v][u], grid[v + 1][u], grid[v + 1][u + 1], grid[v][u + 1]))
            else:
                bm.faces.new((grid[v][u], grid[v][u + 1], grid[v + 1][u + 1], grid[v + 1][u]))
    wl.finalize_part(bm, f"{name}_shell", loc, (0, 0, 0), armor_mat, bone, col, parts,
                     smooth=True, solidify=0.062, subsurf=1)

    for sy in (-0.22, 0.22):
        bm_r = bmesh.new()
        pts_in, pts_out = [], []
        for u in range(u_segs + 1):
            fu = u / u_segs
            ang = (-0.24 + fu * 0.86) * math.pi * side
            r_in = r * 0.44
            r_out = r * 0.56
            pts_in.append(bm_r.verts.new((math.sin(ang) * r_in, sy, math.cos(ang) * r_in)))
            pts_out.append(bm_r.verts.new((math.sin(ang) * r_out, sy, math.cos(ang) * r_out)))
        for u in range(u_segs):
            bm_r.faces.new((pts_in[u], pts_out[u], pts_out[u + 1], pts_in[u + 1]))
        wl.finalize_part(bm_r, f"{name}_edge_{sy:.2f}", loc, (0, 0, 0), gold_mat, bone, col, parts,
                         smooth=True, solidify=0.058)

    bm_l = bmesh.new()
    segs = 12
    ring_i, ring_o = [], []
    for s in range(segs):
        a = (s / segs) * math.tau
        sx = math.sin(a) * 0.265 + side * 0.06
        sy = math.cos(a) * 0.23
        ring_o.append(bm_l.verts.new((sx, sy, -0.05)))
        ring_i.append(bm_l.verts.new((sx * 0.80, sy * 0.82, -0.05)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm_l.faces.new((ring_i[s], ring_o[s], ring_o[sn], ring_i[sn]))
    wl.finalize_part(bm_l, f"{name}_lip", loc, (0, 0, 0), gold_mat, bone, col, parts,
                     smooth=True, solidify=0.052)

    for i in range(6):
        ang = (-0.16 + i * 0.14) * math.pi * side
        for sy in (-0.215, 0.215):
            wl.make_sphere(f"{name}_riv_{i}_{sy:.2f}", 0.019,
                           loc=(loc[0] + math.sin(ang) * 0.21, loc[1] + sy, loc[2] + math.cos(ang) * 0.21),
                           mat=gold_mat, bone=bone, col=col, parts=parts, segs=8, rings=6)

    wl.make_sphere(f"{name}_core", 0.215, loc=(loc[0] + side * 0.02, loc[1], loc[2] - 0.01),
                   scale=(1.04, 0.94, 0.94), mat=armor_mat, bone=bone, col=col, parts=parts, segs=12, rings=8)
    wl.make_cyl(f"{name}_seal", 0.145, 0.145, 0.14, 10, loc=(loc[0], loc[1], loc[2] - 0.14),
                mat=under_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)


def make_corrupted_crux(loc, side, iron_mat, skull_mat, gold_mat, bone, col, parts):
    """Corrupted dark-iron Crux Terminatus Maltese cross + central skull on left pauldron."""
    cx, cy, cz = loc
    for ang_deg in (0, 90, 180, 270):
        ar = math.radians(ang_deg)
        oy = math.sin(ar) * 0.088
        oz = math.cos(ar) * 0.088
        wl.make_bevel_box(f"fl_crux_arm_{ang_deg}", (0.045, 0.092, 0.115),
                          loc=(cx, cy + oy, cz + oz), rot_deg=(ang_deg, 18 * side, 0),
                          mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.009, taper_top=(1.0, 0.65))
    wl.make_skull("fl_crux_skull", (cx + side * 0.032, cy, cz + 0.006), 1.05, skull_mat, bone, col, parts)
    wl.make_cyl("fl_crux_halo", 0.135, 0.135, 0.022, 16, loc=(cx - side * 0.012, cy, cz),
                rot_deg=(0, 90, 0), mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)


def make_winged_sword_emblem(loc, side, mat, bone, col, parts):
    """Winged-Sword relief mounted flush on right Terminator pauldron."""
    cx, cy, cz = loc
    wl.make_bevel_box("fl_pauld_sword", (0.035, 0.030, 0.24), loc=(cx, cy, cz),
                      rot_deg=(0, 16 * side, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    wl.make_bevel_box("fl_pauld_guard", (0.035, 0.105, 0.026), loc=(cx, cy, cz + 0.05),
                      rot_deg=(0, 16 * side, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    for dy in (-1, 1):
        for i in range(4):
            wl.make_bevel_box(f"fl_pauld_wing_{dy}_{i}", (0.030, 0.115 - i * 0.018, 0.026),
                              loc=(cx + side * 0.006, cy + dy * (0.082 - i * 0.008), cz + 0.04 - i * 0.034),
                              rot_deg=(dy * (22 - i * 10), 16 * side, 0),
                              mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.004)


def build_fallen_lord():
    wl.clear_scene()
    wl.setup_cycles(samples=28, device_pref="CUDA")
    col = wl.ensure_collection("fallen_lord")
    parts = []
    hooks = wl.MaterialHooks()
    S = 1.32  # Towering Boss scale matching Fallen Lord Malakor!

    # TRUE LINEAR grimdark obsidian-black, burnished gold & blood-crimson (fallen_lord.png)
    obsidian_armor = wl.make_procedural_ceramite(
        hooks, "fl_obsidian",
        base_col=(0.024, 0.025, 0.032, 1.0),
        grime_col=(0.008, 0.009, 0.012, 1.0),
        wear_col=(0.18, 0.19, 0.23, 1.0),
        rough_base=0.52, metallic=0.22, chip_scale=24.0
    )
    dark_steel = wl.make_procedural_steel(
        hooks, "fl_dark_steel",
        base_col=(0.010, 0.012, 0.016, 1.0),
        dark_col=(0.003, 0.004, 0.006, 1.0), rough_base=0.46
    )
    burnished_gold = wl.make_procedural_gold(
        hooks, "fl_gold",
        base_col=(0.58, 0.36, 0.08, 1.0),
        tarnish_col=(0.12, 0.07, 0.016, 1.0), rough_base=0.34
    )
    blood_crimson = wl.make_procedural_cloth(
        hooks, "fl_crimson_cloth",
        base_col=(0.18, 0.018, 0.022, 1.0),
        fold_dark=(0.038, 0.004, 0.005, 1.0),
        hem_grime=(0.08, 0.022, 0.020, 1.0)
    )
    gunmetal = wl.make_procedural_steel(
        hooks, "fl_gunmetal",
        base_col=(0.068, 0.072, 0.082, 1.0),
        dark_col=(0.014, 0.016, 0.020, 1.0), rough_base=0.42
    )
    undersuit = wl.make_procedural_steel(
        hooks, "fl_undersuit",
        base_col=(0.022, 0.024, 0.028, 1.0),
        dark_col=(0.006, 0.006, 0.008, 1.0), rough_base=0.68
    )
    leather = wl.make_procedural_leather(
        hooks, "fl_leather",
        base_col=(0.12, 0.042, 0.022, 1.0),
        dark_col=(0.035, 0.012, 0.007, 1.0)
    )
    wax_red = wl.make_procedural_ceramite(
        hooks, "fl_wax_red",
        base_col=(0.28, 0.020, 0.022, 1.0),
        grime_col=(0.08, 0.006, 0.006, 1.0),
        wear_col=(0.48, 0.08, 0.06, 1.0), rough_base=0.52, metallic=0.04
    )
    crimson_emblem = wl.make_procedural_ceramite(
        hooks, "fl_emblem_red",
        base_col=(0.30, 0.024, 0.028, 1.0),
        grime_col=(0.08, 0.008, 0.008, 1.0),
        wear_col=(0.52, 0.12, 0.10, 1.0), rough_base=0.50, metallic=0.14
    )
    parchment = wl.make_procedural_cloth(
        hooks, "fl_parchment",
        base_col=(0.36, 0.28, 0.18, 1.0),
        fold_dark=(0.12, 0.08, 0.04, 1.0),
        hem_grime=(0.18, 0.12, 0.07, 1.0)
    )
    crux_iron = wl.make_procedural_ceramite(
        hooks, "fl_crux_iron",
        base_col=(0.09, 0.095, 0.11, 1.0),
        grime_col=(0.022, 0.024, 0.030, 1.0),
        wear_col=(0.30, 0.32, 0.36, 1.0), rough_base=0.52, metallic=0.55
    )
    warp_blade = wl.make_procedural_emissive(
        hooks, "fl_warp_blade",
        core_col=(0.76, 0.06, 0.88, 1.0),
        vein_col=(1.0, 0.56, 1.0, 1.0), strength=1.55
    )
    optic_red = wl.make_procedural_emissive(
        hooks, "fl_optic_red",
        core_col=(0.98, 0.05, 0.03, 1.0),
        vein_col=(1.0, 0.32, 0.10, 1.0), strength=2.2
    )
    ammo_slit = wl.make_procedural_emissive(
        hooks, "fl_ammo_slit",
        core_col=(0.95, 0.62, 0.08, 1.0),
        vein_col=(1.0, 0.84, 0.32, 1.0), strength=1.6
    )

    # -----------------------------------------------------------------------
    # 1. Towering Contraposto Indomitus Terminator Legs (grounded at z=0)
    # -----------------------------------------------------------------------
    for side, bn, foot_yaw, hip_x, knee_y in ((-1.0, "leg_R", -24.0, -0.35, -0.05), (1.0, "leg_L", 28.0, 0.36, -0.08)):
        wl.make_bevel_box(f"fl_sab_sole_{bn}", (0.31, 0.46, 0.068),
                          loc=(hip_x * 1.12, -0.04, 0.034), rot_deg=(0, 0, foot_yaw),
                          mat=gunmetal, bone=bn, col=col, parts=parts, bevel_w=0.016)
        wl.make_loft(f"fl_sab_toe_{bn}", [
            {"z": 0.04, "rx": 0.155, "ry": 0.225, "sq": 0.72},
            {"z": 0.115, "rx": 0.142, "ry": 0.195, "oy": 0.02, "sq": 0.76},
            {"z": 0.165, "rx": 0.118, "ry": 0.135, "oy": 0.05, "sq": 0.80},
        ], segs=14, loc=(hip_x * 1.12, -0.05, 0.0), rot_deg=(0, 0, foot_yaw),
            mat=obsidian_armor, bone=bn, col=col, parts=parts, subsurf=1)
        wl.make_bevel_box(f"fl_sab_band_{bn}", (0.29, 0.16, 0.095),
                          loc=(hip_x * 1.12, -0.10, 0.12), rot_deg=(12, 0, foot_yaw),
                          mat=burnished_gold, bone=bn, col=col, parts=parts, bevel_w=0.015)

        wl.make_loft(f"fl_greave_{bn}", [
            {"z": 0.13, "rx": 0.195, "ry": 0.215, "sq": 0.76},
            {"z": 0.30, "rx": 0.172, "ry": 0.186, "oy": -0.01, "sq": 0.78},
            {"z": 0.56, "rx": 0.156, "ry": 0.165, "oy": -0.02, "sq": 0.80},
        ], segs=14, loc=(hip_x * 1.08, -0.02, 0.0), rot_deg=(4, -side * 5, foot_yaw * 0.55),
            mat=obsidian_armor, bone=bn, col=col, parts=parts, subsurf=1)
        wl.make_bevel_box(f"fl_shin_ridge_{bn}", (0.068, 0.08, 0.38),
                          loc=(hip_x * 1.08, -0.195, 0.36), rot_deg=(6, 0, foot_yaw * 0.6),
                          mat=burnished_gold, bone=bn, col=col, parts=parts, bevel_w=0.014)
        if side < 0:
            wl.make_eagle_wing("fl_rshin_wing", -1, (hip_x * 1.08, -0.22, 0.30), (0, 0, foot_yaw * 0.6),
                               burnished_gold, bn, col, parts, feathers=4, span=0.17, height=0.14)
            wl.make_eagle_wing("fl_rshin_wing", 1, (hip_x * 1.08, -0.22, 0.30), (0, 0, foot_yaw * 0.6),
                               burnished_gold, bn, col, parts, feathers=4, span=0.17, height=0.14)
        for px in (-0.08, 0.08):
            wl.make_cyl(f"fl_piston_{bn}_{px:.2f}", 0.024, 0.022, 0.34, 8,
                        loc=(hip_x * 1.08 + px, 0.17, 0.30), rot_deg=(-8, 0, 0),
                        mat=gunmetal, bone=bn, col=col, parts=parts, bevel_w=0.004)
        wl.make_bevel_box(f"fl_calf_vent_{bn}", (0.20, 0.09, 0.16),
                          loc=(hip_x * 1.08, 0.17, 0.44), mat=dark_steel, bone=bn, col=col, parts=parts, bevel_w=0.016)

        wl.make_cyl(f"fl_ujoint_{bn}", 0.135, 0.135, 0.14, 12,
                    loc=(hip_x, knee_y + 0.02, 0.56), mat=undersuit, bone=bn, col=col, parts=parts, bevel_w=0.008)
        wl.make_sphere(f"fl_poleyn_{bn}", 0.155, loc=(hip_x, knee_y - 0.115, 0.57),
                       scale=(1.05, 0.85, 1.08), mat=obsidian_armor, bone=bn, col=col, parts=parts, segs=12, rings=8)
        wl.make_cyl(f"fl_poleyn_trim_{bn}", 0.150, 0.145, 0.045, 14,
                    loc=(hip_x, knee_y - 0.125, 0.57), rot_deg=(90, 0, 0),
                    mat=burnished_gold, bone=bn, col=col, parts=parts, bevel_w=0.008)
        if side < 0:
            wl.make_skull("fl_rknee_skull", (hip_x, knee_y - 0.215, 0.575), 0.78, burnished_gold, bn, col, parts)
        else:
            wl.make_purity_seal("fl_lknee_seal", (hip_x + 0.16, knee_y - 0.06, 0.48), (0, -25, 22),
                                wax_red, parchment, bn, col, parts, scale=0.82)

        wl.make_loft(f"fl_thigh_{bn}", [
            {"z": 0.58, "rx": 0.150, "ry": 0.162, "sq": 0.78},
            {"z": 0.88, "rx": 0.175, "ry": 0.185, "sq": 0.76},
        ], segs=12, loc=(hip_x * 0.94, 0.0, 0.0), rot_deg=(-4, side * 6, 0),
            mat=obsidian_armor, bone=bn, col=col, parts=parts, subsurf=1)
        wl.make_bevel_box(f"fl_thigh_strip_{bn}", (0.14, 0.09, 0.26),
                          loc=(hip_x * 0.94, -0.155, 0.75), rot_deg=(-6, side * 8, 0),
                          mat=burnished_gold, bone=bn, col=col, parts=parts, bevel_w=0.014)

    # -----------------------------------------------------------------------
    # 2. Pelvis, Skull Belt, Tassets, Cincture, Reliquary & Blood-Crimson Tabard
    # -----------------------------------------------------------------------
    wl.make_bevel_box("fl_pelvis_core", (0.58, 0.40, 0.20), loc=(0, 0.0, 0.90),
                      mat=undersuit, bone="pelvis", col=col, parts=parts, bevel_w=0.025)
    wl.make_bevel_box("fl_belt_main", (0.64, 0.44, 0.13), loc=(0, -0.01, 0.95),
                      mat=burnished_gold, bone="pelvis", col=col, parts=parts, bevel_w=0.022)
    wl.make_bevel_box("fl_belt_buckle", (0.20, 0.11, 0.17), loc=(0, -0.23, 0.95),
                      mat=burnished_gold, bone="pelvis", col=col, parts=parts, bevel_w=0.018)
    wl.make_skull("fl_belt_skull", (0, -0.285, 0.955), 0.92, burnished_gold, "pelvis", col, parts)
    wl.make_cyl("fl_belt_wax", 0.048, 0.044, 0.032, 10, loc=(0.15, -0.24, 0.95), rot_deg=(90, 0, 0),
                mat=wax_red, bone="pelvis", col=col, parts=parts)
    for sx in (-0.28, 0.28):
        wl.make_bevel_box(f"fl_tasset_{sx:.2f}", (0.22, 0.28, 0.26), loc=(sx * 1.15, -0.06, 0.84),
                          rot_deg=(12, -sx * 48, 0), mat=obsidian_armor, bone="pelvis", col=col, parts=parts, bevel_w=0.020)
        wl.make_bevel_box(f"fl_pouch_{sx:.2f}", (0.14, 0.12, 0.16), loc=(sx * 0.95, -0.20, 0.93),
                          mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.018)

    wl.make_cable("fl_cincture_rope", [
        (-0.26, -0.21, 0.90), (-0.10, -0.25, 0.84), (0.0, -0.26, 0.72), (-0.08, -0.27, 0.54)
    ], radius=0.016, mat=burnished_gold, bone="pelvis", col=col, parts=parts, corrugated=True)
    wl.make_bevel_box("fl_reliquary_box", (0.12, 0.08, 0.22), loc=(0.16, -0.26, 0.71),
                      rot_deg=(8, -6, 0), mat=burnished_gold, bone="pelvis", col=col, parts=parts, bevel_w=0.014, taper_top=(0.8, 0.8))
    wl.make_bevel_box("fl_reliquary_inset", (0.075, 0.09, 0.14), loc=(0.16, -0.265, 0.71),
                      rot_deg=(8, -6, 0), mat=dark_steel, bone="pelvis", col=col, parts=parts, bevel_w=0.006)

    wl.make_draped_cape("fl_tabard_front", 0.34, 0.48, 0.74, -0.10,
                        loc=(0.0, -0.22, 0.92), rot_deg=(0, 0, 0), mat=blood_crimson,
                        bone="pelvis", col=col, parts=parts, folds=4, tattered=True, asym_x=0.05)

    # -----------------------------------------------------------------------
    # 3. Massive Obsidian Cuirass, Crimson Diagonal Sash, Dorsal Hood Arch & Heraldic Wings!
    # -----------------------------------------------------------------------
    wl.make_loft("fl_ab_rib", [
        {"z": 0.95, "rx": 0.26, "ry": 0.21, "sq": 0.76},
        {"z": 1.12, "rx": 0.31, "ry": 0.25, "sq": 0.76},
    ], segs=14, mat=undersuit, bone="torso", col=col, parts=parts, subsurf=1)
    wl.make_loft("fl_chest_cuirass", [
        {"z": 1.06, "rx": 0.33, "ry": 0.24, "oy": -0.01, "sq": 0.62},
        {"z": 1.28, "rx": 0.45, "ry": 0.29, "oy": -0.04, "sq": 0.56},
        {"z": 1.50, "rx": 0.48, "ry": 0.31, "oy": -0.02, "sq": 0.56},
        {"z": 1.62, "rx": 0.42, "ry": 0.28, "oy": 0.00, "sq": 0.62},
    ], segs=16, mat=obsidian_armor, bone="torso", col=col, parts=parts, subsurf=1)

    wl.make_bevel_box("fl_gorget_collar", (0.50, 0.22, 0.14), loc=(0, -0.20, 1.53),
                      rot_deg=(14, 0, 0), mat=obsidian_armor, bone="torso", col=col, parts=parts, bevel_w=0.025)
    wl.make_bevel_box("fl_gorget_trim", (0.52, 0.24, 0.045), loc=(0, -0.21, 1.59),
                      rot_deg=(14, 0, 0), mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.010)
    for vx in (-0.11, -0.04, 0.04, 0.11):
        wl.make_bevel_box(f"fl_gorget_slot_{vx:.2f}", (0.024, 0.06, 0.075), loc=(vx, -0.30, 1.52),
                          rot_deg=(14, 0, 0), mat=undersuit, bone="torso", col=col, parts=parts, bevel_w=0.003)

    # Golden Winged-Sword Imperialis on Chest
    wl.make_eagle_wing("fl_imp_wing", -1, (-0.03, -0.33, 1.35), (6, 0, 0), burnished_gold, "torso", col, parts, feathers=6, span=0.35, height=0.18)
    wl.make_eagle_wing("fl_imp_wing", 1, (0.03, -0.33, 1.35), (6, 0, 0), burnished_gold, "torso", col, parts, feathers=6, span=0.35, height=0.18)
    wl.make_bevel_box("fl_imp_sword", (0.038, 0.052, 0.30), loc=(0, -0.345, 1.34), mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("fl_imp_guard", (0.12, 0.056, 0.032), loc=(0, -0.35, 1.40), mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.006)

    # Blood-crimson diagonal chest sash + skull clasp + purity seal
    wl.make_draped_cape("fl_breast_sash", 0.18, 0.28, 0.56, -0.04,
                        loc=(0.24, -0.255, 1.48), rot_deg=(4, 0, -28), mat=blood_crimson,
                        bone="torso", col=col, parts=parts, folds=3, tattered=False, asym_x=-0.18)
    wl.make_cyl("fl_clasp_ring", 0.072, 0.068, 0.032, 14, loc=(0.28, -0.29, 1.44), rot_deg=(88, 0, -18),
                mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.006)
    wl.make_skull("fl_clasp_skull", (0.28, -0.315, 1.44), 0.72, burnished_gold, "torso", col, parts)
    wl.make_purity_seal("fl_chest_seal", (0.34, -0.27, 1.34), (0, 0, -18), wax_red, parchment, "torso", col, parts, scale=0.88)

    # Raised Terminator Dorsal Hood Arch + Rear Exhaust Carapace
    wl.make_bevel_box("fl_term_roof", (0.64, 0.46, 0.10), loc=(0, 0.08, 1.88),
                      mat=obsidian_armor, bone="torso", col=col, parts=parts, bevel_w=0.032, taper_top=(0.90, 0.90))
    for sx in (-0.30, 0.30):
        wl.make_bevel_box(f"fl_arch_wall_{sx:.2f}", (0.12, 0.42, 0.36), loc=(sx, 0.08, 1.70),
                          mat=obsidian_armor, bone="torso", col=col, parts=parts, bevel_w=0.024)
        wl.make_bevel_box(f"fl_arch_trim_{sx:.2f}", (0.042, 0.06, 0.34), loc=(sx * 0.90, -0.14, 1.68),
                          mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.008)
        wl.make_bevel_box(f"fl_rear_vent_{sx:.2f}", (0.20, 0.24, 0.30), loc=(sx * 0.92, 0.36, 1.56),
                          rot_deg=(-12, sx * 24, 0), mat=dark_steel, bone="torso", col=col, parts=parts, bevel_w=0.024, taper_top=(0.82, 0.85))
        for lz in (-0.06, 0.0, 0.06):
            wl.make_bevel_box(f"fl_rear_louver_{sx:.2f}_{lz:.2f}", (0.14, 0.05, 0.024),
                              loc=(sx * 0.94, 0.47, 1.56 + lz), rot_deg=(-12, sx * 24, 0),
                              mat=gunmetal, bone="torso", col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box("fl_pack_core", (0.50, 0.24, 0.56), loc=(0, 0.33, 1.38),
                      mat=dark_steel, bone="torso", col=col, parts=parts, bevel_w=0.030)
    wl.make_bevel_box("fl_spine_trim", (0.10, 0.06, 0.48), loc=(0, 0.45, 1.38),
                      mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.010)
    for rz in (1.20, 1.38, 1.56):
        wl.make_sphere(f"fl_rear_riv_{rz:.2f}", 0.024, loc=(0, 0.48, rz), mat=gunmetal, bone="torso", col=col, parts=parts, segs=8, rings=6)

    # Golden Winged-Sword Heraldic Crest atop Terminator carapace!
    wl.make_cyl("fl_crest_plinth", 0.075, 0.055, 0.12, 10, loc=(0, 0.06, 1.97), mat=burnished_gold, bone="torso", col=col, parts=parts)
    wl.make_bevel_box("fl_crest_sword", (0.046, 0.048, 0.34), loc=(0, 0.06, 2.13), mat=burnished_gold, bone="torso", col=col, parts=parts, bevel_w=0.008)
    wl.make_eagle_wing("fl_crest_wing", -1, (-0.02, 0.06, 2.02), (0, 0, 0), burnished_gold, "torso", col, parts, feathers=9, span=0.52, height=0.46)
    wl.make_eagle_wing("fl_crest_wing", 1, (0.02, 0.06, 2.02), (0, 0, 0), burnished_gold, "torso", col, parts, feathers=9, span=0.52, height=0.46)

    # Wide Billowing Tattered Blood-Crimson War-Cape draping dramatically down back (+Y)!
    wl.make_draped_cape("fl_war_cape", 0.84, 1.28, 1.52, 0.50,
                        loc=(0, 0.26, 1.62), rot_deg=(0, 0, 0), mat=blood_crimson,
                        bone="cape", col=col, parts=parts, folds=7, tattered=True)

    # -----------------------------------------------------------------------
    # 4. Blood-Crimson Hooded Cowl + Obsidian Terminator Helmet w/ Blazing Red Lenses
    # -----------------------------------------------------------------------
    hx, hy, hz = 0.0, -0.04, 1.56
    wl.make_cyl("fl_neck", 0.13, 0.12, 0.12, 12, loc=(hx, hy, hz - 0.02), mat=undersuit, bone="head", col=col, parts=parts)
    wl.make_loft("fl_helm", [
        {"z": 0.00, "rx": 0.145, "ry": 0.165, "sq": 0.78},
        {"z": 0.11, "rx": 0.155, "ry": 0.178, "oy": -0.015, "sq": 0.76},
        {"z": 0.22, "rx": 0.138, "ry": 0.155, "sq": 0.80},
        {"z": 0.28, "rx": 0.088, "ry": 0.105, "sq": 0.85},
    ], segs=14, loc=(hx, hy, hz + 0.02), mat=obsidian_armor, bone="head", col=col, parts=parts, subsurf=1)
    wl.make_bevel_box("fl_brow", (0.24, 0.095, 0.048), loc=(hx, hy - 0.148, hz + 0.195),
                      rot_deg=(14, 0, 0), mat=obsidian_armor, bone="head", col=col, parts=parts, bevel_w=0.012)
    wl.make_skull("fl_forehead_skull", (hx, hy - 0.185, hz + 0.205), 0.36, burnished_gold, "head", col, parts)
    wl.make_bevel_box("fl_snout", (0.165, 0.13, 0.13), loc=(hx, hy - 0.145, hz + 0.095),
                      rot_deg=(12, 0, 0), mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.018, taper_top=(0.82, 0.85))
    for sx in (-0.042, 0.0, 0.042):
        wl.make_bevel_box(f"fl_grille_{sx:.2f}", (0.016, 0.04, 0.085), loc=(hx + sx, hy - 0.212, hz + 0.088),
                          rot_deg=(12, 0, 0), mat=undersuit, bone="head", col=col, parts=parts, bevel_w=0.002)
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"fl_eye_{sx:.0f}", (0.058, 0.038, 0.024),
                          loc=(hx + sx * 0.058, hy - 0.168, hz + 0.158),
                          rot_deg=(0, sx * 12, -sx * 16), mat=optic_red, bone="head", col=col, parts=parts, bevel_w=0.004)
        wl.make_cable(f"fl_htube_{sx:.0f}", [
            (hx + sx * 0.09, hy - 0.16, hz + 0.08),
            (hx + sx * 0.16, hy - 0.08, hz + 0.07),
            (hx + sx * 0.16, hy + 0.04, hz + 0.10),
        ], radius=0.018, mat=gunmetal, bone="head", col=col, parts=parts, corrugated=True)

    bm_h = bmesh.new()
    u_s, v_s = 14, 8
    h_grid = []
    for v in range(v_s + 1):
        fv = v / v_s
        elev = -0.22 + fv * 1.25
        z = math.sin(elev * math.pi * 0.52) * 0.255
        rr = math.cos(elev * math.pi * 0.40) * 0.245
        brow_pull = -0.125 * (fv ** 1.15)
        row = []
        for u in range(u_s + 1):
            fu = u / u_s
            ang = (fu - 0.5) * math.radians(270.0)
            row.append(bm_h.verts.new((math.sin(ang) * rr, math.cos(ang) * rr + brow_pull, z)))
        h_grid.append(row)
    for v in range(v_s):
        for u in range(u_s):
            bm_h.faces.new((h_grid[v][u], h_grid[v][u + 1], h_grid[v + 1][u + 1], h_grid[v + 1][u]))
    wl.finalize_part(bm_h, "fl_crimson_hood", (hx, hy - 0.01, hz + 0.145), (0, 0, 0),
                     blood_crimson, "head", col, parts, smooth=True, solidify=0.048, subsurf=1)

    # -----------------------------------------------------------------------
    # 5. Pauldrons, Seamless Arms, Coaxial Warp Greatsword & Wrist Storm Bolter
    # -----------------------------------------------------------------------
    # Right Shoulder (-X): Winged-Sword emblem (fallen_lord.png!)
    make_terminator_pauldron("fl_pauldron_R", -1.0, (-0.54, 0.0, 1.48), obsidian_armor, burnished_gold, undersuit, "arm_R", col, parts)
    make_winged_sword_emblem((-0.80, 0.0, 1.50), -1.0, crimson_emblem, "arm_R", col, parts)

    # Left Shoulder (+X): Corrupted Dark-Iron Crux Terminatus + Purity Seal
    make_terminator_pauldron("fl_pauldron_L", 1.0, (0.54, 0.0, 1.48), obsidian_armor, burnished_gold, undersuit, "arm_L", col, parts)
    make_corrupted_crux((0.79, 0.0, 1.50), 1.0, crux_iron, crux_iron, burnished_gold, "arm_L", col, parts)
    wl.make_purity_seal("fl_lpauld_seal", (0.64, -0.24, 1.40), (0, 0, 18), wax_red, parchment, "arm_L", col, parts, scale=0.82)

    # Right Arm (-X): Continuous seamless arm ending squarely at hand_loc = (-0.66, -0.26, 1.04)
    hand_r_loc = (-0.66, -0.26, 1.04)
    el_r = (-0.60, -0.04, 1.15)
    wl.make_organic_limb("fl_arm_R_chain", [(-0.54, 0.0, 1.42), el_r, hand_r_loc],
                         [0.140, 0.125, 0.122], obsidian_armor, "arm_R", col, parts, segs=12, subsurf=1)
    wl.make_sphere("fl_elbow_R", 0.122, loc=el_r, mat=undersuit, bone="arm_R", col=col, parts=parts, segs=10, rings=7)
    wl.make_cable("fl_arm_cable_R", [(-0.44, 0.12, 1.24), (-0.58, 0.14, 1.10), (-0.64, -0.08, 1.06)],
                  radius=0.022, mat=gunmetal, bone="arm_R", col=col, parts=parts, corrugated=True)

    # Coaxial Blazing Magenta-Violet Warp Greatsword squarely gripped in right gauntlet!
    wl.make_sword_in_hand(
        "warp_sword",
        hand_loc=hand_r_loc,
        blade_dir=(-0.22, -0.18, 0.96),
        blade_len=1.42,
        blade_w=0.19,
        grip_mat=leather,
        gold_mat=burnished_gold,
        blade_mat=warp_blade,
        armor_mat=obsidian_armor,
        metal_mat=gunmetal,
        bone="arm_R",
        col=col,
        parts=parts,
        skull=True,
        forward_hint=(0.0, -1.0, 0.0),
        side=-1.0,
        grip_len=0.30,
    )

    # Left Arm (+X): Continuous seamless arm + Coaxial Wrist-Mounted Twin-Barrel Storm Bolter!
    hand_l_loc = (0.64, -0.32, 1.02)
    el_l = (0.60, -0.04, 1.15)
    wl.make_organic_limb("fl_arm_L_chain", [(0.54, 0.0, 1.42), el_l, hand_l_loc],
                         [0.140, 0.125, 0.122], obsidian_armor, "arm_L", col, parts, segs=12, subsurf=1)
    wl.make_sphere("fl_elbow_L", 0.122, loc=el_l, mat=undersuit, bone="arm_L", col=col, parts=parts, segs=10, rings=7)
    wl.make_cable("fl_arm_cable_L", [(0.44, 0.12, 1.24), (0.58, 0.14, 1.10), (0.64, -0.08, 1.06)],
                  radius=0.022, mat=gunmetal, bone="arm_L", col=col, parts=parts, corrugated=True)
    wl.make_hand_gauntlet("fl_hand_L", hand_l_loc, (0, 0, 8), obsidian_armor, gunmetal, burnished_gold, "arm_L", col, parts, grip_close=True)

    # Coaxial Twin-Barrel Storm Bolter straight along (0, -1, 0) on outer-top wrist!
    _, _, _, _, sb_box_rot, sb_cyl_rot, sb_pt = wl.make_weapon_frame(
        origin=(0.74, -0.44, 1.09), forward_dir=(0.0, -1.0, 0.0)
    )
    wl.make_bevel_box("fl_sb_receiver", (0.21, 0.56, 0.22), loc=sb_pt(0.0, 0.0, 0.0),
                      rot_deg=sb_box_rot, mat=gunmetal, bone="arm_L", col=col, parts=parts, bevel_w=0.024)
    wl.make_bevel_box("fl_sb_shroud", (0.19, 0.34, 0.08), loc=sb_pt(0.12, 0.10, 0.0),
                      rot_deg=sb_box_rot, mat=burnished_gold, bone="arm_L", col=col, parts=parts, bevel_w=0.012)
    wl.make_bevel_box("fl_sb_mag", (0.12, 0.18, 0.24), loc=sb_pt(0.06, -0.18, 0.0),
                      rot_deg=(sb_box_rot[0] - 12.0, sb_box_rot[1], sb_box_rot[2]),
                      mat=dark_steel, bone="arm_L", col=col, parts=parts, bevel_w=0.016)
    wl.make_bevel_box("fl_sb_emblem", (0.032, 0.16, 0.06), loc=sb_pt(0.02, 0.02, 0.105),
                      rot_deg=sb_box_rot, mat=burnished_gold, bone="arm_L", col=col, parts=parts, bevel_w=0.005)
    wl.make_bevel_box("fl_sb_ammo_slit", (0.024, 0.095, 0.026), loc=sb_pt(-0.04, -0.02, 0.108),
                      rot_deg=sb_box_rot, mat=ammo_slit, bone="arm_L", col=col, parts=parts, bevel_w=0.003)
    for bx in (-0.048, 0.048):
        wl.make_cyl(f"fl_sb_bar_{bx:.2f}", 0.034, 0.034, 0.20, 10, loc=sb_pt(0.34, 0.01, bx),
                    rot_deg=sb_cyl_rot, mat=gunmetal, bone="arm_L", col=col, parts=parts, bevel_w=0.004)
        wl.make_cyl(f"fl_sb_bore_{bx:.2f}", 0.020, 0.020, 0.04, 8, loc=sb_pt(0.435, 0.01, bx),
                    rot_deg=sb_cyl_rot, mat=undersuit, bone="arm_L", col=col, parts=parts, bevel_w=0.0)

    # Scale towering Fallen Lord Malakor cleanly by S = 1.32
    for obj in parts:
        obj.location = obj.location * S
        obj.scale = obj.scale * S

    joined, arm_obj = wl.join_rig_bake_and_export(
        unit_id="fallen_lord",
        parts=parts,
        col=col,
        hooks=hooks,
        pelvis_z=0.92 * S,
        out_glb_path=OUT_GLB,
        bake_res=2048,
        anim_profile="sword_and_bolter",
        sh_x=0.56 * S,
        sh_z=1.42 * S,
        hip_x=0.35 * S,
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.18 * S, radius=4.35 * S, size=640, samples=28)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=1.18 * S, radius=4.25 * S, size=512, samples=16)
    print("[FALLEN LORD MALAKOR] BOSS BUILD COMPLETE.")


if __name__ == "__main__":
    build_fallen_lord()
