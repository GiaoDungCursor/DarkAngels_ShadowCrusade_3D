"""
Chaos/Xenos Cultist — Portrait-faithful Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/cultist.png: grounded buckled boots, tattered split crimson robes,
riveted scrap breastplate, asymmetric shoulder armor, bandolier with 7 brass rounds,
weathered brass gas-mask inside deep pointed hood, wrapped sleeves & Autogun!

Usage:
    blender --background --python tools/build_cultist.py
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

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "cultist.glb")
OUT_TURNTABLE = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_cultist_turntable.png"
OUT_ACTIONS = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures\preview_cultist_actions.png"


def build_cultist():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("cultist")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR grimdark palette matching cultist.png
    crimson_robe = wl.make_procedural_cloth(
        hooks, "cult_crimson",
        base_col=(0.175, 0.024, 0.022, 1.0),
        fold_dark=(0.042, 0.006, 0.005, 1.0),
        hem_grime=(0.085, 0.055, 0.032, 1.0)
    )
    patch_cloth = wl.make_procedural_cloth(
        hooks, "cult_patch",
        base_col=(0.145, 0.068, 0.038, 1.0),
        fold_dark=(0.045, 0.020, 0.012, 1.0),
        hem_grime=(0.09, 0.055, 0.032, 1.0)
    )
    dark_trousers = wl.make_procedural_cloth(
        hooks, "cult_pants",
        base_col=(0.048, 0.042, 0.034, 1.0),
        fold_dark=(0.012, 0.010, 0.008, 1.0),
        hem_grime=(0.06, 0.045, 0.028, 1.0)
    )
    scrap_iron = wl.make_procedural_steel(
        hooks, "cult_iron",
        base_col=(0.055, 0.046, 0.038, 1.0),
        dark_col=(0.015, 0.012, 0.010, 1.0), rough_base=0.64
    )
    gun_steel = wl.make_procedural_steel(
        hooks, "cult_gun_steel",
        base_col=(0.045, 0.042, 0.040, 1.0),
        dark_col=(0.010, 0.010, 0.010, 1.0), rough_base=0.50
    )
    aged_brass = wl.make_procedural_gold(
        hooks, "cult_brass",
        base_col=(0.44, 0.28, 0.09, 1.0),
        tarnish_col=(0.11, 0.065, 0.022, 1.0), rough_base=0.44
    )
    leather = wl.make_procedural_leather(hooks, "cult_leather", (0.135, 0.058, 0.024, 1.0), (0.035, 0.014, 0.006, 1.0))
    dark_sole = wl.make_procedural_leather(hooks, "cult_sole", (0.025, 0.022, 0.018, 1.0), (0.008, 0.006, 0.005, 1.0))
    wood = wl.make_procedural_leather(hooks, "cult_wood", (0.18, 0.082, 0.032, 1.0), (0.055, 0.024, 0.009, 1.0))
    wrap_cloth = wl.make_procedural_cloth(
        hooks, "cult_wrap",
        base_col=(0.24, 0.19, 0.12, 1.0),
        fold_dark=(0.09, 0.065, 0.04, 1.0), hem_grime=(0.12, 0.08, 0.05, 1.0)
    )
    skin_hand = wl.make_procedural_flesh(hooks, "cult_hand", (0.34, 0.18, 0.12, 1.0), (0.14, 0.06, 0.04, 1.0), rough_base=0.76)
    goggle_amber = wl.make_procedural_emissive(
        hooks, "cult_goggle",
        core_col=(0.76, 0.34, 0.05, 1.0),
        vein_col=(1.0, 0.68, 0.18, 1.0), strength=1.55
    )

    # 1. Grounded Wide Combat Stance: Strapped Leather Boots & Creased Trousers!
    for side, bn, fyaw, fx in ((-1.0, "leg_R", -22.0, -0.22), (1.0, "leg_L", 16.0, 0.24)):
        wl.make_bevel_box(f"boot_sole_{bn}", (0.175, 0.32, 0.046), loc=(fx, -0.04, 0.023),
                          rot_deg=(0, 0, fyaw), mat=dark_sole, bone=bn, col=col, parts=parts, bevel_w=0.010)
        wl.make_loft(f"boot_toe_{bn}", [
            {"z": 0.032, "rx": 0.088, "ry": 0.155, "sq": 0.78},
            {"z": 0.095, "rx": 0.080, "ry": 0.125, "oy": 0.02, "sq": 0.80},
            {"z": 0.150, "rx": 0.072, "ry": 0.085, "oy": 0.04, "sq": 0.85},
        ], segs=12, loc=(fx, -0.04, 0.0), rot_deg=(0, 0, fyaw), mat=leather, bone=bn, col=col, parts=parts)
        wl.make_organic_limb(f"boot_shaft_{bn}", [
            (fx, 0.0, 0.10), (fx * 0.96, 0.0, 0.26), (fx * 0.92, -0.02, 0.42)
        ], [0.078, 0.086, 0.092], leather, bn, col, parts, segs=10)
        # 3 buckled boot straps!
        for sz in (0.17, 0.26, 0.35):
            wl.make_cyl(f"strap_{bn}_{sz:.2f}", 0.094, 0.094, 0.028, 12,
                        loc=(fx * 0.96, 0.0, sz), mat=dark_trousers, bone=bn, col=col, parts=parts, bevel_w=0.004)
            wl.make_bevel_box(f"buckle_{bn}_{sz:.2f}", (0.042, 0.032, 0.036),
                              loc=(fx * 0.96, -0.092, sz), mat=aged_brass, bone=bn, col=col, parts=parts, bevel_w=0.004)
        # Creased trousers from boot up to pelvis
        wl.make_organic_limb(f"pants_{bn}", [
            (fx * 0.92, -0.02, 0.40), (fx * 0.86, -0.03, 0.62), (fx * 0.72, 0.0, 0.86)
        ], [0.092, 0.112, 0.125], dark_trousers, bn, col, parts, segs=10)

    # 2. Pelvis, Iron Hip Tassets, Leather Belt, Pouches & Split Tattered Crimson Coat
    wl.make_loft("pelvis_core", [
        {"z": 0.78, "rx": 0.22, "ry": 0.16, "sq": 0.82},
        {"z": 0.96, "rx": 0.21, "ry": 0.15, "sq": 0.80},
    ], segs=12, mat=crimson_robe, bone="pelvis", col=col, parts=parts)
    wl.make_bevel_box("belt", (0.46, 0.34, 0.082), loc=(0, 0, 0.92),
                      mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("belt_buckle", (0.09, 0.06, 0.088), loc=(0, -0.18, 0.92),
                      mat=aged_brass, bone="pelvis", col=col, parts=parts, bevel_w=0.008)
    # Hanging loose belt end + twin leather hip pouches
    wl.make_bevel_box("belt_tail", (0.046, 0.028, 0.32), loc=(0.08, -0.19, 0.74),
                      rot_deg=(12, 6, 0), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.006)
    wl.make_bevel_box("pouch_R", (0.12, 0.11, 0.14), loc=(-0.23, -0.11, 0.86),
                      rot_deg=(8, -14, 0), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.016)
    wl.make_bevel_box("pouch_L", (0.11, 0.10, 0.13), loc=(0.22, -0.12, 0.87),
                      rot_deg=(6, 12, 0), mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.014)

    # Iron hip tasset plates
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"tasset_{sx:.0f}", (0.16, 0.22, 0.24), loc=(sx * 0.22, -0.05, 0.76),
                          rot_deg=(8, -sx * 24, 0), mat=scrap_iron, bone="pelvis", col=col, parts=parts, bevel_w=0.016, taper_top=(0.82, 0.86))

    # Split tattered front crimson coat panels (revealing boots & trousers cleanly!)
    wl.make_draped_cape("coat_front_R", 0.22, 0.30, 0.62, -0.08, loc=(-0.15, -0.15, 0.90), rot_deg=(0, 0, -14),
                        mat=crimson_robe, bone="pelvis", col=col, parts=parts, folds=3, tattered=True, asym_x=-0.04)
    wl.make_draped_cape("coat_front_L", 0.22, 0.30, 0.64, -0.09, loc=(0.15, -0.15, 0.90), rot_deg=(0, 0, 12),
                        mat=crimson_robe, bone="pelvis", col=col, parts=parts, folds=3, tattered=True, asym_x=0.04)
    # Sewn tan cloth patch on left coat skirt!
    wl.make_bevel_box("coat_patch", (0.12, 0.025, 0.12), loc=(0.20, -0.22, 0.56),
                      rot_deg=(-12, 0, 10), mat=patch_cloth, bone="pelvis", col=col, parts=parts, bevel_w=0.005)
    # Tattered rear crimson coat tail
    wl.make_draped_cape("coat_back", 0.46, 0.68, 0.72, 0.16, loc=(0, 0.16, 0.92), rot_deg=(0, 0, 0),
                        mat=crimson_robe, bone="cape", col=col, parts=parts, folds=5, tattered=True)

    # 3. Torso, Battered Riveted Scrap Breastplate, Bandolier w/ 7 Brass Bullets, Neck Scarf
    wl.make_loft("torso_robe", [
        {"z": 0.90, "rx": 0.20, "ry": 0.15, "oy": 0.015, "sq": 0.78},
        {"z": 1.15, "rx": 0.24, "ry": 0.16, "oy": 0.015, "sq": 0.74},
        {"z": 1.38, "rx": 0.25, "ry": 0.16, "oy": 0.015, "sq": 0.76},
    ], segs=12, mat=crimson_robe, bone="torso", col=col, parts=parts)
    # Curved scrap breastplate seated forward at y=-0.168 (ZERO red cloth clipping!)
    bm_cp = bmesh.new()
    nx_c, nz_c = 10, 6
    cp_grid = []
    for iz in range(nz_c + 1):
        fz = iz / nz_c
        z = 1.07 + fz * 0.30
        half_w = 0.155 + fz * 0.032
        row = []
        for ix in range(nx_c + 1):
            fx = (ix / nx_c) - 0.5
            x = fx * 2.0 * half_w
            curve_y = 0.052 * ((fx * 2.0) ** 2) - 0.018 * (fz - 0.5)
            row.append(bm_cp.verts.new((x, -0.172 + curve_y, z)))
        cp_grid.append(row)
    for iz in range(nz_c):
        for ix in range(nx_c):
            bm_cp.faces.new((cp_grid[iz][ix], cp_grid[iz][ix + 1], cp_grid[iz + 1][ix + 1], cp_grid[iz + 1][ix]))
    wl.finalize_part(bm_cp, "scrap_chest", (0, 0, 0), (0, 0, 0),
                     scrap_iron, "torso", col, parts, smooth=True, solidify=0.044, subsurf=1)
    # Rivets seated flush on front of curved breastplate
    for rx, rz in ((-0.145, 1.33), (0.145, 1.33), (-0.125, 1.11), (0.125, 1.11)):
        fz_r = (rz - 1.07) / 0.30
        half_w_r = 0.155 + fz_r * 0.032
        fx_r = rx / half_w_r
        ry_r = -0.194 + 0.052 * (fx_r ** 2) - 0.018 * (fz_r - 0.5)
        wl.make_sphere(f"riv_{rx:.2f}_{rz:.2f}", 0.013, loc=(rx, ry_r, rz), mat=aged_brass, bone="torso", col=col, parts=parts, segs=6, rings=5)

    # Diagonal Leather Bandolier across Chest + 7 Brass Cartridges (flush in front of breastplate!)
    wl.make_cable("bandolier", [
        (0.18, -0.175, 1.36), (0.04, -0.224, 1.22), (-0.12, -0.212, 1.07), (-0.22, -0.02, 0.98)
    ], radius=0.024, mat=leather, bone="torso", col=col, parts=parts, corrugated=False)
    for i in range(7):
        t = i / 6.0
        bx = 0.13 - t * 0.22
        by = -0.236 - 0.018 * math.sin(t * math.pi)
        bz = 1.31 - t * 0.21
        wl.make_cyl(f"bullet_{i}", 0.012, 0.010, 0.068, 8, loc=(bx, by, bz),
                    rot_deg=(12, -38, 0), mat=aged_brass, bone="torso", col=col, parts=parts, bevel_w=0.002)
    for px in (0.06, 0.13):
        wl.make_bevel_box(f"chest_pouch_{px:.2f}", (0.068, 0.062, 0.10), loc=(px, -0.222, 1.11),
                          rot_deg=(6, -8, 0), mat=leather, bone="torso", col=col, parts=parts, bevel_w=0.010)

    # Asymmetric weathered right shoulder scrap pauldron!
    wl.make_sphere("scrap_pauld", 0.145, loc=(-0.31, -0.02, 1.35), scale=(1.05, 0.95, 0.68),
                   rot_deg=(0, -28, 0), mat=scrap_iron, bone="arm_R", col=col, parts=parts, segs=12, rings=8)
    wl.make_sphere("pauld_riv", 0.018, loc=(-0.37, -0.08, 1.36), mat=aged_brass, bone="arm_R", col=col, parts=parts, segs=6, rings=5)

    # Tattered crimson cowl scarf around neck bridging torso -> head seamlessly!
    wl.make_loft("neck_scarf", [
        {"z": 1.34, "rx": 0.24, "ry": 0.21, "oy": -0.01},
        {"z": 1.44, "rx": 0.18, "ry": 0.17, "oy": -0.01},
    ], segs=12, mat=crimson_robe, bone="torso", col=col, parts=parts)

    # 4. Sculpted Brass Gas-Mask inside Deep Pointed Tattered Crimson Hood!
    hx, hy, hz = 0.0, -0.04, 1.46
    wl.make_sphere("mask_head", 0.145, loc=(hx, hy + 0.01, hz + 0.11), scale=(0.94, 1.05, 1.08),
                   mat=leather, bone="head", col=col, parts=parts)
    # Brass faceplate covering front of face
    wl.make_loft("gas_plate", [
        {"z": 0.00, "rx": 0.112, "ry": 0.095},
        {"z": 0.11, "rx": 0.125, "ry": 0.105},
        {"z": 0.21, "rx": 0.102, "ry": 0.090},
    ], segs=12, loc=(hx, hy - 0.06, hz + 0.02), mat=aged_brass, bone="head", col=col, parts=parts)
    # 2 Prominent round brass-rimmed amber goggles!
    for sx in (-0.056, 0.056):
        wl.make_cyl(f"gog_rim_{sx:.2f}", 0.046, 0.044, 0.045, 14,
                    loc=(hx + sx, hy - 0.148, hz + 0.142), rot_deg=(88, 0, -sx * 160),
                    mat=aged_brass, bone="head", col=col, parts=parts, bevel_w=0.005)
        wl.make_sphere(f"gog_lens_{sx:.2f}", 0.036,
                       loc=(hx + sx, hy - 0.165, hz + 0.142), scale=(1.0, 0.45, 1.0),
                       mat=goggle_amber, bone="head", col=col, parts=parts, segs=10, rings=6)
    # Central ribbed front filter snout + twin angled cheek canisters!
    wl.make_cyl("mask_filter", 0.046, 0.038, 0.10, 12,
                loc=(hx, hy - 0.175, hz + 0.058), rot_deg=(106, 0, 0),
                mat=aged_brass, bone="head", col=col, parts=parts, bevel_w=0.006)
    wl.make_cyl("filter_cap", 0.042, 0.042, 0.024, 12,
                loc=(hx, hy - 0.22, hz + 0.045), rot_deg=(106, 0, 0),
                mat=gun_steel, bone="head", col=col, parts=parts, bevel_w=0.003)
    for sx in (-1.0, 1.0):
        wl.make_cyl(f"cheek_can_{sx:.0f}", 0.034, 0.030, 0.075, 10,
                    loc=(hx + sx * 0.095, hy - 0.135, hz + 0.068), rot_deg=(104, 0, sx * 38),
                    mat=gun_steel, bone="head", col=col, parts=parts, bevel_w=0.005)

    # Deep snug pointed crimson hood w/ central pointed back peak fold & crease
    bm_h = bmesh.new()
    u_s, v_s = 14, 9
    hg = []
    for v in range(v_s + 1):
        fv = v / v_s
        elev = -0.35 + fv * 1.42
        z = math.sin(elev * math.pi * 0.48) * 0.245 + (0.045 * (fv ** 2.6))
        rr = math.cos(elev * math.pi * 0.42) * 0.198
        brow_pull = -0.095 * (fv ** 1.05) + 0.14 * (fv ** 3.2)
        row = []
        for u in range(u_s + 1):
            fu = u / u_s
            ang = (fu - 0.5) * math.radians(262.0)
            center_w = max(0.0, 1.0 - abs(fu - 0.5) * 4.0)
            peak_y = 0.072 * (fv ** 2.1) * (center_w ** 1.5)
            peak_z = 0.052 * (fv ** 2.0) * (center_w ** 1.4)
            crease_y = -0.014 * math.sin(abs(fu - 0.5) * math.pi * 6.0) * fv
            row.append(bm_h.verts.new((math.sin(ang) * rr, math.cos(ang) * rr + brow_pull + peak_y + crease_y, z + peak_z)))
        hg.append(row)
    for v in range(v_s):
        for u in range(u_s):
            bm_h.faces.new((hg[v][u], hg[v][u + 1], hg[v + 1][u + 1], hg[v + 1][u]))
    wl.finalize_part(bm_h, "cult_hood", (hx, hy + 0.01, hz + 0.10), (0, 0, 0),
                     crimson_robe, "head", col, parts, smooth=True, solidify=0.032, subsurf=1)
    # Sewn tan patch on top hood side
    wl.make_bevel_box("hood_patch", (0.072, 0.072, 0.020), loc=(0.075, -0.01, hz + 0.28),
                      rot_deg=(-18, 22, 0), mat=patch_cloth, bone="head", col=col, parts=parts, bevel_w=0.004)

    # 5. Parametric Coaxial Autogun (aim_yaw_deg = 16.0 -> torso -16° aims dead straight!)
    gun_yaw_deg = 16.0
    gun_yaw = math.radians(gun_yaw_deg)
    gun_fwd = (math.sin(gun_yaw), -math.cos(gun_yaw), 0.03)
    _, x_axis, fwd_vec, z_up, gun_rot, cyl_rot, gp = wl.make_weapon_frame((-0.09, -0.38, 1.05), gun_fwd)

    def _gpitch(deg):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        y_a = -fwd_vec
        return wl.make_basis_rot_deg(x_axis, y_a * ca + z_up * sa, -y_a * sa + z_up * ca)

    wl.make_bevel_box("gun_stock", (0.058, 0.24, 0.112), loc=gp(-0.22, -0.01), rot_deg=gun_rot, mat=wood, bone="arm_R", col=col, parts=parts, bevel_w=0.010, taper_top=(0.8, 1.0))
    wl.make_bevel_box("gun_recv", (0.080, 0.36, 0.140), loc=gp(0.0, 0.01), rot_deg=gun_rot, mat=gun_steel, bone="arm_R", col=col, parts=parts, bevel_w=0.012)
    wl.make_bevel_box("gun_grip", (0.048, 0.072, 0.15), loc=gp(-0.10, -0.085), rot_deg=_gpitch(22.0), mat=wood, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("gun_mag", (0.054, 0.105, 0.22), loc=gp(0.08, -0.13), rot_deg=_gpitch(-16.0), mat=gun_steel, bone="arm_R", col=col, parts=parts, bevel_w=0.008)
    wl.make_bevel_box("gun_fore", (0.076, 0.24, 0.092), loc=gp(0.24, 0.01), rot_deg=gun_rot, mat=wood, bone="arm_R", col=col, parts=parts, bevel_w=0.010)
    wl.make_bevel_box("gun_tape", (0.084, 0.088, 0.100), loc=gp(0.26, 0.01), rot_deg=gun_rot, mat=wrap_cloth, bone="arm_R", col=col, parts=parts, bevel_w=0.006)
    wl.make_cyl("gun_barrel", 0.022, 0.020, 0.40, 10, loc=gp(0.52, 0.02), rot_deg=cyl_rot, mat=gun_steel, bone="arm_R", col=col, parts=parts, bevel_w=0.003)
    wl.make_cyl("gun_gastube", 0.015, 0.015, 0.24, 8, loc=gp(0.42, 0.06), rot_deg=cyl_rot, mat=gun_steel, bone="arm_R", col=col, parts=parts, bevel_w=0.002)
    wl.make_cyl("gun_muzzle", 0.030, 0.026, 0.10, 10, loc=gp(0.71, 0.02), rot_deg=cyl_rot, mat=scrap_iron, bone="arm_R", col=col, parts=parts, bevel_w=0.004)
    wl.make_bevel_box("gun_sight", (0.020, 0.032, 0.070), loc=gp(0.58, 0.065), rot_deg=gun_rot, mat=gun_steel, bone="arm_R", col=col, parts=parts, bevel_w=0.003)

    # Seamless Wrapped Sleeves meeting shoulders (-0.24,0,1.32) / (+0.24,0,1.32) & weapon grips!
    hand_r_loc = gp(-0.10, -0.085, 0.0)
    wl.make_organic_limb("sleeve_R", [
        (-0.24, 0.0, 1.32), (-0.31, -0.05, 1.13), (-0.24, -0.20, 0.99), hand_r_loc
    ], [0.095, 0.082, 0.070, 0.056], crimson_robe, "arm_R", col, parts, segs=10)
    wl.make_organic_limb("wrap_R", [
        (-0.24, -0.20, 0.99), hand_r_loc
    ], [0.074, 0.060], wrap_cloth, "arm_R", col, parts, segs=10)
    wl.make_bevel_box("hand_R", (0.082, 0.092, 0.086), loc=hand_r_loc, rot_deg=gun_rot,
                      mat=leather, bone="arm_R", col=col, parts=parts, bevel_w=0.016)

    # Left arm (+X): cradles wooden foregrip underneath seamlessly
    hand_l_loc = gp(0.18, -0.056, 0.0)
    wl.make_organic_limb("sleeve_L", [
        (0.24, 0.0, 1.32), (0.30, -0.14, 1.12), (0.18, -0.36, 1.00), hand_l_loc
    ], [0.095, 0.082, 0.070, 0.056], crimson_robe, "arm_L", col, parts, segs=10)
    wl.make_organic_limb("wrap_L", [
        (0.18, -0.36, 1.00), hand_l_loc
    ], [0.074, 0.060], wrap_cloth, "arm_L", col, parts, segs=10)
    wl.make_bevel_box("hand_L", (0.084, 0.094, 0.078), loc=hand_l_loc, rot_deg=gun_rot,
                      mat=skin_hand, bone="arm_L", col=col, parts=parts, bevel_w=0.016)

    # Bake 1536x1536 Cycles RTX PBR maps + rig + export GLB + 2x2 turntable + action strip
    joined, arm_obj = wl.join_rig_bake_and_export(
        "cultist",
        parts,
        col,
        hooks,
        pelvis_z=0.88,
        out_glb_path=OUT_GLB,
        bake_res=1536,
        anim_profile="two_handed_rifle",
        sh_x=0.24,
        sh_z=1.32,
        hip_x=0.20,
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=0.96, radius=3.55, size=640, samples=24)
    wl.render_action_strip(arm_obj, OUT_ACTIONS, target_z=0.96, radius=3.55, size=512, samples=16)
    print("[CULTIST] BUILD COMPLETE.")


if __name__ == "__main__":
    build_cultist()
