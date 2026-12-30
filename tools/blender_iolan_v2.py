"""
Dark Angels: Shadow Crusade 3D — Brother Iolan Character V2 (Master Prototype)
Complete hard-surface visual redesign modeled against the unified orthographic
reference sheet (iolan_v2_reference_sheet.jpg) in Grimdark Stylized 3D PBR
(Warhammer 40,000: Chaos Gate - Daemonhunters inspiration).

Scope lock: builds ONLY Brother Iolan (iolan.glb) without touching any other
character until the user approves this Master Prototype.

Coordinate invariants:
- Blender forward = -Y, up = +Z, character's left = +X, right = -X
- Canonical height ~2.34 m (feet planted strictly at Z = 0.0)
- Exact 23-bone RIG_Marine_Master skeleton & 11 NLA animation clips
- Strict ARM_/WPN_/DEC_/MAT_/RIG_/FX_ naming audit (0 default substrings)
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_master_marine as mm


# ---------------------------------------------------------------------------
# Calibrated Anti-Crush Dark Angels Greenwing PBR Palette (matches Ref Sheet)
# ---------------------------------------------------------------------------

def _build_armor_mat_v2(reg, name, base_hex, grime_hex, wear_hex, chip_hex,
                        rough_base=0.36, metallic=0.18, scratch_scale=28.0,
                        edge_rad=0.014, ao_max=0.52):
    base_col = mm.hex_to_linear(base_hex)
    grime_col = mm.hex_to_linear(grime_hex)
    wear_col = mm.hex_to_linear(wear_hex)
    chip_col = mm.hex_to_linear(chip_hex)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = mm._new_mat_tree(name)

    n_macro = mm._noise(nt, 5.2, 6.0, 0.56, obj_co)
    n_micro = mm._noise(nt, 44.0, 8.0, 0.64, obj_co)
    n_scratch = mm._noise(nt, scratch_scale, 10.0, 0.78, obj_co)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 18.0
    nt.links.new(obj_co, vor.inputs["Vector"])
    pit_mask = mm._ramp(nt, vor.outputs["Distance"], [(0.0, 0.68), (0.042, 0.0)])

    col = mm._mix_rgba(nt, mm._ramp(nt, n_macro, [(0.24, 0.0), (0.82, 0.28)]), base_col, grime_col)
    ao_fac = mm._ramp(nt, ao_sock, [(0.16, ao_max), (0.76, 0.0)])
    col = mm._mix_rgba(nt, ao_fac, col, mm.scale_rgba(grime_col, 0.88))

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    low_dirt = mm._ramp(nt, sep.outputs["Z"], [(0.02, 0.24), (0.54, 0.0)])
    col = mm._mix_rgba(nt, low_dirt, col, mm.hex_to_linear("#4B453C"))

    edge_fac = mm._bevel_edge_mask(nt, geom, radius=edge_rad, scratch_sock=n_scratch)
    col = mm._mix_rgba(nt, edge_fac, col, wear_col)
    chip_fac = mm._mix_float(nt, mm._ramp(nt, n_scratch, [(0.58, 0.0), (0.74, 0.72)]), 0.0, edge_fac)
    col = mm._mix_rgba(nt, chip_fac, col, chip_col)
    col = mm._mix_rgba(nt, pit_mask, col, mm.scale_rgba(grime_col, 0.65))

    rough = mm._mix_float(nt, n_micro, max(0.20, rough_base - 0.08), min(0.76, rough_base + 0.14))
    rough = mm._mix_float(nt, ao_fac, rough, min(0.84, rough_base + 0.22))
    rough = mm._mix_float(nt, low_dirt, rough, 0.80)
    rough = mm._mix_float(nt, chip_fac, rough, 0.26)
    met = mm._mix_float(nt, chip_fac, metallic, 0.86)

    nrm1 = mm._bump(nt, n_micro, 0.07, 0.004)
    nrm2 = mm._bump(nt, n_scratch, 0.09, 0.005, nrm1)
    nrm3 = mm._bump(nt, pit_mask, -0.26, 0.010, nrm2)

    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    nt.links.new(met, bsdf.inputs["Metallic"])
    nt.links.new(nrm3, bsdf.inputs["Normal"])
    mm._set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.56)
    return reg.register(mat, col, rough, met)


def _build_metal_mat_v2(reg, name, hex_col, dark_hex, rough_base=0.30, metallic=0.88):
    base_col = mm.hex_to_linear(hex_col)
    dark_col = mm.hex_to_linear(dark_hex)
    wear_col = mm.mix_col_const(base_col, (0.94, 0.92, 0.86, 1.0), 0.42)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = mm._new_mat_tree(name)
    n_micro = mm._noise(nt, 38.0, 8.0, 0.68, obj_co)
    n_scratch = mm._noise(nt, 26.0, 9.0, 0.78, obj_co)
    ao_fac = mm._ramp(nt, ao_sock, [(0.16, 0.62), (0.76, 0.0)])
    edge_fac = mm._bevel_edge_mask(nt, geom, 0.011, n_scratch)
    col = mm._mix_rgba(nt, mm._ramp(nt, n_micro, [(0.24, 0.0), (0.78, 0.22)]), base_col, dark_col)
    col = mm._mix_rgba(nt, ao_fac, col, dark_col)
    col = mm._mix_rgba(nt, edge_fac, col, wear_col)
    rough = mm._mix_float(nt, n_micro, max(0.16, rough_base - 0.08), min(0.62, rough_base + 0.14))
    rough = mm._mix_float(nt, ao_fac, rough, min(0.76, rough_base + 0.24))
    rough = mm._mix_float(nt, edge_fac, rough, max(0.14, rough_base - 0.10))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(mm._bump(nt, n_scratch, 0.09, 0.004), bsdf.inputs["Normal"])
    return reg.register(mat, col, rough, metallic)


def build_iolan_v2_palette():
    reg = mm.MatRegistry()
    mats = {
        "dark_green": _build_armor_mat_v2(
            reg, "MAT_Armor_Primary",
            "#1E523A", "#0D261A", "#58A67F", "#8A9491",
            rough_base=0.36, metallic=0.18, edge_rad=0.015, ao_max=0.50,
        ),
        "black_green": _build_armor_mat_v2(
            reg, "MAT_Armor_Secondary",
            "#162821", "#09120E", "#3F6455", "#7B8582",
            rough_base=0.42, metallic=0.22, edge_rad=0.013, ao_max=0.52,
        ),
        "bone": _build_armor_mat_v2(
            reg, "MAT_Bone_Aged",
            "#CFC299", "#6E6140", "#EFE4C2", "#B5A57C",
            rough_base=0.50, metallic=0.04, scratch_scale=22.0, edge_rad=0.010, ao_max=0.48,
        ),
        "gold": _build_metal_mat_v2(reg, "MAT_Trim_OldGold", "#C2984A", "#543B15", rough_base=0.27, metallic=0.90),
        "blood_red": _build_armor_mat_v2(
            reg, "MAT_Accent_BloodRed",
            "#8C2824", "#3B0E0C", "#CC5A52", "#8E9492",
            rough_base=0.35, metallic=0.16, scratch_scale=24.0, edge_rad=0.012, ao_max=0.48,
        ),
        "gunmetal": _build_metal_mat_v2(reg, "MAT_Metal_Gunmetal", "#66706E", "#242A29", rough_base=0.31, metallic=0.88),
        "rubber": mm._build_rubber_mat(reg, "MAT_Rubber_Undersuit", "#1F2423"),
        "leather": mm._build_leather_mat(reg, "MAT_Leather_Belt", "#5C351E", "#2A150A"),
        "plasma_fx": mm._build_emissive_mat(reg, "MAT_FX_PrimaryGlow", "#0098FF", "#88F2FF", strength=3.8),
    }
    return reg, mats


# ---------------------------------------------------------------------------
# Smooth Hard-Surface BMesh Geometry Helpers
# ---------------------------------------------------------------------------

def _bm_add_uv_sphere(bm, rx, ry, rz, u_segs=16, v_segs=10, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat_idx=0):
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    bot = bm.verts.new(m @ Vector((0, 0, -rz)))
    top = bm.verts.new(m @ Vector((0, 0, rz)))
    rings = []
    for vi in range(1, v_segs):
        phi = -math.pi * 0.5 + (vi / v_segs) * math.pi
        cp, sp = math.cos(phi), math.sin(phi)
        row = []
        for ui in range(u_segs):
            th = (ui / u_segs) * math.tau
            row.append(bm.verts.new(m @ Vector((math.cos(th) * cp * rx, math.sin(th) * cp * ry, sp * rz))))
        rings.append(row)
    for ui in range(u_segs):
        un = (ui + 1) % u_segs
        bm.faces.new((bot, rings[0][un], rings[0][ui])).material_index = mat_idx
        bm.faces.new((rings[-1][ui], rings[-1][un], top)).material_index = mat_idx
    for vi in range(len(rings) - 1):
        r0, r1 = rings[vi], rings[vi + 1]
        for ui in range(u_segs):
            un = (ui + 1) % u_segs
            bm.faces.new((r0[ui], r0[un], r1[un], r1[ui])).material_index = mat_idx


def _bm_add_smooth_disc(bm, r_outer, r_inner, depth, segs=16, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat_idx=0):
    """Hollow ring / collar cylinder along local Z axis."""
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    hz = depth * 0.5
    ob, ot, ib, it = [], [], [], []
    for s in range(segs):
        a = (s / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        ob.append(bm.verts.new(m @ Vector((ca * r_outer, sa * r_outer, -hz))))
        ot.append(bm.verts.new(m @ Vector((ca * r_outer, sa * r_outer, hz))))
        ib.append(bm.verts.new(m @ Vector((ca * r_inner, sa * r_inner, -hz))))
        it.append(bm.verts.new(m @ Vector((ca * r_inner, sa * r_inner, hz))))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((ob[s], ob[sn], ot[sn], ot[s])).material_index = mat_idx
        bm.faces.new((it[s], it[sn], ib[sn], ib[s])).material_index = mat_idx
        bm.faces.new((ot[s], ot[sn], it[sn], it[s])).material_index = mat_idx
        bm.faces.new((ib[s], ib[sn], ob[sn], ob[s])).material_index = mat_idx


def _bm_add_sculpted_wing_set(bm, origin, x_r, y_f, z_u, side, feathers=5, span=0.145,
                              height=0.068, thick=0.016, sweep_deg=14.0, mat_idx=0, curve_rad=0.0):
    """Builds stepped angled angel feathers aligned to an arbitrary local frame (x_r, y_f, z_u)."""
    m = Matrix.Translation(Vector(origin)) @ mm.basis_matrix(x_r, y_f, z_u)
    for i in range(feathers):
        f = i / max(1, feathers - 1)
        fl = span * (1.0 - 0.50 * f)
        fh = (height / feathers) * 1.12 * (1.0 - 0.16 * f)
        cx = side * (fl * 0.50 + f * span * 0.04)
        cz = (height * 0.48) - f * (height * 0.90)
        # Optional slight wrap back along -y_f (local surface curvature)
        cy = -(cx * cx) / (2.0 * curve_rad) if curve_rad > 0.05 else 0.0
        rz = -side * (sweep_deg - f * sweep_deg * 0.55)
        sub = bmesh.new()
        mm._bm_add_box(sub, (fl, thick, fh), loc=(cx, cy, cz),
                       rot_deg=(0.0, rz, 0.0), taper_top=(0.86, 0.68), taper_bot=(0.94, 0.92))
        bmesh.ops.transform(sub, matrix=m, verts=sub.verts)
        for face in sub.faces:
            bm.faces.new([bm.verts.new(v.co) for v in face.verts]).material_index = mat_idx
        sub.free()


def _bm_add_torus_coil(bm, major_r, minor_r, maj_segs=14, min_segs=8, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat_idx=0):
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    rings = []
    for i in range(maj_segs):
        a = (i / maj_segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        row = []
        for j in range(min_segs):
            b = (j / min_segs) * math.tau
            cb, sb = math.cos(b), math.sin(b)
            rr = major_r + cb * minor_r
            row.append(bm.verts.new(m @ Vector((ca * rr, sa * rr, sb * minor_r))))
        rings.append(row)
    for i in range(maj_segs):
        r0 = rings[i]
        r1 = rings[(i + 1) % maj_segs]
        for j in range(min_segs):
            jn = (j + 1) % min_segs
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j])).material_index = mat_idx


# ---------------------------------------------------------------------------
# 1. HELMET & GORGET (Proud Scale, Scowling Brow, Recessed Lenses, Vox Snout)
# ---------------------------------------------------------------------------

def _build_iolan_helmet_v2(mats, col, weight_reg):
    # Positioned noticeably higher & ~20% larger than V1 so head sits proud above gorget!
    hx, hy, hz = 0.0, -0.028, 2.005
    bm = bmesh.new()
    # mat slots: 0=dark_green, 1=black_green, 2=gunmetal, 3=rubber, 4=gold

    # Ribbed flexible neck seal bridging chest cavity -> helmet base
    for nz, nr in ((1.945, 0.132), (1.975, 0.126), (2.005, 0.120)):
        mm._bm_add_cyl(bm, nr, nr * 0.98, 0.032, segs=16, loc=(hx, hy + 0.012, nz), mat_idx=3)

    # Smooth 14-segment Mk.X cranium dome (wider rounded forehead dome, crown ~2.35m)
    cranium_specs = [
        (0.010, 0.132, 0.138, 0.136, 0.010),
        (0.075, 0.158, 0.150, 0.170, 0.012),
        (0.145, 0.168, 0.154, 0.184, 0.010),
        (0.215, 0.166, 0.152, 0.184, 0.008),
        (0.275, 0.152, 0.140, 0.168, 0.004),
        (0.320, 0.118, 0.112, 0.132, 0.002),
        (0.342, 0.068, 0.070, 0.082, 0.002),
    ]
    segs = 14
    c_rings = []
    for dz, rx, ry_f, ry_b, oy in cranium_specs:
        row = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            sx, cy = math.sin(ang), -math.cos(ang)
            ry = ry_f if cy < 0.0 else ry_b
            # Slight pinched lower jaw & broad forehead dome
            row.append(bm.verts.new((hx + sx * rx, hy + cy * ry + oy, hz + dz)))
        c_rings.append(row)
    for i in range(len(c_rings) - 1):
        r0, r1 = c_rings[i], c_rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 0
    bm.faces.new(tuple(reversed(c_rings[0]))).material_index = 3
    bm.faces.new(tuple(c_rings[-1])).material_index = 0

    # Broad flat-topped sculpted sagittal crest ridge along top center dome (matches Ref Callout 01!)
    mm._bm_add_box(bm, (0.064, 0.215, 0.032), loc=(hx, hy + 0.016, hz + 0.336),
                   rot_deg=(-4, 0, 0), taper_top=(0.82, 0.88), mat_idx=0)
    # Recessed crest vent slot
    mm._bm_add_box(bm, (0.022, 0.135, 0.014), loc=(hx, hy + 0.024, hz + 0.352), rot_deg=(-4, 0, 0), mat_idx=1)

    # Recessed dark gunmetal ocular socket cavity underneath brow
    mm._bm_add_box(bm, (0.210, 0.068, 0.060), loc=(hx, hy - 0.138, hz + 0.156), mat_idx=1)

    # Aggressive scowling V-brow visor plates overhanging the eye lenses
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm, (0.122, 0.088, 0.038),
                       loc=(hx + sx * 0.062, hy - 0.146, hz + 0.194),
                       rot_deg=(16, sx * 20, -sx * 24), taper_bot=(0.88, 0.80), mat_idx=0)
    # Central frown keystone between eyes
    mm._bm_add_box(bm, (0.042, 0.064, 0.078),
                   loc=(hx, hy - 0.172, hz + 0.168),
                   rot_deg=(18, 0, 0), taper_bot=(0.56, 0.82), mat_idx=0)

    # Sculpted rounded cheek jowls & flared jawline merging cleanly into faceplate
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm, (0.098, 0.155, 0.118),
                       loc=(hx + sx * 0.105, hy - 0.078, hz + 0.088),
                       rot_deg=(8, -sx * 12, -sx * 22), taper_bot=(0.86, 0.88), mat_idx=0)
        # Ear sensor puck (layered gunmetal + dark green outer cap)
        mm._bm_add_cyl(bm, 0.056, 0.052, 0.036, segs=10,
                       loc=(hx + sx * 0.156, hy + 0.004, hz + 0.136), rot_deg=(0, 90, 0), mat_idx=2)
        mm._bm_add_cyl(bm, 0.040, 0.036, 0.046, segs=10,
                       loc=(hx + sx * 0.160, hy + 0.004, hz + 0.136), rot_deg=(0, 90, 0), mat_idx=0)
        mm._bm_add_cyl(bm, 0.018, 0.016, 0.052, segs=8,
                       loc=(hx + sx * 0.162, hy + 0.004, hz + 0.136), rot_deg=(0, 90, 0), mat_idx=2)
        # Iconic twin round cheek respirator filter intakes (matches Ref Callout 01!)
        mm._bm_add_cyl(bm, 0.034, 0.030, 0.050, segs=10,
                       loc=(hx + sx * 0.092, hy - 0.158, hz + 0.068), rot_deg=(78, 0, -sx * 28), mat_idx=2)
        mm._bm_add_cyl(bm, 0.022, 0.020, 0.058, segs=8,
                       loc=(hx + sx * 0.094, hy - 0.162, hz + 0.068), rot_deg=(78, 0, -sx * 28), mat_idx=3)
        # Short ribbed conduit tube sweeping from respirator back under ear
        mm._bm_add_tube(bm, [
            (hx + sx * 0.106, hy - 0.132, hz + 0.062),
            (hx + sx * 0.154, hy - 0.072, hz + 0.058),
            (hx + sx * 0.148, hy + 0.025, hz + 0.088),
        ], radius=0.014, segs=6, corrugated=True, mat_idx=2)

    # Protruding sculpted Mk.X/Mk.VII angular triangular vox-snout faceplate
    vp_specs = [
        (0.012, -0.172, 0.058, -0.138, 0.092, -0.048),
        (0.048, -0.222, 0.068, -0.162, 0.108, -0.052),
        (0.118, -0.214, 0.078, -0.164, 0.120, -0.048),
        (0.146, -0.184, 0.082, -0.148, 0.124, -0.044),
    ]
    vp_rows = [[bm.verts.new(p) for p in [
        (hx - sx_p, hy + sy_p, hz + dz), (hx - cx, hy + c_y, hz + dz), (hx, hy + cy, hz + dz),
        (hx + cx, hy + c_y, hz + dz), (hx + sx_p, hy + sy_p, hz + dz),
        (hx + sx_p, hy + 0.04, hz + dz), (hx - sx_p, hy + 0.04, hz + dz),
    ]] for dz, cy, cx, c_y, sx_p, sy_p in vp_specs]
    for i in range(len(vp_rows) - 1):
        r0, r1 = vp_rows[i], vp_rows[i + 1]
        for s in range(len(r0)):
            sn = (s + 1) % len(r0)
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 1 if s in (1, 2) else 0
    bm.faces.new(tuple(reversed(vp_rows[0]))).material_index = 1
    bm.faces.new(tuple(vp_rows[-1])).material_index = 0

    # Raised central snout nose-bridge & 4 crisp recessed angled vox-grille louver ribs per side
    mm._bm_add_box(bm, (0.022, 0.032, 0.126), loc=(hx, hy - 0.210, hz + 0.086), rot_deg=(12, 0, 0), taper_top=(0.82, 0.85), mat_idx=0)
    for sx in (-1.0, 1.0):
        for gi in range(4):
            gz = hz + 0.046 + gi * 0.023
            gy = hy - 0.210 + gi * 0.002
            mm._bm_add_box(bm, (0.042, 0.018, 0.010),
                           loc=(hx + sx * 0.032, gy, gz),
                           rot_deg=(10, sx * 8, -sx * 24), mat_idx=2)

    # Chin bumper plate
    mm._bm_add_box(bm, (0.096, 0.046, 0.028), loc=(hx, hy - 0.186, hz + 0.022), rot_deg=(20, 0, 0), taper_bot=(0.76, 0.88), mat_idx=2)

    # Gunmetal ocular bezels framing recessed eye lenses
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm, (0.070, 0.028, 0.032),
                       loc=(hx + sx * 0.056, hy - 0.158, hz + 0.154),
                       rot_deg=(10, sx * 18, -sx * 24), mat_idx=2)

    # Left tactical comms aerial on ear pod
    mm._bm_add_cyl(bm, 0.010, 0.005, 0.180, segs=8, loc=(hx + 0.168, hy + 0.020, hz + 0.225), rot_deg=(-8, 6, 0), mat_idx=2)

    helmet = mm._new_mesh_obj(
        "ARM_Helmet", bm,
        [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["rubber"], mats["gold"]],
        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=50.0, weighted_normal=True,
    )
    weight_reg[helmet.name] = "RIG_Head"

    # Recessed fierce tear-drop / angular cyan eye lenses
    bm_eye = bmesh.new()
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm_eye, (0.058, 0.024, 0.018),
                       loc=(hx + sx * 0.056, hy - 0.166, hz + 0.155),
                       rot_deg=(10, sx * 19, -sx * 24), taper_top=(0.82, 1.0), taper_bot=(0.72, 1.0), mat_idx=0)
    lenses = mm._new_mesh_obj("FX_HelmetLenses", bm_eye, [mats["plasma_fx"]], col, smooth=False, weighted_normal=False)
    weight_reg[lenses.name] = "RIG_Head"
    return helmet, lenses


# ---------------------------------------------------------------------------
# 2. SCULPTED V-KEELED CHEST CUIRASS, GORGET, AQUILA & ABDOMEN
# ---------------------------------------------------------------------------

def _build_iolan_chest_v2(mats, col, weight_reg):
    bm = bmesh.new()
    # mat slots: 0=dark_green, 1=black_green, 2=gunmetal, 3=gold

    # 16-point rounded dihedral V-keeled Space Marine pectoral cross-section
    # Zero rectangular box wall! Smooth rounded prow sweeping into armhole scallops.
    stations = [
        # (z, hw, fy_keel, fy_pec, fy_side, by_mid, by_side)
        (1.485, 0.258, -0.228, -0.205, -0.075, 0.215, 0.140),
        (1.560, 0.312, -0.280, -0.248, -0.092, 0.240, 0.162),
        (1.650, 0.372, -0.326, -0.285, -0.105, 0.264, 0.184),
        (1.755, 0.415, -0.348, -0.300, -0.105, 0.278, 0.194),
        (1.855, 0.428, -0.330, -0.282, -0.088, 0.272, 0.190),
        (1.928, 0.388, -0.278, -0.242, -0.068, 0.250, 0.172),
        (1.970, 0.325, -0.222, -0.202, -0.045, 0.228, 0.155),
    ]
    rows = []
    for z, hw, fyk, fyp, fys, bym, bys in stations:
        pts = [
            (0.0, fyk, z),
            (hw * 0.28, (fyk * 0.55 + fyp * 0.45), z),
            (hw * 0.56, fyp, z),
            (hw * 0.82, (fyp * 0.48 + fys * 0.52), z),
            (hw * 0.98, fys, z),
            (hw, 0.010, z),
            (hw * 0.92, bys * 0.65, z),
            (hw * 0.72, bys, z),
            (hw * 0.36, bym, z),
            (0.0, bym + 0.012, z),
            (-hw * 0.36, bym, z),
            (-hw * 0.72, bys, z),
            (-hw * 0.92, bys * 0.65, z),
            (-hw, 0.010, z),
            (-hw * 0.98, fys, z),
            (-hw * 0.82, (fyp * 0.48 + fys * 0.52), z),
            (-hw * 0.56, fyp, z),
            (-hw * 0.28, (fyk * 0.55 + fyp * 0.45), z),
        ]
        rows.append([bm.verts.new(p) for p in pts])
    n_p = len(rows[0])
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        for s in range(n_p):
            sn = (s + 1) % n_p
            mi = 1 if (i == 0 or s in (5, 13)) else 0
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = mi
    bm.faces.new(tuple(reversed(rows[0]))).material_index = 1
    bm.faces.new(tuple(rows[-1])).material_index = 0

    # Stepped lateral rib/oblique plates + gunmetal cooling vents
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm, (0.048, 0.190, 0.235), loc=(sx * 0.352, -0.025, 1.635), rot_deg=(0, sx * 15, 0), mat_idx=1)
        for vz in (1.575, 1.630, 1.685):
            mm._bm_add_box(bm, (0.024, 0.118, 0.016), loc=(sx * 0.376, -0.025, vz), mat_idx=2)
        # Upper shoulder-bridge carapace caps (framing arms cleanly)
        mm._bm_add_box(bm, (0.165, 0.265, 0.068), loc=(sx * 0.258, 0.008, 1.946), rot_deg=(0, sx * 14, 0), mat_idx=0)
        # Small gold rivet trim studs on pectoral harness edge
        mm._bm_add_cyl(bm, 0.014, 0.012, 0.018, segs=8, loc=(sx * 0.290, -0.258, 1.882), rot_deg=(75, 0, -sx * 24), mat_idx=3)
        mm._bm_add_cyl(bm, 0.014, 0.012, 0.018, segs=8, loc=(sx * 0.262, -0.278, 1.678), rot_deg=(82, 0, -sx * 22), mat_idx=3)

    # Wide U-shaped sculpted armored Gorget Collar (matches Ref Callout 01 — keeps helmet clear!)
    g_segs = 18
    gi_b, go_b, gi_t, go_t = [], [], [], []
    for s in range(g_segs + 1):
        # ang=0 is BACK (+Y), ang=+-180 is FRONT (-Y)
        ang = math.radians(-148.0 + (s / g_segs) * 296.0)
        ca, sa = math.cos(ang), math.sin(ang)
        # Higher at back & sides, sculpted lower U-dip in front so jawline & snout shine!
        z_top = 1.995 + (0.048 if ca > 0.15 else 0.0) - (0.028 if ca < -0.45 else 0.0)
        r_in_x, r_in_y = 0.198, 0.188
        r_ou_x, r_ou_y = 0.258, 0.242
        gi_b.append(bm.verts.new((sa * r_in_x, ca * r_in_y - 0.008, 1.908)))
        go_b.append(bm.verts.new((sa * r_ou_x, ca * r_ou_y - 0.008, 1.908)))
        gi_t.append(bm.verts.new((sa * (r_in_x + 0.012), ca * (r_in_y + 0.010) - 0.008, z_top)))
        go_t.append(bm.verts.new((sa * (r_ou_x + 0.010), ca * (r_ou_y + 0.010) - 0.008, z_top + 0.008)))
    for s in range(g_segs):
        bm.faces.new((go_b[s], go_b[s + 1], go_t[s + 1], go_t[s])).material_index = 0
        bm.faces.new((gi_t[s], gi_t[s + 1], gi_b[s + 1], gi_b[s])).material_index = 1
        bm.faces.new((go_t[s], go_t[s + 1], gi_t[s + 1], gi_t[s])).material_index = 0
        bm.faces.new((gi_b[s], gi_b[s + 1], go_b[s + 1], go_b[s])).material_index = 1
    bm.faces.new((go_b[0], go_t[0], gi_t[0], gi_b[0])).material_index = 1
    bm.faces.new((gi_b[-1], gi_t[-1], go_t[-1], go_b[-1])).material_index = 1

    # Front rounded gorget lip (low enough to expose entire vox-snout & chin!)
    mm._bm_add_box(bm, (0.245, 0.056, 0.072), loc=(0.0, -0.228, 1.946), rot_deg=(18, 0, 0), taper_top=(1.06, 0.88), mat_idx=0)
    # Thin metallic bevel rim accent on front gorget
    mm._bm_add_box(bm, (0.232, 0.022, 0.018), loc=(0.0, -0.244, 1.980), rot_deg=(18, 0, 0), mat_idx=2)

    # Backpack mounting boss on rear torso
    mm._bm_add_box(bm, (0.320, 0.088, 0.305), loc=(0.0, 0.278, 1.745), mat_idx=2)

    chest = mm._new_mesh_obj(
        "ARM_ChestArmor", bm,
        [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["gold"]],
        col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
    )
    weight_reg[chest.name] = "RIG_Chest"

    # Bold Conformal High-Relief 3D Aged-Gold Imperialis (Winged Skull Aquila)
    # Sculpted armored skull seamlessly locked to sweeping 6-pinion wings!
    bm_aq = bmesh.new()
    # Sculpted cranium + angular cheek/jaw + dark-recessed brow bar & teeth notches
    mm._bm_add_loft(bm_aq, [
        {"z": 1.734, "rx": 0.028, "ry": 0.026, "oy": -0.358, "sq": 0.65},
        {"z": 1.760, "rx": 0.038, "ry": 0.034, "oy": -0.362, "sq": 0.55},
        {"z": 1.792, "rx": 0.048, "ry": 0.038, "oy": -0.360, "sq": 0.45},
        {"z": 1.824, "rx": 0.044, "ry": 0.034, "oy": -0.354, "sq": 0.42},
        {"z": 1.842, "rx": 0.026, "ry": 0.024, "oy": -0.348, "sq": 0.48},
    ], segs=10, mat_idx=0)
    # Heavy stylized skull brow ridge + cheekbone bosses
    mm._bm_add_box(bm_aq, (0.078, 0.026, 0.018), loc=(0.0, -0.382, 1.806), rot_deg=(10, 0, 0), mat_idx=0)
    for sx in (-1.0, 1.0):
        # Cheekbone ridge flanking nasal cavity
        mm._bm_add_box(bm_aq, (0.022, 0.024, 0.024), loc=(sx * 0.026, -0.382, 1.778), rot_deg=(6, 0, -sx * 10), mat_idx=0)
        # Eye socket dark recessed backing
        mm._bm_add_box(bm_aq, (0.020, 0.016, 0.016), loc=(sx * 0.018, -0.386, 1.793), mat_idx=1)
        # Local pectoral tangent basis angled along V-keel
        yaw = sx * math.radians(17.0)
        x_r = Vector((math.cos(yaw), math.sin(yaw), 0.0))
        y_f = Vector((-math.sin(yaw), math.cos(yaw), 0.0)).normalized()
        z_u = Vector((0.0, 0.0, 1.0))
        # Sweeping primary feather fan bridging flush into skull sides (no gap!)
        _bm_add_sculpted_wing_set(
            bm_aq, (sx * 0.022, -0.350, 1.806), x_r, y_f, z_u,
            side=sx, feathers=6, span=0.238, height=0.114, thick=0.028, sweep_deg=18.0, mat_idx=0, curve_rad=0.80,
        )
        # Inner upper wing collar arch framing the skull
        mm._bm_add_box(bm_aq, (0.165, 0.028, 0.026),
                       loc=(sx * 0.105, -0.336, 1.856),
                       rot_deg=(8, -sx * 16, sx * 17), taper_top=(0.88, 0.85), mat_idx=0)
    aquila = mm._new_mesh_obj(
        "DEC_ChestAquila", bm_aq, [mats["gold"], mats["black_green"]],
        col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=44.0, weighted_normal=True,
    )
    weight_reg[aquila.name] = "RIG_Chest"

    # Purity seal pinned cleanly on outer right edge of left pauldron rim/chest corner (zero forearm overlap!)
    bm_ps = bmesh.new()
    mm._bm_add_cyl(bm_ps, 0.032, 0.028, 0.022, segs=10, loc=(0.292, -0.276, 1.855), rot_deg=(78, 0, 26), mat_idx=0)
    mm._bm_add_cyl(bm_ps, 0.020, 0.018, 0.028, segs=8, loc=(0.292, -0.279, 1.855), rot_deg=(78, 0, 26), mat_idx=0)
    mm._bm_add_box(bm_ps, (0.030, 0.010, 0.165), loc=(0.302, -0.268, 1.760), rot_deg=(10, 8, 24), mat_idx=1)
    mm._bm_add_box(bm_ps, (0.026, 0.010, 0.130), loc=(0.278, -0.274, 1.774), rot_deg=(8, -6, 24), mat_idx=1)
    seal = mm._new_mesh_obj(
        "DEC_PuritySeal_Chest", bm_ps, [mats["blood_red"], mats["bone"]],
        col, smooth=False, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
    )
    weight_reg[seal.name] = "RIG_Chest"

    # V-tapered segmented abdominal armor (3 overlapping chevron lames + lateral pistons)
    bm_ab = bmesh.new()
    mm._bm_add_loft(bm_ab, [
        {"z": 1.295, "rx": 0.228, "ry": 0.178, "sq": 0.56},
        {"z": 1.498, "rx": 0.278, "ry": 0.206, "sq": 0.54},
    ], segs=16, mat_idx=0)
    for rz, rx, ry in ((1.348, 0.250, 0.194), (1.410, 0.268, 0.208), (1.472, 0.292, 0.222)):
        mm._bm_add_loft(bm_ab, [
            {"z": rz - 0.022, "rx": rx * 0.96, "ry": ry * 0.96, "sq": 0.62},
            {"z": rz + 0.022, "rx": rx * 1.03, "ry": ry * 1.03, "sq": 0.62},
        ], segs=16, mat_idx=1)
    for sx in (-1.0, 1.0):
        mm._bm_add_cyl(bm_ab, 0.024, 0.020, 0.20, segs=10, loc=(sx * 0.262, 0.035, 1.395), rot_deg=(0, sx * 16, 0), mat_idx=2)
    abdomen = mm._new_mesh_obj(
        "ARM_Abdomen", bm_ab, [mats["rubber"], mats["dark_green"], mats["gunmetal"]],
        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True,
    )
    weight_reg[abdomen.name] = "RIG_Spine"
    return chest, aquila, seal, abdomen


# ---------------------------------------------------------------------------
# 3. BELL-FLARED MULTI-LAYERED PAULDRONS (Gold Trim + Sculpted Winged Sword)
# ---------------------------------------------------------------------------

def _build_iolan_pauldron_v2(name, side, center, mats, col, weight_reg, is_left=True):
    cx, cy, cz = center
    u_segs, v_segs = 14, 12
    # Heroic Mk.X Tacticus bell-flared dome wrapping smoothly over shoulder (matches Ref Callout 02!)
    r_x, r_y, r_z, thick = 0.270, 0.274, 0.258, 0.048

    def surf_pt(u, v, rad_off=0.0):
        # u: 0 (neck top arch) -> 1 (lower flared outer skirt)
        # v: 0 (front vertical trim edge) -> 1 (back vertical trim edge)
        phi = (v - 0.5) * math.radians(176.0)
        ang = (0.04 + u * 0.62) * math.pi
        # Bell flare widens lower rim smoothly outward & wraps around front/back shoulder curve
        flare = 1.0 + 0.12 * (u ** 2.0)
        cp, sp = math.cos(phi * 0.52), math.sin(phi)
        return Vector((
            cx + side * (math.sin(ang) * (r_x + rad_off) * flare * (0.76 + 0.24 * cp)),
            cy + sp * (r_y + rad_off) * (0.82 + 0.18 * math.sin(ang)) * flare * 0.96,
            cz + math.cos(ang) * (r_z + rad_off) * (0.98 + 0.04 * math.sin(u * math.pi)),
        ))

    def surf_nrm(u, v):
        du = surf_pt(min(1.0, u + 0.01), v) - surf_pt(max(0.0, u - 0.01), v)
        dv = surf_pt(u, min(1.0, v + 0.01)) - surf_pt(u, max(0.0, v - 0.01))
        return (du.cross(dv) if side > 0 else dv.cross(du)).normalized()

    bm = bmesh.new()
    # mat slots: 0=dark_green, 1=gold (raised trim lip!), 2=black_green, 3=gunmetal
    outer_grid, inner_grid = [], []
    for vi in range(v_segs + 1):
        vf = vi / v_segs
        o_row, i_row = [], []
        for ui in range(u_segs + 1):
            uf = ui / u_segs
            is_border = (ui in (0, 1, u_segs - 1, u_segs)) or (vi in (0, 1, v_segs - 1, v_segs))
            o_row.append(bm.verts.new(surf_pt(uf, vf, 0.022 if is_border else 0.0)))
            i_row.append(bm.verts.new(surf_pt(uf, vf, -thick)))
        outer_grid.append(o_row)
        inner_grid.append(i_row)
    for vi in range(v_segs):
        for ui in range(u_segs):
            is_trim = (ui == 0 or ui == u_segs - 1 or vi == 0 or vi == v_segs - 1)
            mi = 1 if is_trim else 0
            v00, v10, v11, v01 = outer_grid[vi][ui], outer_grid[vi][ui + 1], outer_grid[vi + 1][ui + 1], outer_grid[vi + 1][ui]
            bm.faces.new((v00, v01, v11, v10) if side > 0 else (v00, v10, v11, v01)).material_index = mi
            i00, i10, i11, i01 = inner_grid[vi][ui], inner_grid[vi][ui + 1], inner_grid[vi + 1][ui + 1], inner_grid[vi + 1][ui]
            bm.faces.new((i00, i10, i11, i01) if side > 0 else (i00, i01, i11, i10)).material_index = 2
    for ui in range(u_segs):
        for vi, flip in ((0, side < 0), (v_segs, side > 0)):
            a, b, c, d = outer_grid[vi][ui], outer_grid[vi][ui + 1], inner_grid[vi][ui + 1], inner_grid[vi][ui]
            bm.faces.new((a, b, c, d) if flip else (d, c, b, a)).material_index = 1
    for vi in range(v_segs):
        for ui, flip in ((0, side > 0), (u_segs, side < 0)):
            a, b, c, d = outer_grid[vi][ui], outer_grid[vi + 1][ui], inner_grid[vi + 1][ui], inner_grid[vi][ui]
            bm.faces.new((a, b, c, d) if flip else (d, c, b, a)).material_index = 1

    # Recessed mechanical inner sub-pauldron lamina (tucked cleanly INSIDE shell, never bulging out!)
    mm._bm_add_loft(bm, [
        {"z": cz - 0.145, "rx": 0.132, "ry": 0.142, "ox": cx + side * 0.068, "oy": cy, "sq": 0.44},
        {"z": cz + 0.012, "rx": 0.148, "ry": 0.158, "ox": cx + side * 0.060, "oy": cy, "sq": 0.44},
        {"z": cz + 0.155, "rx": 0.128, "ry": 0.136, "ox": cx + side * 0.045, "oy": cy, "sq": 0.48},
    ], segs=12, mat_idx=2)

    # Rivet studs along the raised Aged Gold trim frame (matches Ref Callout 02!)
    rivets = [(0.18, 0.04), (0.50, 0.04), (0.82, 0.04), (0.18, 0.96), (0.50, 0.96), (0.82, 0.96), (0.96, 0.25), (0.96, 0.50), (0.96, 0.75)]
    for ru, rv in rivets:
        rp = surf_pt(ru, rv, 0.025)
        rn = surf_nrm(ru, rv)
        mm._bm_add_cyl(bm, 0.010, 0.008, 0.012, segs=6, loc=rp,
                       rot_deg=tuple(math.degrees(a) for a in mm.align_quat((0, 0, 1), rn).to_euler('XYZ')), mat_idx=3)

    bone = "RIG_Shoulder_L" if side > 0 else "RIG_Shoulder_R"
    obj = mm._new_mesh_obj(
        name, bm, [mats["dark_green"], mats["gold"], mats["black_green"], mats["gunmetal"]],
        col, smooth=True, sharp_angle_deg=52.0, bevel_w=0.0, weighted_normal=True,
    )
    weight_reg[obj.name] = bone

    # Conformal 3D Chapter Insignia (Bone White)
    bm_e = bmesh.new()
    eu_c, ev_c = 0.56, 0.50
    em_p, em_n = surf_pt(eu_c, ev_c, 0.014), surf_nrm(eu_c, ev_c)
    up_t = (surf_pt(eu_c - 0.10, ev_c) - surf_pt(eu_c + 0.10, ev_c)).normalized()
    x_t = up_t.cross(em_n).normalized()
    y_t = em_n.cross(x_t).normalized()
    em_m = Matrix.Translation(em_p) @ mm.basis_matrix(x_t, y_t, em_n)

    def ebox(size, lpos, lrot=(0, 0, 0), ttop=(1.0, 1.0), tbot=(1.0, 1.0)):
        sub = bmesh.new()
        mm._bm_add_box(sub, size, loc=lpos, rot_deg=lrot, taper_top=ttop, taper_bot=tbot)
        bmesh.ops.transform(sub, matrix=em_m, verts=sub.verts)
        for f in sub.faces:
            bm_e.faces.new([bm_e.verts.new(v.co) for v in f.verts]).material_index = 0
        sub.free()

    if is_left:
        # Iconic Dark Angels Winged Sword (matches Ref Callout 02!)
        ebox((0.026, 0.172, 0.022), (0, -0.020, 0.004), ttop=(0.90, 0.90), tbot=(0.35, 0.72))  # tapered blade
        ebox((0.088, 0.020, 0.024), (0, 0.044, 0.005))  # crossguard
        ebox((0.020, 0.042, 0.020), (0, 0.072, 0.005))  # hilt
        ebox((0.030, 0.018, 0.024), (0, 0.095, 0.005))  # pommel
        for sx in (-1.0, 1.0):
            for fi, (fw, fh, fy, fx, rz) in enumerate((
                (0.112, 0.020, 0.036, 0.068, sx * 22.0),
                (0.098, 0.019, 0.013, 0.060, sx * 14.0),
                (0.082, 0.017, -0.009, 0.052, sx * 8.0),
                (0.064, 0.015, -0.029, 0.042, sx * 2.0),
                (0.044, 0.013, -0.047, 0.032, -sx * 4.0),
            )):
                ebox((fw, fh, 0.020), (sx * fx, fy, -0.004 - fi * 0.0012), (0.0, -sx * 16.0, rz))
        emb_name = "DEC_PauldronEmblem_L"
    else:
        # Tactical Fire Support Chevron (upward double-chevron with center pip)
        ebox((0.095, 0.022, 0.018), (-0.034, 0.014, 0.003), (0.0, 8.0, 42.0))
        ebox((0.095, 0.022, 0.018), (0.034, 0.014, 0.003), (0.0, -8.0, -42.0))
        ebox((0.095, 0.022, 0.018), (0.0, -0.036, 0.004))
        emb_name = "DEC_PauldronInsignia_R"

    emb_obj = mm._new_mesh_obj(
        emb_name, bm_e, [mats["bone"]], col,
        smooth=False, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
    )
    weight_reg[emb_obj.name] = bone
    return obj, emb_obj


# ---------------------------------------------------------------------------
# 4. HEAVY CRUSADER LEGS, INTEGRATED KNEE GUARDS, FLARED GREAVES & SABATONS
# ---------------------------------------------------------------------------

def _build_iolan_legs_v2(hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L, mats, col, weight_reg):
    objs = []
    for side, s_ch, h_p, k_p, a_p, fyaw in (
        (-1.0, "R", hip_R, knee_R, ankle_R, -16.0),
        (1.0, "L", hip_L, knee_L, ankle_L, 16.0),
    ):
        # --- Heavy Multi-Plate Armored Sabaton Boot ---
        bm_b = bmesh.new()
        # mat slots: 0=dark_green, 1=gunmetal, 2=black_green
        # Thick treaded heavy boot sole (wide & grounded!)
        mm._bm_add_box(bm_b, (0.282, 0.445, 0.058), loc=(0, -0.068, 0.029), taper_top=(0.94, 0.96), mat_idx=1)
        # Splayed traction lugs along sole bottom
        for ty in (-0.21, -0.11, -0.01, 0.09):
            mm._bm_add_box(bm_b, (0.296, 0.038, 0.026), loc=(0, ty, 0.013), mat_idx=2)
        # Rounded broad armored toe-cap dome + overlapping instep lames (matches Ref Front/Side!)
        mm._bm_add_loft(bm_b, [
            {"z": 0.052, "rx": 0.140, "ry": 0.216, "oy": -0.068, "sq": 0.50},
            {"z": 0.105, "rx": 0.134, "ry": 0.194, "oy": -0.050, "sq": 0.52},
            {"z": 0.155, "rx": 0.120, "ry": 0.155, "oy": -0.022, "sq": 0.56},
            {"z": 0.198, "rx": 0.106, "ry": 0.122, "oy": 0.002, "sq": 0.58},
        ], segs=16, mat_idx=0)
        # Stepped instep plate bands
        mm._bm_add_box(bm_b, (0.168, 0.088, 0.024), loc=(0, -0.140, 0.136), rot_deg=(30, 0, 0), taper_top=(0.86, 0.92), mat_idx=2)
        mm._bm_add_box(bm_b, (0.148, 0.068, 0.022), loc=(0, -0.088, 0.168), rot_deg=(32, 0, 0), taper_top=(0.86, 0.92), mat_idx=1)
        # Heavy heel counter & rear stabilizer spur
        mm._bm_add_box(bm_b, (0.216, 0.132, 0.128), loc=(0, 0.092, 0.108), taper_top=(0.88, 0.86), mat_idx=2)
        # Twin ankle hydraulic pistons
        for sx in (-1.0, 1.0):
            mm._bm_add_cyl(bm_b, 0.026, 0.022, 0.150, segs=10, loc=(sx * 0.132, 0.015, 0.168), rot_deg=(-10, sx * 8, 0), mat_idx=1)
        bmesh.ops.transform(
            bm_b,
            matrix=Matrix.Translation(Vector((a_p.x, a_p.y, 0.0))) @ Euler((0, 0, math.radians(fyaw)), 'XYZ').to_matrix().to_4x4(),
            verts=bm_b.verts,
        )
        boot = mm._new_mesh_obj(
            f"ARM_Boot_{s_ch}", bm_b, [mats["dark_green"], mats["gunmetal"], mats["black_green"]],
            col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True,
        )
        weight_reg[boot.name] = f"RIG_Foot_{s_ch}"
        objs.append(boot)

        # --- Bell-Flared Heavy Crusader Greave (matches Ref Front & Side!) ---
        gx, gy = (a_p.x + k_p.x) * 0.5, (a_p.y + k_p.y) * 0.5
        bm_g = bmesh.new()
        specs = [
            # (z, rx, fy_keel, fy_side, by_calf, lift)
            (0.156, 0.194, -0.216, -0.152, 0.184, 0.046),
            (0.240, 0.180, -0.196, -0.140, 0.174, 0.020),
            (0.365, 0.164, -0.182, -0.128, 0.172, 0.004),
            (0.505, 0.152, -0.168, -0.118, 0.156, 0.000),
            (0.625, 0.142, -0.156, -0.112, 0.132, 0.000),
            (0.695, 0.136, -0.148, -0.106, 0.114, 0.000),
        ]
        rows = []
        for z, rx, fyk, fys, bcy, lift in specs:
            pts = [
                (0.0, fyk, z + lift),
                (rx * 0.42, (fyk * 0.5 + fys * 0.5), z + lift * 0.65),
                (rx * 0.78, fys, z + lift * 0.3),
                (rx, -0.020, z),
                (rx * 0.96, bcy * 0.48, z),
                (rx * 0.74, bcy * 0.85, z),
                (rx * 0.36, bcy, z),
                (-rx * 0.36, bcy, z),
                (-rx * 0.74, bcy * 0.85, z),
                (-rx * 0.96, bcy * 0.48, z),
                (-rx, -0.020, z),
                (-rx * 0.78, fys, z + lift * 0.3),
                (-rx * 0.42, (fyk * 0.5 + fys * 0.5), z + lift * 0.65),
            ]
            rows.append([bm_g.verts.new(p) for p in pts])
        np_g = len(rows[0])
        for i in range(len(rows) - 1):
            r0, r1 = rows[i], rows[i + 1]
            for s in range(np_g):
                sn = (s + 1) % np_g
                bm_g.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 0
        bm_g.faces.new(tuple(reversed(rows[0]))).material_index = 2
        bm_g.faces.new(tuple(rows[-1])).material_index = 2

        # Rear calf exhaust ribs & vertical ankle strut
        for vz in (0.32, 0.39, 0.46):
            mm._bm_add_box(bm_g, (0.106, 0.028, 0.020), loc=(0, 0.178, vz), mat_idx=1)
        mm._bm_add_cyl(bm_g, 0.024, 0.020, 0.20, segs=10, loc=(0, 0.160, 0.220), rot_deg=(-12, 0, 0), mat_idx=1)

        # Prominent circular rounded ankle joint bosses on both flanks (matches Ref!)
        for sx in (-1.0, 1.0):
            mm._bm_add_cyl(bm_g, 0.068, 0.064, 0.040, segs=16, loc=(sx * 0.184, 0.008, 0.214), rot_deg=(0, 90, 0), mat_idx=0)
            mm._bm_add_cyl(bm_g, 0.036, 0.032, 0.048, segs=12, loc=(sx * 0.188, 0.008, 0.214), rot_deg=(0, 90, 0), mat_idx=1)

        # Subtle left greave purity seal for authentic Dark Angels asymmetry
        if side > 0:
            mm._bm_add_cyl(bm_g, 0.028, 0.024, 0.020, segs=10, loc=(0.158, -0.055, 0.505), rot_deg=(0, 90, -18), mat_idx=3)
            mm._bm_add_box(bm_g, (0.012, 0.026, 0.165), loc=(0.166, -0.045, 0.415), rot_deg=(12, 8, -12), mat_idx=4)

        bmesh.ops.transform(
            bm_g,
            matrix=Matrix.Translation(Vector((gx, gy, 0.0))) @ Euler((0, 0, math.radians(fyaw * 0.5)), 'XYZ').to_matrix().to_4x4(),
            verts=bm_g.verts,
        )
        greave = mm._new_mesh_obj(
            f"ARM_Greave_{s_ch}", bm_g, [mats["dark_green"], mats["gunmetal"], mats["black_green"], mats["blood_red"], mats["bone"]],
            col, smooth=True, sharp_angle_deg=48.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
        )
        weight_reg[greave.name] = f"RIG_Shin_{s_ch}"
        objs.append(greave)

        # --- Integrated Domed Mk.X Flanged Knee Guard (Poleyn) ---
        k_fwd = Vector((math.sin(math.radians(fyaw * 0.5)), -math.cos(math.radians(fyaw * 0.5)), 0.0)).normalized()
        x_r = k_fwd.cross(Vector((0, 0, 1))).normalized()
        z_u = x_r.cross(k_fwd).normalized()
        bm_k = bmesh.new()
        # Mechanical knee drum core inside joint
        mm._bm_add_cyl(bm_k, 0.112, 0.112, 0.228, segs=14, loc=(0, -0.015, 0), rot_deg=(0, 90, 0), mat_idx=2)
        # Smooth domed poleyn shield integrating seamlessly into upper greave lip
        _bm_add_uv_sphere(bm_k, 0.140, 0.095, 0.132, u_segs=12, v_segs=8, loc=(0, 0.095, 0.010), mat_idx=0)
        # Swept upper rounded flanged crest lip (classic Mk.X silhouette!)
        mm._bm_add_loft(bm_k, [
            {"z": -0.075, "rx": 0.132, "ry": 0.048, "oy": 0.105, "sq": 0.52},
            {"z": 0.035, "rx": 0.148, "ry": 0.056, "oy": 0.112, "sq": 0.48},
            {"z": 0.118, "rx": 0.118, "ry": 0.044, "oy": 0.098, "sq": 0.54},
        ], segs=14, mat_idx=0)
        mm._bm_add_box(bm_k, (0.145, 0.022, 0.020), loc=(0, 0.145, 0.092), rot_deg=(-14, 0, 0), taper_top=(0.82, 1.0), mat_idx=1)
        bmesh.ops.transform(bm_k, matrix=Matrix.Translation(k_p) @ mm.basis_matrix(x_r, k_fwd, z_u), verts=bm_k.verts)
        knee = mm._new_mesh_obj(
            f"ARM_KneePad_{s_ch}", bm_k, [mats["dark_green"], mats["black_green"], mats["rubber"]],
            col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
        )
        weight_reg[knee.name] = f"RIG_Shin_{s_ch}"
        objs.append(knee)

        # --- Thick Rounded Muscular Thigh Armor (Cuisse) ---
        bm_t = bmesh.new()
        mm._bm_add_loft(bm_t, [
            {"z": 0.742, "rx": 0.138, "ry": 0.148, "oy": -0.022, "sq": 0.44},
            {"z": 0.905, "rx": 0.164, "ry": 0.172, "oy": -0.015, "sq": 0.42},
            {"z": 1.055, "rx": 0.176, "ry": 0.184, "oy": -0.006, "sq": 0.42},
            {"z": 1.168, "rx": 0.172, "ry": 0.176, "oy": 0.0, "sq": 0.46},
        ], segs=16, mat_idx=0)
        # Subtle layered outer thigh plate + rear hamstring scallop vent
        mm._bm_add_box(bm_t, (0.044, 0.215, 0.295), loc=(side * 0.164, -0.006, 0.960),
                       rot_deg=(0, side * 5, 0), taper_bot=(0.82, 0.85), mat_idx=1)
        for rz in (0.91, 0.955, 1.00):
            mm._bm_add_box(bm_t, (0.022, 0.095, 0.014), loc=(side * 0.184, -0.006, rz), mat_idx=2)
        bmesh.ops.transform(
            bm_t,
            matrix=Matrix.Translation(Vector(((k_p.x + h_p.x) * 0.5, (k_p.y + h_p.y) * 0.5, 0.0))) @ Euler((0, 0, math.radians(fyaw * 0.25)), 'XYZ').to_matrix().to_4x4(),
            verts=bm_t.verts,
        )
        thigh = mm._new_mesh_obj(
            f"ARM_Thigh_{s_ch}", bm_t, [mats["dark_green"], mats["black_green"], mats["gunmetal"]],
            col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
        )
        weight_reg[thigh.name] = f"RIG_Thigh_{s_ch}"
        objs.append(thigh)
    return objs


# ---------------------------------------------------------------------------
# 5. PELVIS, LAYERED HIP TASSETS, BELT & POUCHES
# ---------------------------------------------------------------------------

def _build_iolan_pelvis_v2(mats, col, weight_reg):
    bm_p = bmesh.new()
    # mat slots: 0=dark_green, 1=black_green, 2=gunmetal, 3=rubber, 4=gold
    mm._bm_add_loft(bm_p, [
        {"z": 1.115, "rx": 0.232, "ry": 0.168, "sq": 0.54},
        {"z": 1.298, "rx": 0.258, "ry": 0.190, "sq": 0.54},
    ], segs=16, mat_idx=3)
    # Sculpted rounded beveled codpiece
    mm._bm_add_loft(bm_p, [
        {"z": 1.035, "rx": 0.072, "ry": 0.068, "oy": -0.148, "sq": 0.56},
        {"z": 1.155, "rx": 0.112, "ry": 0.095, "oy": -0.172, "sq": 0.52},
        {"z": 1.265, "rx": 0.122, "ry": 0.092, "oy": -0.164, "sq": 0.56},
    ], segs=12, mat_idx=0)
    # Rear buttock armor plate
    mm._bm_add_box(bm_p, (0.390, 0.120, 0.218), loc=(0, 0.170, 1.195), rot_deg=(-8, 0, 0), taper_bot=(0.82, 0.85), mat_idx=0)
    # Heavy armor belt + gunmetal trim + ornate gothic buckle
    mm._bm_add_loft(bm_p, [
        {"z": 1.238, "rx": 0.278, "ry": 0.202, "sq": 0.58},
        {"z": 1.335, "rx": 0.276, "ry": 0.200, "sq": 0.58},
    ], segs=16, mat_idx=1)
    mm._bm_add_box(bm_p, (0.148, 0.066, 0.122), loc=(0, -0.214, 1.286), mat_idx=2)
    mm._bm_add_box(bm_p, (0.092, 0.028, 0.072), loc=(0, -0.244, 1.286), mat_idx=4)
    # Layered hip tasset armor plates framing upper thighs (matches Ref Front/Side!)
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm_p, (0.078, 0.278, 0.268), loc=(sx * 0.312, -0.010, 1.132),
                       rot_deg=(0, -sx * 24, 0), taper_bot=(0.84, 0.82), mat_idx=0)
        mm._bm_add_box(bm_p, (0.048, 0.082, 0.076), loc=(sx * 0.278, -0.010, 1.258),
                       rot_deg=(0, -sx * 12, 0), mat_idx=2)
    pelvis = mm._new_mesh_obj(
        "ARM_Pelvis", bm_p, [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["rubber"], mats["gold"]],
        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True,
    )
    weight_reg[pelvis.name] = "RIG_Pelvis"

    bm_po = bmesh.new()
    for px, py, rz in ((-0.205, -0.195, -20), (0.205, -0.195, 22), (-0.282, 0.135, -145)):
        mm._bm_add_box(bm_po, (0.098, 0.088, 0.128), loc=(px, py, 1.262), rot_deg=(4, 0, rz), mat_idx=0)
        mm._bm_add_box(bm_po, (0.104, 0.048, 0.046), loc=(px * 1.02, py - 0.022 if py < 0 else py + 0.022, 1.306), rot_deg=(4, 0, rz), mat_idx=0)
        mm._bm_add_cyl(bm_po, 0.012, 0.012, 0.016, segs=8, loc=(px * 1.02, py - 0.044 if py < 0 else py + 0.044, 1.284), rot_deg=(90, 0, rz), mat_idx=1)
    # Krak grenade / plasma canister on right-side belt
    mm._bm_add_cyl(bm_po, 0.038, 0.038, 0.104, segs=12, loc=(0.288, -0.122, 1.248), rot_deg=(8, -14, 0), mat_idx=2)
    mm._bm_add_cyl(bm_po, 0.042, 0.042, 0.022, segs=12, loc=(0.288, -0.122, 1.274), rot_deg=(8, -14, 0), mat_idx=3)
    pouches = mm._new_mesh_obj(
        "DEC_BeltPouches", bm_po, [mats["leather"], mats["gunmetal"], mats["gunmetal"], mats["blood_red"]],
        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.0, weighted_normal=True,
    )
    weight_reg[pouches.name] = "RIG_Pelvis"
    return pelvis, pouches


# ---------------------------------------------------------------------------
# 6. ICONIC SPACE MARINE POWER BACKPACK (Spherical Hooded Lateral Vents!)
# ---------------------------------------------------------------------------

def _build_iolan_backpack_v2(mats, col, weight_reg):
    bm = bmesh.new()
    # mat slots: 0=dark_green, 1=black_green, 2=gunmetal

    # Tapered lower reactor base housing
    mm._bm_add_box(bm, (0.420, 0.245, 0.200), loc=(0, 0.365, 1.545), taper_bot=(0.76, 0.80), mat_idx=0)
    # Main sculpted central power carapace (rounded chamfered upper torso pack)
    mm._bm_add_loft(bm, [
        {"z": 1.60, "rx": 0.235, "ry": 0.165, "oy": 0.388, "sq": 0.56},
        {"z": 1.82, "rx": 0.275, "ry": 0.185, "oy": 0.398, "sq": 0.54},
        {"z": 1.98, "rx": 0.252, "ry": 0.168, "oy": 0.390, "sq": 0.56},
        {"z": 2.06, "rx": 0.195, "ry": 0.128, "oy": 0.376, "sq": 0.58},
    ], segs=16, mat_idx=0)

    # Top central radiator louver bank (matches Ref Callout 03!)
    for li in range(5):
        mm._bm_add_box(bm, (0.018, 0.095, 0.044), loc=(-0.068 + li * 0.034, 0.420, 2.066), mat_idx=2)

    # Bold domed central circular reactor core housing + lower circular cap
    _bm_add_uv_sphere(bm, 0.145, 0.105, 0.145, u_segs=12, v_segs=8, loc=(0, 0.525, 1.825), mat_idx=0)
    mm._bm_add_cyl(bm, 0.156, 0.150, 0.036, segs=12, loc=(0, 0.515, 1.825), rot_deg=(90, 0, 0), mat_idx=1)
    # Outer ring bolts around central dome
    for bi in range(6):
        a = (bi / 6.0) * math.tau
        mm._bm_add_cyl(bm, 0.014, 0.012, 0.022, segs=6,
                       loc=(math.cos(a) * 0.142, 0.535, 1.825 + math.sin(a) * 0.142), rot_deg=(90, 0, 0), mat_idx=2)
    # Secondary smaller lower reactor cap
    mm._bm_add_cyl(bm, 0.088, 0.078, 0.068, segs=10, loc=(0, 0.505, 1.585), rot_deg=(90, 0, 0), mat_idx=0)
    mm._bm_add_cyl(bm, 0.056, 0.052, 0.082, segs=10, loc=(0, 0.515, 1.585), rot_deg=(90, 0, 0), mat_idx=2)

    # Iconic twin wide-set spherical hooded stabilizer exhaust pods (matches Ref Callout 03!)
    for sx in (-1.0, 1.0):
        # Armored boom strut sweeping up & outward
        mm._bm_add_box(bm, (0.145, 0.148, 0.285), loc=(sx * 0.268, 0.422, 1.985),
                       rot_deg=(-14, sx * 36, 0), taper_top=(0.88, 0.90), mat_idx=0)
        # Large spherical upper stabilizer pod housing
        pod_c = Vector((sx * 0.365, 0.452, 2.095))
        _bm_add_uv_sphere(bm, 0.138, 0.138, 0.136, u_segs=12, v_segs=8, loc=pod_c, mat_idx=0)
        # Hooded collar ring + circular jet exhaust nozzle facing slightly down & outward
        noz_rot = (-28, sx * 68, 0)
        mm._bm_add_cyl(bm, 0.122, 0.114, 0.062, segs=12, loc=pod_c + Vector((sx * 0.085, 0.025, -0.055)), rot_deg=noz_rot, mat_idx=1)
        mm._bm_add_cyl(bm, 0.104, 0.088, 0.058, segs=12, loc=pod_c + Vector((sx * 0.112, 0.036, -0.072)), rot_deg=noz_rot, mat_idx=2)
        mm._bm_add_cyl(bm, 0.066, 0.056, 0.066, segs=10, loc=pod_c + Vector((sx * 0.124, 0.042, -0.080)), rot_deg=noz_rot, mat_idx=1)

        # Twin angled lower thruster exhaust housings (rectangular armored nozzles!)
        mm._bm_add_box(bm, (0.082, 0.088, 0.145), loc=(sx * 0.165, 0.460, 1.472), rot_deg=(-22, sx * 24, 0), taper_bot=(0.86, 0.86), mat_idx=0)
        mm._bm_add_box(bm, (0.066, 0.070, 0.052), loc=(sx * 0.194, 0.484, 1.410), rot_deg=(-22, sx * 24, 0), mat_idx=2)
        # Curved cooling pipe linking lower reactor housing up toward stabilizer arm
        mm._bm_add_tube(bm, [
            (sx * 0.185, 0.440, 1.595),
            (sx * 0.258, 0.456, 1.720),
            (sx * 0.268, 0.440, 1.885),
        ], radius=0.020, segs=6, corrugated=True, mat_idx=2)

    pack_outlet = Vector((-0.242, 0.365, 1.555))
    mm._bm_add_cyl(bm, 0.044, 0.038, 0.092, segs=12, loc=pack_outlet, rot_deg=(0, -68, 0), mat_idx=2)
    bp = mm._new_mesh_obj(
        "ARM_Backpack", bm, [mats["dark_green"], mats["black_green"], mats["gunmetal"]],
        col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=50.0, weighted_normal=True,
    )
    weight_reg[bp.name] = "RIG_Chest"
    return bp, pack_outlet


# ---------------------------------------------------------------------------
# 7. STANDALONE HARD-SURFACE PLASMA INCINERATOR (Matches Ref Callout 04!)
# ---------------------------------------------------------------------------

def _build_iolan_plasma_incinerator_v2(w_x, w_y, w_z, w_rot, wpt, pack_outlet, mats, col, weight_reg):
    grip_rot = tuple(math.degrees(a) for a in (mm.basis_matrix(w_x, w_y, w_z) @ Euler((math.radians(-18), 0, 0), 'XYZ').to_matrix().to_4x4()).to_euler('XYZ'))
    rot_barrel = tuple(math.degrees(a) for a in mm.basis_matrix(w_x, -w_z, w_y).to_euler('XYZ'))
    rot_side = tuple(math.degrees(a) for a in mm.basis_matrix(-w_z, w_y, w_x).to_euler('XYZ'))

    bm = bmesh.new()
    # mat slots: 0=gunmetal, 1=blood_red, 2=gold, 3=rubber

    # --- Sculpted Angled Buttstock & Receiver Housing ---
    mm._bm_add_box(bm, (0.096, 0.145, 0.142), loc=wpt(0, -0.175, 0.088), rot_deg=w_rot, taper_bot=(0.82, 0.85), mat_idx=0)
    mm._bm_add_box(bm, (0.104, 0.044, 0.158), loc=wpt(0, -0.254, 0.086), rot_deg=w_rot, mat_idx=3)  # buttpad
    # Crimson main upper/mid receiver casing (beveled & stepped!)
    mm._bm_add_box(bm, (0.138, 0.365, 0.162), loc=wpt(0, 0.125, 0.102), rot_deg=w_rot, taper_top=(0.94, 0.96), mat_idx=1)
    # Lower dark gunmetal chassis spine
    mm._bm_add_box(bm, (0.118, 0.560, 0.098), loc=wpt(0, 0.250, 0.025), rot_deg=w_rot, mat_idx=0)
    # Raised octagonal receiver containment collar linking receiver -> coil bay
    mm._bm_add_cyl(bm, 0.072, 0.072, 0.164, segs=12, loc=wpt(0, 0.135, 0.108), rot_deg=rot_side, mat_idx=0)
    mm._bm_add_cyl(bm, 0.048, 0.048, 0.174, segs=12, loc=wpt(0, 0.135, 0.108), rot_deg=rot_side, mat_idx=2)

    # Elevated armored iron-sight / carry-handle rail (matches Ref Callout 04!)
    mm._bm_add_box(bm, (0.068, 0.300, 0.036), loc=wpt(0, 0.055, 0.222), rot_deg=w_rot, taper_top=(0.85, 0.94), mat_idx=1)
    mm._bm_add_box(bm, (0.052, 0.048, 0.044), loc=wpt(0, -0.055, 0.194), rot_deg=w_rot, mat_idx=0)
    mm._bm_add_box(bm, (0.052, 0.058, 0.044), loc=wpt(0, 0.175, 0.194), rot_deg=w_rot, mat_idx=0)
    for ri in range(6):
        mm._bm_add_box(bm, (0.056, 0.018, 0.014), loc=wpt(0, -0.052 + ri * 0.042, 0.244), rot_deg=w_rot, mat_idx=3)

    # Pistol grip + trigger guard
    mm._bm_add_box(bm, (0.054, 0.078, 0.172), loc=wpt(0, 0.0, -0.022), rot_deg=grip_rot, mat_idx=3)
    mm._bm_add_box(bm, (0.042, 0.088, 0.016), loc=wpt(0, 0.068, -0.048), rot_deg=w_rot, mat_idx=0)

    # Twin angled under-barrel deuterium coolant flasks (distinctive Ref Callout 04 silhouette!)
    cable_intake = wpt(-0.052, 0.165, -0.048)
    for fy, tilt in ((0.180, -14.0), (0.268, 12.0)):
        f_rot = tuple(math.degrees(a) for a in (mm.basis_matrix(w_x, w_y, w_z) @ Euler((math.radians(tilt), 0, 0), 'XYZ').to_matrix().to_4x4()).to_euler('XYZ'))
        mm._bm_add_cyl(bm, 0.046, 0.042, 0.145, segs=12, loc=wpt(0, fy, -0.062), rot_deg=f_rot, mat_idx=0)
        mm._bm_add_cyl(bm, 0.050, 0.050, 0.024, segs=12, loc=wpt(0, fy, -0.095), rot_deg=f_rot, mat_idx=3)
    mm._bm_add_cyl(bm, 0.036, 0.034, 0.088, segs=10, loc=cable_intake, rot_deg=grip_rot, mat_idx=2)

    # --- Forward Ribbed Handguard & Slotted Plasma Coil Containment Cage ---
    mm._bm_add_box(bm, (0.122, 0.445, 0.106), loc=wpt(0, 0.495, 0.064), rot_deg=w_rot, mat_idx=0)
    # Ribbed lower forward heat-shield grip (cradled naturally by left gauntlet)
    mm._bm_add_box(bm, (0.104, 0.295, 0.056), loc=wpt(0, 0.455, -0.008), rot_deg=w_rot, mat_idx=3)
    for rgi in range(6):
        mm._bm_add_box(bm, (0.112, 0.020, 0.024), loc=wpt(0, 0.345 + rgi * 0.042, -0.028), rot_deg=w_rot, mat_idx=0)
    # Crimson side containment rails + slotted dark gunmetal rib arches framing glowing plasma coils!
    for sx in (-0.066, 0.066):
        mm._bm_add_box(bm, (0.024, 0.415, 0.072), loc=wpt(sx, 0.495, 0.114), rot_deg=w_rot, mat_idx=1)
        mm._bm_add_box(bm, (0.018, 0.395, 0.024), loc=wpt(sx * 0.96, 0.495, 0.194), rot_deg=w_rot, mat_idx=0)
    for rci in range(4):
        ry_rib = 0.380 + rci * 0.078
        mm._bm_add_box(bm, (0.146, 0.018, 0.018), loc=wpt(0, ry_rib, 0.214), rot_deg=w_rot, mat_idx=0)
    # Rear & front end-caps locking the coil chamber
    mm._bm_add_box(bm, (0.148, 0.052, 0.158), loc=wpt(0, 0.300, 0.124), rot_deg=w_rot, mat_idx=1)
    mm._bm_add_box(bm, (0.148, 0.048, 0.158), loc=wpt(0, 0.695, 0.124), rot_deg=w_rot, mat_idx=1)

    # --- Heavy Chamfered Slotted Muzzle Accelerator Shroud + Under-Barrel Lamp ---
    mm._bm_add_box(bm, (0.132, 0.185, 0.182), loc=wpt(0, 0.795, 0.106), rot_deg=w_rot, taper_top=(0.82, 0.92), taper_bot=(0.86, 0.92), mat_idx=0)
    mm._bm_add_box(bm, (0.118, 0.135, 0.062), loc=wpt(0, 0.785, 0.182), rot_deg=w_rot, mat_idx=1)  # crimson crown strip
    for vi in range(3):
        for sx in (-0.068, 0.068):
            mm._bm_add_box(bm, (0.016, 0.018, 0.088), loc=wpt(sx, 0.748 + vi * 0.036, 0.102), rot_deg=w_rot, mat_idx=3)
    # Recessed accelerator barrel bore ring
    mm._bm_add_cyl(bm, 0.048, 0.044, 0.082, segs=14, loc=wpt(0, 0.892, 0.106), rot_deg=rot_barrel, mat_idx=0)
    # Under-barrel targeter / coolant nozzle pod
    mm._bm_add_cyl(bm, 0.034, 0.030, 0.140, segs=12, loc=wpt(0, 0.735, -0.022), rot_deg=rot_barrel, mat_idx=0)
    mm._bm_add_box(bm, (0.034, 0.044, 0.048), loc=wpt(0, 0.715, 0.214), rot_deg=w_rot, mat_idx=2)  # front sight post

    wpn = mm._new_mesh_obj(
        "WPN_PlasmaIncinerator", bm,
        [mats["gunmetal"], mats["blood_red"], mats["gold"], mats["rubber"]],
        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=50.0, weighted_normal=True,
    )
    weight_reg[wpn.name] = "RIG_Weapon"

    # --- Signature 12-Ring Glowing Ice-Cyan Plasma Coil Core + Muzzle Vent Glow ---
    bm_pc = bmesh.new()
    mm._bm_add_cyl(bm_pc, 0.042, 0.042, 0.365, segs=8, loc=wpt(0, 0.498, 0.156), rot_deg=rot_barrel, mat_idx=0)
    for ci in range(12):
        _bm_add_torus_coil(
            bm_pc, major_r=0.048, minor_r=0.015, maj_segs=9, min_segs=6,
            loc=wpt(0, 0.336 + ci * 0.0295, 0.156), rot_deg=rot_barrel, mat_idx=0,
        )
    # Glowing side cooling vent strips on muzzle shroud + inner muzzle bore
    for sx in (-0.068, 0.068):
        mm._bm_add_box(bm_pc, (0.010, 0.062, 0.056), loc=wpt(sx, 0.782, 0.102), rot_deg=w_rot, mat_idx=0)
    mm._bm_add_cyl(bm_pc, 0.032, 0.032, 0.030, segs=10, loc=wpt(0, 0.902, 0.106), rot_deg=rot_barrel, mat_idx=0)
    coils = mm._new_mesh_obj(
        "FX_PlasmaCoils", bm_pc, [mats["plasma_fx"]],
        col, smooth=True, sharp_angle_deg=50.0, weighted_normal=False,
    )
    weight_reg[coils.name] = "RIG_Weapon"

    # --- Corrugated Power Cable (Backpack -> Weapon Intake) ---
    bm_cb = bmesh.new()
    mm._bm_add_tube(bm_cb, [
        pack_outlet,
        Vector((-0.41, 0.25, 1.38)),
        Vector((-0.46, -0.02, 1.24)),
        Vector((-0.36, -0.25, 1.24)),
        cable_intake,
    ], radius=0.025, segs=8, corrugated=True, mat_idx=0, collar_mat_idx=1)
    cable = mm._new_mesh_obj(
        "WPN_PowerCable", bm_cb, [mats["rubber"], mats["gunmetal"]],
        col, smooth=True, sharp_angle_deg=55.0, weighted_normal=False,
    )
    weight_reg[cable.name] = ("SMOOTH_CABLE", pack_outlet, cable_intake)
    return [wpn, coils, cable]


# ---------------------------------------------------------------------------
# Close-Up Callout Sheet & High-Res 4-View Turnaround Renderers
# ---------------------------------------------------------------------------

def render_turnaround_4view(out_png_path, target_z=1.18, radius=4.35, size=800, samples=28):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.samples = samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.72
    cam, tgt = mm._ensure_studio_rig(target_z, radius), Vector((0, 0, target_z))
    # Brighter balanced neutral slate studio world so dark green armor bevels pop cleanly!
    if scene.world and scene.world.use_nodes:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs["Color"].default_value = (0.095, 0.105, 0.120, 1.0)
            bg.inputs["Strength"].default_value = 1.25
    # Boost studio lights slightly for crisp AgX readability
    for lname, energy in (("QC_KeyLight", 430.0), ("QC_FillLight", 230.0), ("QC_RimLight", 410.0)):
        lo = bpy.data.objects.get(lname)
        if lo is not None and lo.data is not None:
            lo.data.energy = energy

    tmp_dir, quads = tempfile.mkdtemp(prefix="da_iolan_v2_tt_"), []
    # Top-left: Front (0°), Top-right: 3/4 (-36°), Bottom-left: Side (-90°), Bottom-right: Back (180°)
    for idx, (ang_d, z_off) in enumerate(((0.0, 0.24), (-36.0, 0.36), (-90.0, 0.16), (180.0, 0.24))):
        ang = math.radians(ang_d)
        cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, target_z + z_off))
        cam.rotation_euler = (tgt - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(tmp_dir, f"tt{idx}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp)
        quads.append(np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4)))
        bpy.data.images.remove(img)
    mm._stitch_grid(quads, 2, 2, size, (0.76, 0.62, 0.30), out_png_path)
    print(f"[IOLAN V2] Saved 4-view Cycles turnaround: {out_png_path}")


def render_detail_callouts(out_png_path, wpt_fn, size=800, samples=26):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.samples = samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.72
    cam = mm._ensure_studio_rig(1.18, 4.35)
    old_lens = cam.data.lens
    cam.data.lens = 58.0

    # 4 targeted close-up shots:
    # 0: Helmet, Gorget & Layered Chest Aquila
    # 1: Left Pauldron (Winged Sword & Gold Trim) + Power Backpack
    # 2: Crusader Legs, Integrated Knees, Flared Greaves & Heavy Sabatons
    # 3: Standalone Plasma Incinerator (angled close-up on coil chamber & muzzle)
    shots = [
        (Vector((-0.34, -1.78, 2.08)), Vector((0.0, -0.08, 1.94))),       # Helmet + Chest Aquila
        (Vector((1.72, 1.18, 2.02)), Vector((0.18, 0.20, 1.88))),         # Pauldron + Backpack
        (Vector((-0.58, -2.18, 0.78)), Vector((0.0, -0.04, 0.56))),       # Legs & Sabatons
        (wpt_fn(1.18, 0.42, 0.26), wpt_fn(0.0, 0.34, 0.10)),              # Plasma Incinerator close-up
    ]
    tmp_dir, quads = tempfile.mkdtemp(prefix="da_iolan_v2_dt_"), []
    for idx, (cloc, ctgt) in enumerate(shots):
        cam.location = cloc
        cam.rotation_euler = (ctgt - cloc).normalized().to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(tmp_dir, f"dt{idx}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp)
        quads.append(np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4)))
        bpy.data.images.remove(img)
    cam.data.lens = old_lens
    mm._stitch_grid(quads, 2, 2, size, (0.28, 0.78, 0.96), out_png_path)
    print(f"[IOLAN V2] Saved 2x2 close-up callout sheet: {out_png_path}")


# ---------------------------------------------------------------------------
# Main Builder Entry Point
# ---------------------------------------------------------------------------

def build_iolan_v2(
    out_glb_path="",
    out_blend_path="",
    qc_turnaround_png="",
    qc_callouts_png="",
    bake_res=2048,
):
    mm.clear_scene()
    mm.setup_cycles(samples=24, device_pref="CUDA")
    col = mm.ensure_collection("RIG_iolan_v2_Col")
    reg, mats = build_iolan_v2_palette()
    weight_reg, all_meshes = {}, []

    def track(o):
        if o is not None:
            all_meshes.append(o)
        return o

    # Heroic Chaos Gate proportions (~2.35 m height, planted stance, lower rifle hold so Aquila gleams!)
    hip_x, ankle_x = 0.220, 0.305
    pelvis_z, knee_z, ankle_z = 1.21, 0.725, 0.170
    sh_x, sh_y, sh_z = 0.435, -0.024, 1.805

    hip_R, hip_L = Vector((-hip_x, 0.0, pelvis_z - 0.03)), Vector((hip_x, 0.0, pelvis_z - 0.03))
    knee_R, knee_L = Vector((-0.252, -0.042, knee_z)), Vector((0.252, -0.042, knee_z))
    ankle_R, ankle_L = Vector((-ankle_x, 0.015, ankle_z)), Vector((ankle_x, 0.015, ankle_z))
    sh_R, sh_L = Vector((-sh_x, sh_y, sh_z)), Vector((sh_x, sh_y, sh_z))

    # Rifle positioned slightly lower & across chest (matches Ref Front View!)
    # Forward-left diagonal (-Y forward, +X left) at 44 deg yaw, -10 deg slight muzzle dip
    L_UPPER, L_FORE = 0.425, 0.415
    gun_yaw = math.radians(44.0)
    gun_fwd = Vector((math.sin(gun_yaw), -math.cos(gun_yaw), -0.14)).normalized()
    grip_R = Vector((-0.18, -0.37, 1.43))
    _, w_x, w_y, w_z, w_rot, wpt = mm.weapon_frame(grip_R, gun_fwd)
    grip_L = wpt(0.0, 0.420, -0.018)
    elbow_R = mm.solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.92, 0.38, -0.46)))
    elbow_L = mm.solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.76, -0.28, -0.68)))

    # 1. LEGS (Heavy Sabatons, Flared Greaves, Integrated Knees, Muscular Thighs)
    for lo in _build_iolan_legs_v2(hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L, mats, col, weight_reg):
        track(lo)

    # 2. PELVIS, TASSETS, BELT & POUCHES
    pel, po = _build_iolan_pelvis_v2(mats, col, weight_reg)
    track(pel); track(po)

    # 3. CHEST CUIRASS, GORGET, WINGED-SKULL AQUILA, PURITY SEAL & ABDOMEN
    co, aq, ps, ab = _build_iolan_chest_v2(mats, col, weight_reg)
    track(co); track(aq); track(ps); track(ab)

    # 4. HELMET & RECESSED LENSES
    ho, eo = _build_iolan_helmet_v2(mats, col, weight_reg)
    track(ho); track(eo)

    # 5. ICONIC POWER BACKPACK
    bp, pack_outlet = _build_iolan_backpack_v2(mats, col, weight_reg)
    track(bp)

    # 6. BELL-FLARED MULTI-LAYERED PAULDRONS & CONFORMAL INSIGNIA
    p_R, e_R = _build_iolan_pauldron_v2("ARM_Pauldron_R", -1.0, (-0.324, sh_y, sh_z + 0.020), mats, col, weight_reg, is_left=False)
    p_L, e_L = _build_iolan_pauldron_v2("ARM_Pauldron_L", 1.0, (0.324, sh_y, sh_z + 0.020), mats, col, weight_reg, is_left=True)
    track(p_R); track(e_R); track(p_L); track(e_L)

    # 7. COHERENT ARMORED ARMS & GAUNTLETS
    arm_mats = [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["gold"]]
    track(mm._build_arm_segment("ARM_UpperArm_R", sh_R + Vector((0, 0, -0.04)), elbow_R, 0.136, 0.120, 14, mats, col, weight_reg, "RIG_UpperArm_R", armor_idx=0, mat_list=arm_mats))
    track(mm._build_joint_cop("ARM_Elbow_R", elbow_R, -(elbow_R - sh_R).cross(Vector((0, 0, 1))), 0.098, mats, col, weight_reg, "RIG_Forearm_R", False, False))
    track(mm._build_arm_segment("ARM_Forearm_R", elbow_R, grip_R - w_y * 0.02, 0.116, 0.130, 14, mats, col, weight_reg, "RIG_Forearm_R", armor_idx=0, mat_list=arm_mats, add_cuff=True, auspex=True, gold_trim=False))
    track(mm._build_gauntlet("ARM_Glove_R", grip_R, w_x, w_y, w_z, mats, col, weight_reg, "RIG_Hand_R", cradle=False, gold_trim=False))

    track(mm._build_arm_segment("ARM_UpperArm_L", sh_L + Vector((0, 0, -0.04)), elbow_L, 0.136, 0.120, 14, mats, col, weight_reg, "RIG_UpperArm_L", armor_idx=0, mat_list=arm_mats))
    track(mm._build_joint_cop("ARM_Elbow_L", elbow_L, (elbow_L - sh_L).cross(Vector((0, 0, 1))), 0.098, mats, col, weight_reg, "RIG_Forearm_L", False, False))
    track(mm._build_arm_segment("ARM_Forearm_L", elbow_L, grip_L - w_x * 0.01 - w_z * 0.02, 0.116, 0.130, 14, mats, col, weight_reg, "RIG_Forearm_L", armor_idx=0, mat_list=arm_mats, add_cuff=True, gold_trim=False))
    track(mm._build_gauntlet("ARM_Glove_L", grip_L, w_x, w_y, w_z, mats, col, weight_reg, "RIG_Hand_L", cradle=True, open_hand=False, gold_trim=False))

    # 8. STANDALONE HARD-SURFACE PLASMA INCINERATOR
    for wo in _build_iolan_plasma_incinerator_v2(w_x, w_y, w_z, w_rot, wpt, pack_outlet, mats, col, weight_reg):
        track(wo)

    # 9. APPLY MODIFIERS + TRIANGULATE + POLY BUDGET AUDIT
    total_tris = 0
    print("\n" + "=" * 72)
    print("[IOLAN CHARACTER V2 — MASTER PROTOTYPE]")
    print("=" * 72)
    for obj in all_meshes:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for mod in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        tri = obj.modifiers.new("Triangulate", 'TRIANGULATE')
        tri.quad_method = 'BEAUTY'
        tri.ngon_method = 'BEAUTY'
        if hasattr(tri, "keep_custom_normals"):
            tri.keep_custom_normals = True
        bpy.ops.object.modifier_apply(modifier=tri.name)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        obj.data.name = obj.name + "_Mesh"
        tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
        total_tris += tris
        print(f"  {obj.name:<32s} : {tris:6d} tris")
    print("-" * 72)
    print(f"  TOTAL EVALUATED TRIANGLES         : {total_tris:6d} tris (target 15000 - 25000)")
    print("=" * 72)
    assert 15000 <= total_tris <= 25000, f"iolan_v2 tris={total_tris} out of [15000, 25000]"

    # 10. SHARED UV ATLAS & 2048x2048 CYCLES PBR BAKE
    mm._pack_shared_uv_atlas(all_meshes)
    mm._bake_shared_pbr_atlas(all_meshes, reg, "iolan_v2", bake_res=bake_res)

    # 11. EXACT 23-BONE HUMANOID ARMATURE (RIG_Marine_Master)
    arm_data = bpy.data.armatures.new("RIG_Marine_Master_Data")
    arm_obj = bpy.data.objects.new("RIG_Marine_Master", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    def add_bone(name, head, tail, parent=None, connected=False):
        b = arm_data.edit_bones.new(name)
        b.head, b.tail, b.roll = Vector(head), Vector(tail), 0.0
        if parent is not None:
            b.parent = parent
            b.use_connect = connected
        return b

    b_root = add_bone("RIG_Root", (0, 0, 0), (0, 0, 0.25))
    b_pelvis = add_bone("RIG_Pelvis", (0, 0, pelvis_z), (0, 0, pelvis_z + 0.14), b_root)
    b_spine = add_bone("RIG_Spine", (0, 0, 1.35), (0, 0, 1.50), b_pelvis, True)
    b_chest = add_bone("RIG_Chest", (0, 0, 1.50), (0, 0, 1.91), b_spine, True)
    b_neck = add_bone("RIG_Neck", (0, 0, 1.91), (0, 0, 2.02), b_chest, True)
    add_bone("RIG_Head", (0, 0, 2.02), (0, 0, 2.35), b_neck, True)
    b_sh_R = add_bone("RIG_Shoulder_R", (-0.22, 0.0, 1.83), sh_R, b_chest)
    b_ua_R = add_bone("RIG_UpperArm_R", sh_R, elbow_R, b_sh_R, True)
    b_fa_R = add_bone("RIG_Forearm_R", elbow_R, grip_R, b_ua_R, True)
    b_ha_R = add_bone("RIG_Hand_R", grip_R, grip_R + w_y * 0.14, b_fa_R, True)
    add_bone("RIG_Weapon", grip_R, grip_R + w_y * 0.45, b_ha_R)
    b_sh_L = add_bone("RIG_Shoulder_L", (0.22, 0.0, 1.83), sh_L, b_chest)
    b_ua_L = add_bone("RIG_UpperArm_L", sh_L, elbow_L, b_sh_L, True)
    b_fa_L = add_bone("RIG_Forearm_L", elbow_L, grip_L, b_ua_L, True)
    b_ha_L = add_bone("RIG_Hand_L", grip_L, grip_L + w_y * 0.14, b_fa_L, True)
    add_bone("RIG_Weapon_L", grip_L, grip_L + Vector((0, -0.35, 0.04)), b_ha_L)
    b_th_R = add_bone("RIG_Thigh_R", hip_R, knee_R, b_pelvis)
    b_sn_R = add_bone("RIG_Shin_R", knee_R, ankle_R, b_th_R, True)
    add_bone("RIG_Foot_R", ankle_R, (ankle_R.x - 0.04, -0.24, 0.04), b_sn_R, True)
    b_th_L = add_bone("RIG_Thigh_L", hip_L, knee_L, b_pelvis)
    b_sn_L = add_bone("RIG_Shin_L", knee_L, ankle_L, b_th_L, True)
    add_bone("RIG_Foot_L", ankle_L, (ankle_L.x + 0.04, -0.24, 0.04), b_sn_L, True)
    add_bone("RIG_Tabard", (0, -0.224, 1.242), (0, -0.265, 0.60), b_pelvis)
    bpy.ops.object.mode_set(mode='OBJECT')

    for obj in all_meshes:
        wspec = weight_reg[obj.name]
        obj.parent = arm_obj
        obj.modifiers.new("RIG_Armature", 'ARMATURE').object = arm_obj
        if isinstance(wspec, str):
            vg = obj.vertex_groups.new(name=wspec)
            if len(obj.data.vertices) > 0:
                vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
        elif wspec[0] == "SMOOTH_CABLE":
            _, p_start, p_end = wspec
            vg_c = obj.vertex_groups.new(name="RIG_Chest")
            vg_w = obj.vertex_groups.new(name="RIG_Weapon")
            dv = p_end - p_start
            d2 = max(1e-5, dv.length_squared)
            for v in obj.data.vertices:
                t = max(0.0, min(1.0, (v.co - p_start).dot(dv) / d2))
                w = t * t * (3.0 - 2.0 * t)
                vg_c.add([v.index], 1.0 - w, 'REPLACE')
                vg_w.add([v.index], w, 'REPLACE')

    # 12. 11 SKELETAL ANIMATIONS + STRICT NAMING AUDIT + GLB EXPORT
    mm._author_marine_animations(arm_obj, "two_handed_rifle", sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, L_UPPER, L_FORE)
    mm._audit_naming(all_meshes, arm_obj, reg)

    if out_blend_path:
        os.makedirs(os.path.dirname(out_blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend_path)
    if out_glb_path:
        os.makedirs(os.path.dirname(out_glb_path), exist_ok=True)
        mm._export_glb(arm_obj, all_meshes, out_glb_path, total_tris)

    # 13. VALIDATION RENDERS (4-View Turnaround + 4-Panel Close-Up Callouts)
    if qc_turnaround_png:
        render_turnaround_4view(qc_turnaround_png, target_z=1.18, radius=4.35, size=800, samples=26)
    if qc_callouts_png:
        render_detail_callouts(qc_callouts_png, wpt, size=800, samples=24)

    return all_meshes, arm_obj, total_tris
