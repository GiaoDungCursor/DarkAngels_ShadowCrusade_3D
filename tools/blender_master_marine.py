"""
Dark Angels: Shadow Crusade 3D — Master Space Marine Production Module (V2 Full)
Covers ALL 9 Space Marines (6 Dark Angels Heroes + 3 Chaos Marines):
- P0: Heavy Chaos Gate proportions (2.30 m canonical height, ~7.30 heads, bold V-taper)
      + class decoration hierarchy (tactical / veteran / heavy / commander / chaplain)
      + 6 distinct chapter/chaos palettes + 8 helmet variants + 5 backpack variants
- P1: Custom hard-surface BMesh Helmet, Chest Armor, 100% Solid Pauldron & Flared Mk.X Greaves
- P2: Angle-based Mark Sharp + Flat planar faces / Smooth curved faces
      + BEVEL + WEIGHTED_NORMAL(keep_sharp=True) + TRIANGULATE(keep_custom_normals=True)
- P3: Forged painted ceramite PBR materials, bevel-edge steel chips, AO grime & dust
- P4: 23-bone RIG_* humanoid skeleton, 10 modular weapons, 6 archetype anim profiles,
      11 NLA clips, strict ARM_/WPN_/DEC_/MAT_/RIG_/FX_ naming audit & Godot 4.4 GLB export.
"""

import math
import os
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

ALLOWED_PREFIXES = ("ARM_", "WPN_", "DEC_", "MAT_", "RIG_", "FX_")
DEFAULT_BAD_SUBSTRS = ("Cube", "Sphere", "Cylinder", "Cone", "Torus", "Plane", "Icosphere", "Circle", "Material")

CLASS_PROFILES = {
    "tactical": {
        "has_hood": False, "has_tabard": False, "has_purity_seal": False, "has_cape": False,
        "pauldron_trim": "black_green", "aquila_mat": "gold", "aquila_scale": 0.86,
        "knee_gold": False, "backpack_gold": False, "belt_gold": False,
        "comms_aerial": True, "pouch_count": 2, "min_tris": 15000, "max_tris": 25000,
    },
    "veteran": {
        "has_hood": True, "has_tabard": True, "has_purity_seal": True, "has_cape": False,
        "pauldron_trim": "gold", "aquila_mat": "gold", "aquila_scale": 1.0,
        "knee_gold": True, "backpack_gold": True, "belt_gold": True,
        "comms_aerial": False, "pouch_count": 3, "min_tris": 15000, "max_tris": 30000,
    },
    "heavy": {
        "has_hood": False, "has_tabard": False, "has_purity_seal": True, "has_cape": False,
        "pauldron_trim": "gold", "aquila_mat": "gold", "aquila_scale": 0.94,
        "knee_gold": False, "backpack_gold": False, "belt_gold": False,
        "comms_aerial": True, "pouch_count": 3, "min_tris": 14000, "max_tris": 35000,
    },
    "commander": {
        "has_hood": True, "has_tabard": True, "has_purity_seal": True, "has_cape": True,
        "pauldron_trim": "gold", "aquila_mat": "gold", "aquila_scale": 1.08,
        "knee_gold": True, "backpack_gold": True, "belt_gold": True,
        "comms_aerial": False, "pouch_count": 3, "min_tris": 15000, "max_tris": 45000,
    },
    "chaplain": {
        "has_hood": True, "has_tabard": True, "has_purity_seal": True, "has_cape": False,
        "pauldron_trim": "gold", "aquila_mat": "bone", "aquila_scale": 1.0,
        "knee_gold": True, "backpack_gold": True, "belt_gold": True,
        "comms_aerial": False, "pouch_count": 2, "min_tris": 16000, "max_tris": 35000,
    },
}

PALETTES = {
    "greenwing": {
        "dark_green": ("#173C2B", "#08100C", "#3C7659", 0.40, 0.22),
        "black_green": ("#101A16", "#050907", "#2E483E", 0.44, 0.20),
        "bone": ("#B9AA7A", "#5A4F33", "#DDD0A6", 0.58, 0.04),
        "gold": ("#9B793D", "#423012", 0.32, 0.90),
        "blood_red": ("#702C27", "#30100D", "#A65148", 0.40, 0.14),
        "gunmetal": ("#555B59", "#1E2221", 0.34, 0.88),
        "cloth": ("#A6966B", "#473B25", "#3C3020"),
        "fx_core": "#14BFFF", "fx_vein": "#B6F7FF", "fx_strength": 2.4,
        "fx2_core": "#FF9A18", "fx2_vein": "#FFE89A", "fx2_strength": 2.2,
    },
    "deathwing": {
        "dark_green": ("#B9AA7A", "#5D5236", "#E2D6B0", 0.42, 0.12),
        "black_green": ("#85764E", "#3F3620", "#B5A578", 0.48, 0.14),
        "bone": ("#D4C79E", "#6B6042", "#F2E8C8", 0.52, 0.06),
        "gold": ("#A8843E", "#4A3512", 0.30, 0.92),
        "blood_red": ("#7A2420", "#340D0B", "#B34840", 0.40, 0.12),
        "gunmetal": ("#555B59", "#1E2221", 0.34, 0.88),
        "cloth": ("#173C2B", "#0A1B13", "#2A241A"),
        "fx_core": "#FFB424", "fx_vein": "#FFF2B2", "fx_strength": 2.6,
        "fx2_core": "#18CCFF", "fx2_vein": "#B8F6FF", "fx2_strength": 2.4,
    },
    "deathwing_medic": {
        "dark_green": ("#B9AA7A", "#5D5236", "#E2D6B0", 0.42, 0.12),
        "black_green": ("#82744C", "#3D351E", "#B2A274", 0.48, 0.14),
        "bone": ("#D8CCB0", "#6B624C", "#F4ECE0", 0.50, 0.06),
        "gold": ("#9B793D", "#423012", 0.32, 0.90),
        "blood_red": ("#7D2420", "#350C0A", "#B54640", 0.40, 0.10),
        "gunmetal": ("#555B59", "#1E2221", 0.34, 0.88),
        "cloth": ("#173C2B", "#0A1B13", "#2A241A"),
        "fx_core": "#22F296", "fx_vein": "#C6FFE4", "fx_strength": 2.4,
        "fx2_core": "#18C4FF", "fx2_vein": "#C2F2FF", "fx2_strength": 2.3,
    },
    "ravenwing": {
        "dark_green": ("#1E2424", "#090B0C", "#4C5858", 0.36, 0.28),
        "black_green": ("#111516", "#050607", "#343D3E", 0.42, 0.24),
        "bone": ("#B9AA7A", "#5A4F33", "#DDD0A6", 0.56, 0.04),
        "gold": ("#9B793D", "#423012", 0.32, 0.90),
        "blood_red": ("#742622", "#320E0B", "#AC4840", 0.42, 0.12),
        "gunmetal": ("#5C6464", "#222626", 0.32, 0.88),
        "cloth": ("#6E2420", "#2A0C0B", "#261614"),
        "fx_core": "#38DCFF", "fx_vein": "#D0F8FF", "fx_strength": 2.6,
        "fx2_core": "#FF3C28", "fx2_vein": "#FFB8A8", "fx2_strength": 2.4,
    },
    "librarian": {
        "dark_green": ("#1B3B68", "#0A182E", "#4D7AB8", 0.38, 0.24),
        "black_green": ("#0F213B", "#050B16", "#315380", 0.44, 0.22),
        "bone": ("#B9AA7A", "#5A4F33", "#DDD0A6", 0.56, 0.04),
        "gold": ("#A6833E", "#483412", 0.30, 0.92),
        "blood_red": ("#702C27", "#30100D", "#A65148", 0.42, 0.12),
        "gunmetal": ("#555B59", "#1E2221", 0.34, 0.88),
        "cloth": ("#A6966B", "#473B25", "#3C3020"),
        "fx_core": "#28E2FF", "fx_vein": "#D2FAFF", "fx_strength": 2.7,
        "fx2_core": "#B884FF", "fx2_vein": "#F0DCFF", "fx2_strength": 2.4,
    },
    "chaos_crimson": {
        "dark_green": ("#4B1A22", "#1A070A", "#8A3E48", 0.40, 0.22),
        "black_green": ("#1D191F", "#0A080B", "#463E4A", 0.46, 0.24),
        "bone": ("#A8946E", "#4D4029", "#CFC09E", 0.58, 0.04),
        "gold": ("#8F6A2B", "#3B280E", 0.34, 0.90),
        "blood_red": ("#6E1E1E", "#2D0A0A", "#A8403E", 0.42, 0.14),
        "gunmetal": ("#4B4F50", "#1B1D1E", 0.36, 0.88),
        "cloth": ("#3D1618", "#18080A", "#1E1414"),
        "fx_core": "#EC24BE", "fx_vein": "#FFB8F0", "fx_strength": 2.6,
        "fx2_core": "#FF5C1E", "fx2_vein": "#FFC89A", "fx2_strength": 2.4,
    },
    "fallen": {
        "dark_green": ("#1C1C23", "#09090D", "#4A4A5C", 0.36, 0.28),
        "black_green": ("#111116", "#050508", "#30303C", 0.42, 0.26),
        "bone": ("#A89872", "#4B422C", "#D0C49E", 0.56, 0.04),
        "gold": ("#987232", "#3E2C0F", 0.30, 0.92),
        "blood_red": ("#762020", "#300A0A", "#B24040", 0.40, 0.14),
        "gunmetal": ("#52565B", "#1E2024", 0.34, 0.88),
        "cloth": ("#6E1E20", "#2A0A0B", "#241212"),
        "fx_core": "#F224CA", "fx_vein": "#FFC0F4", "fx_strength": 2.8,
        "fx2_core": "#FF4824", "fx2_vein": "#FFC2A8", "fx2_strength": 2.5,
    },
}


# ---------------------------------------------------------------------------
# Color & Math Helpers
# ---------------------------------------------------------------------------

def hex_to_linear(hex_str, alpha=1.0):
    h = hex_str.lstrip("#")
    vals = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        vals.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (vals[0], vals[1], vals[2], alpha)


def scale_rgba(col, factor):
    return (min(1.0, col[0] * factor), min(1.0, col[1] * factor), min(1.0, col[2] * factor), col[3])


def mix_col_const(a, b, t):
    return tuple(a[i] * (1.0 - t) + b[i] * t for i in range(4))


def basis_matrix(x_axis, y_axis, z_axis):
    x = Vector(x_axis).normalized()
    y = Vector(y_axis).normalized()
    z = Vector(z_axis).normalized()
    return Matrix((
        (x.x, y.x, z.x, 0.0),
        (x.y, y.y, z.y, 0.0),
        (x.z, y.z, z.z, 0.0),
        (0.0, 0.0, 0.0, 1.0),
    ))


def weapon_frame(origin, forward_dir, up_hint=(0.0, 0.0, 1.0)):
    y_fwd = Vector(forward_dir).normalized()
    up_v = Vector(up_hint).normalized()
    x_right = y_fwd.cross(up_v).normalized()
    z_up = x_right.cross(y_fwd).normalized()
    orig = Vector(origin)
    rot_deg = tuple(math.degrees(a) for a in basis_matrix(x_right, y_fwd, z_up).to_euler('XYZ'))

    def pt(lx, ly, lz):
        return orig + x_right * lx + y_fwd * ly + z_up * lz

    return orig, x_right, y_fwd, z_up, rot_deg, pt


def solve_two_bone_ik(root, target, l1, l2, pole_hint):
    r, t = Vector(root), Vector(target)
    d_vec = t - r
    d = d_vec.length
    if d < 1e-5:
        return r + Vector(pole_hint).normalized() * l1
    d_c = max(abs(l1 - l2) + 0.02, min((l1 + l2) * 0.992, d))
    fwd = d_vec / d
    pole = Vector(pole_hint)
    bend = pole - fwd * pole.dot(fwd)
    if bend.length < 1e-4:
        bend = fwd.cross(Vector((0, 0, 1)))
        if bend.length < 1e-4:
            bend = fwd.cross(Vector((1, 0, 0)))
    bend.normalize()
    cos_a = max(-1.0, min(1.0, (l1 * l1 + d_c * d_c - l2 * l2) / (2.0 * l1 * d_c)))
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))
    return r + fwd * (l1 * cos_a) + bend * (l1 * sin_a)


def align_quat(from_dir, to_dir):
    return Vector(from_dir).normalized().rotation_difference(Vector(to_dir).normalized())


# ---------------------------------------------------------------------------
# Scene & Cycles Setup
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24


def ensure_collection(name="RIG_MasterMarine"):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def setup_cycles(samples=24, device_pref="CUDA"):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = False
    configured = False
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.refresh_devices()
        for dev_type in (device_pref, "CUDA", "OPTIX"):
            matches = [d for d in prefs.devices if d.type == dev_type]
            if matches:
                prefs.compute_device_type = dev_type
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = 'GPU'
                print(f"[CYCLES] GPU backend: {dev_type} ({matches[0].name})")
                configured = True
                break
    except Exception as ex:
        print(f"[CYCLES] GPU setup warning: {ex}")
    if not configured:
        scene.cycles.device = 'CPU'
        print("[CYCLES] Fallback to CPU")


# ---------------------------------------------------------------------------
# P3 — Material Registry & Forged Ceramite PBR Shaders
# ---------------------------------------------------------------------------

class MatRegistry:
    def __init__(self):
        self.hooks = {}
        self.mats = {}

    def register(self, mat, base_color, roughness, metallic, emission=(0.0, 0.0, 0.0, 1.0), em_strength=0.0):
        self.mats[mat.name] = mat
        self.hooks[mat.name] = {
            "base_color": base_color, "roughness": roughness, "metallic": metallic,
            "emission": emission, "emission_strength": em_strength,
        }
        return mat


def _set_bsdf(bsdf, names, val):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = val
            return bsdf.inputs[n]
    return None


def _mix_rgba(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'RGBA'
    n.blend_type = blend
    n.clamp_factor = True
    n.clamp_result = True
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    if isinstance(a, (tuple, list)):
        n.inputs[6].default_value = tuple(a)
    else:
        nt.links.new(a, n.inputs[6])
    if isinstance(b, (tuple, list)):
        n.inputs[7].default_value = tuple(b)
    else:
        nt.links.new(b, n.inputs[7])
    return n.outputs[2]


def _mix_float(nt, fac, a, b):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'FLOAT'
    n.clamp_factor = True
    n.clamp_result = True
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    if isinstance(a, (int, float)):
        n.inputs[2].default_value = float(a)
    else:
        nt.links.new(a, n.inputs[2])
    if isinstance(b, (int, float)):
        n.inputs[3].default_value = float(b)
    else:
        nt.links.new(b, n.inputs[3])
    return n.outputs[0]


def _ramp(nt, sock, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    elems = r.color_ramp.elements
    while len(elems) > 1:
        elems.remove(elems[-1])
    elems[0].position = stops[0][0]
    elems[0].color = (stops[0][1], stops[0][1], stops[0][1], 1.0)
    for pos, val in stops[1:]:
        e = elems.new(pos)
        e.color = (val, val, val, 1.0)
    nt.links.new(sock, r.inputs["Fac"])
    return r.outputs["Color"]


def _noise(nt, scale, detail=7.0, roughness=0.62, coord_sock=None):
    n = nt.nodes.new("ShaderNodeTexNoise")
    if hasattr(n, "noise_type"):
        n.noise_type = 'FBM'
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = roughness
    if coord_sock is not None:
        nt.links.new(coord_sock, n.inputs["Vector"])
    return n.outputs["Fac"]


def _bump(nt, height_sock, strength=0.14, dist=0.008, prev_normal=None):
    b = nt.nodes.new("ShaderNodeBump")
    b.invert = (strength < 0.0)
    b.inputs["Strength"].default_value = min(1.0, abs(strength))
    b.inputs["Distance"].default_value = dist
    nt.links.new(height_sock, b.inputs["Height"])
    if prev_normal is not None:
        nt.links.new(prev_normal, b.inputs["Normal"])
    return b.outputs["Normal"]


def _bevel_edge_mask(nt, geom, radius=0.015, scratch_sock=None):
    bev = nt.nodes.new("ShaderNodeBevel")
    bev.samples = 4
    bev.inputs["Radius"].default_value = radius
    dot = nt.nodes.new("ShaderNodeVectorMath")
    dot.operation = 'DOT_PRODUCT'
    nt.links.new(geom.outputs["Normal"], dot.inputs[0])
    nt.links.new(bev.outputs["Normal"], dot.inputs[1])
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(dot.outputs["Value"], inv.inputs[1])
    edge = _ramp(nt, inv.outputs["Value"], [(0.008, 0.0), (0.072, 0.95)])
    if scratch_sock is not None:
        mod = _ramp(nt, scratch_sock, [(0.24, 0.36), (0.70, 1.0)])
        return _mix_float(nt, mod, 0.0, edge)
    return edge


def _new_mat_tree(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 10
    ao.inputs["Distance"].default_value = 0.24
    return mat, nt, bsdf, out, tc.outputs["Object"], geom, ao.outputs["AO"]


def _build_armor_mat(reg, name, base_hex, grime_hex, wear_col, metal_edge_col,
                     rough_base=0.40, metallic=0.22, scratch_scale=28.0, edge_rad=0.015):
    base_col, grime_col = hex_to_linear(base_hex), hex_to_linear(grime_hex)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_mat_tree(name)
    n_macro = _noise(nt, 5.5, 6.0, 0.58, obj_co)
    n_micro = _noise(nt, 48.0, 8.0, 0.68, obj_co)
    n_scratch = _noise(nt, scratch_scale, 10.0, 0.80, obj_co)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = 16.0
    nt.links.new(obj_co, vor.inputs["Vector"])
    pit_mask = _ramp(nt, vor.outputs["Distance"], [(0.0, 0.90), (0.048, 0.0)])

    col = _mix_rgba(nt, _ramp(nt, n_macro, [(0.22, 0.0), (0.80, 0.38)]), base_col, grime_col)
    ao_fac = _ramp(nt, ao_sock, [(0.18, 0.86), (0.78, 0.0)])
    col = _mix_rgba(nt, ao_fac, col, scale_rgba(grime_col, 0.68))

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    low_dirt = _ramp(nt, sep.outputs["Z"], [(0.02, 0.42), (0.64, 0.0)])
    col = _mix_rgba(nt, low_dirt, col, hex_to_linear("#4B4338"))

    edge_fac = _bevel_edge_mask(nt, geom, radius=edge_rad, scratch_sock=n_scratch)
    col = _mix_rgba(nt, edge_fac, col, wear_col)
    chip_fac = _mix_float(nt, _ramp(nt, n_scratch, [(0.52, 0.0), (0.70, 0.95)]), 0.0, edge_fac)
    col = _mix_rgba(nt, chip_fac, col, metal_edge_col)
    col = _mix_rgba(nt, pit_mask, col, scale_rgba(grime_col, 0.42))

    rough = _mix_float(nt, n_micro, max(0.20, rough_base - 0.08), min(0.84, rough_base + 0.14))
    rough = _mix_float(nt, ao_fac, rough, min(0.92, rough_base + 0.28))
    rough = _mix_float(nt, low_dirt, rough, 0.88)
    rough = _mix_float(nt, chip_fac, rough, 0.28)
    met = _mix_float(nt, chip_fac, metallic, 0.88)

    nrm1 = _bump(nt, n_micro, 0.08, 0.004)
    nrm2 = _bump(nt, n_scratch, 0.10, 0.005, nrm1)
    nrm3 = _bump(nt, pit_mask, -0.34, 0.012, nrm2)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    nt.links.new(met, bsdf.inputs["Metallic"])
    nt.links.new(nrm3, bsdf.inputs["Normal"])
    _set_bsdf(bsdf, ["Specular IOR Level", "Specular"], 0.54)
    return reg.register(mat, col, rough, met)


def _build_metal_mat(reg, name, hex_col, dark_hex, rough_base=0.34, metallic=0.88):
    base_col, dark_col = hex_to_linear(hex_col), hex_to_linear(dark_hex)
    wear_col = mix_col_const(base_col, (0.86, 0.88, 0.84, 1.0), 0.36)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_mat_tree(name)
    n_micro = _noise(nt, 40.0, 8.0, 0.72, obj_co)
    n_scratch = _noise(nt, 24.0, 9.0, 0.80, obj_co)
    ao_fac = _ramp(nt, ao_sock, [(0.16, 0.88), (0.78, 0.0)])
    edge_fac = _bevel_edge_mask(nt, geom, 0.012, n_scratch)
    col = _mix_rgba(nt, _ramp(nt, n_micro, [(0.24, 0.0), (0.76, 0.28)]), base_col, dark_col)
    col = _mix_rgba(nt, ao_fac, col, dark_col)
    col = _mix_rgba(nt, edge_fac, col, wear_col)
    rough = _mix_float(nt, n_micro, max(0.18, rough_base - 0.10), min(0.72, rough_base + 0.14))
    rough = _mix_float(nt, ao_fac, rough, min(0.84, rough_base + 0.28))
    rough = _mix_float(nt, edge_fac, rough, max(0.16, rough_base - 0.12))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = metallic
    nt.links.new(_bump(nt, n_scratch, 0.10, 0.004), bsdf.inputs["Normal"])
    return reg.register(mat, col, rough, metallic)


def _build_cloth_mat(reg, name, hex_col, fold_hex, hem_hex, rough_base=0.90):
    base_col, fold_col, hem_col = hex_to_linear(hex_col), hex_to_linear(fold_hex), hex_to_linear(hem_hex)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_mat_tree(name)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = 34.0
    wave.inputs["Distortion"].default_value = 1.6
    nt.links.new(obj_co, wave.inputs["Vector"])
    n_macro = _noise(nt, 6.0, 5.0, 0.60, obj_co)
    ao_fac = _ramp(nt, ao_sock, [(0.20, 0.84), (0.80, 0.0)])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    hem_fac = _ramp(nt, sep.outputs["Z"], [(0.42, 0.58), (0.86, 0.0)])
    col = _mix_rgba(nt, _ramp(nt, n_macro, [(0.25, 0.0), (0.80, 0.30)]), base_col, fold_col)
    col = _mix_rgba(nt, ao_fac, col, fold_col)
    col = _mix_rgba(nt, hem_fac, col, hem_col)
    rough = _mix_float(nt, wave.outputs["Fac"], rough_base - 0.04, min(0.96, rough_base + 0.05))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(_bump(nt, wave.outputs["Fac"], 0.14, 0.005), bsdf.inputs["Normal"])
    return reg.register(mat, col, rough, 0.0)


def _build_rubber_mat(reg, name, hex_col="#171B1A"):
    base_col = hex_to_linear(hex_col)
    mat, nt, bsdf, _, obj_co, _, ao_sock = _new_mat_tree(name)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs["Scale"].default_value = 30.0
    wave.inputs["Distortion"].default_value = 0.3
    nt.links.new(obj_co, wave.inputs["Vector"])
    ao_fac = _ramp(nt, ao_sock, [(0.20, 0.80), (0.78, 0.0)])
    col = _mix_rgba(nt, ao_fac, base_col, scale_rgba(base_col, 0.42))
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.82
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(_bump(nt, wave.outputs["Fac"], 0.24, 0.006), bsdf.inputs["Normal"])
    return reg.register(mat, col, 0.82, 0.0)


def _build_leather_mat(reg, name, hex_col="#4E2B18", dark_hex="#221108"):
    base_col, dark_col = hex_to_linear(hex_col), hex_to_linear(dark_hex)
    wear_col = mix_col_const(base_col, (0.55, 0.36, 0.22, 1.0), 0.38)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_mat_tree(name)
    n_grain = _noise(nt, 36.0, 7.0, 0.72, obj_co)
    col = _mix_rgba(nt, _ramp(nt, ao_sock, [(0.20, 0.78), (0.78, 0.0)]), base_col, dark_col)
    col = _mix_rgba(nt, _bevel_edge_mask(nt, geom, 0.010, n_grain), col, wear_col)
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Metallic"].default_value = 0.0
    nt.links.new(_bump(nt, n_grain, 0.16, 0.005), bsdf.inputs["Normal"])
    return reg.register(mat, col, 0.68, 0.0)


def _build_emissive_mat(reg, name, core_hex, vein_hex, strength=2.4):
    c_core, c_vein = hex_to_linear(core_hex), hex_to_linear(vein_hex)
    mat, nt, bsdf, _, obj_co, _, _ = _new_mat_tree(name)
    n = _noise(nt, 18.0, 5.0, 0.55, obj_co)
    col = _mix_rgba(nt, _ramp(nt, n, [(0.25, 0.0), (0.78, 0.85)]), c_core, c_vein)
    nt.links.new(col, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.18
    bsdf.inputs["Metallic"].default_value = 0.0
    em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_sock is not None:
        nt.links.new(col, em_sock)
    _set_bsdf(bsdf, ["Emission Strength"], strength)
    return reg.register(mat, col, 0.18, 0.0, emission=col, em_strength=strength)


def build_palette(palette_id="greenwing"):
    p = PALETTES[palette_id]
    reg = MatRegistry()
    steel_chip = hex_to_linear("#6D7472")
    dg, bg, bn, gd, br, gm, cl = p["dark_green"], p["black_green"], p["bone"], p["gold"], p["blood_red"], p["gunmetal"], p["cloth"]
    mats = {
        "dark_green": _build_armor_mat(reg, "MAT_Armor_Primary", dg[0], dg[1], hex_to_linear(dg[2]), steel_chip, dg[3], dg[4]),
        "black_green": _build_armor_mat(reg, "MAT_Armor_Secondary", bg[0], bg[1], hex_to_linear(bg[2]), steel_chip, bg[3], bg[4]),
        "bone": _build_armor_mat(reg, "MAT_Bone_Aged", bn[0], bn[1], hex_to_linear(bn[2]), hex_to_linear("#9E8F64"), bn[3], bn[4], 22.0, 0.010),
        "gold": _build_metal_mat(reg, "MAT_Trim_OldGold", gd[0], gd[1], gd[2], gd[3]),
        "blood_red": _build_armor_mat(reg, "MAT_Accent_BloodRed", br[0], br[1], hex_to_linear(br[2]), steel_chip, br[3], br[4], 24.0, 0.012),
        "gunmetal": _build_metal_mat(reg, "MAT_Metal_Gunmetal", gm[0], gm[1], gm[2], gm[3]),
        "rubber": _build_rubber_mat(reg, "MAT_Rubber_Undersuit", "#171B1A"),
        "cloth": _build_cloth_mat(reg, "MAT_Cloth_Robe", cl[0], cl[1], cl[2], 0.90),
        "leather": _build_leather_mat(reg, "MAT_Leather_Belt", "#4E2B18", "#221108"),
        "plasma_fx": _build_emissive_mat(reg, "MAT_FX_PrimaryGlow", p["fx_core"], p["fx_vein"], p["fx_strength"]),
        "alt_fx": _build_emissive_mat(reg, "MAT_FX_SecondaryGlow", p["fx2_core"], p["fx2_vein"], p["fx2_strength"]),
    }
    return reg, mats


# ---------------------------------------------------------------------------
# P2 — Hard-Surface BMesh Primitives & Flat/Smooth/MarkSharp Pipeline
# ---------------------------------------------------------------------------

def _apply_hard_surface_shading_bm(bm, sharp_angle_deg=34.0, allow_smooth=True):
    sharp_rad = math.radians(sharp_angle_deg)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < sharp_rad)
    for f in bm.faces:
        if not allow_smooth:
            f.smooth = False
            continue
        sharp_cnt = sum(1 for e in f.edges if not e.smooth)
        f.smooth = ((len(f.edges) - sharp_cnt) > sharp_cnt)


def _new_mesh_obj(name, bm, mat, col, smooth=True, sharp_angle_deg=34.0,
                  bevel_w=0.0, bevel_segs=1, bevel_angle_deg=34.0,
                  weighted_normal=True, solidify=0.0, loc=(0, 0, 0), rot_deg=(0, 0, 0)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _apply_hard_surface_shading_bm(bm, sharp_angle_deg=sharp_angle_deg, allow_smooth=smooth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    if len(mesh.uv_layers) == 0:
        mesh.uv_layers.new(name="UVMap")
    else:
        mesh.uv_layers[0].name = "UVMap"
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], 'XYZ')
    if mat is not None:
        for m in (mat if isinstance(mat, (list, tuple)) else [mat]):
            obj.data.materials.append(m)
    col.objects.link(obj)
    if solidify > 0.0:
        sm = obj.modifiers.new("Solidify", 'SOLIDIFY')
        sm.thickness = solidify
        sm.offset = 0.0
    if bevel_w > 0.0:
        bv = obj.modifiers.new("Bevel", 'BEVEL')
        bv.limit_method = 'ANGLE'
        bv.angle_limit = math.radians(bevel_angle_deg)
        bv.width = bevel_w
        bv.segments = bevel_segs
        bv.harden_normals = False
        bv.use_clamp_overlap = True
        if hasattr(bv, "miter_outer"):
            bv.miter_outer = 'MITER_ARC'
    if weighted_normal:
        wn = obj.modifiers.new("WeightedNormal", 'WEIGHTED_NORMAL')
        wn.mode = 'FACE_AREA'
        wn.weight = 65
        wn.keep_sharp = True
    return obj


def _bm_add_box(bm, size, loc=(0, 0, 0), rot_deg=(0, 0, 0), taper_top=(1.0, 1.0), taper_bot=(1.0, 1.0), mat_idx=0):
    sx, sy, sz = size
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    coords = [
        (-hx * taper_bot[0], -hy * taper_bot[1], -hz), (hx * taper_bot[0], -hy * taper_bot[1], -hz),
        (hx * taper_bot[0], hy * taper_bot[1], -hz), (-hx * taper_bot[0], hy * taper_bot[1], -hz),
        (-hx * taper_top[0], -hy * taper_top[1], hz), (hx * taper_top[0], -hy * taper_top[1], hz),
        (hx * taper_top[0], hy * taper_top[1], hz), (-hx * taper_top[0], hy * taper_top[1], hz),
    ]
    vs = [bm.verts.new(m @ Vector(c)) for c in coords]
    for fv in ((vs[0], vs[3], vs[2], vs[1]), (vs[4], vs[5], vs[6], vs[7]), (vs[0], vs[1], vs[5], vs[4]),
               (vs[1], vs[2], vs[6], vs[5]), (vs[2], vs[3], vs[7], vs[6]), (vs[3], vs[0], vs[4], vs[7])):
        bm.faces.new(fv).material_index = mat_idx


def _bm_add_loft(bm, rings, segs=12, loc=(0, 0, 0), rot_deg=(0, 0, 0), cap_bot=True, cap_top=True, mat_idx=0):
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    vert_rings = []
    for r in rings:
        z, rx, ry = r["z"], r["rx"], r["ry"]
        ox, oy, sq = r.get("ox", 0.0), r.get("oy", 0.0), r.get("sq", 0.55)
        exp = max(0.32, 1.0 - sq * 0.62)
        ring_v = []
        for s in range(segs):
            a = (s / segs) * math.tau + (math.pi / segs)
            ca, sa = math.cos(a), math.sin(a)
            ring_v.append(bm.verts.new(m @ Vector((math.copysign(abs(ca) ** exp, ca) * rx + ox,
                                                   math.copysign(abs(sa) ** exp, sa) * ry + oy, z))))
        vert_rings.append(ring_v)
    for i in range(len(vert_rings) - 1):
        r0, r1 = vert_rings[i], vert_rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = mat_idx
    if cap_bot:
        bm.faces.new(tuple(reversed(vert_rings[0]))).material_index = mat_idx
    if cap_top:
        bm.faces.new(tuple(vert_rings[-1])).material_index = mat_idx


def _bm_add_cyl(bm, r_bot, r_top, height, segs=12, loc=(0, 0, 0), rot_deg=(0, 0, 0), cap=True, mat_idx=0):
    m = Matrix.Translation(Vector(loc)) @ Euler([math.radians(a) for a in rot_deg], 'XYZ').to_matrix().to_4x4()
    hz = height * 0.5
    rb, rt = [], []
    for s in range(segs):
        a = (s / segs) * math.tau
        ca, sa = math.cos(a), math.sin(a)
        rb.append(bm.verts.new(m @ Vector((ca * r_bot, sa * r_bot, -hz))))
        rt.append(bm.verts.new(m @ Vector((ca * r_top, sa * r_top, hz))))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rb[s], rb[sn], rt[sn], rt[s])).material_index = mat_idx
    if cap:
        bm.faces.new(tuple(reversed(rb))).material_index = mat_idx
        bm.faces.new(tuple(rt)).material_index = mat_idx


def _bm_add_tube(bm, points, radius, segs=8, corrugated=False, mat_idx=0, collar_mat_idx=None):
    pts = [Vector(p) for p in points]
    dense = []
    for i in range(len(pts) - 1):
        p0, p1 = pts[i], pts[i + 1]
        steps = max(4, int((p1 - p0).length / 0.035))
        for k in range(steps):
            dense.append(p0.lerp(p1, k / steps))
    dense.append(pts[-1])
    rings, prev_n = [], None
    for idx, p in enumerate(dense):
        t = ((dense[1] - dense[0]) if idx == 0 else (dense[-1] - dense[-2]) if idx == len(dense) - 1
             else (dense[idx + 1] - dense[idx - 1])).normalized()
        if prev_n is None:
            n = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))).normalized()
        else:
            n = prev_n - t * prev_n.dot(t)
            n = n.normalized() if n.length > 1e-4 else t.cross(Vector((0, 1, 0))).normalized()
        b = t.cross(n).normalized()
        prev_n = n
        is_ridge = corrugated and (idx % 2 == 1)
        rr = radius * (1.18 if is_ridge else 0.88)
        rings.append(([bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * rr)
                       for a in [(s / segs) * math.tau for s in range(segs)]], is_ridge))
    for i in range(len(rings) - 1):
        r0, g0 = rings[i]
        r1, g1 = rings[i + 1]
        mi = collar_mat_idx if (collar_mat_idx is not None and (g0 or g1)) else mat_idx
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = mi
    bm.faces.new(tuple(reversed(rings[0][0]))).material_index = mat_idx
    bm.faces.new(tuple(rings[-1][0])).material_index = mat_idx


def _bm_add_wing(bm, side, origin, yaw_deg=0.0, pitch_deg=0.0, feathers=6, span=0.34, height=0.28, thick=0.024, mat_idx=0):
    orig = Vector(origin)
    m = Matrix.Translation(orig) @ Euler((math.radians(pitch_deg), 0, math.radians(yaw_deg)), 'XYZ').to_matrix().to_4x4()
    for i in range(feathers):
        f = i / max(1, feathers - 1)
        fl = span * (1.0 - 0.56 * f)
        fh = 0.036 * (1.0 - 0.30 * f)
        ang = math.radians(52.0 - f * 48.0) * side
        px = side * (fl * 0.44 + f * 0.02)
        pz = height * (0.86 - f * 0.72)
        py = f * 0.04
        sub = bmesh.new()
        _bm_add_box(sub, (fl, thick, fh), loc=(px, py, pz), rot_deg=(0, -side * (34.0 - f * 26.0), 0), taper_top=(0.85, 0.72))
        bmesh.ops.transform(sub, matrix=m, verts=sub.verts)
        for face in sub.faces:
            bm.faces.new([bm.verts.new(v.co) for v in face.verts]).material_index = mat_idx
        sub.free()


def _bm_add_horn(bm, side, base_loc, tilt_y=42.0, length=0.28, r_base=0.034, mat_idx=0):
    pts = []
    for i in range(5):
        t = i / 4.0
        pts.append((
            base_loc[0] + side * (math.sin(t * 1.4) * length * 0.62),
            base_loc[1] + t * length * 0.35 - (t ** 2) * length * 0.12,
            base_loc[2] + t * length * 0.85 + math.sin(t * 1.1) * 0.05,
        ))
    rings = []
    for i, p in enumerate(pts):
        t = i / (len(pts) - 1)
        rr = max(0.004, r_base * ((1.0 - t) ** 0.82))
        pv = Vector(p)
        d = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        n = d.cross(Vector((0, 1, 0))).normalized()
        b = d.cross(n).normalized()
        rings.append([bm.verts.new(pv + (n * math.cos(a) + b * math.sin(a)) * rr)
                      for a in [(s / 7) * math.tau for s in range(7)]])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(7):
            sn = (s + 1) % 7
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = mat_idx
    bm.faces.new(tuple(rings[-1])).material_index = mat_idx


# ---------------------------------------------------------------------------
# P1 — Custom Hard-Surface Hero Parts (with Variant Support)
# ---------------------------------------------------------------------------

def _build_custom_helmet(mats, col, weight_reg, helmet_variant="tactical_mkx", comms_aerial=True):
    hx, hy, hz = 0.0, -0.015, 1.985
    bm = bmesh.new()
    # 0=dark_green, 1=black_green, 2=gunmetal, 3=rubber, 4=gold, 5=bone
    _bm_add_cyl(bm, 0.114, 0.104, 0.115, segs=12, loc=(hx, hy + 0.008, hz - 0.018), mat_idx=3)

    cranium_specs = [
        (0.020, 0.106, 0.125, 0.120, 0.004),
        (0.105, 0.130, 0.128, 0.148, 0.012),
        (0.195, 0.132, 0.126, 0.152, 0.008),
        (0.270, 0.108, 0.106, 0.130, 0.000),
        (0.315, 0.056, 0.064, 0.078, 0.002),
    ]
    c_rings, segs = [], 12
    for dz, rx, ry_f, ry_b, oy in cranium_specs:
        row = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            sx, cy = math.sin(ang), -math.cos(ang)
            ry = ry_f if cy < 0.0 else ry_b
            crest = 0.009 if (s in (0, 6) and dz >= 0.195) else 0.0
            row.append(bm.verts.new((hx + math.copysign(abs(sx) ** 0.84, sx) * rx, hy + cy * (ry + crest) + oy, hz + dz)))
        c_rings.append(row)
    for i in range(len(c_rings) - 1):
        r0, r1 = c_rings[i], c_rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 0
    bm.faces.new(tuple(reversed(c_rings[0]))).material_index = 3
    bm.faces.new(tuple(c_rings[-1])).material_index = 0

    _bm_add_box(bm, (0.032, 0.215, 0.030), loc=(hx, hy + 0.018, hz + 0.304), rot_deg=(-4, 0, 0), taper_top=(0.68, 0.88), mat_idx=1)

    # Brow visor hood
    brow_thick = 0.044 if helmet_variant == "heavy_gravis" else 0.034
    for sx in (-1.0, 1.0):
        _bm_add_box(bm, (0.118, 0.094, brow_thick), loc=(hx + sx * 0.052, hy - 0.118, hz + 0.194),
                    rot_deg=(16, sx * 16, -sx * 24), taper_bot=(0.86, 0.78), mat_idx=0)
    _bm_add_box(bm, (0.034, 0.068, 0.066), loc=(hx, hy - 0.158, hz + 0.172), rot_deg=(18, 0, 0), taper_top=(0.76, 0.85), mat_idx=1)
    _bm_add_box(bm, (0.185, 0.052, 0.046), loc=(hx, hy - 0.126, hz + 0.154), mat_idx=3)

    # Faceted V-prow faceplate / vox-mask
    prow_ext = -0.218 if helmet_variant == "ravenwing_stealth" else -0.194
    vp_rings = [
        (0.012, -0.152, 0.064, -0.122, 0.098, -0.048),
        (0.048, prow_ext + 0.008, 0.078, -0.146, 0.118, -0.052),
        (0.118, prow_ext, 0.088, -0.148, 0.128, -0.046),
        (0.146, -0.168, 0.090, -0.132, 0.126, -0.042),
    ]
    vp_rows = [[bm.verts.new(p) for p in [
        (hx - sx_p, hy + sy_p, hz + dz), (hx - cx, hy + c_y, hz + dz), (hx, hy + cy, hz + dz),
        (hx + cx, hy + c_y, hz + dz), (hx + sx_p, hy + sy_p, hz + dz), (hx + sx_p, hy + 0.03, hz + dz),
        (hx - sx_p, hy + 0.03, hz + dz),
    ]] for dz, cy, cx, c_y, sx_p, sy_p in vp_rings]
    for i in range(len(vp_rows) - 1):
        r0, r1 = vp_rows[i], vp_rows[i + 1]
        for s in range(len(r0)):
            sn = (s + 1) % len(r0)
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 1 if s in (1, 2) else 0
    bm.faces.new(tuple(reversed(vp_rows[0]))).material_index = 1
    bm.faces.new(tuple(vp_rows[-1])).material_index = 1

    for sx in (-1.0, 1.0):
        for dx, dy in ((0.022, prow_ext + 0.010), (0.050, prow_ext + 0.026)):
            _bm_add_box(bm, (0.011, 0.024, 0.068), loc=(hx + sx * dx, hy + dy, hz + 0.088),
                        rot_deg=(10, 0, -sx * 26), mat_idx=2)
        _bm_add_cyl(bm, 0.044, 0.038, 0.042, segs=10, loc=(hx + sx * 0.130, hy + 0.004, hz + 0.128), rot_deg=(0, 90, 0), mat_idx=2)
        _bm_add_tube(bm, [(hx + sx * 0.072, hy - 0.145, hz + 0.062), (hx + sx * 0.128, hy - 0.075, hz + 0.052),
                          (hx + sx * 0.124, hy + 0.020, hz + 0.078)], radius=0.013, segs=8, corrugated=True, mat_idx=2)

    # Helmet Variant Silhouettes!
    if helmet_variant == "heavy_gravis":
        # Brow bumper + right optical targeter lens pod
        _bm_add_box(bm, (0.195, 0.042, 0.028), loc=(hx, hy - 0.132, hz + 0.246), rot_deg=(10, 0, 0), mat_idx=2)
        _bm_add_cyl(bm, 0.028, 0.024, 0.055, segs=8, loc=(hx - 0.078, hy - 0.138, hz + 0.215), rot_deg=(90, 0, 0), mat_idx=2)
    elif helmet_variant == "apothecary_visor":
        # Surgical multi-lens reductor optic housing on right brow
        _bm_add_box(bm, (0.056, 0.064, 0.048), loc=(hx - 0.058, hy - 0.148, hz + 0.172), mat_idx=2)
        _bm_add_cyl(bm, 0.020, 0.018, 0.030, segs=8, loc=(hx - 0.058, hy - 0.180, hz + 0.172), rot_deg=(90, 0, 0), mat_idx=4)
    elif helmet_variant == "lion_winged":
        # Iconic Azrael swept golden Lion Wings (compact height so Godot normalization keeps commander imposing!)
        _bm_add_wing(bm, -1.0, (hx - 0.112, hy + 0.010, hz + 0.185), yaw_deg=-14, pitch_deg=-8, feathers=6, span=0.28, height=0.31, thick=0.024, mat_idx=4)
        _bm_add_wing(bm,  1.0, (hx + 0.112, hy + 0.010, hz + 0.185), yaw_deg= 14, pitch_deg=-8, feathers=6, span=0.28, height=0.31, thick=0.024, mat_idx=4)
        _bm_add_box(bm, (0.052, 0.030, 0.058), loc=(hx, hy - 0.150, hz + 0.238), rot_deg=(12, 0, 0), mat_idx=4)
    elif helmet_variant == "librarian_psychic":
        # Ornate arched Old Gold Psychic Hood curving heroically around cranium
        for s in range(9):
            a = math.radians(-115.0 + s * (230.0 / 8.0))
            _bm_add_box(bm, (0.054, 0.068, 0.046),
                        loc=(hx + math.sin(a) * 0.195, hy + 0.015 + math.cos(a) * 0.155, hz + 0.195 + max(0.0, math.cos(a)) * 0.10),
                        rot_deg=(0, math.degrees(a) * 0.35, -math.degrees(a) * 0.65), mat_idx=4)
        _bm_add_cyl(bm, 0.020, 0.016, 0.026, segs=8, loc=(hx, hy - 0.145, hz + 0.240), rot_deg=(90, 0, 0), mat_idx=4)
    elif helmet_variant == "chaos_horned":
        _bm_add_horn(bm, -1.0, (hx - 0.095, hy - 0.020, hz + 0.245), length=0.24, r_base=0.032, mat_idx=5)
        _bm_add_horn(bm,  1.0, (hx + 0.095, hy - 0.020, hz + 0.245), length=0.24, r_base=0.032, mat_idx=5)
    elif helmet_variant == "fallen_lord":
        _bm_add_wing(bm, -1.0, (hx - 0.115, hy + 0.010, hz + 0.185), yaw_deg=-16, pitch_deg=-8, feathers=6, span=0.29, height=0.31, thick=0.024, mat_idx=4)
        _bm_add_wing(bm,  1.0, (hx + 0.115, hy + 0.010, hz + 0.185), yaw_deg= 16, pitch_deg=-8, feathers=6, span=0.29, height=0.31, thick=0.024, mat_idx=4)
        _bm_add_horn(bm, -1.0, (hx - 0.088, hy - 0.055, hz + 0.240), length=0.22, r_base=0.026, mat_idx=5)
        _bm_add_horn(bm,  1.0, (hx + 0.088, hy - 0.055, hz + 0.240), length=0.22, r_base=0.026, mat_idx=5)
    elif helmet_variant == "ravenwing_stealth":
        _bm_add_box(bm, (0.028, 0.255, 0.068), loc=(hx, hy + 0.035, hz + 0.320), rot_deg=(-12, 0, 0), taper_top=(0.60, 0.72), mat_idx=1)

    if comms_aerial:
        _bm_add_cyl(bm, 0.010, 0.005, 0.165, segs=6, loc=(hx - 0.146, hy + 0.015, hz + 0.220), rot_deg=(-10, -4, 0), mat_idx=2)

    helmet = _new_mesh_obj(
        "ARM_Helmet", bm,
        [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["rubber"], mats["gold"], mats["bone"]],
        col, smooth=True, sharp_angle_deg=30.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True,
    )
    weight_reg[helmet.name] = "RIG_Head"

    bm_eye = bmesh.new()
    for sx in (-1.0, 1.0):
        _bm_add_box(bm_eye, (0.054, 0.026, 0.016), loc=(hx + sx * 0.048, hy - 0.145, hz + 0.156),
                    rot_deg=(8, sx * 16, -sx * 24), taper_top=(0.82, 1.0), mat_idx=0)
    lenses = _new_mesh_obj("FX_HelmetLenses", bm_eye, [mats["plasma_fx"]], col, smooth=False, weighted_normal=False)
    weight_reg[lenses.name] = "RIG_Head"
    return helmet, lenses


def _build_custom_chest_armor(mats, col, weight_reg, cls_cfg, gravis=False):
    bm = bmesh.new()
    w_mul = 1.08 if gravis else 1.0
    stations = [
        (1.485, 0.270 * w_mul, -0.195, -0.018, 0.195, 0.0),
        (1.565, 0.340 * w_mul, -0.268, -0.036, 0.228, 0.012),
        (1.735, 0.405 * w_mul, -0.282, -0.042, 0.258, 0.016),
        (1.885, 0.422 * w_mul, -0.252, -0.028, 0.250, 0.010),
        (1.950, 0.345 * w_mul, -0.195, -0.012, 0.225, 0.0),
    ]
    rows = [[bm.verts.new(p) for p in [
        (-hw, -0.06, z), (-hw * 0.72, fy + 0.035, z), (-hw * 0.32, fy, z), (0.0, fy + pe, z),
        (hw * 0.32, fy, z), (hw * 0.72, fy + 0.035, z), (hw, -0.06, z),
        (hw * 0.88 + rxp, by * 0.65, z), (hw * 0.45, by, z), (-hw * 0.45, by, z), (-hw * 0.88 - rxp, by * 0.65, z),
    ]] for z, hw, fy, pe, by, rxp in stations]
    np_len = len(rows[0])
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        for s in range(np_len):
            sn = (s + 1) % np_len
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 1 if s in (6, 10) else 0
    bm.faces.new(tuple(reversed(rows[0]))).material_index = 1
    bm.faces.new(tuple(rows[-1])).material_index = 0

    for sx in (-1.0, 1.0):
        _bm_add_box(bm, (0.044, 0.175, 0.220), loc=(sx * 0.342 * w_mul, -0.025, 1.625), rot_deg=(0, sx * 14, 0), mat_idx=1)
        for vz in (1.57, 1.62, 1.67):
            _bm_add_box(bm, (0.024, 0.105, 0.016), loc=(sx * 0.365 * w_mul, -0.025, vz), mat_idx=2)
        _bm_add_box(bm, (0.145, 0.245, 0.062), loc=(sx * 0.255 * w_mul, 0.005, 1.930), rot_deg=(0, sx * 14, 0), mat_idx=1)

    g_segs = 10
    gi_b, go_b, gi_t, go_t = [], [], [], []
    for s in range(g_segs + 1):
        ang = math.radians(-148.0 + (s / g_segs) * 296.0)
        ca, sa = math.cos(ang), math.sin(ang)
        z_top = (2.015 if gravis else 1.995) + (0.055 if ca > 0.2 else 0.0) - (0.018 if ca < -0.5 else 0.0)
        gi_b.append(bm.verts.new((sa * 0.180, ca * 0.165 + 0.005, 1.895)))
        go_b.append(bm.verts.new((sa * 0.238, ca * 0.215 + 0.005, 1.895)))
        gi_t.append(bm.verts.new((sa * 0.192, ca * 0.175 + 0.005, z_top)))
        go_t.append(bm.verts.new((sa * 0.246, ca * 0.225 + 0.005, z_top + 0.010)))
    for s in range(g_segs):
        bm.faces.new((go_b[s], go_b[s + 1], go_t[s + 1], go_t[s])).material_index = 0
        bm.faces.new((gi_t[s], gi_t[s + 1], gi_b[s + 1], gi_b[s])).material_index = 1
        bm.faces.new((go_t[s], go_t[s + 1], gi_t[s + 1], gi_t[s])).material_index = 3 if cls_cfg["backpack_gold"] else 1
        bm.faces.new((gi_b[s], gi_b[s + 1], go_b[s + 1], go_b[s])).material_index = 1
    bm.faces.new((go_b[0], go_t[0], gi_t[0], gi_b[0])).material_index = 1
    bm.faces.new((gi_b[-1], gi_t[-1], go_t[-1], go_b[-1])).material_index = 1
    _bm_add_box(bm, (0.215, 0.056, 0.088), loc=(0.0, -0.205, 1.945), rot_deg=(16, 0, 0), taper_top=(1.08, 0.90), mat_idx=0)
    if cls_cfg["backpack_gold"]:
        _bm_add_box(bm, (0.228, 0.062, 0.022), loc=(0.0, -0.218, 1.986), rot_deg=(16, 0, 0), mat_idx=3)
    _bm_add_box(bm, (0.315, 0.082, 0.295), loc=(0.0, 0.258, 1.735), mat_idx=2)

    chest = _new_mesh_obj(
        "ARM_ChestArmor", bm, [mats["dark_green"], mats["black_green"], mats["gunmetal"], mats["gold"]],
        col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.006, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True,
    )
    weight_reg[chest.name] = "RIG_Chest"

    aq_s = cls_cfg["aquila_scale"]
    aq_mat = mats[cls_cfg["aquila_mat"]]
    bm_aq = bmesh.new()
    _bm_add_box(bm_aq, (0.028 * aq_s, 0.026, 0.195 * aq_s), loc=(0, -0.320, 1.745), rot_deg=(6, 0, 0), mat_idx=0)
    _bm_add_box(bm_aq, (0.095 * aq_s, 0.024, 0.024 * aq_s), loc=(0, -0.324, 1.800), rot_deg=(6, 0, 0), mat_idx=0)
    for sx in (-1.0, 1.0):
        for fw, fh, fx, fz, fy, rz in (
            (0.175 * aq_s, 0.028 * aq_s, 0.125 * aq_s, 1.812, -0.304, sx * 20.0),
            (0.145 * aq_s, 0.024 * aq_s, 0.108 * aq_s, 1.778, -0.306, sx * 14.0),
            (0.105 * aq_s, 0.022 * aq_s, 0.088 * aq_s, 1.748, -0.308, sx * 9.0),
        ):
            _bm_add_box(bm_aq, (fw, 0.024, fh), loc=(sx * fx, fy, fz), rot_deg=(6, -sx * rz * 0.45, sx * 18.0), mat_idx=0)
    aquila = _new_mesh_obj("DEC_ChestAquila", bm_aq, [aq_mat], col, smooth=False, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True)
    weight_reg[aquila.name] = "RIG_Chest"
    return chest, aquila


def _build_custom_pauldron(name, side, center, mats, col, weight_reg, cls_cfg, add_emblem=True, spiked=False, gravis=False):
    cx, cy, cz = center
    u_segs, v_segs = 12, 10
    s_mul = 1.08 if gravis else 1.0
    r_x, r_y, r_z, thick = 0.258 * s_mul, 0.242 * s_mul, 0.252 * s_mul, 0.052

    def surf_pt(u, v, rad_off=0.0):
        phi = (v - 0.5) * math.radians(156.0)
        ang = (-0.06 + u * 0.68) * math.pi
        flare = 1.0 + 0.09 * (u ** 2.0)
        cp, sp = math.cos(phi * 0.48), math.sin(phi)
        return Vector((cx + side * (math.sin(ang) * (r_x + rad_off) * flare * (0.80 + 0.20 * cp)),
                       cy + sp * (r_y + rad_off) * (0.86 + 0.14 * math.sin(ang)),
                       cz + math.cos(ang) * (r_z + rad_off)))

    def surf_nrm(u, v):
        du = surf_pt(min(1.0, u + 0.01), v) - surf_pt(max(0.0, u - 0.01), v)
        dv = surf_pt(u, min(1.0, v + 0.01)) - surf_pt(u, max(0.0, v - 0.01))
        return (du.cross(dv) if side > 0 else dv.cross(du)).normalized()

    bm = bmesh.new()
    outer_grid, inner_grid = [], []
    for vi in range(v_segs + 1):
        vf = vi / v_segs
        o_row, i_row = [], []
        for ui in range(u_segs + 1):
            uf = ui / u_segs
            is_b = (ui in (0, 1, u_segs - 1, u_segs)) or (vi in (0, 1, v_segs - 1, v_segs))
            o_row.append(bm.verts.new(surf_pt(uf, vf, 0.022 if is_b else 0.0)))
            i_row.append(bm.verts.new(surf_pt(uf, vf, -thick)))
        outer_grid.append(o_row)
        inner_grid.append(i_row)
    for vi in range(v_segs):
        for ui in range(u_segs):
            mi = 1 if (ui == 0 or ui == u_segs - 1 or vi == 0 or vi == v_segs - 1) else 0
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

    # Inner cap switched from black rubber -> Secondary armor (mat_idx=2) so front/back seam reads as steel!
    _bm_add_loft(bm, [
        {"z": cz - 0.145, "rx": 0.148 * s_mul, "ry": 0.168 * s_mul, "ox": cx + side * 0.088, "oy": cy, "sq": 0.45},
        {"z": cz + 0.025, "rx": 0.172 * s_mul, "ry": 0.192 * s_mul, "ox": cx + side * 0.075, "oy": cy, "sq": 0.45},
        {"z": cz + 0.175, "rx": 0.142 * s_mul, "ry": 0.158 * s_mul, "ox": cx + side * 0.048, "oy": cy, "sq": 0.50},
    ], segs=12, mat_idx=2)

    for ru, rv in ((0.20, 0.18), (0.20, 0.82), (0.80, 0.18), (0.80, 0.82)):
        rp = surf_pt(ru, rv, 0.014)
        _bm_add_cyl(bm, 0.012, 0.009, 0.016, segs=6, loc=rp,
                    rot_deg=tuple(math.degrees(a) for a in align_quat((0, 0, 1), surf_nrm(ru, rv)).to_euler('XYZ')), mat_idx=4)

    if spiked:
        for sv in (0.24, 0.50, 0.76):
            sp = surf_pt(0.32, sv, 0.022)
            sn = surf_nrm(0.32, sv)
            _bm_add_cyl(bm, 0.026, 0.004, 0.165, segs=6, loc=sp + sn * 0.075,
                        rot_deg=tuple(math.degrees(a) for a in align_quat((0, 0, 1), sn).to_euler('XYZ')), mat_idx=4)

    bone = "RIG_Shoulder_L" if side > 0 else "RIG_Shoulder_R"
    obj = _new_mesh_obj(
        name, bm, [mats["dark_green"], mats[cls_cfg["pauldron_trim"]], mats["black_green"], mats["rubber"], mats["gunmetal"]],
        col, smooth=True, sharp_angle_deg=36.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True,
    )
    weight_reg[obj.name] = bone

    emb_obj = None
    if add_emblem:
        bm_e = bmesh.new()
        eu_c, ev_c = 0.56, 0.50
        em_p, em_n = surf_pt(eu_c, ev_c, 0.010), surf_nrm(eu_c, ev_c)
        up_t = (surf_pt(eu_c - 0.08, ev_c) - surf_pt(eu_c + 0.08, ev_c)).normalized()
        x_t = up_t.cross(em_n).normalized()
        y_t = em_n.cross(x_t).normalized()
        em_m = Matrix.Translation(em_p) @ basis_matrix(x_t, y_t, em_n)

        def ebox(size, lpos, lrot=(0, 0, 0)):
            sub = bmesh.new()
            _bm_add_box(sub, size, loc=lpos, rot_deg=lrot)
            bmesh.ops.transform(sub, matrix=em_m, verts=sub.verts)
            for f in sub.faces:
                bm_e.faces.new([bm_e.verts.new(v.co) for v in f.verts]).material_index = 0
            sub.free()

        ebox((0.022, 0.145, 0.022), (0, -0.015, 0.004))
        ebox((0.072, 0.018, 0.022), (0, 0.028, 0.004))
        ebox((0.018, 0.036, 0.020), (0, 0.056, 0.004))
        for sx in (-1.0, 1.0):
            for fw, fh, fy, fx, rz, dz in ((0.082, 0.018, 0.024, 0.054, sx * 22.0, -0.008),
                                           (0.068, 0.016, 0.001, 0.044, sx * 12.0, -0.006),
                                           (0.048, 0.014, -0.021, 0.034, sx * 4.0, -0.004)):
                ebox((fw, fh, 0.018), (sx * fx, fy, dz), (0.0, -sx * 16.0, rz))
        side_ch = "L" if side > 0 else "R"
        emb_obj = _new_mesh_obj(f"DEC_PauldronEmblem_{side_ch}", bm_e, [mats["bone"]], col,
                                smooth=False, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True)
        weight_reg[emb_obj.name] = bone
    return obj, emb_obj


def _build_custom_greave(side, s_ch, gx, gy, fyaw, mats, col, weight_reg):
    bm = bmesh.new()
    specs = [
        (0.148, 0.172, -0.192, -0.145, 0.168, 0.042),
        (0.245, 0.156, -0.176, -0.132, 0.156, 0.014),
        (0.415, 0.138, -0.162, -0.118, 0.152, 0.000),
        (0.575, 0.126, -0.146, -0.106, 0.126, 0.000),
        (0.660, 0.120, -0.138, -0.098, 0.108, 0.000),
    ]
    rows = [[bm.verts.new(p) for p in [
        (0.0, fpy, z + lift), (rx * 0.56, fsy, z + lift * 0.5), (rx, -0.015, z),
        (rx * 0.84, bcy * 0.72, z), (rx * 0.42, bcy, z), (-rx * 0.42, bcy, z),
        (-rx * 0.84, bcy * 0.72, z), (-rx, -0.015, z), (-rx * 0.56, fsy, z + lift * 0.5),
    ]] for z, rx, fpy, fsy, bcy, lift in specs]
    n_p = len(rows[0])
    for i in range(len(rows) - 1):
        r0, r1 = rows[i], rows[i + 1]
        for s in range(n_p):
            sn = (s + 1) % n_p
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 1 if (i == 0 and s in (0, 8)) or s == 4 else 0
    bm.faces.new(tuple(reversed(rows[0]))).material_index = 1
    bm.faces.new(tuple(rows[-1])).material_index = 1
    for vz in (0.31, 0.38, 0.45):
        _bm_add_box(bm, (0.092, 0.026, 0.020), loc=(0, 0.160, vz), mat_idx=2)
    _bm_add_cyl(bm, 0.022, 0.018, 0.19, segs=8, loc=(0, 0.145, 0.215), rot_deg=(-12, 0, 0), mat_idx=2)
    _bm_add_box(bm, (0.026, 0.118, 0.295), loc=(side * 0.132, -0.010, 0.415), rot_deg=(0, side * 5, 0), mat_idx=1)
    for sx in (-1.0, 1.0):
        _bm_add_cyl(bm, 0.044, 0.040, 0.030, segs=10, loc=(sx * 0.164, 0.005, 0.200), rot_deg=(0, 90, 0), mat_idx=2)
    m_grv = Matrix.Translation(Vector((gx, gy, 0.0))) @ Euler((0, 0, math.radians(fyaw * 0.5)), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=m_grv, verts=bm.verts)
    greave = _new_mesh_obj(f"ARM_Greave_{s_ch}", bm, [mats["dark_green"], mats["black_green"], mats["gunmetal"]],
                           col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
    weight_reg[greave.name] = f"RIG_Shin_{s_ch}"
    return greave


def _build_joint_cop(name, center, forward_dir, radius, mats, col, weight_reg, bone, is_knee=False, gold_trim=False):
    y_f = Vector(forward_dir).normalized()
    x_r = y_f.cross(Vector((0, 0, 1))).normalized()
    z_u = x_r.cross(y_f).normalized()
    m = Matrix.Translation(Vector(center)) @ basis_matrix(x_r, y_f, z_u)
    bm = bmesh.new()
    _bm_add_cyl(bm, radius * 0.88, radius * 0.88, radius * 1.92, segs=10, loc=(0, 0.012, 0), rot_deg=(0, 90, 0), mat_idx=0)
    if is_knee:
        _bm_add_loft(bm, [
            {"z": -0.098, "rx": 0.072, "ry": 0.044, "oy": radius * 0.90, "sq": 0.78},
            {"z": -0.025, "rx": 0.128, "ry": 0.066, "oy": radius * 1.05, "sq": 0.72},
            {"z": 0.048, "rx": 0.132, "ry": 0.062, "oy": radius * 1.08, "sq": 0.74},
            {"z": 0.108, "rx": 0.090, "ry": 0.042, "oy": radius * 0.96, "sq": 0.80},
        ], segs=8, mat_idx=1)
        if gold_trim:
            _bm_add_box(bm, (0.142, 0.028, 0.026), loc=(0, radius * 1.50, 0.068), rot_deg=(-12, 0, 0), taper_top=(0.82, 1.0), mat_idx=2)
    else:
        _bm_add_loft(bm, [
            {"z": -0.064, "rx": 0.072, "ry": 0.042, "oy": -radius * 0.88, "sq": 0.74},
            {"z": 0.0, "rx": 0.098, "ry": 0.054, "oy": -radius * 1.02, "sq": 0.70},
            {"z": 0.064, "rx": 0.072, "ry": 0.042, "oy": -radius * 0.88, "sq": 0.74},
        ], segs=8, mat_idx=1)
        _bm_add_box(bm, (0.036, 0.024, 0.088), loc=(0, -radius * 1.36, 0.0), mat_idx=3)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    obj = _new_mesh_obj(name, bm, [mats["rubber"], mats["dark_green"], mats["gold"] if gold_trim else mats["black_green"], mats["gunmetal"]],
                        col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
    weight_reg[obj.name] = bone
    return obj


def _build_arm_segment(name, p_start, p_end, r_start, r_end, segs, mats, col, weight_reg, bone,
                       armor_idx=0, mat_list=None, add_cuff=False, auspex=False, gold_trim=False):
    v = Vector(p_end) - Vector(p_start)
    length, mid = v.length, (Vector(p_start) + Vector(p_end)) * 0.5
    z_ax = v.normalized()
    x_ax = (Vector((0, 1, 0)) if abs(z_ax.y) < 0.85 else Vector((1, 0, 0))).cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    bm = bmesh.new()
    if add_cuff:
        _bm_add_loft(bm, [
            {"z": -length * 0.44, "rx": r_start, "ry": r_start * 0.94, "sq": 0.62},
            {"z": -length * 0.10, "rx": (r_start + r_end) * 0.54, "ry": (r_start + r_end) * 0.52, "sq": 0.66},
            {"z": length * 0.34, "rx": r_end * 1.12, "ry": r_end * 1.04, "sq": 0.72},
            {"z": length * 0.46, "rx": r_end * 1.04, "ry": r_end * 0.96, "sq": 0.74},
        ], segs=segs, mat_idx=armor_idx)
        _bm_add_cyl(bm, r_end * 1.14, r_end * 1.12, 0.036, segs=segs, loc=(0, 0, length * 0.40), mat_idx=1 if gold_trim else 2)
        _bm_add_box(bm, (0.048, r_end * 0.68, length * 0.72), loc=(0, -r_end * 0.80, 0.02), taper_top=(0.82, 0.85), mat_idx=2)
        if auspex:
            _bm_add_box(bm, (0.068, 0.026, 0.080), loc=(0, -r_end * 1.04, length * 0.12), mat_idx=2)
    else:
        _bm_add_loft(bm, [
            {"z": -length * 0.42, "rx": r_start * 0.98, "ry": r_start * 0.94, "sq": 0.62},
            {"z": 0.0, "rx": (r_start + r_end) * 0.56, "ry": (r_start + r_end) * 0.52, "sq": 0.66},
            {"z": length * 0.42, "rx": r_end * 0.96, "ry": r_end * 0.92, "sq": 0.62},
        ], segs=segs, mat_idx=armor_idx)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ basis_matrix(x_ax, y_ax, z_ax), verts=bm.verts)
    obj = _new_mesh_obj(name, bm, mat_list, col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
    weight_reg[obj.name] = bone
    return obj


def _build_gauntlet(name, palm_loc, x_r, y_f, z_u, mats, col, weight_reg, bone, cradle=False, open_hand=False, gold_trim=False):
    rot_deg = tuple(math.degrees(a) for a in basis_matrix(x_r, y_f, z_u).to_euler('XYZ'))
    orig = Vector(palm_loc)
    wpt = lambda lx, ly, lz: orig + x_r * lx + y_f * ly + z_u * lz
    bm = bmesh.new()
    _bm_add_box(bm, (0.120, 0.114, 0.094), loc=wpt(0, 0, 0), rot_deg=rot_deg, taper_top=(0.94, 0.90), mat_idx=0)
    _bm_add_box(bm, (0.124, 0.038, 0.028), loc=wpt(0, 0.015 if cradle else -0.042, -0.044 if cradle else 0.032), rot_deg=rot_deg, mat_idx=1)
    if open_hand:
        for fx in (-0.040, -0.013, 0.013, 0.040):
            _bm_add_box(bm, (0.022, 0.088, 0.026), loc=wpt(fx, 0.082, 0.012), rot_deg=rot_deg, mat_idx=2)
    elif cradle:
        for fy in (-0.039, -0.013, 0.013, 0.039):
            _bm_add_box(bm, (0.030, 0.022, 0.078), loc=wpt(-0.046, fy, 0.040), rot_deg=rot_deg, mat_idx=0)
            _bm_add_box(bm, (0.026, 0.018, 0.024), loc=wpt(-0.036, fy, 0.076), rot_deg=rot_deg, mat_idx=2)
    else:
        for fz in (-0.034, -0.011, 0.011, 0.034):
            _bm_add_box(bm, (0.088, 0.036, 0.020), loc=wpt(0, -0.034, fz), rot_deg=rot_deg, mat_idx=2)
    _bm_add_box(bm, (0.032, 0.040, 0.068), loc=wpt(0.054, -0.015, 0.028), rot_deg=rot_deg, mat_idx=2)
    obj = _new_mesh_obj(name, bm, [mats["dark_green"], mats["gold"] if gold_trim else mats["black_green"], mats["gunmetal"], mats["rubber"]],
                        col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
    weight_reg[obj.name] = bone
    return obj


# ---------------------------------------------------------------------------
# All 10 Hard-Surface Weapons
# ---------------------------------------------------------------------------

def _build_power_sword_objs(name_prefix, hand_loc, blade_dir, blade_len, mats, col, weight_reg, bone, glow_mat_key="plasma_fx", spiked=False):
    _, x_r, y_f, z_u, rot_deg, pt = weapon_frame(hand_loc, blade_dir)
    cyl_rot = tuple(math.degrees(a) for a in basis_matrix(x_r, -z_u, y_f).to_euler('XYZ'))
    bm = bmesh.new()
    # 0=gold, 1=leather, 2=gunmetal
    _bm_add_cyl(bm, 0.028, 0.024, 0.24, segs=8, loc=pt(0, -0.02, 0), rot_deg=cyl_rot, mat_idx=1)
    _bm_add_cyl(bm, 0.042, 0.030, 0.055, segs=8, loc=pt(0, -0.155, 0), rot_deg=cyl_rot, mat_idx=0)
    # Winged ornate crossguard + blade collar socket
    _bm_add_box(bm, (0.285 if not spiked else 0.310, 0.048, 0.052), loc=pt(0, 0.115, 0), rot_deg=rot_deg, taper_top=(0.82, 0.85), mat_idx=0)
    _bm_add_box(bm, (0.112, 0.095, 0.064), loc=pt(0, 0.125, 0), rot_deg=rot_deg, mat_idx=2)
    hilt = _new_mesh_obj(f"WPN_{name_prefix}_Hilt", bm, [mats["gold"], mats["leather"], mats["gunmetal"]],
                         col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
    weight_reg[hilt.name] = bone

    bm_bl = bmesh.new()
    # Continuous single-piece diamond-section power greatsword blade (zero detached tip!)
    y_base = 0.132
    stations = [
        (0.00, 0.052, 0.020),
        (0.14, 0.050, 0.019),
        (0.76, 0.040, 0.015),
        (0.84, 0.034, 0.013),
    ]
    rings = []
    for t, hw, ht in stations:
        yy = y_base + blade_len * t
        rings.append([
            bm_bl.verts.new(pt(-hw, yy, 0.0)),
            bm_bl.verts.new(pt(0.0, yy, ht)),
            bm_bl.verts.new(pt(hw, yy, 0.0)),
            bm_bl.verts.new(pt(0.0, yy, -ht)),
        ])
    v_tip = bm_bl.verts.new(pt(0.0, y_base + blade_len * 1.02, 0.0))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm_bl.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 0
    r_last = rings[-1]
    for s in range(4):
        sn = (s + 1) % 4
        bm_bl.faces.new((r_last[s], r_last[sn], v_tip)).material_index = 0
    bm_bl.faces.new(tuple(reversed(rings[0]))).material_index = 0
    blade = _new_mesh_obj(f"FX_{name_prefix}_Blade", bm_bl, [mats[glow_mat_key]], col, smooth=False, weighted_normal=False)
    weight_reg[blade.name] = bone
    return [hilt, blade]


def _build_weapon_set(weapon_variant, grip_R, grip_L, w_x, w_y, w_z, w_rot, wpt, pack_outlet, mats, col, weight_reg):
    out = []
    grip_rot_deg = tuple(math.degrees(a) for a in (basis_matrix(w_x, w_y, w_z) @ Euler((math.radians(-18), 0, 0), 'XYZ').to_matrix().to_4x4()).to_euler('XYZ'))
    rot_barrel = tuple(math.degrees(a) for a in basis_matrix(w_x, -w_z, w_y).to_euler('XYZ'))
    rot_drum = tuple(math.degrees(a) for a in basis_matrix(-w_z, w_y, w_x).to_euler('XYZ'))

    if weapon_variant in ("plasma_incinerator", "bolter", "chaos_bolter"):
        bm = bmesh.new()
        if weapon_variant == "plasma_incinerator":
            _bm_add_box(bm, (0.118, 0.175, 0.155), loc=wpt(0, -0.045, 0.085), rot_deg=w_rot, mat_idx=1)
            _bm_add_box(bm, (0.104, 0.115, 0.130), loc=wpt(0, -0.155, 0.090), rot_deg=w_rot, mat_idx=0)
            _bm_add_box(bm, (0.136, 0.340, 0.172), loc=wpt(0, 0.165, 0.095), rot_deg=w_rot, mat_idx=1)
            _bm_add_box(bm, (0.146, 0.155, 0.068), loc=wpt(0, 0.085, 0.098), rot_deg=w_rot, mat_idx=0)
            _bm_add_box(bm, (0.068, 0.360, 0.044), loc=wpt(0, 0.145, 0.198), rot_deg=w_rot, taper_top=(0.88, 0.94), mat_idx=0)
            for ri in range(7):
                _bm_add_box(bm, (0.056, 0.020, 0.016), loc=wpt(0, 0.010 + ri * 0.046, 0.226), rot_deg=w_rot, mat_idx=3)
            _bm_add_cyl(bm, 0.058, 0.058, 0.152, segs=12, loc=wpt(0, 0.135, 0.105), rot_deg=rot_drum, mat_idx=0)
            _bm_add_box(bm, (0.052, 0.076, 0.165), loc=wpt(0, 0, -0.010), rot_deg=grip_rot_deg, mat_idx=3)
            cable_intake = wpt(-0.045, 0.160, -0.040)
            _bm_add_cyl(bm, 0.044, 0.040, 0.110, segs=10, loc=wpt(0, 0.215, -0.025), rot_deg=w_rot, mat_idx=0)
            _bm_add_cyl(bm, 0.038, 0.034, 0.095, segs=10, loc=cable_intake, rot_deg=grip_rot_deg, mat_idx=2)
            _bm_add_box(bm, (0.112, 0.440, 0.110), loc=wpt(0, 0.445, 0.088), rot_deg=w_rot, mat_idx=0)
            _bm_add_box(bm, (0.098, 0.250, 0.058), loc=wpt(0, 0.370, 0.024), rot_deg=w_rot, mat_idx=3)
            for sx in (-0.060, 0.060):
                _bm_add_box(bm, (0.020, 0.330, 0.034), loc=wpt(sx, 0.460, 0.132), rot_deg=w_rot, mat_idx=0)
            _bm_add_box(bm, (0.124, 0.175, 0.162), loc=wpt(0, 0.700, 0.105), rot_deg=w_rot, taper_top=(0.86, 0.90), mat_idx=1)
            for vi in range(3):
                for sx in (-0.064, 0.064):
                    _bm_add_box(bm, (0.014, 0.018, 0.066), loc=wpt(sx, 0.655 + vi * 0.032, 0.110), rot_deg=w_rot, mat_idx=3)
            _bm_add_cyl(bm, 0.048, 0.042, 0.105, segs=12, loc=wpt(0, 0.815, 0.102), rot_deg=rot_barrel, mat_idx=0)
            _bm_add_box(bm, (0.024, 0.038, 0.046), loc=wpt(0, 0.650, 0.200), rot_deg=w_rot, mat_idx=2)
            wpn = _new_mesh_obj("WPN_PlasmaIncinerator", bm, [mats["gunmetal"], mats["blood_red"], mats["gold"], mats["rubber"]],
                                col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
            weight_reg[wpn.name] = "RIG_Weapon"
            out.append(wpn)
            bm_pc = bmesh.new()
            _bm_add_cyl(bm_pc, 0.042, 0.042, 0.295, segs=8, loc=wpt(0, 0.455, 0.155), rot_deg=rot_barrel, mat_idx=0)
            for ci in range(9):
                _bm_add_cyl(bm_pc, 0.056, 0.056, 0.018, segs=10, loc=wpt(0, 0.320 + ci * 0.033, 0.155), rot_deg=rot_barrel, mat_idx=0)
            coils = _new_mesh_obj("FX_PlasmaCoils", bm_pc, [mats["plasma_fx"]], col, smooth=True, sharp_angle_deg=42.0, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True)
            weight_reg[coils.name] = "RIG_Weapon"
            out.append(coils)
            bm_cb = bmesh.new()
            _bm_add_tube(bm_cb, [pack_outlet, Vector((-0.39, 0.24, 1.38)), Vector((-0.45, -0.05, 1.24)), Vector((-0.32, -0.26, 1.26)), cable_intake],
                         radius=0.025, segs=8, corrugated=True, mat_idx=0, collar_mat_idx=1)
            cable = _new_mesh_obj("WPN_PowerCable", bm_cb, [mats["rubber"], mats["gunmetal"]], col, smooth=True, sharp_angle_deg=55.0, weighted_normal=False)
            weight_reg[cable.name] = ("SMOOTH_CABLE", pack_outlet, cable_intake)
            out.append(cable)
        else:
            is_chaos = (weapon_variant == "chaos_bolter")
            _bm_add_box(bm, (0.114, 0.210, 0.145), loc=wpt(0, -0.060, 0.085), rot_deg=w_rot, mat_idx=1)
            _bm_add_box(bm, (0.100, 0.095, 0.125), loc=wpt(0, -0.180, 0.088), rot_deg=w_rot, mat_idx=3)
            _bm_add_box(bm, (0.128, 0.420, 0.168), loc=wpt(0, 0.215, 0.095), rot_deg=w_rot, mat_idx=1)
            _bm_add_box(bm, (0.136, 0.165, 0.056), loc=wpt(0, 0.125, 0.105), rot_deg=w_rot, mat_idx=0)
            _bm_add_box(bm, (0.062, 0.340, 0.036), loc=wpt(0, 0.180, 0.194), rot_deg=w_rot, mat_idx=0)
            _bm_add_cyl(bm, 0.032, 0.030, 0.155, segs=10, loc=wpt(0, 0.140, 0.236), rot_deg=rot_barrel, mat_idx=0)
            _bm_add_box(bm, (0.052, 0.076, 0.162), loc=wpt(0, 0, -0.010), rot_deg=grip_rot_deg, mat_idx=3)
            mag_rot = tuple(math.degrees(a) for a in (basis_matrix(w_x, w_y, w_z) @ Euler((math.radians(14), 0, 0), 'XYZ').to_matrix().to_4x4()).to_euler('XYZ'))
            _bm_add_box(bm, (0.064, 0.115, 0.215), loc=wpt(0, 0.235, -0.052), rot_deg=mag_rot, mat_idx=2 if is_chaos else 0)
            _bm_add_box(bm, (0.098, 0.240, 0.062), loc=wpt(0, 0.375, 0.022), rot_deg=w_rot, mat_idx=3)
            _bm_add_box(bm, (0.112, 0.295, 0.132), loc=wpt(0, 0.545, 0.105), rot_deg=w_rot, mat_idx=0)
            _bm_add_cyl(bm, 0.042, 0.038, 0.120, segs=10, loc=wpt(0, 0.740, 0.108), rot_deg=rot_barrel, mat_idx=0)
            if is_chaos:
                # Underslung serrated Chaos bayonet & spiked receiver crests
                _bm_add_box(bm, (0.022, 0.255, 0.042), loc=wpt(0, 0.680, 0.015), rot_deg=w_rot, taper_top=(0.45, 0.85), mat_idx=0)
                _bm_add_box(bm, (0.045, 0.065, 0.075), loc=wpt(0, 0.420, 0.195), rot_deg=w_rot, taper_top=(0.35, 0.5), mat_idx=2)
            wpn = _new_mesh_obj("WPN_ChaosBoltRifle" if is_chaos else "WPN_BoltRifle", bm,
                                [mats["gunmetal"], mats["blood_red"], mats["gold"], mats["rubber"]],
                                col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
            weight_reg[wpn.name] = "RIG_Weapon"
            out.append(wpn)
            if is_chaos:
                bm_rfx = bmesh.new()
                _bm_add_box(bm_rfx, (0.140, 0.070, 0.026), loc=wpt(0, 0.265, 0.115), rot_deg=w_rot, mat_idx=0)
                rfx = _new_mesh_obj("FX_ChaosRunes", bm_rfx, [mats["plasma_fx"]], col, smooth=False, weighted_normal=False)
                weight_reg[rfx.name] = "RIG_Weapon"
                out.append(rfx)
        return out

    if weapon_variant in ("heavy_bolter", "autocannon"):
        is_auto = (weapon_variant == "autocannon")
        bm = bmesh.new()
        _bm_add_box(bm, (0.195, 0.480, 0.225), loc=wpt(0, 0.165, 0.095), rot_deg=w_rot, mat_idx=1 if not is_auto else 0)
        _bm_add_box(bm, (0.205, 0.160, 0.195), loc=wpt(0, -0.105, 0.090), rot_deg=w_rot, mat_idx=3)
        _bm_add_box(bm, (0.145, 0.260, 0.044), loc=wpt(0, 0.225, 0.228), rot_deg=w_rot, mat_idx=2)
        _bm_add_box(bm, (0.052, 0.076, 0.165), loc=wpt(0, 0, -0.010), rot_deg=grip_rot_deg, mat_idx=3)
        _bm_add_box(bm, (0.115, 0.220, 0.058), loc=wpt(0, 0.360, 0.010), rot_deg=w_rot, mat_idx=3)
        if is_auto:
            # Massive twin-barrel Reaper Autocannon
            for bx in (-0.052, 0.052):
                _bm_add_cyl(bm, 0.044, 0.038, 0.720, segs=10, loc=wpt(bx, 0.690, 0.105), rot_deg=rot_barrel, mat_idx=0)
                _bm_add_cyl(bm, 0.056, 0.048, 0.110, segs=8, loc=wpt(bx, 1.010, 0.105), rot_deg=rot_barrel, mat_idx=2)
            _bm_add_box(bm, (0.195, 0.240, 0.175), loc=wpt(0, 0.560, 0.105), rot_deg=w_rot, mat_idx=1)
        else:
            # Iconic Twin-Muzzle Heavy Bolter + heavy side drum
            for bz in (0.058, 0.145):
                _bm_add_cyl(bm, 0.048, 0.044, 0.420, segs=10, loc=wpt(0, 0.560, bz), rot_deg=rot_barrel, mat_idx=0)
            _bm_add_box(bm, (0.165, 0.280, 0.195), loc=wpt(0, 0.465, 0.102), rot_deg=w_rot, mat_idx=0)
            _bm_add_cyl(bm, 0.095, 0.095, 0.125, segs=12, loc=wpt(0.145, 0.140, 0.045), rot_deg=rot_drum, mat_idx=2)
        wpn = _new_mesh_obj("WPN_Autocannon" if is_auto else "WPN_HeavyBolter", bm,
                            [mats["gunmetal"], mats["blood_red"], mats["gold"], mats["rubber"]],
                            col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
        weight_reg[wpn.name] = "RIG_Weapon"
        out.append(wpn)

        if is_auto:
            bm_fx = bmesh.new()
            _bm_add_cyl(bm_fx, 0.046, 0.046, 0.240, segs=8, loc=wpt(0, 0.340, 0.220), rot_deg=rot_barrel, mat_idx=0)
            fx = _new_mesh_obj("FX_WarpConduit", bm_fx, [mats["plasma_fx"]], col, smooth=True, weighted_normal=False)
            weight_reg[fx.name] = "RIG_Weapon"
            out.append(fx)

        # Curved ammo feed belt / power cable from backpack -> weapon!
        bm_cb = bmesh.new()
        intake = wpt(-0.085, 0.140, -0.025)
        _bm_add_tube(bm_cb, [pack_outlet, Vector((-0.46, 0.22, 1.32)), Vector((-0.52, -0.10, 1.15)), Vector((-0.34, -0.28, 1.20)), intake],
                     radius=0.030, segs=8, corrugated=True, mat_idx=0 if is_auto else 2, collar_mat_idx=1)
        cable = _new_mesh_obj("WPN_AmmoFeedBelt", bm_cb, [mats["rubber"], mats["gunmetal"], mats["gold"]], col, smooth=True, sharp_angle_deg=55.0, weighted_normal=False)
        weight_reg[cable.name] = ("SMOOTH_CABLE", pack_outlet, intake)
        out.append(cable)
        return out

    if weapon_variant in ("sword_and_combi", "warp_sword_combi"):
        is_warp = (weapon_variant == "warp_sword_combi")
        out.extend(_build_power_sword_objs("WarpSword" if is_warp else "SwordOfSecrets", grip_R, Vector((0.18, -0.68, 0.72)).normalized(),
                                           1.26 if is_warp else 1.18, mats, col, weight_reg, "RIG_Weapon", "plasma_fx", spiked=is_warp))
        # Left hand Combi-Plasma Pistol/Carbine
        _, cx_r, cy_f, cz_u, c_rot, cpt = weapon_frame(grip_L, Vector((-0.08, -0.99, 0.08)).normalized())
        c_brl = tuple(math.degrees(a) for a in basis_matrix(cx_r, -cz_u, cy_f).to_euler('XYZ'))
        bm_c = bmesh.new()
        _bm_add_box(bm_c, (0.118, 0.340, 0.165), loc=cpt(0, 0.165, 0.075), rot_deg=c_rot, mat_idx=1)
        _bm_add_box(bm_c, (0.095, 0.210, 0.105), loc=cpt(0, 0.380, 0.095), rot_deg=c_rot, mat_idx=0)
        _bm_add_cyl(bm_c, 0.036, 0.032, 0.120, segs=8, loc=cpt(0, 0.505, 0.098), rot_deg=c_brl, mat_idx=0)
        _bm_add_box(bm_c, (0.056, 0.098, 0.165), loc=cpt(0, 0.195, -0.055), rot_deg=c_rot, mat_idx=2)
        combi = _new_mesh_obj("WPN_CombiPlasma", bm_c, [mats["gunmetal"], mats["blood_red"], mats["gold"]],
                              col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
        weight_reg[combi.name] = "RIG_Weapon_L"
        out.append(combi)
        bm_cfx = bmesh.new()
        _bm_add_cyl(bm_cfx, 0.032, 0.032, 0.195, segs=8, loc=cpt(0, 0.305, 0.168), rot_deg=c_brl, mat_idx=0)
        cfx = _new_mesh_obj("FX_CombiCoils", bm_cfx, [mats["alt_fx"]], col, smooth=True, weighted_normal=False)
        weight_reg[cfx.name] = "RIG_Weapon_L"
        out.append(cfx)
        return out

    if weapon_variant == "narthecium_plasma":
        # Right forearm surgical Narthecium gauntlet + Left hand Absolver Pistol
        _, rx_r, ry_f, rz_u, r_rot, rpt = weapon_frame(grip_R, Vector((0.06, -0.99, 0.05)).normalized())
        r_brl = tuple(math.degrees(a) for a in basis_matrix(rx_r, -rz_u, ry_f).to_euler('XYZ'))
        bm_n = bmesh.new()
        _bm_add_box(bm_n, (0.138, 0.240, 0.125), loc=rpt(-0.02, 0.08, 0.04), rot_deg=r_rot, mat_idx=0)
        _bm_add_cyl(bm_n, 0.055, 0.055, 0.020, segs=12, loc=rpt(-0.04, 0.235, 0.045), rot_deg=tuple(math.degrees(a) for a in basis_matrix(-rz_u, ry_f, rx_r).to_euler('XYZ')), mat_idx=2)
        _bm_add_cyl(bm_n, 0.014, 0.004, 0.160, segs=6, loc=rpt(0.03, 0.250, 0.060), rot_deg=r_brl, mat_idx=2)
        nart = _new_mesh_obj("WPN_Narthecium", bm_n, [mats["bone"], mats["blood_red"], mats["gunmetal"]],
                             col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
        weight_reg[nart.name] = "RIG_Weapon"
        out.append(nart)
        bm_gv = bmesh.new()
        _bm_add_cyl(bm_gv, 0.030, 0.030, 0.120, segs=8, loc=rpt(-0.055, 0.08, 0.125), rot_deg=r_rot, mat_idx=0)
        vial = _new_mesh_obj("FX_GeneSeedVial", bm_gv, [mats["plasma_fx"]], col, smooth=True, weighted_normal=False)
        weight_reg[vial.name] = "RIG_Weapon"
        out.append(vial)

        _, lx_r, ly_f, lz_u, l_rot, lpt = weapon_frame(grip_L, Vector((-0.06, -0.99, 0.06)).normalized())
        l_brl = tuple(math.degrees(a) for a in basis_matrix(lx_r, -lz_u, ly_f).to_euler('XYZ'))
        bm_p = bmesh.new()
        _bm_add_box(bm_p, (0.095, 0.285, 0.145), loc=lpt(0, 0.145, 0.075), rot_deg=l_rot, mat_idx=1)
        _bm_add_cyl(bm_p, 0.030, 0.028, 0.120, segs=8, loc=lpt(0, 0.315, 0.090), rot_deg=l_brl, mat_idx=0)
        _bm_add_box(bm_p, (0.052, 0.082, 0.145), loc=lpt(0, 0.145, -0.045), rot_deg=l_rot, mat_idx=0)
        pist = _new_mesh_obj("WPN_AbsolverPistol", bm_p, [mats["gunmetal"], mats["blood_red"]],
                             col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
        weight_reg[pist.name] = "RIG_Weapon_L"
        out.append(pist)
        bm_pfx = bmesh.new()
        _bm_add_cyl(bm_pfx, 0.026, 0.026, 0.140, segs=8, loc=lpt(0, 0.205, 0.158), rot_deg=l_brl, mat_idx=0)
        pfx = _new_mesh_obj("FX_PistolCoils", bm_pfx, [mats["alt_fx"]], col, smooth=True, weighted_normal=False)
        weight_reg[pfx.name] = "RIG_Weapon_L"
        out.append(pfx)
        return out

    if weapon_variant == "lightning_claws":
        for ch, g_pos, b_name, dir_v in (("R", grip_R, "RIG_Weapon", Vector((-0.08, -0.98, 0.14))),
                                         ("L", grip_L, "RIG_Weapon_L", Vector((0.08, -0.98, 0.14)))):
            _, cx_r, cy_f, cz_u, c_rot, cpt = weapon_frame(g_pos, dir_v)
            bm_h = bmesh.new()
            _bm_add_box(bm_h, (0.148, 0.215, 0.115), loc=cpt(0, 0.035, 0.025), rot_deg=c_rot, mat_idx=0)
            _bm_add_box(bm_h, (0.156, 0.055, 0.042), loc=cpt(0, 0.115, 0.052), rot_deg=c_rot, mat_idx=1)
            h_obj = _new_mesh_obj(f"WPN_ClawGauntlet_{ch}", bm_h, [mats["dark_green"], mats["gold"]],
                                  col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
            weight_reg[h_obj.name] = b_name
            out.append(h_obj)
            bm_cl = bmesh.new()
            for ox in (-0.044, 0.0, 0.044):
                _bm_add_box(bm_cl, (0.016, 0.440, 0.042), loc=cpt(ox, 0.305, 0.018), rot_deg=c_rot, taper_top=(0.35, 0.72), mat_idx=0)
            cl_obj = _new_mesh_obj(f"FX_LightningClaw_{ch}", bm_cl, [mats["plasma_fx"]], col, smooth=False, weighted_normal=False)
            weight_reg[cl_obj.name] = b_name
            out.append(cl_obj)
        return out

    if weapon_variant == "force_staff":
        _, sx_r, sy_f, sz_u, s_rot, spt = weapon_frame(grip_R, Vector((0.06, -0.18, 0.98)).normalized())
        s_cyl = tuple(math.degrees(a) for a in basis_matrix(sx_r, -sz_u, sy_f).to_euler('XYZ'))
        bm_s = bmesh.new()
        _bm_add_cyl(bm_s, 0.026, 0.024, 1.88, segs=8, loc=spt(0, 0.16, 0), rot_deg=s_cyl, mat_idx=0)
        _bm_add_cyl(bm_s, 0.042, 0.026, 0.12, segs=8, loc=spt(0, -0.78, 0), rot_deg=s_cyl, mat_idx=1)
        # Ornate Dark Angels winged finial head cradling psychic orb
        _bm_add_box(bm_s, (0.145, 0.085, 0.062), loc=spt(0, 1.06, 0), rot_deg=s_rot, mat_idx=1)
        _bm_add_wing(bm_s, -1.0, spt(-0.04, 1.08, 0), pitch_deg=90, feathers=4, span=0.22, height=0.20, thick=0.022, mat_idx=1)
        _bm_add_wing(bm_s,  1.0, spt( 0.04, 1.08, 0), pitch_deg=90, feathers=4, span=0.22, height=0.20, thick=0.022, mat_idx=1)
        stf = _new_mesh_obj("WPN_ForceStaff", bm_s, [mats["gunmetal"], mats["gold"]],
                            col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True)
        weight_reg[stf.name] = "RIG_Weapon"
        out.append(stf)
        bm_orb = bmesh.new()
        bmesh.ops.create_icosphere(bm_orb, subdivisions=2, radius=0.095, matrix=Matrix.Translation(spt(0, 1.24, 0)))
        for f in bm_orb.faces:
            f.material_index = 0
        orb = _new_mesh_obj("FX_PsychicOrb", bm_orb, [mats["plasma_fx"]], col, smooth=True, weighted_normal=False)
        weight_reg[orb.name] = "RIG_Weapon"
        out.append(orb)
        return out

    raise ValueError(f"Unknown weapon_variant: {weapon_variant}")


# ---------------------------------------------------------------------------
# Master Space Marine Assembly (V2 Full)
# ---------------------------------------------------------------------------

def build_master_marine(
    unit_id="iolan",
    out_glb_path="",
    out_blend_path="",
    qc_viewport_png="",
    qc_render_png="",
    qc_anim_png="",
    bake_res=1536,
    palette_id="greenwing",
    armor_class="tactical",
    helmet_variant="tactical_mkx",
    backpack_variant="standard",
    weapon_variant="plasma_incinerator",
    anim_profile="two_handed_rifle",
    has_hood=None,
    has_tabard=None,
    has_cape=None,
    spiked_pauldrons=False,
    gravis=False,
):
    if armor_class not in CLASS_PROFILES:
        raise ValueError(f"Unknown armor_class '{armor_class}'")
    cls_cfg = dict(CLASS_PROFILES[armor_class])
    if has_hood is not None:
        cls_cfg["has_hood"] = bool(has_hood)
    if has_tabard is not None:
        cls_cfg["has_tabard"] = bool(has_tabard)
    if has_cape is not None:
        cls_cfg["has_cape"] = bool(has_cape)

    clear_scene()
    setup_cycles(samples=22, device_pref="CUDA")
    col = ensure_collection(f"RIG_{unit_id}_Col")
    reg, mats = build_palette(palette_id)
    weight_reg, all_meshes = {}, []

    def track(o):
        if o is not None:
            all_meshes.append(o)
        return o

    # Canonical 2.30 m Heroic Proportions (~7.30 heads)
    hip_x, ankle_x = 0.215, 0.280
    pelvis_z, knee_z, ankle_z = 1.20, 0.715, 0.165
    sh_x = 0.448 if gravis else 0.422
    sh_y, sh_z = -0.025, 1.795
    hip_R, hip_L = Vector((-hip_x, 0.0, pelvis_z - 0.03)), Vector((hip_x, 0.0, pelvis_z - 0.03))
    knee_R, knee_L = Vector((-0.238, -0.038, knee_z)), Vector((0.238, -0.038, knee_z))
    ankle_R, ankle_L = Vector((-ankle_x, 0.015, ankle_z)), Vector((ankle_x, 0.015, ankle_z))
    sh_R, sh_L = Vector((-sh_x, sh_y, sh_z)), Vector((sh_x, sh_y, sh_z))

    L_UPPER, L_FORE = 0.405, 0.395
    two_handed = anim_profile in ("two_handed_rifle", "heavy_gun")
    if anim_profile == "two_handed_rifle":
        gun_yaw = math.radians(38.0)
        gun_fwd = Vector((math.sin(gun_yaw), -math.cos(gun_yaw), 0.02)).normalized()
        grip_R = Vector((-0.14, -0.30, 1.52))
        _, w_x, w_y, w_z, w_rot, wpt = weapon_frame(grip_R, gun_fwd)
        grip_L = wpt(0.0, 0.365, -0.012)
        elbow_R = solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.90, 0.40, -0.55)))
        elbow_L = solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.72, -0.32, -0.68)))
    elif anim_profile == "heavy_gun":
        gun_yaw = math.radians(34.0)
        gun_fwd = Vector((math.sin(gun_yaw), -math.cos(gun_yaw), -0.02)).normalized()
        grip_R = Vector((-0.24, -0.26, 1.38))
        _, w_x, w_y, w_z, w_rot, wpt = weapon_frame(grip_R, gun_fwd)
        grip_L = wpt(0.0, 0.360, -0.018)
        elbow_R = solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.95, 0.35, -0.30)))
        elbow_L = solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.72, -0.20, -0.72)))
    elif anim_profile == "sword_and_gun":
        grip_R = Vector((-0.52, -0.32, 1.44))
        grip_L = Vector((0.46, -0.40, 1.46))
        _, w_x, w_y, w_z, w_rot, wpt = weapon_frame(grip_R, Vector((0.18, -0.68, 0.72)))
        elbow_R = solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.85, 0.38, -0.45)))
        elbow_L = solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.85, 0.38, -0.45)))
    elif anim_profile == "staff_caster":
        grip_R = Vector((-0.50, -0.36, 1.48))
        grip_L = Vector((0.48, -0.38, 1.54))
        _, w_x, w_y, w_z, w_rot, wpt = weapon_frame(grip_R, Vector((0.06, -0.18, 0.98)))
        elbow_R = solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.85, 0.36, -0.50)))
        elbow_L = solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.82, 0.32, -0.52)))
    else:  # pistol_medic | dual_claws
        grip_R = Vector((-0.44, -0.42, 1.46))
        grip_L = Vector((0.44, -0.42, 1.46))
        _, w_x, w_y, w_z, w_rot, wpt = weapon_frame(grip_R, Vector((0.0, -0.99, 0.08)))
        elbow_R = solve_two_bone_ik(sh_R, grip_R, L_UPPER, L_FORE, Vector((-0.88, 0.38, -0.48)))
        elbow_L = solve_two_bone_ik(sh_L, grip_L, L_UPPER, L_FORE, Vector((0.88, 0.38, -0.48)))

    # 1. LEGS
    for side, s_ch, h_p, k_p, a_p, fyaw in ((-1.0, "R", hip_R, knee_R, ankle_R, -16.0), (1.0, "L", hip_L, knee_L, ankle_L, 16.0)):
        bm_b = bmesh.new()
        _bm_add_box(bm_b, (0.245, 0.405, 0.050), loc=(0, -0.060, 0.025), taper_top=(0.94, 0.96), mat_idx=1)
        for ty in (-0.19, -0.10, -0.01, 0.08):
            _bm_add_box(bm_b, (0.256, 0.032, 0.026), loc=(0, ty, 0.013), mat_idx=2)
        _bm_add_loft(bm_b, [{"z": 0.048, "rx": 0.125, "ry": 0.192, "oy": -0.060, "sq": 0.78},
                            {"z": 0.118, "rx": 0.115, "ry": 0.158, "oy": -0.032, "sq": 0.80},
                            {"z": 0.180, "rx": 0.098, "ry": 0.112, "oy": 0.0, "sq": 0.82}], segs=10, mat_idx=0)
        _bm_add_box(bm_b, (0.072, 0.142, 0.028), loc=(0, -0.158, 0.122), rot_deg=(28, 0, 0), mat_idx=2)
        _bm_add_box(bm_b, (0.185, 0.115, 0.118), loc=(0, 0.082, 0.102), taper_top=(0.88, 0.86), mat_idx=2)
        for sx in (-1.0, 1.0):
            _bm_add_cyl(bm_b, 0.024, 0.020, 0.135, segs=8, loc=(sx * 0.118, 0.015, 0.160), rot_deg=(-10, sx * 8, 0), mat_idx=1)
        bmesh.ops.transform(bm_b, matrix=Matrix.Translation(Vector((a_p.x, a_p.y, 0.0))) @ Euler((0, 0, math.radians(fyaw)), 'XYZ').to_matrix().to_4x4(), verts=bm_b.verts)
        track(_new_mesh_obj(f"ARM_Boot_{s_ch}", bm_b, [mats["dark_green"], mats["gunmetal"], mats["black_green"]],
                            col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg[f"ARM_Boot_{s_ch}"] = f"RIG_Foot_{s_ch}"

        track(_build_custom_greave(side, s_ch, (a_p.x + k_p.x) * 0.5, (a_p.y + k_p.y) * 0.5, fyaw, mats, col, weight_reg))
        k_fwd = Vector((math.sin(math.radians(fyaw * 0.5)), math.cos(math.radians(fyaw * 0.5)), 0.0))
        track(_build_joint_cop(f"ARM_KneePad_{s_ch}", k_p, -k_fwd, 0.104, mats, col, weight_reg, f"RIG_Shin_{s_ch}", is_knee=True, gold_trim=cls_cfg["knee_gold"]))

        bm_t = bmesh.new()
        _bm_add_loft(bm_t, [{"z": 0.745, "rx": 0.128, "ry": 0.136, "oy": -0.020, "sq": 0.72},
                            {"z": 0.925, "rx": 0.146, "ry": 0.154, "oy": -0.012, "sq": 0.70},
                            {"z": 1.158, "rx": 0.158, "ry": 0.164, "oy": 0.0, "sq": 0.70}], segs=12, mat_idx=0)
        _bm_add_box(bm_t, (0.048, 0.195, 0.305), loc=(side * 0.146, -0.005, 0.955), rot_deg=(0, side * 5, 0), taper_bot=(0.82, 0.85), mat_idx=1)
        bmesh.ops.transform(bm_t, matrix=Matrix.Translation(Vector(((k_p.x + h_p.x) * 0.5, (k_p.y + h_p.y) * 0.5, 0.0))) @ Euler((0, 0, math.radians(fyaw * 0.25)), 'XYZ').to_matrix().to_4x4(), verts=bm_t.verts)
        track(_new_mesh_obj(f"ARM_Thigh_{s_ch}", bm_t, [mats["dark_green"], mats["black_green"]],
                            col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg[f"ARM_Thigh_{s_ch}"] = f"RIG_Thigh_{s_ch}"

    # 2. PELVIS, BELT, POUCHES & OPTIONAL TABARD
    belt_accent = mats["gold"] if cls_cfg["belt_gold"] else mats["gunmetal"]
    bm_p = bmesh.new()
    _bm_add_box(bm_p, (0.45, 0.30, 0.21), loc=(0, 0, 1.215), mat_idx=3)
    _bm_add_box(bm_p, (0.20, 0.125, 0.245), loc=(0, -0.152, 1.155), rot_deg=(8, 0, 0), taper_bot=(0.68, 0.78), mat_idx=0)
    _bm_add_box(bm_p, (0.044, 0.042, 0.195), loc=(0, -0.206, 1.155), rot_deg=(8, 0, 0), taper_bot=(0.65, 0.85), mat_idx=2)
    _bm_add_box(bm_p, (0.37, 0.105, 0.205), loc=(0, 0.162, 1.195), rot_deg=(-8, 0, 0), taper_bot=(0.82, 0.85), mat_idx=1)
    _bm_add_box(bm_p, (0.50, 0.35, 0.105), loc=(0, -0.005, 1.285), mat_idx=1)
    _bm_add_box(bm_p, (0.52, 0.365, 0.022), loc=(0, -0.005, 1.242), mat_idx=4)
    _bm_add_box(bm_p, (0.140, 0.064, 0.118), loc=(0, -0.195, 1.285), mat_idx=2)
    _bm_add_box(bm_p, (0.090, 0.028, 0.070), loc=(0, -0.226, 1.285), mat_idx=1)
    for sx in (-1.0, 1.0):
        _bm_add_box(bm_p, (0.068, 0.250, 0.230), loc=(sx * 0.305, -0.01, 1.135), rot_deg=(0, -sx * 24, 0), taper_bot=(0.88, 0.84), mat_idx=0)
        _bm_add_box(bm_p, (0.044, 0.068, 0.068), loc=(sx * 0.268, -0.01, 1.245), rot_deg=(0, -sx * 10, 0), mat_idx=4)
        if cls_cfg["belt_gold"]:
            _bm_add_box(bm_p, (0.028, 0.205, 0.030), loc=(sx * 0.342, -0.01, 1.052), rot_deg=(0, -sx * 24, 0), mat_idx=2)
    track(_new_mesh_obj("ARM_Pelvis", bm_p, [mats["dark_green"], mats["black_green"], belt_accent, mats["rubber"], mats["gunmetal"]],
                        col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_Pelvis"] = "RIG_Pelvis"

    bm_po = bmesh.new()
    ps = [(-0.195, -0.185, -18), (0.195, -0.185, 22)] + ([(-0.268, -0.120, -40)] if cls_cfg["pouch_count"] >= 3 else [])
    for px, py, rz in ps:
        _bm_add_box(bm_po, (0.090, 0.084, 0.120), loc=(px, py, 1.255), rot_deg=(4, 0, rz), mat_idx=0)
        _bm_add_box(bm_po, (0.096, 0.044, 0.044), loc=(px * 1.02, py - 0.026, 1.298), rot_deg=(4, 0, rz), mat_idx=0)
        _bm_add_cyl(bm_po, 0.011, 0.011, 0.014, segs=6, loc=(px * 1.02, py - 0.046, 1.276), rot_deg=(90, 0, rz), mat_idx=1)
    _bm_add_cyl(bm_po, 0.036, 0.036, 0.096, segs=10, loc=(0.278, -0.118, 1.245), rot_deg=(8, -14, 0), mat_idx=2)
    _bm_add_cyl(bm_po, 0.040, 0.040, 0.020, segs=10, loc=(0.278, -0.118, 1.268), rot_deg=(8, -14, 0), mat_idx=3)
    track(_new_mesh_obj("DEC_BeltPouches", bm_po, [mats["leather"], belt_accent, mats["gunmetal"], mats["blood_red"]],
                        col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
    weight_reg["DEC_BeltPouches"] = "RIG_Pelvis"

    if cls_cfg["has_tabard"]:
        def build_drape(bm, top_w, bot_w, height, y_top, z_top, flare_y, folds=4, side_sgn=-1.0):
            cols, rows = 10, 8
            grid = [[bm.verts.new((
                (c / cols - 0.5) * (top_w + (bot_w - top_w) * ((r / rows) ** 0.85)),
                y_top + flare_y * ((r / rows) ** 1.35) + math.sin((c / cols) * folds * math.pi) * (0.012 + 0.024 * (r / rows)) * side_sgn,
                z_top - (r / rows) * height + (-0.068 * ((1.0 - abs(c / cols - 0.5) * 2.0) ** 1.4) if r == rows else 0.0),
            )) for c in range(cols + 1)] for r in range(rows + 1)]
            for r in range(rows):
                for c in range(cols):
                    vs = (grid[r][c], grid[r][c + 1], grid[r + 1][c + 1], grid[r + 1][c])
                    bm.faces.new(vs if side_sgn < 0 else tuple(reversed(vs))).material_index = 1 if r == rows - 1 else 0
        bm_tb = bmesh.new()
        build_drape(bm_tb, 0.220, 0.320, 0.63, -0.224, 1.242, -0.055, 4, -1.0)
        build_drape(bm_tb, 0.250, 0.355, 0.50, 0.224, 1.242, 0.065, 4, 1.0)
        track(_new_mesh_obj("DEC_Tabard", bm_tb, [mats["cloth"], mats["gold"]], col, smooth=True, sharp_angle_deg=55.0, solidify=0.020, weighted_normal=False))
        weight_reg["DEC_Tabard"] = ("SMOOTH_TABARD", 1.242, 0.56)

    # 3. ABDOMEN, CUIRASS, OPTIONAL PURITY SEAL
    bm_ab = bmesh.new()
    _bm_add_loft(bm_ab, [{"z": 1.305, "rx": 0.215, "ry": 0.165, "sq": 0.65}, {"z": 1.495, "rx": 0.260, "ry": 0.192, "sq": 0.62}], segs=12, mat_idx=0)
    for rz, rx, ry in ((1.355, 0.238, 0.180), (1.415, 0.258, 0.194), (1.472, 0.280, 0.208)):
        _bm_add_loft(bm_ab, [{"z": rz - 0.022, "rx": rx * 0.96, "ry": ry * 0.96, "sq": 0.72}, {"z": rz + 0.022, "rx": rx * 1.02, "ry": ry * 1.02, "sq": 0.72}], segs=12, mat_idx=1)
    for sx in (-1.0, 1.0):
        _bm_add_cyl(bm_ab, 0.024, 0.022, 0.18, segs=8, loc=(sx * 0.255, 0.04, 1.40), rot_deg=(0, sx * 16, 0), mat_idx=2)
    track(_new_mesh_obj("ARM_Abdomen", bm_ab, [mats["rubber"], mats["black_green"], mats["gunmetal"]],
                        col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_Abdomen"] = "RIG_Spine"

    co, ao = _build_custom_chest_armor(mats, col, weight_reg, cls_cfg, gravis=gravis)
    track(co); track(ao)

    if cls_cfg["has_purity_seal"]:
        bm_ps = bmesh.new()
        _bm_add_cyl(bm_ps, 0.034, 0.030, 0.022, segs=10, loc=(-0.215, -0.285, 1.655), rot_deg=(84, 0, -16), mat_idx=0)
        _bm_add_box(bm_ps, (0.030, 0.010, 0.155), loc=(-0.228, -0.278, 1.568), rot_deg=(8, -6, -16), mat_idx=1)
        _bm_add_box(bm_ps, (0.026, 0.010, 0.122), loc=(-0.198, -0.282, 1.585), rot_deg=(8, 8, -16), mat_idx=1)
        track(_new_mesh_obj("DEC_PuritySeal_Chest", bm_ps, [mats["blood_red"], mats["bone"]], col, smooth=False, bevel_w=0.002, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True))
        weight_reg["DEC_PuritySeal_Chest"] = "RIG_Chest"

    # 4. HELMET, LENSES, OPTIONAL HOOD
    ho, eo = _build_custom_helmet(mats, col, weight_reg, helmet_variant=helmet_variant, comms_aerial=cls_cfg["comms_aerial"])
    track(ho); track(eo)

    if cls_cfg["has_hood"]:
        hx, hy, hz = 0.0, -0.015, 1.985
        bm_hd = bmesh.new()
        u_s, v_s = 14, 9
        grid = []
        for vi in range(v_s + 1):
            fv = vi / v_s
            z = -0.045 + fv * 0.375
            rx = 0.175 * (1.0 - 0.32 * (fv ** 1.7)) + 0.025 * math.sin(fv * math.pi)
            ry = 0.175 * (1.0 - 0.16 * (fv ** 1.5)) + 0.022 * math.sin(fv * math.pi)
            row = []
            for ui in range(u_s + 1):
                fu = ui / u_s
                ang = (fu - 0.5) * math.radians(232.0)
                cf = max(0.0, 1.0 - abs(fu - 0.5) * 2.0)
                fold = math.sin(fu * 5.0 * math.pi) * 0.008 * (1.0 - fv * 0.4)
                y = math.cos(ang) * (ry + fold) - 0.095 * (fv ** 1.6) * (0.45 + 0.55 * cf) + 0.040 * (1.0 - fv)
                if abs(ang) < math.radians(40.0) and fv < 0.35:
                    y += 0.055 * (1.0 - fv / 0.35)
                row.append(bm_hd.verts.new((hx + math.sin(ang) * (rx + fold), hy + y, hz + 0.020 + z + 0.028 * (fv ** 2.4) * (cf ** 1.8))))
            grid.append(row)
        for vi in range(v_s):
            for ui in range(u_s):
                bm_hd.faces.new((grid[vi][ui], grid[vi][ui + 1], grid[vi + 1][ui + 1], grid[vi + 1][ui])).material_index = 0
        track(_new_mesh_obj("DEC_Hood", bm_hd, [mats["cloth"]], col, smooth=True, sharp_angle_deg=55.0, solidify=0.026, weighted_normal=False))
        weight_reg["DEC_Hood"] = "RIG_Head"

    # 5. BACKPACK (+ Optional Cape!)
    bm_bp = bmesh.new()
    bp_trim = mats["gold"] if cls_cfg["backpack_gold"] else mats["gunmetal"]
    _bm_add_box(bm_bp, (0.45, 0.24, 0.16), loc=(0, 0.35, 1.54), taper_bot=(0.82, 0.85), mat_idx=1)
    _bm_add_box(bm_bp, (0.49, 0.28, 0.36), loc=(0, 0.38, 1.78), taper_top=(0.94, 0.90), mat_idx=0)
    _bm_add_box(bm_bp, (0.35, 0.22, 0.14), loc=(0, 0.37, 1.99), taper_top=(0.76, 0.82), mat_idx=1)
    _bm_add_cyl(bm_bp, 0.110, 0.104, 0.092, segs=12, loc=(0, 0.515, 1.80), rot_deg=(90, 0, 0), mat_idx=2)
    _bm_add_cyl(bm_bp, 0.130, 0.124, 0.032, segs=12, loc=(0, 0.502, 1.80), rot_deg=(90, 0, 0), mat_idx=3)
    for ri in range(4):
        _bm_add_box(bm_bp, (0.168, 0.018, 0.020), loc=(0, 0.560, 1.80), rot_deg=(0, ri * 45.0, 0), mat_idx=1)
    for sx in (-1.0, 1.0):
        _bm_add_cyl(bm_bp, 0.056, 0.042, 0.095, segs=8, loc=(sx * 0.135, 0.42, 1.46), rot_deg=(-18, sx * 12, 0), mat_idx=2)
        if backpack_variant == "jump_wing":
            _bm_add_box(bm_bp, (0.155, 0.165, 0.400), loc=(sx * 0.305, 0.425, 1.96), rot_deg=(-18, sx * 22, 0), mat_idx=1)
            _bm_add_wing(bm_bp, sx, (sx * 0.36, 0.47, 1.92), pitch_deg=-12, feathers=4, span=0.22, height=0.28, thick=0.022, mat_idx=3)
        elif backpack_variant == "heavy_ammo":
            _bm_add_box(bm_bp, (0.205, 0.240, 0.340), loc=(sx * 0.305, 0.415, 1.84), mat_idx=1)
            _bm_add_cyl(bm_bp, 0.092, 0.084, 0.160, segs=8, loc=(sx * 0.352, 0.445, 2.085), rot_deg=(-12, sx * 76, 0), mat_idx=0)
        else:
            _bm_add_box(bm_bp, (0.112, 0.116, 0.290), loc=(sx * 0.270, 0.405, 1.98), rot_deg=(-14, sx * 30, 0), taper_top=(0.88, 0.88), mat_idx=1)
            _bm_add_cyl(bm_bp, 0.112, 0.098, 0.178, segs=8, loc=(sx * 0.352, 0.445, 2.095), rot_deg=(-12, sx * 76, 0), mat_idx=0)
            _bm_add_cyl(bm_bp, 0.116, 0.106, 0.036, segs=8, loc=(sx * 0.422, 0.458, 2.110), rot_deg=(-12, sx * 76, 0), mat_idx=3)
            _bm_add_cyl(bm_bp, 0.070, 0.060, 0.050, segs=8, loc=(sx * 0.442, 0.462, 2.114), rot_deg=(-12, sx * 76, 0), mat_idx=2)
    if backpack_variant == "apothecary":
        # Dorsal articulated servo-arm + lamp above left shoulder!
        _bm_add_tube(bm_bp, [(0.19, 0.42, 1.96), (0.28, 0.32, 2.26), (0.34, 0.05, 2.24)], radius=0.022, segs=8, corrugated=True, mat_idx=2)
        _bm_add_box(bm_bp, (0.095, 0.125, 0.088), loc=(0.34, 0.02, 2.24), mat_idx=2)
    pack_outlet = Vector((-0.245, 0.34, 1.56))
    _bm_add_cyl(bm_bp, 0.044, 0.036, 0.09, segs=8, loc=pack_outlet, rot_deg=(0, -68, 0), mat_idx=2)
    track(_new_mesh_obj("ARM_Backpack", bm_bp, [mats["dark_green"], mats["black_green"], mats["gunmetal"], bp_trim],
                        col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_Backpack"] = "RIG_Chest"

    if backpack_variant == "apothecary":
        bm_ml = bmesh.new()
        _bm_add_box(bm_ml, (0.072, 0.032, 0.056), loc=(0.34, -0.046, 2.24), mat_idx=0)
        track(_new_mesh_obj("FX_MedicLamp", bm_ml, [mats["plasma_fx"]], col, smooth=False, weighted_normal=False))
        weight_reg["FX_MedicLamp"] = "RIG_Chest"

    if cls_cfg["has_cape"]:
        bm_cp = bmesh.new()
        cols, rows = 12, 10
        grid = [[bm_cp.verts.new((
            (c / cols - 0.5) * (0.72 + 0.44 * ((r / rows) ** 0.85)),
            0.29 + 0.46 * ((r / rows) ** 1.15) + math.sin((c / cols) * 5.0 * math.pi) * (0.018 + 0.038 * (r / rows)),
            1.88 - (r / rows) * 1.54 + (-0.06 * abs(math.sin((c / cols) * 6.0 * math.pi)) if r == rows else 0.0),
        )) for c in range(cols + 1)] for r in range(rows + 1)]
        for r in range(rows):
            for c in range(cols):
                bm_cp.faces.new((grid[r][c + 1], grid[r][c], grid[r + 1][c], grid[r + 1][c + 1])).material_index = 1 if r == rows - 1 else 0
        track(_new_mesh_obj("DEC_CommanderCape", bm_cp, [mats["cloth"], mats["gold"]], col, smooth=True, sharp_angle_deg=55.0, solidify=0.024, weighted_normal=False))
        weight_reg["DEC_CommanderCape"] = ("SMOOTH_TABARD", 1.88, 0.45)

    # 6. PAULDRONS & MODULAR ARMS
    p_R, e_R = _build_custom_pauldron("ARM_Pauldron_R", -1.0, (-0.340 if not gravis else -0.355, sh_y, sh_z + 0.025), mats, col, weight_reg, cls_cfg,
                                      add_emblem=(armor_class != "tactical" and not spiked_pauldrons), spiked=spiked_pauldrons, gravis=gravis)
    p_L, e_L = _build_custom_pauldron("ARM_Pauldron_L", 1.0, (0.340 if not gravis else 0.355, sh_y, sh_z + 0.025), mats, col, weight_reg, cls_cfg,
                                      add_emblem=not spiked_pauldrons, spiked=spiked_pauldrons, gravis=gravis)
    track(p_R); track(e_R); track(p_L); track(e_L)

    arm_mats = [mats["dark_green"], mats["gold"] if cls_cfg["knee_gold"] else mats["black_green"], mats["black_green"], mats["gunmetal"]]
    track(_build_arm_segment("ARM_UpperArm_R", sh_R + Vector((0, 0, -0.04)), elbow_R, 0.128, 0.112, 10, mats, col, weight_reg, "RIG_UpperArm_R", armor_idx=2, mat_list=arm_mats))
    track(_build_joint_cop("ARM_Elbow_R", elbow_R, -(elbow_R - sh_R).cross(Vector((0, 0, 1))), 0.094, mats, col, weight_reg, "RIG_Forearm_R", False, cls_cfg["knee_gold"]))
    track(_build_arm_segment("ARM_Forearm_R", elbow_R, grip_R - w_y * 0.02, 0.108, 0.122, 10, mats, col, weight_reg, "RIG_Forearm_R", armor_idx=0, mat_list=arm_mats, add_cuff=True, auspex=True, gold_trim=cls_cfg["knee_gold"]))
    track(_build_gauntlet("ARM_Glove_R", grip_R, w_x, w_y, w_z, mats, col, weight_reg, "RIG_Hand_R", cradle=False, gold_trim=cls_cfg["knee_gold"]))

    track(_build_arm_segment("ARM_UpperArm_L", sh_L + Vector((0, 0, -0.04)), elbow_L, 0.128, 0.112, 10, mats, col, weight_reg, "RIG_UpperArm_L", armor_idx=2, mat_list=arm_mats))
    track(_build_joint_cop("ARM_Elbow_L", elbow_L, (elbow_L - sh_L).cross(Vector((0, 0, 1))), 0.094, mats, col, weight_reg, "RIG_Forearm_L", False, cls_cfg["knee_gold"]))
    track(_build_arm_segment("ARM_Forearm_L", elbow_L, grip_L - w_x * 0.01 - w_z * 0.02, 0.108, 0.122, 10, mats, col, weight_reg, "RIG_Forearm_L", armor_idx=0, mat_list=arm_mats, add_cuff=True, gold_trim=cls_cfg["knee_gold"]))
    track(_build_gauntlet("ARM_Glove_L", grip_L, w_x, w_y, w_z, mats, col, weight_reg, "RIG_Hand_L",
                          cradle=two_handed, open_hand=(anim_profile == "staff_caster"), gold_trim=cls_cfg["knee_gold"]))

    # 7. MODULAR WEAPON SET
    for wo in _build_weapon_set(weapon_variant, grip_R, grip_L, w_x, w_y, w_z, w_rot, wpt, pack_outlet, mats, col, weight_reg):
        track(wo)

    # 8. MODIFIER APPLY + TRIANGULATE(keep_custom_normals) + POLY BUDGET AUDIT
    total_tris = 0
    print("\n" + "=" * 72)
    print(f"[MASTER MARINE V2] {unit_id} | class={armor_class} | pal={palette_id} | wpn={weapon_variant}")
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
    print(f"  TOTAL EVALUATED TRIANGLES         : {total_tris:6d} tris (target {cls_cfg['min_tris']} - {cls_cfg['max_tris']})")
    print("=" * 72)
    assert cls_cfg["min_tris"] <= total_tris <= cls_cfg["max_tris"], f"{unit_id} tris={total_tris} out of [{cls_cfg['min_tris']}, {cls_cfg['max_tris']}]"

    # 9. SHARED UV ATLAS & CYCLES PBR BAKE
    _pack_shared_uv_atlas(all_meshes)
    _bake_shared_pbr_atlas(all_meshes, reg, unit_id, bake_res=bake_res)

    # 10. REUSABLE 23-BONE HUMANOID SKELETON (RIG_Marine_Master)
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
    b_spine = add_bone("RIG_Spine", (0, 0, 1.34), (0, 0, 1.50), b_pelvis, True)
    b_chest = add_bone("RIG_Chest", (0, 0, 1.50), (0, 0, 1.90), b_spine, True)
    b_neck = add_bone("RIG_Neck", (0, 0, 1.90), (0, 0, 2.00), b_chest, True)
    add_bone("RIG_Head", (0, 0, 2.00), (0, 0, 2.30), b_neck, True)
    b_sh_R = add_bone("RIG_Shoulder_R", (-0.22, 0.0, 1.82), sh_R, b_chest)
    b_ua_R = add_bone("RIG_UpperArm_R", sh_R, elbow_R, b_sh_R, True)
    b_fa_R = add_bone("RIG_Forearm_R", elbow_R, grip_R, b_ua_R, True)
    b_ha_R = add_bone("RIG_Hand_R", grip_R, grip_R + w_y * 0.14, b_fa_R, True)
    add_bone("RIG_Weapon", grip_R, grip_R + w_y * 0.45, b_ha_R)
    b_sh_L = add_bone("RIG_Shoulder_L", (0.22, 0.0, 1.82), sh_L, b_chest)
    b_ua_L = add_bone("RIG_UpperArm_L", sh_L, elbow_L, b_sh_L, True)
    b_fa_L = add_bone("RIG_Forearm_L", elbow_L, grip_L, b_ua_L, True)
    b_ha_L = add_bone("RIG_Hand_L", grip_L, grip_L + w_y * 0.14, b_fa_L, True)
    add_bone("RIG_Weapon_L", grip_L, grip_L + Vector((0, -0.35, 0.04)), b_ha_L)
    b_th_R = add_bone("RIG_Thigh_R", hip_R, knee_R, b_pelvis)
    b_sn_R = add_bone("RIG_Shin_R", knee_R, ankle_R, b_th_R, True)
    add_bone("RIG_Foot_R", ankle_R, (ankle_R.x - 0.04, -0.22, 0.04), b_sn_R, True)
    b_th_L = add_bone("RIG_Thigh_L", hip_L, knee_L, b_pelvis)
    b_sn_L = add_bone("RIG_Shin_L", knee_L, ankle_L, b_th_L, True)
    add_bone("RIG_Foot_L", ankle_L, (ankle_L.x + 0.04, -0.22, 0.04), b_sn_L, True)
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
        elif wspec[0] == "SMOOTH_TABARD":
            _, z_top, z_bot = wspec
            vg_p, vg_t = obj.vertex_groups.new(name="RIG_Pelvis"), obj.vertex_groups.new(name="RIG_Tabard")
            for v in obj.data.vertices:
                t = max(0.0, min(1.0, (z_top - v.co.z) / max(0.01, z_top - z_bot)))
                w = t * t * (3.0 - 2.0 * t)
                vg_p.add([v.index], 1.0 - w, 'REPLACE')
                vg_t.add([v.index], w, 'REPLACE')
        elif wspec[0] == "SMOOTH_CABLE":
            _, p_start, p_end = wspec
            vg_c, vg_w = obj.vertex_groups.new(name="RIG_Chest"), obj.vertex_groups.new(name="RIG_Weapon")
            dv = p_end - p_start
            d2 = max(1e-5, dv.length_squared)
            for v in obj.data.vertices:
                t = max(0.0, min(1.0, (v.co - p_start).dot(dv) / d2))
                w = t * t * (3.0 - 2.0 * t)
                vg_c.add([v.index], 1.0 - w, 'REPLACE')
                vg_w.add([v.index], w, 'REPLACE')

    # 11. 11 Archetype-Tailored Skeletal Animations + Strict Naming Audit
    _author_marine_animations(arm_obj, anim_profile, sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, L_UPPER, L_FORE)
    _audit_naming(all_meshes, arm_obj, reg)

    if out_blend_path:
        os.makedirs(os.path.dirname(out_blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend_path)
    if out_glb_path:
        os.makedirs(os.path.dirname(out_glb_path), exist_ok=True)
        _export_glb(arm_obj, all_meshes, out_glb_path, total_tris)
    if qc_viewport_png:
        render_viewport_sheet(qc_viewport_png, target_z=1.18, radius=4.45, size=640)
    if qc_render_png:
        render_cycles_sheet(qc_render_png, target_z=1.18, radius=4.45, size=640, samples=22)
    if qc_anim_png:
        render_animation_contact_sheet(arm_obj, qc_anim_png, target_z=1.18, radius=4.65, size=480, samples=14)
    return all_meshes, arm_obj, total_tris


def _export_glb(arm_obj, all_meshes, out_glb_path, total_tris):
    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    for o in all_meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj
    rna_keys = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    desired = {
        "filepath": out_glb_path, "export_format": "GLB", "use_selection": True,
        "export_yup": True, "export_apply": False, "export_texcoords": True,
        "export_normals": True, "export_tangents": True, "export_materials": "EXPORT",
        "export_image_format": "AUTO", "export_animations": True, "export_nla_strips": True,
        "export_nla_strips_merged_animation_name": "", "export_optimize_animation_size": False,
        "export_skins": True, "export_influence_nb": 4,
    }
    bpy.ops.export_scene.gltf(**{k: v for k, v in desired.items() if k in rna_keys})
    sz_mb = os.path.getsize(out_glb_path) / (1024.0 * 1024.0)
    print(f"[EXPORTED] {out_glb_path} ({sz_mb:.2f} MB, {total_tris} tris, 11 clips)")


# ---------------------------------------------------------------------------
# Shared UV Pack, Cycles PBR Bake & Naming Audit (reused by blender_master_xenos.py!)
# ---------------------------------------------------------------------------

def _pack_shared_uv_atlas(meshes):
    for o in meshes:
        if len(o.data.uv_layers) == 0:
            o.data.uv_layers.new(name="UVMap")
        else:
            o.data.uv_layers[0].name = "UVMap"
        o.data.uv_layers.active_index = 0
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    sp_keys = set(bpy.ops.uv.smart_project.get_rna_type().properties.keys())
    bpy.ops.uv.smart_project(**{k: v for k, v in {"angle_limit": math.radians(66.0), "island_margin": 0.004, "correct_aspect": True, "scale_to_bounds": False}.items() if k in sp_keys})
    pk_keys = set(bpy.ops.uv.pack_islands.get_rna_type().properties.keys())
    bpy.ops.uv.pack_islands(**{k: v for k, v in {"margin": 0.004, "rotate": True, "scale": True}.items() if k in pk_keys})
    bpy.ops.object.mode_set(mode='OBJECT')
    print(f"[UV] Packed shared non-overlapping atlas across {len(meshes)} modular objects.")


def _wire_emit_hook(mat, val, strength=1.0):
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = strength
    if isinstance(val, (tuple, list)):
        em.inputs["Color"].default_value = tuple(val)
    elif isinstance(val, (int, float)):
        em.inputs["Color"].default_value = (float(val), float(val), float(val), 1.0)
    else:
        nt.links.new(val, em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return em


def _bake_atlas_pass(meshes, mats, reg, channel, img_name, res, colorspace, bake_type='EMIT'):
    img = bpy.data.images.new(img_name, width=res, height=res, alpha=False, float_buffer=False)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass
    temp_em, temp_tex, orig_links = [], [], {}
    for mat in mats:
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if out is not None and out.inputs["Surface"].is_linked:
            orig_links[mat.name] = out.inputs["Surface"].links[0].from_socket
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex
        temp_tex.append((nt, tex))
        if bake_type == 'EMIT':
            hk = reg.hooks.get(mat.name, {})
            if channel == "base_color":
                em = _wire_emit_hook(mat, hk.get("base_color", (0.5, 0.5, 0.5, 1.0)), 1.0)
            elif channel == "roughness":
                em = _wire_emit_hook(mat, hk.get("roughness", 0.50), 1.0)
            elif channel == "metallic":
                em = _wire_emit_hook(mat, hk.get("metallic", 0.0), 1.0)
            elif channel == "emission":
                es = float(hk.get("emission_strength", 0.0))
                em = _wire_emit_hook(mat, hk.get("emission", (0, 0, 0, 1)) if es > 0.01 else (0, 0, 0, 1), min(1.0, es / 2.6) if es > 0.01 else 1.0)
            temp_em.append((nt, em))
        elif bake_type == 'NORMAL' and bsdf is not None and out is not None:
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.context.scene.render.bake.margin = 4
    bpy.context.scene.render.bake.use_clear = True
    try:
        bpy.ops.object.bake(type=bake_type, margin=4, use_clear=True)
    except Exception as ex:
        print(f"[BAKE] GPU fallback to CPU on {channel}: {ex}")
        prev = bpy.context.scene.cycles.device
        bpy.context.scene.cycles.device = 'CPU'
        bpy.ops.object.bake(type=bake_type, margin=4, use_clear=True)
        bpy.context.scene.cycles.device = prev
    img.pack()
    for nt, em in temp_em:
        nt.nodes.remove(em)
    for nt, tex in temp_tex:
        nt.nodes.remove(tex)
    for mat in mats:
        if mat.name in orig_links:
            out = next((n for n in mat.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'), None)
            if out is not None:
                mat.node_tree.links.new(orig_links[mat.name], out.inputs["Surface"])
    print(f"  [BAKED] {img_name} ({res}x{res}, {channel})")
    return img


def _bake_shared_pbr_atlas(meshes, reg, unit_id, bake_res=1536):
    mats = list(reg.mats.values())
    prev_vt, prev_s = bpy.context.scene.view_settings.view_transform, bpy.context.scene.cycles.samples
    bpy.context.scene.view_settings.view_transform = 'Standard'
    bpy.context.scene.cycles.samples = 10
    img_alb = _bake_atlas_pass(meshes, mats, reg, "base_color", f"TEX_{unit_id}_Albedo", bake_res, 'sRGB', 'EMIT')
    img_rgh = _bake_atlas_pass(meshes, mats, reg, "roughness", f"TEX_{unit_id}_Roughness", bake_res, 'Non-Color', 'EMIT')
    img_met = _bake_atlas_pass(meshes, mats, reg, "metallic", f"TEX_{unit_id}_Metallic", bake_res, 'Non-Color', 'EMIT')
    img_emi = _bake_atlas_pass(meshes, mats, reg, "emission", f"TEX_{unit_id}_Emission", max(512, bake_res // 2), 'sRGB', 'EMIT')
    img_nrm = _bake_atlas_pass(meshes, mats, reg, "normal", f"TEX_{unit_id}_Normal", bake_res, 'Non-Color', 'NORMAL')
    bpy.context.scene.cycles.samples, bpy.context.scene.view_settings.view_transform = prev_s, prev_vt
    for mat in mats:
        es = float(reg.hooks.get(mat.name, {}).get("emission_strength", 0.0))
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

        def tnode(img, non_color=False):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = img
            try:
                img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
            except Exception:
                pass
            return t

        t_alb, t_rgh, t_met, t_nrm = tnode(img_alb, False), tnode(img_rgh, True), tnode(img_met, True), tnode(img_nrm, True)
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 1.0
        nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
        nt.links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])
        nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        if es > 0.01:
            t_emi = tnode(img_emi, False)
            em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
            if em_sock is not None:
                nt.links.new(t_emi.outputs["Color"], em_sock)
            _set_bsdf(bsdf, ["Emission Strength"], es)


def _audit_naming(meshes, arm_obj, reg):
    violations = []
    for o in list(meshes) + [arm_obj]:
        if not o.name.startswith(ALLOWED_PREFIXES):
            violations.append(f"Invalid prefix: {o.name}")
        for bad in DEFAULT_BAD_SUBSTRS:
            if bad.lower() in o.name.lower():
                violations.append(f"Default substring '{bad}' in {o.name}")
    for m in reg.mats.keys():
        if not m.startswith("MAT_"):
            violations.append(f"Material missing MAT_: {m}")
    for b in arm_obj.data.bones:
        if not b.name.startswith("RIG_"):
            violations.append(f"Bone missing RIG_: {b.name}")
    assert not violations, "Naming violations:\n  " + "\n  ".join(violations)
    print(f"[NAMING AUDIT] OK — 0 violations across {len(meshes)} meshes, {len(reg.mats)} materials, {len(arm_obj.data.bones)} RIG_ bones.")


# ---------------------------------------------------------------------------
# Archetype-Tailored 11-Clip Skeletal Animations
# ---------------------------------------------------------------------------

def _set_world_pose_rot(pb, world_rot_mat):
    m_rest = pb.bone.matrix_local.to_3x3()
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (m_rest.inverted() @ world_rot_mat @ m_rest).to_euler('XYZ')


def _set_world_pose_loc(pb, world_loc):
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(world_loc)


def _solve_arm_fk_ik(pb_ua, pb_fa, pb_ha, sh_w, tgt_w, l1, l2, pole_w, rest_ua, rest_fa, des_rot, par_rot):
    ew = solve_two_bone_ik(sh_w, tgt_w, l1, l2, pole_w)
    ua_r = align_quat(rest_ua, (ew - sh_w).normalized()).to_matrix()
    _set_world_pose_rot(pb_ua, par_rot.inverted() @ ua_r)
    fa_r = align_quat(rest_fa, (tgt_w - ew).normalized()).to_matrix()
    _set_world_pose_rot(pb_fa, ua_r.inverted() @ fa_r)
    _set_world_pose_rot(pb_ha, fa_r.inverted() @ des_rot)


def _author_marine_animations(arm_obj, anim_profile, sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, l_upper, l_fore):
    pbs = arm_obj.pose.bones
    rest_ua_R, rest_fa_R = (elbow_R - sh_R).normalized(), (grip_R - elbow_R).normalized()
    rest_ua_L, rest_fa_L = (elbow_L - sh_L).normalized(), (grip_L - elbow_L).normalized()
    grip_off_R = grip_R - Vector((0, 0, 1.50))
    two_h = anim_profile in ("two_handed_rifle", "heavy_gun")
    rxyz = lambda d: Euler([math.radians(a) for a in d], 'XYZ').to_matrix()

    def apply_pose(cfg):
        for pb in pbs:
            pb.rotation_mode = 'XYZ'
            pb.location = Vector((0, 0, 0))
            pb.rotation_euler = Euler((0, 0, 0), 'XYZ')
        pel_loc = Vector(cfg.get("pelvis_loc", (0, 0, 0)))
        pel_rot, spn_rot, chs_rot = rxyz(cfg.get("pelvis_rot", (0, 0, 0))), rxyz(cfg.get("spine_rot", (0, 0, 0))), rxyz(cfg.get("chest_rot", (0, 0, 0)))
        _set_world_pose_loc(pbs["RIG_Pelvis"], pel_loc)
        _set_world_pose_rot(pbs["RIG_Pelvis"], pel_rot)
        _set_world_pose_rot(pbs["RIG_Spine"], spn_rot)
        _set_world_pose_rot(pbs["RIG_Chest"], chs_rot)
        _set_world_pose_rot(pbs["RIG_Head"], rxyz(cfg.get("head_rot", (0, 0, 0))))
        _set_world_pose_rot(pbs["RIG_Tabard"], rxyz(cfg.get("tabard_rot", (0, 0, 0))))
        for ch in ("R", "L"):
            _set_world_pose_rot(pbs[f"RIG_Thigh_{ch}"], rxyz(cfg.get(f"thigh_{ch}", (0, 0, 0))))
            _set_world_pose_rot(pbs[f"RIG_Shin_{ch}"], rxyz(cfg.get(f"shin_{ch}", (0, 0, 0))))
            _set_world_pose_rot(pbs[f"RIG_Foot_{ch}"], rxyz(cfg.get(f"foot_{ch}", (0, 0, 0))))

        if two_h:
            w_ch = pel_rot @ spn_rot @ chs_rot
            piv = Vector((0, 0, 1.50)) + pel_loc
            ws, wt = Vector(cfg.get("wpn_shift", (0, 0, 0))), rxyz(cfg.get("wpn_rot", (0, 0, 0)))
            g_Rw = piv + w_ch @ (grip_off_R + ws)
            g_Lw = piv + w_ch @ (grip_off_R + ws + wt @ (grip_L - grip_R))
            _solve_arm_fk_ik(pbs["RIG_UpperArm_R"], pbs["RIG_Forearm_R"], pbs["RIG_Hand_R"],
                             piv + w_ch @ (sh_R - Vector((0, 0, 1.50))), g_Rw, l_upper, l_fore,
                             w_ch @ Vector((-0.90, 0.40, -0.55)), rest_ua_R, rest_fa_R, w_ch @ wt, w_ch)
            _solve_arm_fk_ik(pbs["RIG_UpperArm_L"], pbs["RIG_Forearm_L"], pbs["RIG_Hand_L"],
                             piv + w_ch @ (sh_L - Vector((0, 0, 1.50))), g_Lw, l_upper, l_fore,
                             w_ch @ Vector((0.72, -0.32, -0.68)), rest_ua_L, rest_fa_L, w_ch @ wt, w_ch)
        else:
            for ch in ("R", "L"):
                _set_world_pose_rot(pbs[f"RIG_UpperArm_{ch}"], rxyz(cfg.get(f"ua_{ch}", (0, 0, 0))))
                _set_world_pose_rot(pbs[f"RIG_Forearm_{ch}"], rxyz(cfg.get(f"fa_{ch}", (0, 0, 0))))
                _set_world_pose_rot(pbs[f"RIG_Hand_{ch}"], rxyz(cfg.get(f"ha_{ch}", (0, 0, 0))))

    def make_clip(name, kfs):
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        for frame, cfg in sorted(kfs.items()):
            apply_pose(cfg)
            for pb in pbs:
                pb.keyframe_insert(data_path="location", frame=frame)
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)
        tr = arm_obj.animation_data.nla_tracks.new()
        tr.name, tr.mute = name, False
        tr.strips.new(name, int(min(kfs.keys())), act).name = name
        arm_obj.animation_data.action = None

    aim_z = -16 if two_h else 0
    make_clip("Idle", {
        1:  {"pelvis_loc": (0, 0, 0.00), "chest_rot": (2, 0, aim_z), "head_rot": (-2, 0, -aim_z)},
        24: {"pelvis_loc": (0, 0, -0.028), "chest_rot": (4, 0, aim_z - 2), "head_rot": (-3, 0, -aim_z + 2), "wpn_shift": (0, 0, -0.014), "tabard_rot": (4, 0, 0)},
        48: {"pelvis_loc": (0, 0, 0.00), "chest_rot": (2, 0, aim_z), "head_rot": (-2, 0, -aim_z)},
    })
    make_clip("Walk", {
        1:  {"pelvis_loc": (0, 0, -0.045), "pelvis_rot": (3, 0, 5), "chest_rot": (4, 0, aim_z - 2), "head_rot": (-4, 0, -aim_z + 2),
             "thigh_R": (18, 0, 0), "shin_R": (-10, 0, 0), "foot_R": (-8, 0, 0), "thigh_L": (-16, 0, 0), "shin_L": (-18, 0, 0), "foot_L": (10, 0, 0),
             "ua_R": (-18, 0, 0), "ua_L": (18, 0, 0), "tabard_rot": (14, 0, 0)},
        9:  {"pelvis_loc": (0, 0, -0.01), "pelvis_rot": (2, 0, 0), "chest_rot": (3, 0, aim_z), "thigh_R": (0, 0, 0), "shin_R": (-4, 0, 0),
             "thigh_L": (6, 0, 0), "shin_L": (-28, 0, 0), "foot_L": (12, 0, 0), "tabard_rot": (8, 0, 0)},
        17: {"pelvis_loc": (0, 0, -0.045), "pelvis_rot": (3, 0, -5), "chest_rot": (4, 0, aim_z + 4), "head_rot": (-4, 0, -aim_z - 4),
             "thigh_R": (-16, 0, 0), "shin_R": (-18, 0, 0), "foot_R": (10, 0, 0), "thigh_L": (18, 0, 0), "shin_L": (-10, 0, 0), "foot_L": (-8, 0, 0),
             "ua_R": (18, 0, 0), "ua_L": (-18, 0, 0), "tabard_rot": (14, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.01), "pelvis_rot": (2, 0, 0), "chest_rot": (3, 0, aim_z), "thigh_R": (6, 0, 0), "shin_R": (-28, 0, 0), "foot_R": (12, 0, 0), "tabard_rot": (8, 0, 0)},
        33: {"pelvis_loc": (0, 0, -0.045), "pelvis_rot": (3, 0, 5), "chest_rot": (4, 0, aim_z - 2), "head_rot": (-4, 0, -aim_z + 2),
             "thigh_R": (18, 0, 0), "shin_R": (-10, 0, 0), "foot_R": (-8, 0, 0), "thigh_L": (-16, 0, 0), "shin_L": (-18, 0, 0), "foot_L": (10, 0, 0),
             "ua_R": (-18, 0, 0), "ua_L": (18, 0, 0), "tabard_rot": (14, 0, 0)},
    })
    make_clip("Run", {
        1:  {"pelvis_loc": (0, 0, -0.095), "pelvis_rot": (10, 0, 8), "spine_rot": (6, 0, 0), "chest_rot": (6, 0, aim_z - 6), "head_rot": (-14, 0, -aim_z + 6),
             "thigh_R": (28, 0, 0), "shin_R": (-16, 0, 0), "thigh_L": (-26, 0, 0), "shin_L": (-34, 0, 0),
             "ua_R": (-26, 0, 0), "ua_L": (26, 0, 0), "wpn_shift": (0, -0.03, 0.05), "tabard_rot": (26, 0, 0)},
        13: {"pelvis_loc": (0, 0, -0.095), "pelvis_rot": (10, 0, -8), "spine_rot": (6, 0, 0), "chest_rot": (6, 0, aim_z + 4), "head_rot": (-14, 0, -aim_z - 4),
             "thigh_R": (-26, 0, 0), "shin_R": (-34, 0, 0), "thigh_L": (28, 0, 0), "shin_L": (-16, 0, 0),
             "ua_R": (26, 0, 0), "ua_L": (-26, 0, 0), "wpn_shift": (0, -0.03, 0.05), "tabard_rot": (26, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.095), "pelvis_rot": (10, 0, 8), "spine_rot": (6, 0, 0), "chest_rot": (6, 0, aim_z - 6), "head_rot": (-14, 0, -aim_z + 6),
             "thigh_R": (28, 0, 0), "shin_R": (-16, 0, 0), "thigh_L": (-26, 0, 0), "shin_L": (-34, 0, 0),
             "ua_R": (-26, 0, 0), "ua_L": (26, 0, 0), "wpn_shift": (0, -0.03, 0.05), "tabard_rot": (26, 0, 0)},
    })
    make_clip("Aim", {
        1:  {"pelvis_loc": (0, 0, -0.06), "pelvis_rot": (4, 0, -10 if two_h else 0), "spine_rot": (3, 0, -8 if two_h else 0), "chest_rot": (2, 0, -16 if two_h else 0),
             "head_rot": (-2, 0, 32 if two_h else 0), "wpn_shift": (0.02, -0.04, 0.14),
             "ua_L": (-36, 0, 0) if anim_profile in ("sword_and_gun", "pistol_medic") else (0, 0, 0), "ua_R": (-22, 0, 0) if not two_h else (0, 0, 0)},
        24: {"pelvis_loc": (0, 0, -0.068), "pelvis_rot": (4, 0, -10 if two_h else 0), "spine_rot": (3, 0, -8 if two_h else 0), "chest_rot": (2.5, 0, -16 if two_h else 0),
             "head_rot": (-2, 0, 32 if two_h else 0), "wpn_shift": (0.02, -0.04, 0.13),
             "ua_L": (-38, 0, 0) if anim_profile in ("sword_and_gun", "pistol_medic") else (0, 0, 0), "ua_R": (-22, 0, 0) if not two_h else (0, 0, 0)},
    })
    make_clip("Shoot", {
        1:  {"pelvis_loc": (0, 0, -0.06), "pelvis_rot": (4, 0, -10 if two_h else 0), "chest_rot": (2, 0, -16 if two_h else 0), "head_rot": (-2, 0, 32 if two_h else 0), "wpn_shift": (0.02, -0.04, 0.14),
             "ua_L": (-36, 0, 0) if not two_h else (0, 0, 0)},
        5:  {"pelvis_loc": (0, 0.03, -0.07), "spine_rot": (-4, 0, -8 if two_h else 0), "chest_rot": (-9, 0, -16 if two_h else 0), "head_rot": (6, 0, 32 if two_h else 0),
             "wpn_shift": (0.02, 0.09, 0.16), "wpn_rot": (-14, 0, 0), "ua_L": (-54, 0, 0) if not two_h else (0, 0, 0), "tabard_rot": (-8, 0, 0)},
        18: {"pelvis_loc": (0, 0, -0.06), "pelvis_rot": (4, 0, -10 if two_h else 0), "chest_rot": (2, 0, -16 if two_h else 0), "head_rot": (-2, 0, 32 if two_h else 0), "wpn_shift": (0.02, -0.04, 0.14),
             "ua_L": (-36, 0, 0) if not two_h else (0, 0, 0)},
    })
    make_clip("Melee", {
        1:  {"pelvis_loc": (0, 0, -0.03), "chest_rot": (4, 0, aim_z)},
        7:  {"pelvis_loc": (0, 0.04, -0.08), "pelvis_rot": (6, 0, -22), "chest_rot": (6, 0, -28), "head_rot": (-8, 0, 30),
             "wpn_shift": (-0.05, 0.04, 0.14), "wpn_rot": (-10, 0, -10), "ua_R": (-78, -22, 16), "ua_L": (-32, 16, 0)},
        12: {"pelvis_loc": (0, -0.14, -0.11), "pelvis_rot": (16, 0, -6), "spine_rot": (10, 0, -6), "chest_rot": (14, 0, -10), "head_rot": (-18, 0, 12),
             "wpn_shift": (0.04, -0.10, 0.10), "wpn_rot": (22, 0, 12), "ua_R": (38, 12, -18), "ua_L": (30, -12, 12),
             "thigh_R": (24, 0, 0), "shin_R": (-22, 0, 0), "thigh_L": (-20, 0, 0), "tabard_rot": (24, 0, 0)},
        22: {"pelvis_loc": (0, 0, -0.03), "chest_rot": (4, 0, aim_z)},
    })
    make_clip("Cast", {
        1:  {"pelvis_loc": (0, 0, 0.0), "chest_rot": (2, 0, aim_z)},
        10: {"pelvis_loc": (0, 0, 0.03), "spine_rot": (-6, 0, 0), "chest_rot": (-8, 0, -10), "head_rot": (-12, 0, 10),
             "wpn_shift": (0, -0.04, 0.22), "wpn_rot": (-18, 0, 0), "ua_R": (-58, 0, 10), "ua_L": (-64, 0, -14), "tabard_rot": (-10, 0, 0)},
        22: {"pelvis_loc": (0, 0, 0.0), "chest_rot": (2, 0, aim_z)},
    })
    make_clip("Hit", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        5:  {"pelvis_loc": (0, 0.08, -0.09), "pelvis_rot": (-10, 8, -12), "spine_rot": (-12, 6, 0), "chest_rot": (-16, 10, 12),
             "head_rot": (18, 0, -16), "wpn_shift": (0, 0.04, -0.06), "wpn_rot": (-14, 0, 0), "ua_R": (22, 0, 0), "ua_L": (22, 0, 0), "tabard_rot": (-18, 0, 0)},
        20: {"pelvis_loc": (0, 0, 0.0)},
    })
    make_clip("Stun", {
        1:  {"pelvis_loc": (0, 0, -0.34), "pelvis_rot": (24, 0, 0), "spine_rot": (16, 0, 0), "chest_rot": (18, 0, -6),
             "head_rot": (24, 0, 0), "thigh_R": (64, 0, 0), "shin_R": (-72, 0, 0), "thigh_L": (-26, 0, 0), "shin_L": (-88, 0, 0), "tabard_rot": (22, 0, 0)},
        20: {"pelvis_loc": (0, 0, -0.37), "pelvis_rot": (28, 0, 0), "spine_rot": (18, 0, 0), "chest_rot": (22, 0, -4),
             "head_rot": (28, 0, 6), "thigh_R": (66, 0, 0), "shin_R": (-74, 0, 0), "thigh_L": (-26, 0, 0), "shin_L": (-88, 0, 0), "tabard_rot": (24, 0, 0)},
        40: {"pelvis_loc": (0, 0, -0.34), "pelvis_rot": (24, 0, 0), "spine_rot": (16, 0, 0), "chest_rot": (18, 0, -6),
             "head_rot": (24, 0, 0), "thigh_R": (64, 0, 0), "shin_R": (-72, 0, 0), "thigh_L": (-26, 0, 0), "shin_L": (-88, 0, 0), "tabard_rot": (22, 0, 0)},
    })
    make_clip("Execute", {
        1:  {"pelvis_loc": (0, 0, -0.04)},
        8:  {"pelvis_loc": (0, 0.06, 0.16), "pelvis_rot": (-10, 0, -16), "chest_rot": (-18, 0, -24),
             "wpn_shift": (0, -0.04, 0.24), "wpn_rot": (-32, 0, 0), "ua_R": (-110, 0, 12), "ua_L": (-95, 0, -12)},
        16: {"pelvis_loc": (0, -0.16, -0.22), "pelvis_rot": (24, 0, 14), "spine_rot": (14, 0, 0), "chest_rot": (20, 0, 18),
             "wpn_shift": (0, -0.08, -0.04), "wpn_rot": (26, 0, 10), "ua_R": (46, 0, -12), "ua_L": (40, 0, 12),
             "thigh_R": (46, 0, 0), "shin_R": (-52, 0, 0), "thigh_L": (-28, 0, 0), "shin_L": (-46, 0, 0), "tabard_rot": (28, 0, 0)},
        28: {"pelvis_loc": (0, 0, -0.04)},
    })
    make_clip("Death", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        8:  {"pelvis_loc": (0, 0.06, -0.24), "pelvis_rot": (-18, 6, 0), "spine_rot": (-14, 0, 0), "chest_rot": (-18, 0, 0), "thigh_R": (28, 0, 0), "shin_R": (-54, 0, 0), "thigh_L": (20, 0, 0), "shin_L": (-48, 0, 0)},
        22: {"pelvis_loc": (0, 0.34, -0.92), "pelvis_rot": (-82, 0, 8), "head_rot": (10, 0, -18), "thigh_R": (10, 0, -8), "shin_R": (-16, 0, 0), "thigh_L": (6, 0, 10), "tabard_rot": (-12, 0, 0)},
        30: {"pelvis_loc": (0, 0.36, -0.94), "pelvis_rot": (-86, 0, 8), "head_rot": (12, 0, -20), "thigh_R": (8, 0, -8), "shin_R": (-12, 0, 0), "thigh_L": (4, 0, 10), "tabard_rot": (-10, 0, 0)},
    })
    bpy.context.scene.frame_set(1)
    print(f"[ANIMATIONS] Authored 11 clips ({anim_profile}, {len(arm_obj.data.bones)} RIG_ bones).")


# ---------------------------------------------------------------------------
# QC Renderers (reused by blender_master_xenos.py!)
# ---------------------------------------------------------------------------

def _ensure_studio_rig(target_z=1.18, radius=4.45):
    scene = bpy.context.scene
    if scene.world is None:
        w = bpy.data.worlds.new("StudioWorld")
        scene.world = w
        w.use_nodes = True
        bg = w.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs["Color"].default_value = (0.048, 0.052, 0.060, 1.0)
            bg.inputs["Strength"].default_value = 1.0
    if bpy.data.objects.get("QC_Pedestal") is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.22, depth=0.14, location=(0, 0, -0.07))
        ped = bpy.context.active_object
        ped.name = "QC_Pedestal"
        pm = bpy.data.materials.new("QC_PedestalMat")
        pm.use_nodes = True
        pb = pm.node_tree.nodes.get("Principled BSDF")
        pb.inputs["Base Color"].default_value = (0.12, 0.125, 0.135, 1.0)
        pb.inputs["Roughness"].default_value = 0.65
        ped.data.materials.append(pm)

    def area(name, loc, energy, color, sz):
        if bpy.data.objects.get(name) is not None:
            return
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy, ld.color, ld.size = energy, color, sz
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0, 0, target_z)) - Vector(loc)).normalized().to_track_quat('-Z', 'Y').to_euler()

    area("QC_KeyLight", (-3.2, -3.8, 3.8), 350.0, (1.0, 0.92, 0.80), 2.5)
    area("QC_FillLight", (4.0, -2.6, 2.2), 145.0, (0.68, 0.82, 1.0), 3.0)
    area("QC_RimLight", (1.2, 4.4, 3.6), 360.0, (1.0, 0.82, 0.56), 2.2)
    cam = bpy.data.objects.get("QC_Cam")
    if cam is None:
        cd = bpy.data.cameras.new("QC_Cam")
        cd.lens = 50.0
        cam = bpy.data.objects.new("QC_Cam", cd)
        scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def _stitch_grid(quads, cols, rows, size, border_rgb, out_png_path):
    row_imgs = [np.concatenate(quads[r * cols:(r + 1) * cols], axis=1) for r in range(rows - 1, -1, -1)]
    grid = np.concatenate(row_imgs, axis=0)
    bcol = np.array([border_rgb[0], border_rgb[1], border_rgb[2], 1.0], dtype=np.float32)
    for c in range(1, cols):
        grid[:, c * size - 2:c * size + 2, :] = bcol
    for r in range(1, rows):
        grid[r * size - 2:r * size + 2, :, :] = bcol
    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    out_img = bpy.data.images.new("QC_Sheet", width=cols * size, height=rows * size, alpha=False)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = out_png_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)


def render_viewport_sheet(out_png_path, target_z=1.18, radius=4.45, size=640):
    scene = bpy.context.scene
    pe, pv, px = scene.render.engine, scene.view_settings.view_transform, scene.view_settings.exposure
    scene.render.resolution_x, scene.render.resolution_y, scene.render.image_settings.file_format = size, size, 'PNG'
    cam, tgt = _ensure_studio_rig(target_z, radius), Vector((0, 0, target_z))
    tmp_dir = tempfile.mkdtemp(prefix="da_vp_")
    try:
        scene.render.engine = 'BLENDER_WORKBENCH'
        scene.display.shading.light, scene.display.shading.color_type = 'STUDIO', 'MATERIAL'
        scene.display.shading.show_backface_culling = True
        scene.display.shading.show_cavity, scene.display.shading.cavity_type = True, 'BOTH'
        scene.display.shading.cavity_ridge_factor, scene.display.shading.cavity_valley_factor = 1.8, 1.5
        scene.view_settings.view_transform, scene.view_settings.exposure = 'Standard', 0.0
    except Exception:
        scene.render.engine = 'CYCLES'
    quads = []
    for idx, ang_d in enumerate((0.0, -38.0, -90.0, 180.0)):
        ang = math.radians(ang_d)
        cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, target_z + (0.42 if idx != 2 else 0.22)))
        cam.rotation_euler = (tgt - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(tmp_dir, f"vp{idx}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp)
        quads.append(np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4)))
        bpy.data.images.remove(img)
    scene.render.engine, scene.view_settings.view_transform, scene.view_settings.exposure = pe, pv, px
    _stitch_grid(quads, 2, 2, size, (0.62, 0.72, 0.80), out_png_path)
    print(f"[TURNTABLE] Saved viewport sheet: {out_png_path}")


def render_cycles_sheet(out_png_path, target_z=1.18, radius=4.45, size=640, samples=22):
    scene = bpy.context.scene
    scene.render.engine, scene.render.resolution_x, scene.render.resolution_y = 'CYCLES', size, size
    scene.render.image_settings.file_format, scene.cycles.samples = 'PNG', samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.50
    cam, tgt = _ensure_studio_rig(target_z, radius), Vector((0, 0, target_z))
    tmp_dir, quads = tempfile.mkdtemp(prefix="da_cy_"), []
    for idx, ang_d in enumerate((0.0, -38.0, -90.0, 180.0)):
        ang = math.radians(ang_d)
        cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, target_z + (0.42 if idx != 2 else 0.22)))
        cam.rotation_euler = (tgt - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
        fp = os.path.join(tmp_dir, f"cy{idx}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp)
        quads.append(np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4)))
        bpy.data.images.remove(img)
    _stitch_grid(quads, 2, 2, size, (0.76, 0.60, 0.28), out_png_path)
    print(f"[TURNTABLE] Saved Cycles 2x2 sheet: {out_png_path}")


def render_animation_contact_sheet(arm_obj, out_png_path, target_z=1.18, radius=4.65, size=480, samples=14):
    scene = bpy.context.scene
    scene.render.engine, scene.render.resolution_x, scene.render.resolution_y = 'CYCLES', size, size
    scene.render.image_settings.file_format, scene.cycles.samples = 'PNG', samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.50
    cam, tgt = _ensure_studio_rig(target_z, radius), Vector((0, 0, target_z))
    ang = math.radians(-38.0)
    cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, target_z + 0.48))
    cam.rotation_euler = (tgt - cam.location).normalized().to_track_quat('-Z', 'Y').to_euler()
    saved_mute = {tr.name: tr.mute for tr in arm_obj.animation_data.nla_tracks}
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = True
    tmp_dir, quads = tempfile.mkdtemp(prefix="da_an_"), []
    for idx, (act_name, frame) in enumerate((("Idle", 1), ("Walk", 1), ("Run", 1), ("Aim", 1),
                                             ("Shoot", 5), ("Melee", 12), ("Hit", 5), ("Death", 22))):
        arm_obj.animation_data.action = bpy.data.actions.get(act_name)
        scene.frame_set(frame)
        fp = os.path.join(tmp_dir, f"an{idx}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(fp)
        quads.append(np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4)))
        bpy.data.images.remove(img)
    arm_obj.animation_data.action = None
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    scene.frame_set(1)
    _stitch_grid(quads, 4, 2, size, (0.28, 0.78, 0.92), out_png_path)
    print(f"[ACTION_STRIP] Saved 4x2 animation contact sheet: {out_png_path}")
