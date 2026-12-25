"""
Reusable high-craft Warhammer 40,000 sculpting, procedural grimdark PBR shading,
Cycles RTX 2048x2048 baking (metallic-safe!), Armature rigging, NLA animation,
and 4-angle Cycles Studio Turntable rendering library for Blender 4.x / 5.x.

All characters face -Y in Blender (+Z up) so glTF export (export_yup=True)
maps front -> +Z and up -> +Y in Godot 4.4.1.
"""

import math
import os
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler


# ---------------------------------------------------------------------------
# Compatibility & Cycles RTX Setup
# ---------------------------------------------------------------------------

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24


def ensure_collection(name="Unit"):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def setup_cycles(samples=32, device_pref="CUDA"):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False

    # Try GPU (CUDA -> OPTIX -> CPU) cleanly
    configured = False
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.refresh_devices()
        for dev_type in ([device_pref, "CUDA", "OPTIX"]):
            matches = [d for d in prefs.devices if d.type == dev_type]
            if matches:
                prefs.compute_device_type = dev_type
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = 'GPU'
                print(f"[CYCLES] Using GPU backend: {dev_type} ({matches[0].name})")
                configured = True
                break
    except Exception as ex:
        print(f"[CYCLES] GPU setup warning: {ex}")

    if not configured:
        scene.cycles.device = 'CPU'
        print("[CYCLES] Falling back to CPU")


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return bsdf.inputs[n]
    return None


def set_smooth(obj, smooth=True):
    mesh = obj.data
    if isinstance(mesh, bpy.types.Mesh) and len(mesh.polygons) > 0:
        mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
        mesh.update()


def apply_all_modifiers(obj):
    if not obj.modifiers:
        return
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Procedural Grimdark PBR Material Library (Baked via Cycles EMIT/NORMAL!)
# ---------------------------------------------------------------------------

class MaterialHooks:
    """Tracks explicit socket/constant hooks for metallic-safe Cycles baking."""
    def __init__(self):
        self.hooks = {}  # mat.name -> dict

    def register(self, mat, base_color, roughness, metallic, emission=(0.0, 0.0, 0.0, 1.0), emission_strength=0.0):
        self.hooks[mat.name] = {
            "base_color": base_color,
            "roughness": roughness,
            "metallic": metallic,
            "emission": emission,
            "emission_strength": emission_strength,
        }


def _mix_rgba(nt, fac, col_a, col_b, blend_type='MIX', loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'RGBA'
    n.blend_type = blend_type
    n.clamp_factor = True
    n.clamp_result = True
    n.location = loc
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    if isinstance(col_a, (tuple, list)):
        n.inputs[6].default_value = tuple(col_a)
    else:
        nt.links.new(col_a, n.inputs[6])
    if isinstance(col_b, (tuple, list)):
        n.inputs[7].default_value = tuple(col_b)
    else:
        nt.links.new(col_b, n.inputs[7])
    return n.outputs[2]


def _mix_float(nt, fac, val_a, val_b, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeMix")
    n.data_type = 'FLOAT'
    n.clamp_factor = True
    n.clamp_result = True
    n.location = loc
    if isinstance(fac, (int, float)):
        n.inputs[0].default_value = float(fac)
    else:
        nt.links.new(fac, n.inputs[0])
    if isinstance(val_a, (int, float)):
        n.inputs[2].default_value = float(val_a)
    else:
        nt.links.new(val_a, n.inputs[2])
    if isinstance(val_b, (int, float)):
        n.inputs[3].default_value = float(val_b)
    else:
        nt.links.new(val_b, n.inputs[3])
    return n.outputs[0]


def _ramp(nt, inp_socket, stops, loc=(0, 0)):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.location = loc
    elems = r.color_ramp.elements
    while len(elems) > 1:
        elems.remove(elems[-1])
    elems[0].position = stops[0][0]
    elems[0].color = (stops[0][1], stops[0][1], stops[0][1], 1.0)
    for pos, val in stops[1:]:
        e = elems.new(pos)
        e.color = (val, val, val, 1.0)
    nt.links.new(inp_socket, r.inputs["Fac"])
    return r.outputs["Color"]


def _noise(nt, scale, detail=8.0, roughness=0.62, coord_sock=None, loc=(0, 0)):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.location = loc
    if hasattr(n, "noise_type"):
        n.noise_type = 'FBM'
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = roughness
    if coord_sock is not None:
        nt.links.new(coord_sock, n.inputs["Vector"])
    return n.outputs["Fac"]


def _new_base_tree(name):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (760, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (440, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-960, 0)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-960, -260)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-680, 260)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.28
    return mat, nt, bsdf, out, tc.outputs["Object"], geom, ao.outputs["AO"]


def _make_bump(nt, height_sock, strength=0.22, dist=0.015, prev_normal=None, loc=(180, -280)):
    b = nt.nodes.new("ShaderNodeBump")
    b.location = loc
    b.invert = (strength < 0.0)
    b.inputs["Strength"].default_value = min(1.0, abs(strength))
    b.inputs["Distance"].default_value = dist
    nt.links.new(height_sock, b.inputs["Height"])
    if prev_normal is not None:
        nt.links.new(prev_normal, b.inputs["Normal"])
    return b.outputs["Normal"]


def make_procedural_ceramite(hooks, name, base_col, grime_col, wear_col,
                             rough_base=0.58, metallic=0.08, chip_scale=18.0):
    """Hand-painted Deathwing/Dark Angels ceramite with AO wash, edge chips & micro-scratches."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)

    # Multi-scale mottled paint variation + fine grain
    n_macro = _noise(nt, 6.5, detail=6.0, roughness=0.58, coord_sock=obj_co, loc=(-700, 40))
    n_micro = _noise(nt, 48.0, detail=9.0, roughness=0.72, coord_sock=obj_co, loc=(-700, -140))
    n_scratches = _noise(nt, chip_scale, detail=10.0, roughness=0.80, coord_sock=obj_co, loc=(-700, -340))

    # Voronoi gouges / bullet pockmarks (subtle!)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-700, -520)
    vor.inputs["Scale"].default_value = 14.0
    nt.links.new(obj_co, vor.inputs["Vector"])
    gouge_mask = _ramp(nt, vor.outputs["Distance"], [(0.0, 1.0), (0.09, 0.0)], loc=(-460, -520))

    # Mottled base color
    col_var = _mix_rgba(nt, _ramp(nt, n_macro, [(0.25, 0.0), (0.78, 0.55)], (-460, 40)),
                        base_col, grime_col, loc=(-200, 120))
    # Deep sepia-umber raytraced crevice AO wash
    ao_fac = _ramp(nt, ao_sock, [(0.15, 0.90), (0.78, 0.0)], (-460, 280))
    col_ao = _mix_rgba(nt, ao_fac, col_var, grime_col, loc=(0, 180))

    # World-Z lower leg dirt/ash weathering
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-700, 440)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    low_dirt = _ramp(nt, sep.outputs["Z"], [(0.02, 0.52), (0.65, 0.0)], (-460, 440))
    col_dirt = _mix_rgba(nt, low_dirt, col_ao, grime_col, loc=(120, 220))

    # Pointiness chipped highlights along beveled corners & edges!
    edge_mask = _ramp(nt, geom.outputs["Pointiness"], [(0.525, 0.0), (0.575, 0.85)], (-460, -240))
    chip_fac = _mix_float(nt, _ramp(nt, n_scratches, [(0.35, 0.25), (0.75, 1.0)], (-460, -370)),
                          0.0, edge_mask, loc=(-220, -240))
    col_final = _mix_rgba(nt, chip_fac, col_dirt, wear_col, loc=(240, 180))

    # Gouge dark pits
    col_final = _mix_rgba(nt, gouge_mask, col_final, (grime_col[0] * 0.45, grime_col[1] * 0.45, grime_col[2] * 0.45, 1.0), loc=(320, 180))

    # Roughness variation (chipped edges slightly smoother, grime slightly rougher)
    rough_var = _mix_float(nt, n_micro, rough_base - 0.12, rough_base + 0.16, loc=(-120, -40))
    rough_final = _mix_float(nt, ao_fac, rough_var, min(0.95, rough_base + 0.22), loc=(120, -40))
    # Metallic slight bump on exposed chips
    met_final = _mix_float(nt, chip_fac, metallic, max(metallic, 0.35), loc=(120, -140))

    n_bump1 = _make_bump(nt, n_micro, strength=0.14, dist=0.008, loc=(80, -320))
    n_bump2 = _make_bump(nt, gouge_mask, strength=-0.38, dist=0.018, prev_normal=n_bump1, loc=(240, -320))

    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    nt.links.new(met_final, bsdf.inputs["Metallic"])
    nt.links.new(n_bump2, bsdf.inputs["Normal"])
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.42)

    hooks.register(mat, col_final, rough_final, met_final)
    return mat


def make_procedural_gold(hooks, name, base_col=(0.76, 0.56, 0.22, 1.0),
                         tarnish_col=(0.24, 0.16, 0.06, 1.0), rough_base=0.34):
    """Burnished antique brass/gold with dark bronze AO recesses & bright brushed edges."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    n_brush = _noise(nt, 38.0, detail=8.0, roughness=0.65, coord_sock=obj_co, loc=(-700, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.15, 0.88), (0.76, 0.0)], (-460, 220))
    col_ao = _mix_rgba(nt, ao_fac, base_col, tarnish_col, loc=(-120, 140))
    edge_hi = _ramp(nt, geom.outputs["Pointiness"], [(0.525, 0.0), (0.58, 0.65)], (-460, -160))
    col_final = _mix_rgba(nt, edge_hi, col_ao, (min(1.0, base_col[0] * 1.25), min(1.0, base_col[1] * 1.22), min(1.0, base_col[2] * 1.18), 1.0), loc=(160, 140))
    rough_final = _mix_float(nt, ao_fac, _mix_float(nt, n_brush, rough_base - 0.08, rough_base + 0.12, (-220, -60)), 0.62, (80, -60))
    bump = _make_bump(nt, n_brush, strength=0.10, dist=0.006)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.86)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.86)
    return mat


def make_procedural_steel(hooks, name, base_col=(0.24, 0.25, 0.27, 1.0),
                          dark_col=(0.08, 0.08, 0.09, 1.0), rough_base=0.44):
    """Weathered gunmetal iron / ribbed undersuit cabling with silver edge wear."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    n_grain = _noise(nt, 34.0, detail=8.0, roughness=0.72, coord_sock=obj_co, loc=(-700, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.15, 0.90), (0.78, 0.0)], (-460, 220))
    col_ao = _mix_rgba(nt, ao_fac, base_col, dark_col, loc=(-120, 140))
    edge_hi = _ramp(nt, geom.outputs["Pointiness"], [(0.528, 0.0), (0.585, 0.72)], (-460, -160))
    col_final = _mix_rgba(nt, edge_hi, col_ao, (0.58, 0.60, 0.63, 1.0), loc=(160, 140))
    rough_final = _mix_float(nt, ao_fac, _mix_float(nt, n_grain, rough_base - 0.12, rough_base + 0.14, (-220, -60)), 0.72, (80, -60))
    bump = _make_bump(nt, n_grain, strength=0.14, dist=0.007)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.80)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.80)
    return mat


def make_procedural_cloth(hooks, name, base_col=(0.08, 0.22, 0.13, 1.0),
                          fold_dark=(0.025, 0.07, 0.04, 1.0), hem_grime=(0.14, 0.11, 0.08, 1.0)):
    """Matte woven monastic wool/linen with deep raytraced fold AO & dirty weathered hem."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    n_weave = _noise(nt, 68.0, detail=9.0, roughness=0.78, coord_sock=obj_co, loc=(-700, 0))
    n_dirt = _noise(nt, 8.0, detail=5.0, roughness=0.60, coord_sock=obj_co, loc=(-700, -180))
    ao_fac = _ramp(nt, ao_sock, [(0.15, 0.94), (0.82, 0.0)], (-460, 240))
    col_ao = _mix_rgba(nt, ao_fac, base_col, fold_dark, loc=(-120, 140))

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-700, 420)
    nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
    hem_z = _ramp(nt, sep.outputs["Z"], [(0.05, 0.65), (0.58, 0.0)], (-460, 420))
    hem_fac = _mix_float(nt, _ramp(nt, n_dirt, [(0.2, 0.35), (0.8, 1.0)], (-460, -180)), 0.0, hem_z, (-200, 260))
    col_final = _mix_rgba(nt, hem_fac, col_ao, hem_grime, loc=(160, 140))

    rough_final = _mix_float(nt, n_weave, 0.86, 0.96, loc=(80, -60))
    bump = _make_bump(nt, n_weave, strength=0.22, dist=0.008)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.0)
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.18)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.0)
    return mat


def make_procedural_leather(hooks, name, base_col=(0.24, 0.13, 0.07, 1.0),
                            dark_col=(0.08, 0.04, 0.02, 1.0)):
    mat, nt, bsdf, _, obj_co, _, ao_sock = _new_base_tree(name)
    n_pebble = _noise(nt, 52.0, detail=8.0, roughness=0.72, coord_sock=obj_co, loc=(-700, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.15, 0.88), (0.78, 0.0)], (-460, 220))
    col_final = _mix_rgba(nt, ao_fac, base_col, dark_col, loc=(0, 140))
    rough_final = _mix_float(nt, n_pebble, 0.56, 0.78, loc=(0, -60))
    bump = _make_bump(nt, n_pebble, strength=0.18, dist=0.006)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.0)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.0)
    return mat


def make_procedural_emissive(hooks, name, core_col=(1.0, 0.78, 0.24, 1.0),
                             vein_col=(1.0, 0.96, 0.65, 1.0), strength=2.0):
    """Calibrated energy blade / eye optic material (avoids white bloom blowout!)."""
    mat, nt, bsdf, _, obj_co, _, _ = _new_base_tree(name)
    n_arc = _noise(nt, 14.0, detail=9.0, roughness=0.68, coord_sock=obj_co, loc=(-700, 0))
    arc_fac = _ramp(nt, n_arc, [(0.38, 0.0), (0.64, 1.0)], (-460, 0))
    col_final = _mix_rgba(nt, arc_fac, core_col, vein_col, loc=(-120, 80))
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    set_bsdf_input(bsdf, ["Roughness"], 0.22)
    set_bsdf_input(bsdf, ["Metallic"], 0.15)
    em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_sock is not None:
        nt.links.new(col_final, em_sock)
    set_bsdf_input(bsdf, ["Emission Strength"], float(strength))
    hooks.register(mat, col_final, 0.22, 0.15, emission=col_final, emission_strength=strength)
    return mat


def make_procedural_chitin(hooks, name, base_col=(0.055, 0.042, 0.115, 1.0),
                           dark_col=(0.014, 0.010, 0.032, 1.0),
                           edge_col=(0.18, 0.14, 0.28, 1.0), rough_base=0.38):
    """Satin armored Tyranid chitin carapace with AO wash, pale-violet edge highlights & ridge bump."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    n_ridge = _noise(nt, 22.0, detail=9.0, roughness=0.68, coord_sock=obj_co, loc=(-700, 20))
    n_pock = _noise(nt, 56.0, detail=8.0, roughness=0.72, coord_sock=obj_co, loc=(-700, -160))
    ao_fac = _ramp(nt, ao_sock, [(0.14, 0.92), (0.78, 0.0)], (-460, 240))
    col_var = _mix_rgba(nt, _ramp(nt, n_ridge, [(0.25, 0.0), (0.78, 0.55)], (-460, 20)),
                        base_col, dark_col, loc=(-180, 140))
    col_ao = _mix_rgba(nt, ao_fac, col_var, dark_col, loc=(0, 160))
    edge_hi = _ramp(nt, geom.outputs["Pointiness"], [(0.525, 0.0), (0.580, 0.78)], (-460, -240))
    col_final = _mix_rgba(nt, edge_hi, col_ao, edge_col, loc=(220, 160))
    rough_final = _mix_float(nt, ao_fac, _mix_float(nt, n_pock, rough_base - 0.10, rough_base + 0.14, (-160, -40)), 0.72, (120, -40))
    bump = _make_bump(nt, n_ridge, strength=0.22, dist=0.012)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.06)
    set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], 0.34)
    set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], 0.30)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.06)
    return mat


def make_procedural_flesh(hooks, name, base_col=(0.145, 0.068, 0.115, 1.0),
                          crease_col=(0.032, 0.012, 0.028, 1.0), rough_base=0.72):
    """Sinewy organic alien muscle with striated bump & deep violet-crimson crease AO."""
    mat, nt, bsdf, _, obj_co, _, ao_sock = _new_base_tree(name)
    # Stretched noise for muscle fiber striations
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.location = (-840, 0)
    mapping.inputs["Scale"].default_value = (1.8, 1.8, 6.2)
    nt.links.new(obj_co, mapping.inputs["Vector"])
    n_fib = _noise(nt, 14.0, detail=9.0, roughness=0.72, coord_sock=mapping.outputs["Vector"], loc=(-640, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.16, 0.94), (0.82, 0.0)], (-460, 240))
    col_var = _mix_rgba(nt, _ramp(nt, n_fib, [(0.22, 0.0), (0.78, 0.58)], (-420, 0)),
                        base_col, crease_col, loc=(-140, 140))
    col_final = _mix_rgba(nt, ao_fac, col_var, crease_col, loc=(120, 160))
    rough_final = _mix_float(nt, ao_fac, _mix_float(nt, n_fib, rough_base - 0.12, rough_base + 0.12, (-120, -60)), 0.88, (120, -60))
    bump = _make_bump(nt, n_fib, strength=0.26, dist=0.014)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.0)
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.34)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.0)
    return mat


def make_procedural_blood_claw(hooks, name, bone_col=(0.44, 0.33, 0.21, 1.0),
                               blood_col=(0.24, 0.015, 0.012, 1.0)):
    """Aged horn/ivory talon stained with glossy dark crimson blood toward tips & edges."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    n_splat = _noise(nt, 12.0, detail=8.0, roughness=0.70, coord_sock=obj_co, loc=(-700, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.14, 0.85), (0.72, 0.0)], (-460, 220))
    blood_mask = _ramp(nt, n_splat, [(0.36, 0.0), (0.64, 0.88)], (-440, -10))
    col_bone = _mix_rgba(nt, ao_fac, bone_col, (0.14, 0.09, 0.05, 1.0), loc=(-160, 140))
    col_final = _mix_rgba(nt, blood_mask, col_bone, blood_col, loc=(120, 140))
    rough_final = _mix_float(nt, blood_mask, 0.58, 0.24, loc=(120, -60))
    bump = _make_bump(nt, n_splat, strength=0.14, dist=0.008)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], 0.02)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, 0.02)
    return mat


def make_procedural_psychic_brain(hooks, name, flesh_col=(0.14, 0.06, 0.19, 1.0),
                                  vein_col=(0.88, 0.18, 1.0, 1.0), strength=1.95):
    """Voronoi Distance-to-Edge crackling magenta-violet psychic veins glowing on Broodlord brain lobes!"""
    mat, nt, bsdf, _, obj_co, _, ao_sock = _new_base_tree(name)
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-700, 0)
    vor.feature = 'DISTANCE_TO_EDGE'
    vor.inputs["Scale"].default_value = 18.0
    nt.links.new(obj_co, vor.inputs["Vector"])
    n_warp = _noise(nt, 16.0, detail=6.0, roughness=0.65, coord_sock=obj_co, loc=(-700, -220))
    vein_mask = _ramp(nt, vor.outputs["Distance"], [(0.0, 1.0), (0.085, 0.0)], loc=(-440, 0))
    ao_fac = _ramp(nt, ao_sock, [(0.16, 0.78), (0.76, 0.0)], (-440, 220))
    col_flesh = _mix_rgba(nt, ao_fac, flesh_col, (0.04, 0.015, 0.06, 1.0), loc=(-160, 140))
    col_final = _mix_rgba(nt, vein_mask, col_flesh, vein_col, loc=(120, 160))
    em_col = _mix_rgba(nt, vein_mask, (0.0, 0.0, 0.0, 1.0), vein_col, loc=(120, -40))
    bump = _make_bump(nt, vor.outputs["Distance"], strength=0.35, dist=0.018)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    set_bsdf_input(bsdf, ["Roughness"], 0.34)
    set_bsdf_input(bsdf, ["Metallic"], 0.02)
    em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_sock is not None:
        nt.links.new(em_col, em_sock)
    set_bsdf_input(bsdf, ["Emission Strength"], float(strength))
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, 0.34, 0.02, emission=em_col, emission_strength=strength)
    return mat


# ---------------------------------------------------------------------------
# High-Craft Sculpting Primitives (bmesh + Curves + Modifiers)
# ---------------------------------------------------------------------------

def finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts, smooth=True,
                  bevel_w=0.0, bevel_segs=2, subsurf=0, solidify=0.0, scale=(1, 1, 1)):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler([math.radians(a) for a in rot_deg], 'XYZ')
    obj.scale = Vector(scale)
    if mat is not None:
        obj.data.materials.append(mat)
    if solidify > 0.0:
        m = obj.modifiers.new("Solidify", 'SOLIDIFY')
        m.thickness = solidify
        m.offset = 0.0
    if bevel_w > 0.0:
        m = obj.modifiers.new("Bevel", 'BEVEL')
        m.width = bevel_w
        m.segments = bevel_segs
        m.limit_method = 'ANGLE'
        m.angle_limit = math.radians(32.0)
        m.use_clamp_overlap = True
    if subsurf > 0:
        m = obj.modifiers.new("Subsurf", 'SUBSURF')
        m.levels = subsurf
        m.render_levels = subsurf
    set_smooth(obj, smooth)
    obj["bone"] = bone
    parts.append(obj)
    return obj


def make_loft(name, rings, segs=14, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat=None, bone="torso",
              col=None, parts=None, cap_bot=True, cap_top=True, subsurf=1, bevel_w=0.0, smooth=True, scale=(1, 1, 1)):
    bm = bmesh.new()
    ring_verts = []
    for rd in rings:
        z = float(rd["z"])
        rx = max(0.004, float(rd["rx"]))
        ry = max(0.004, float(rd.get("ry", rx)))
        ox = float(rd.get("ox", 0.0))
        oy = float(rd.get("oy", 0.0))
        sq = float(rd.get("sq", 1.0))  # <1.0 creates squircle armor cross-section!
        pts = []
        for s in range(segs):
            ang = (float(s) / segs) * math.tau
            ca, sa = math.cos(ang), math.sin(ang)
            x = ox + math.copysign(abs(ca) ** sq, ca) * rx
            y = oy + math.copysign(abs(sa) ** sq, sa) * ry
            pts.append(bm.verts.new((x, y, z)))
        ring_verts.append(pts)
    for ri in range(len(ring_verts) - 1):
        c, n = ring_verts[ri], ring_verts[ri + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((c[s], c[sn], n[sn], n[s]))
    if cap_bot and len(ring_verts[0]) >= 3:
        bm.faces.new(list(reversed(ring_verts[0])))
    if cap_top and len(ring_verts[-1]) >= 3:
        bm.faces.new(ring_verts[-1])
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=smooth, bevel_w=bevel_w, subsurf=subsurf, scale=scale)


def make_bevel_box(name, size, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat=None, bone="torso",
                   col=None, parts=None, bevel_w=0.022, segs=2, taper_top=(1.0, 1.0), smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        tx = taper_top[0] if v.co.z > 0 else 1.0
        ty = taper_top[1] if v.co.z > 0 else 1.0
        v.co.x *= sx * tx
        v.co.y *= sy * ty
        v.co.z *= sz
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=smooth, bevel_w=bevel_w, bevel_segs=segs)


def make_cyl(name, r_bot, r_top, height, segs=12, loc=(0, 0, 0), rot_deg=(0, 0, 0),
             mat=None, bone="torso", col=None, parts=None, bevel_w=0.010, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r_bot, radius2=r_top, depth=height)
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=smooth, bevel_w=bevel_w, bevel_segs=1)


def make_sphere(name, radius, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=(1, 1, 1),
                mat=None, bone="torso", col=None, parts=None, segs=14, rings=9):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=True, scale=scale)


def make_cable(name, points, radius, mat, bone, col, parts, corrugated=True):
    """Smooth Bezier/Poly power cable or braided cincture rope with optional corrugated rings."""
    curve_data = bpy.data.curves.new(name + "_curve", type='CURVE')
    curve_data.dimensions = '3D'
    curve_data.resolution_u = 8
    curve_data.bevel_depth = radius
    curve_data.bevel_resolution = 4
    spline = curve_data.splines.new('NURBS')
    spline.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    spline.use_endpoint_u = True

    c_obj = bpy.data.objects.new(name + "_tmp", curve_data)
    col.objects.link(c_obj)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    eval_obj = c_obj.evaluated_get(depsgraph)
    mesh = bpy.data.meshes.new_from_object(eval_obj)
    bpy.data.objects.remove(c_obj, do_unlink=True)
    bpy.data.curves.remove(curve_data, do_unlink=True)

    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    if mat is not None:
        obj.data.materials.append(mat)
    set_smooth(obj, True)
    obj["bone"] = bone
    parts.append(obj)

    if corrugated and len(points) >= 2:
        # Add subtle ribbed conduit collar beads along cable!
        total_segs = 9
        for i in range(1, total_segs):
            t = i / total_segs
            idx = min(len(points) - 2, int(t * (len(points) - 1)))
            lt = t * (len(points) - 1) - idx
            p0, p1 = Vector(points[idx]), Vector(points[idx + 1])
            pos = p0.lerp(p1, lt)
            tang = (p1 - p0).normalized()
            quat = tang.to_track_quat('Z', 'Y')
            make_cyl(f"{name}_ring_{i}", radius * 1.32, radius * 1.32, radius * 0.85, 8,
                     loc=tuple(pos), rot_deg=tuple(math.degrees(a) for a in quat.to_euler('XYZ')),
                     mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.002)
    return obj


def make_skull(name, loc, scale, bone_mat, bone, col, parts, eye_mat=None):
    make_sphere(f"{name}_cran", 0.082 * scale, loc=loc, scale=(0.95, 1.05, 1.08),
                mat=bone_mat, bone=bone, col=col, parts=parts, segs=12, rings=8)
    make_bevel_box(f"{name}_cheek", (0.125 * scale, 0.095 * scale, 0.065 * scale),
                   loc=(loc[0], loc[1] - 0.032 * scale, loc[2] - 0.035 * scale),
                   mat=bone_mat, bone=bone, col=col, parts=parts, bevel_w=0.014 * scale)
    make_bevel_box(f"{name}_teeth", (0.086 * scale, 0.055 * scale, 0.048 * scale),
                   loc=(loc[0], loc[1] - 0.058 * scale, loc[2] - 0.072 * scale),
                   mat=bone_mat, bone=bone, col=col, parts=parts, bevel_w=0.009 * scale)
    if eye_mat is not None:
        for sx in (-0.032, 0.032):
            make_sphere(f"{name}_eye_{sx:.2f}", 0.019 * scale,
                        loc=(loc[0] + sx * scale, loc[1] - 0.076 * scale, loc[2] + 0.004 * scale),
                        mat=eye_mat, bone=bone, col=col, parts=parts, segs=8, rings=6)


def make_purity_seal(name, loc, rot_deg, wax_mat, parchment_mat, bone, col, parts, scale=1.0):
    """Wax seal medallion + twin curling gothic parchment ribbons."""
    make_cyl(f"{name}_wax", 0.055 * scale, 0.048 * scale, 0.026 * scale, 12,
             loc=loc, rot_deg=(rot_deg[0] + 90, rot_deg[1], rot_deg[2]),
             mat=wax_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    for rx, length, sway in ((-0.022, 0.28, -0.04), (0.022, 0.22, 0.03)):
        bm = bmesh.new()
        segs = 6
        prev = None
        for i in range(segs + 1):
            t = i / segs
            z = -t * length * scale
            y = (math.sin(t * math.pi * 1.4) * 0.032 + sway * t) * scale
            w = 0.028 * scale * (1.0 - 0.15 * t)
            v0 = bm.verts.new((rx * scale - w, y, z))
            v1 = bm.verts.new((rx * scale + w, y, z))
            if prev is not None:
                bm.faces.new((prev[0], prev[1], v1, v0))
            prev = (v0, v1)
        finalize_part(bm, f"{name}_rib_{rx:.2f}", loc, rot_deg, parchment_mat, bone, col, parts,
                      smooth=True, solidify=0.010 * scale)


def make_eagle_wing(name, side, loc, rot_deg, mat, bone, col, parts, feathers=9, span=0.58, height=0.50):
    """Sculpted tightly overlapping curved gothic angel wing (zero spiky black gaps!)."""
    # Curved leading wing bone arch
    make_cable(f"{name}_arch_{side}", [
        (loc[0], loc[1], loc[2]),
        (loc[0] + side * span * 0.28, loc[1] + 0.015, loc[2] + height * 0.32),
        (loc[0] + side * span * 0.56, loc[1] + 0.035, loc[2] + height * 0.72),
        (loc[0] + side * span * 0.76, loc[1] + 0.050, loc[2] + height * 1.02),
    ], radius=0.030 * (span / 0.58), mat=mat, bone=bone, col=col, parts=parts, corrugated=False)

    # Solid sculpted inner wing web backing in local coords so rotated wings never detach!
    bm_w = bmesh.new()
    web = [
        bm_w.verts.new((side * 0.02 * span, 0.01, 0.02 * height)),
        bm_w.verts.new((side * 0.58 * span, 0.03, 0.80 * height)),
        bm_w.verts.new((side * 0.72 * span, 0.04, 0.56 * height)),
        bm_w.verts.new((side * 0.52 * span, 0.03, 0.16 * height)),
        bm_w.verts.new((side * 0.16 * span, 0.02, 0.02 * height)),
    ]
    bm_w.faces.new(web if side > 0 else list(reversed(web)))
    finalize_part(bm_w, f"{name}_web_{side}", loc, rot_deg, mat, bone, col, parts,
                  smooth=True, solidify=0.028 * (span / 0.58), subsurf=1)

    for i in range(feathers):
        t = i / max(1, feathers - 1)
        # Long primary tips near top, broad overlapping secondary feathers downward
        f_len = (0.50 - 0.24 * (t ** 1.05)) * (span / 0.58)
        f_w = (0.118 - 0.026 * t) * (span / 0.58)
        bx = loc[0] + side * (0.16 + 0.30 * (1.0 - t) ** 0.7) * span * (0.42 + 0.58 * (1.0 - t * 0.35))
        by = loc[1] + 0.005 + 0.006 * (i % 2)
        bz = loc[2] + (0.68 - 0.58 * t) * height
        bm = bmesh.new()
        pts = [
            bm.verts.new((0.0, 0.0, -f_w * 0.45)),
            bm.verts.new((side * f_len * 0.68, 0.012, -f_w * 0.52)),
            bm.verts.new((side * f_len, 0.024, 0.04 * f_w)),
            bm.verts.new((side * f_len * 0.70, 0.012, f_w * 0.52)),
            bm.verts.new((0.0, 0.0, f_w * 0.48)),
        ]
        bm.faces.new(pts)
        ang_y = -side * (56.0 - t * 44.0)
        finalize_part(bm, f"{name}_f_{side}_{i}",
                      loc=(bx, by, bz),
                      rot_deg=(rot_deg[0] + 4.0, rot_deg[1] + ang_y, rot_deg[2] + side * (6.0 + t * 10.0)),
                      mat=mat, bone=bone, col=col, parts=parts, smooth=True, solidify=0.028 * (span / 0.58), bevel_w=0.006)


def make_hand_gauntlet(name, loc, rot_deg, armor_mat, metal_mat, gold_mat, bone, col, parts, grip_close=True):
    """Articulated armored Space Marine gauntlet with palm, cuff, knuckles, thumb & 4 curved fingers!"""
    # Flared cuff + palm
    make_bevel_box(f"{name}_palm", (0.145, 0.135, 0.115), loc=loc, rot_deg=rot_deg,
                   mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.022)
    make_bevel_box(f"{name}_knuckle", (0.155, 0.055, 0.048),
                   loc=(loc[0], loc[1] - 0.068, loc[2] + 0.025), rot_deg=rot_deg,
                   mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.010)
    # 4 individually segmented armored fingers
    curl = 68.0 if grip_close else 22.0
    for i, fx in enumerate((-0.052, -0.018, 0.018, 0.052)):
        flen = 0.088 if i in (1, 2) else 0.074
        make_bevel_box(f"{name}_fg{i}", (0.030, 0.034, flen),
                       loc=(loc[0] + fx, loc[1] - 0.082, loc[2] - 0.026),
                       rot_deg=(rot_deg[0] + curl, rot_deg[1], rot_deg[2]),
                       mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    # Opposing thumb
    make_bevel_box(f"{name}_thumb", (0.038, 0.040, 0.076),
                   loc=(loc[0] - 0.078, loc[1] - 0.045, loc[2] + 0.005),
                   rot_deg=(rot_deg[0] + 42.0, rot_deg[1], rot_deg[2] - 32.0),
                   mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)


def make_draped_cape(name, top_w, bot_w, height, flare_back, loc, rot_deg, mat, bone, col, parts,
                     folds=6, tattered=True, asym_x=0.0):
    """Deep sculptural tattered war-cape / monastic tabard with heavy multi-wave folds."""
    bm = bmesh.new()
    nx = folds * 3 + 2
    nz = 10
    grid = []
    for iz in range(nz + 1):
        fz = iz / nz
        w = top_w + (bot_w - top_w) * (fz ** 0.82)
        y_base = flare_back * (fz ** 1.25)
        z = -height * fz
        row = []
        for ix in range(nx + 1):
            fx = (ix / nx) - 0.5
            x = fx * w + asym_x * fz
            # Deep dramatic double-frequency billowing cloth folds
            fold = (math.sin(fx * math.tau * folds * 0.5) * 0.072 +
                    math.cos(fx * math.tau * folds) * 0.028) * (0.25 + 0.75 * fz)
            # Jagged torn battle-worn hem
            hem = 0.0
            if tattered and iz == nz:
                hem = -0.095 * abs(math.sin(fx * 13.7 + 0.8)) - 0.055 * (1.0 - abs(fx * 2.0))
            elif tattered and iz == nz - 1:
                hem = -0.032 * abs(math.sin(fx * 13.7 + 0.8))
            row.append(bm.verts.new((x, y_base + fold, z + hem)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=True, solidify=0.028, subsurf=1)


def make_organic_limb(name, points, radii, mat, bone, col, parts, segs=10, cap_start=True, cap_end=True, subsurf=1):
    """
    Builds a single continuous smoothly-tapered curved organic limb mesh along 3D control points
    using a parallel-transport frame (ZERO twisting, ZERO disconnected floating tubes!).
    """
    pts = [Vector(p) for p in points]
    if len(pts) < 2 or len(pts) != len(radii):
        return None
    bm = bmesh.new()
    rings = []
    prev_n = None
    for i, p in enumerate(pts):
        if i == 0:
            tang = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            tang = (pts[-1] - pts[-2]).normalized()
        else:
            t0 = (pts[i] - pts[i - 1]).normalized()
            t1 = (pts[i + 1] - pts[i]).normalized()
            tang = (t0 + t1)
            tang = tang.normalized() if tang.length > 1e-4 else t1
        if prev_n is None:
            ref = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
            n_vec = tang.cross(ref).normalized()
        else:
            n_vec = (prev_n - tang * prev_n.dot(tang))
            n_vec = n_vec.normalized() if n_vec.length > 1e-4 else prev_n
        b_vec = tang.cross(n_vec).normalized()
        prev_n = n_vec

        r_val = radii[i]
        rx, ry = (r_val[0], r_val[1]) if isinstance(r_val, (tuple, list)) else (r_val, r_val)
        ring = []
        for s in range(segs):
            ang = (s / segs) * math.tau
            v_pos = p + n_vec * (math.cos(ang) * rx) + b_vec * (math.sin(ang) * ry)
            ring.append(bm.verts.new(v_pos))
        rings.append(ring)

    for i in range(len(rings) - 1):
        c, n = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((c[s], c[sn], n[sn], n[s]))
    if cap_start and len(rings[0]) >= 3:
        bm.faces.new(list(reversed(rings[0])))
    if cap_end and len(rings[-1]) >= 3:
        bm.faces.new(rings[-1])
    return finalize_part(bm, name, (0, 0, 0), (0, 0, 0), mat, bone, col, parts,
                         smooth=True, subsurf=subsurf)


def make_procedural_hazard(hooks, name, yellow_col=(0.52, 0.34, 0.03, 1.0),
                           black_col=(0.025, 0.025, 0.025, 1.0), grime_col=(0.08, 0.035, 0.018, 1.0),
                           stripe_scale=9.0, rough_base=0.62, metallic=0.18):
    """Weathered chipped yellow-black Ork hazard stripes with rust/grime AO wash."""
    mat, nt, bsdf, _, obj_co, geom, ao_sock = _new_base_tree(name)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-740, 60)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = stripe_scale
    wave.inputs["Distortion"].default_value = 0.25
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(obj_co, wave.inputs["Vector"])
    stripe_mask = _ramp(nt, wave.outputs["Fac"], [(0.45, 0.0), (0.55, 1.0)], (-480, 60))
    n_chip = _noise(nt, 22.0, detail=9.0, roughness=0.78, coord_sock=obj_co, loc=(-740, -180))
    col_stripes = _mix_rgba(nt, stripe_mask, black_col, yellow_col, loc=(-180, 140))
    ao_fac = _ramp(nt, ao_sock, [(0.16, 0.90), (0.78, 0.0)], (-460, 280))
    col_ao = _mix_rgba(nt, ao_fac, col_stripes, grime_col, loc=(40, 160))
    rust_fac = _ramp(nt, n_chip, [(0.56, 0.0), (0.80, 0.65)], (-440, -180))
    col_final = _mix_rgba(nt, rust_fac, col_ao, grime_col, loc=(220, 160))
    rough_final = _mix_float(nt, rust_fac, rough_base, 0.86, loc=(120, -60))
    bump = _make_bump(nt, n_chip, strength=0.18, dist=0.010)
    nt.links.new(col_final, bsdf.inputs["Base Color"])
    nt.links.new(rough_final, bsdf.inputs["Roughness"])
    set_bsdf_input(bsdf, ["Metallic"], metallic)
    nt.links.new(bump, bsdf.inputs["Normal"])
    hooks.register(mat, col_final, rough_final, metallic)
    return mat


def make_basis_rot_deg(x_axis, y_axis, z_axis):
    """Build exact XYZ Euler degrees from orthonormal basis columns (x_axis, y_axis, z_axis)."""
    x = Vector(x_axis).normalized()
    y = Vector(y_axis).normalized()
    z = Vector(z_axis).normalized()
    mat = Matrix((x, y, z)).transposed()
    return tuple(math.degrees(a) for a in mat.to_euler('XYZ'))


def make_weapon_frame(origin, forward_dir, up_hint=(0.0, 0.0, 1.0)):
    """
    Returns (origin_vec, x_right, fwd, z_up, box_rot_deg, cyl_rot_deg, pt_fn).
    In Blender local space, box_rot_deg maps local -Y -> fwd and +Z -> z_up.
    cyl_rot_deg maps cylinder local +Z -> fwd (so barrels/muzzles are strictly coaxial).
    pt_fn(s_fwd=0.0, s_up=0.0, s_right=0.0) returns world-space tuple along the weapon frame.
    """
    orig = Vector(origin)
    fwd = Vector(forward_dir).normalized()
    y_axis = -fwd
    up_h = Vector(up_hint).normalized()
    if abs(y_axis.dot(up_h)) > 0.96:
        up_h = Vector((1.0, 0.0, 0.0))
    x_axis = y_axis.cross(up_h).normalized()
    z_axis = x_axis.cross(y_axis).normalized()
    box_rot_deg = make_basis_rot_deg(x_axis, y_axis, z_axis)
    cyl_y = fwd.cross(x_axis).normalized()
    cyl_rot_deg = make_basis_rot_deg(x_axis, cyl_y, fwd)

    def pt_fn(s_fwd=0.0, s_up=0.0, s_right=0.0):
        return tuple(orig + fwd * float(s_fwd) + z_axis * float(s_up) + x_axis * float(s_right))

    return orig, x_axis, fwd, z_axis, box_rot_deg, cyl_rot_deg, pt_fn


def make_sword_in_hand(name, hand_loc, blade_dir, blade_len, blade_w,
                       grip_mat, gold_mat, blade_mat, armor_mat, metal_mat,
                       bone, col, parts, skull=True, forward_hint=(0.0, -1.0, 0.0),
                       side=-1.0, grip_len=0.28):
    """
    Builds a clenched armored gauntlet squarely wrapping a strictly coaxial sword hilt,
    pommel, crossguard, optional skull medallion, and diamond fuller blade.
    Zero crooked hovers: every piece derives from the exact same orthonormal blade basis!
    """
    orig = Vector(hand_loc)
    z_axis = Vector(blade_dir).normalized()
    fh = Vector(forward_hint).normalized()
    if abs(z_axis.dot(fh)) > 0.94:
        fh = Vector((1.0, 0.0, 0.0))
    x_axis = z_axis.cross(fh).normalized()
    y_axis = z_axis.cross(x_axis).normalized()  # local -Y faces forward
    rot_deg = make_basis_rot_deg(x_axis, y_axis, z_axis)

    def wpt(lx, ly, lz):
        return tuple(orig + x_axis * lx + y_axis * ly + z_axis * lz)

    # Clenched gauntlet centered ON grip (grip runs along local Z at lx=0, ly=0)
    make_bevel_box(f"{name}_palm", (0.145, 0.135, 0.120), loc=wpt(0.0, 0.015, 0.0),
                   rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.020)
    make_bevel_box(f"{name}_knuckle", (0.152, 0.052, 0.050), loc=wpt(0.0, -0.052, 0.026),
                   rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)
    for i, fz in enumerate((-0.044, -0.015, 0.015, 0.044)):
        make_bevel_box(f"{name}_fg{i}", (0.095, 0.042, 0.026), loc=wpt(0.0, -0.035, fz),
                       rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    make_bevel_box(f"{name}_thumb", (0.042, 0.048, 0.082), loc=wpt(-side * 0.068, -0.028, 0.032),
                   rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)

    # Coaxial pommel -> grip -> crossguard -> blade along exact Z axis!
    make_sphere(f"{name}_pommel", 0.050, loc=wpt(0.0, 0.0, -grip_len * 0.56 - 0.035),
                scale=(1.0, 0.9, 1.15), mat=gold_mat, bone=bone, col=col, parts=parts, segs=10, rings=7)
    make_cyl(f"{name}_grip", 0.035, 0.037, grip_len, 10, loc=wpt(0.0, 0.0, 0.0),
             rot_deg=rot_deg, mat=grip_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    guard_z = grip_len * 0.5 + 0.028
    make_bevel_box(f"{name}_guard", (blade_w * 2.25, 0.088, 0.082), loc=wpt(0.0, 0.0, guard_z),
                   rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.016)
    for qx in (-1.0, 1.0):
        make_bevel_box(f"{name}_quillon_{qx:.0f}", (0.078, 0.070, 0.066),
                       loc=wpt(qx * blade_w * 1.12, 0.0, guard_z + 0.022),
                       rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.012)
    if skull:
        make_skull(f"{name}_skull", wpt(0.0, -0.052, guard_z + 0.004), 0.68, gold_mat, bone, col, parts)

    # Tapered diamond fuller blade rooted directly inside crossguard!
    bm_b = bmesh.new()
    segs_b = 10
    b_rings = []
    for i in range(segs_b + 1):
        t = i / segs_b
        z = t * blade_len
        w = blade_w * (1.0 - 0.88 * (t ** 2.6))
        th = max(0.018, blade_w * 0.34 * (1.0 - 0.58 * t))
        b_rings.append((
            bm_b.verts.new((-w * 0.5, 0.0, z)),
            bm_b.verts.new((0.0, th * 0.5, z)),
            bm_b.verts.new((w * 0.5, 0.0, z)),
            bm_b.verts.new((0.0, -th * 0.5, z)),
        ))
    for i in range(segs_b):
        c, n = b_rings[i], b_rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_b.faces.new((c[k], c[kn], n[kn], n[k]))
    bm_b.faces.new(list(reversed(b_rings[0])))
    bm_b.faces.new(b_rings[-1])
    finalize_part(bm_b, f"{name}_blade", loc=wpt(0.0, 0.0, guard_z + 0.020),
                  rot_deg=rot_deg, mat=blade_mat, bone=bone, col=col, parts=parts, smooth=False, bevel_w=0.006)
    return orig, x_axis, y_axis, z_axis, rot_deg


def make_staff_in_hand(name, hand_loc, staff_dir, shaft_len,
                       wood_mat, gold_mat, metal_mat, glow_mat, armor_mat,
                       bone, col, parts, forward_hint=(0.0, -1.0, 0.0), side=-1.0):
    """
    Builds a clenched armored gauntlet squarely wrapping a strictly coaxial Runic Force Staff
    with winged skull finial and levitating psychic crystal aligned along the shaft axis.
    """
    orig = Vector(hand_loc)
    z_axis = Vector(staff_dir).normalized()
    fh = Vector(forward_hint).normalized()
    if abs(z_axis.dot(fh)) > 0.94:
        fh = Vector((1.0, 0.0, 0.0))
    x_axis = z_axis.cross(fh).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot_deg = make_basis_rot_deg(x_axis, y_axis, z_axis)

    def wpt(lx, ly, lz):
        return tuple(orig + x_axis * lx + y_axis * ly + z_axis * lz)

    # Clenched right gauntlet gripping shaft at lz = 0.0
    make_bevel_box(f"{name}_palm", (0.135, 0.125, 0.112), loc=wpt(0.0, 0.015, 0.0),
                   rot_deg=rot_deg, mat=armor_mat, bone=bone, col=col, parts=parts, bevel_w=0.018)
    make_bevel_box(f"{name}_knuckle", (0.142, 0.048, 0.046), loc=wpt(0.0, -0.048, 0.024),
                   rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.007)
    for i, fz in enumerate((-0.040, -0.013, 0.013, 0.040)):
        make_bevel_box(f"{name}_fg{i}", (0.088, 0.038, 0.024), loc=wpt(0.0, -0.032, fz),
                       rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    make_bevel_box(f"{name}_thumb", (0.038, 0.044, 0.075), loc=wpt(-side * 0.062, -0.024, 0.028),
                   rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)

    # Shaft extends from buttcap below hand (-0.82) to finial (+shaft_len - 0.82)
    z_bot = -0.82
    z_top = z_bot + shaft_len
    z_mid = (z_bot + z_top) * 0.5
    make_cyl(f"{name}_shaft", 0.032, 0.036, shaft_len, 12, loc=wpt(0.0, 0.0, z_mid),
             rot_deg=rot_deg, mat=wood_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    # Buttcap spike & brass grip collars
    make_cyl(f"{name}_butt", 0.008, 0.044, 0.14, 10, loc=wpt(0.0, 0.0, z_bot - 0.05),
             rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
    for cz in (-0.16, 0.16, z_top - 0.18, z_top - 0.02):
        make_cyl(f"{name}_col_{cz:.2f}", 0.048, 0.048, 0.052, 12, loc=wpt(0.0, 0.0, cz),
                 rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)

    # Winged Librarian Skull Headpiece at staff top
    make_bevel_box(f"{name}_head_plate", (0.28, 0.070, 0.24), loc=wpt(0.0, 0.0, z_top + 0.08),
                   rot_deg=rot_deg, mat=gold_mat, bone=bone, col=col, parts=parts, bevel_w=0.014, taper_top=(1.18, 0.90))
    make_bevel_box(f"{name}_head_inset", (0.20, 0.082, 0.16), loc=wpt(0.0, 0.0, z_top + 0.08),
                   rot_deg=rot_deg, mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)
    make_skull(f"{name}_skull", wpt(0.0, -0.056, z_top + 0.08), 0.92, gold_mat, bone, col, parts, eye_mat=glow_mat)
    for sx in (-1.0, 1.0):
        make_eagle_wing(f"{name}_wing", sx, wpt(sx * 0.06, 0.0, z_top + 0.02), rot_deg,
                        gold_mat, bone, col, parts, feathers=5, span=0.22, height=0.22)
        make_bevel_box(f"{name}_rune_{sx:.0f}", (0.022, 0.095, 0.11), loc=wpt(sx * 0.11, 0.0, z_top + 0.08),
                       rot_deg=rot_deg, mat=glow_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)

    # Faceted glowing cyan psychic crystal atop the winged skull!
    bm_c = bmesh.new()
    v_top = bm_c.verts.new((0.0, 0.0, 0.15))
    v_bot = bm_c.verts.new((0.0, 0.0, -0.11))
    ring = [bm_c.verts.new((math.cos(a) * 0.068, math.sin(a) * 0.068, 0.0)) for a in [k * math.tau / 6.0 for k in range(6)]]
    for k in range(6):
        kn = (k + 1) % 6
        bm_c.faces.new((ring[k], ring[kn], v_top))
        bm_c.faces.new((ring[kn], ring[k], v_bot))
    finalize_part(bm_c, f"{name}_crystal", loc=wpt(0.0, 0.0, z_top + 0.34),
                  rot_deg=rot_deg, mat=glow_mat, bone=bone, col=col, parts=parts, smooth=False)
    return orig, x_axis, y_axis, z_axis, rot_deg


def make_marine_pauldron(name, side, loc, armor_mat, trim_mat, under_mat, bone, col, parts,
                         radius=0.235, width=0.20, spiked=False, spike_mat=None):
    """Domed Space Marine Mk.X / Terminator shoulder pauldron with stepped brass trim rim."""
    bm = bmesh.new()
    u_segs, v_segs = 12, 8
    grid = []
    for v in range(v_segs + 1):
        fv = v / v_segs
        phi = (fv - 0.5) * math.radians(152.0)
        cp = math.cos(phi)
        y = math.sin(phi) * width
        row = []
        for u in range(u_segs + 1):
            fu = u / u_segs
            ang = (-0.22 + fu * 0.84) * math.pi * side
            rr = radius * (0.44 + 0.56 * max(0.0, cp))
            row.append(bm.verts.new((math.sin(ang) * rr, y, math.cos(ang) * rr)))
        grid.append(row)
    for v in range(v_segs):
        for u in range(u_segs):
            if side > 0:
                bm.faces.new((grid[v][u], grid[v + 1][u], grid[v + 1][u + 1], grid[v][u + 1]))
            else:
                bm.faces.new((grid[v][u], grid[v][u + 1], grid[v + 1][u + 1], grid[v + 1][u]))
    finalize_part(bm, f"{name}_shell", loc, (0, 0, 0), armor_mat, bone, col, parts,
                  smooth=True, solidify=0.052, subsurf=1)

    for sy in (-width * 0.90, width * 0.90):
        bm_r = bmesh.new()
        pts_in, pts_out = [], []
        for u in range(u_segs + 1):
            fu = u / u_segs
            ang = (-0.22 + fu * 0.84) * math.pi * side
            r_in = radius * 0.44
            r_out = radius * 0.57
            pts_in.append(bm_r.verts.new((math.sin(ang) * r_in, sy, math.cos(ang) * r_in)))
            pts_out.append(bm_r.verts.new((math.sin(ang) * r_out, sy, math.cos(ang) * r_out)))
        for u in range(u_segs):
            bm_r.faces.new((pts_in[u], pts_out[u], pts_out[u + 1], pts_in[u + 1]))
        finalize_part(bm_r, f"{name}_rim_{sy:.2f}", loc, (0, 0, 0), trim_mat, bone, col, parts,
                      smooth=True, solidify=0.048)

    # Lower trim lip + solid core preventing gaps
    bm_l = bmesh.new()
    segs = 12
    ring_i, ring_o = [], []
    for s in range(segs):
        a = (s / segs) * math.tau
        sx = math.sin(a) * radius * 0.92 + side * 0.045
        sy = math.cos(a) * width * 0.96
        ring_o.append(bm_l.verts.new((sx, sy, -0.045)))
        ring_i.append(bm_l.verts.new((sx * 0.78, sy * 0.80, -0.045)))
    for s in range(segs):
        sn = (s + 1) % segs
        bm_l.faces.new((ring_i[s], ring_o[s], ring_o[sn], ring_i[sn]))
    finalize_part(bm_l, f"{name}_lip", loc, (0, 0, 0), trim_mat, bone, col, parts,
                  smooth=True, solidify=0.044)
    make_sphere(f"{name}_core", radius * 0.76, loc=(loc[0] + side * 0.02, loc[1], loc[2] - 0.01),
                scale=(1.04, 0.92, 0.94), mat=armor_mat, bone=bone, col=col, parts=parts, segs=12, rings=8)
    make_cyl(f"{name}_seal", radius * 0.50, radius * 0.50, 0.12, 10, loc=(loc[0], loc[1], loc[2] - 0.12),
             mat=under_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    if spiked:
        sm = spike_mat if spike_mat is not None else trim_mat
        for sp_y in (-0.09, 0.0, 0.09):
            make_cyl(f"{name}_sp_{sp_y:.2f}", 0.032, 0.005, 0.17, 6,
                     loc=(loc[0] + side * radius * 0.62, loc[1] + sp_y, loc[2] + radius * 0.72),
                     rot_deg=(sp_y * 140.0, side * 34.0, 0.0), mat=sm, bone=bone, col=col, parts=parts, bevel_w=0.0)


def make_marine_base_body(prefix, armor_mat, dark_mat, trim_mat, under_mat, metal_mat, leather_mat,
                          cloth_mat, eye_mat, col, parts, scale_m=1.0, has_hood=True, has_cape=False,
                          has_tabard=True, has_mantle=False, spiked_pauldrons=False, gravis=False,
                          skull_helm=False, bone_mat=None):
    """
    Reusable heroic Mk.X / Gravis Space Marine body anatomy (contrapposto legs, boots, poleyns,
    pelvis belt + pouches, sculpted cuirass, winged Aquila, power backpack, domed pauldrons,
    helmet + lenses + optional hood/mantle/cape). Returns exact joint coords for weapons & rig!
    """
    hip_x = 0.255 * scale_m
    pelvis_z = 0.88 * scale_m
    sh_x = (0.45 if gravis else 0.415) * scale_m
    sh_z = 1.38 * scale_m

    # Legs (wide heroic stance grounded cleanly at z=0)
    for side, bn, fyaw in ((-1.0, "leg_R", -20.0), (1.0, "leg_L", 22.0)):
        lx = side * hip_x
        make_bevel_box(f"{prefix}_sole_{bn}", (0.24 * scale_m, 0.39 * scale_m, 0.056 * scale_m),
                       loc=(lx * 1.12, -0.04 * scale_m, 0.028 * scale_m), rot_deg=(0, 0, fyaw),
                       mat=metal_mat, bone=bn, col=col, parts=parts, bevel_w=0.014)
        make_loft(f"{prefix}_toe_{bn}", [
            {"z": 0.036 * scale_m, "rx": 0.125 * scale_m, "ry": 0.19 * scale_m, "sq": 0.74},
            {"z": 0.105 * scale_m, "rx": 0.115 * scale_m, "ry": 0.16 * scale_m, "oy": 0.02 * scale_m, "sq": 0.78},
            {"z": 0.145 * scale_m, "rx": 0.095 * scale_m, "ry": 0.115 * scale_m, "oy": 0.04 * scale_m, "sq": 0.82},
        ], segs=12, loc=(lx * 1.12, -0.04 * scale_m, 0.0), rot_deg=(0, 0, fyaw),
            mat=armor_mat, bone=bn, col=col, parts=parts)
        make_loft(f"{prefix}_greave_{bn}", [
            {"z": 0.12 * scale_m, "rx": 0.155 * scale_m, "ry": 0.17 * scale_m, "sq": 0.76},
            {"z": 0.30 * scale_m, "rx": 0.140 * scale_m, "ry": 0.15 * scale_m, "oy": -0.01 * scale_m, "sq": 0.78},
            {"z": 0.54 * scale_m, "rx": 0.126 * scale_m, "ry": 0.136 * scale_m, "oy": -0.02 * scale_m, "sq": 0.80},
        ], segs=12, loc=(lx * 1.08, -0.01 * scale_m, 0.0), rot_deg=(4, -side * 4, fyaw * 0.55),
            mat=armor_mat, bone=bn, col=col, parts=parts)
        make_bevel_box(f"{prefix}_shin_{bn}", (0.056 * scale_m, 0.068 * scale_m, 0.34 * scale_m),
                       loc=(lx * 1.08, -0.155 * scale_m, 0.34 * scale_m), rot_deg=(5, 0, fyaw * 0.55),
                       mat=trim_mat, bone=bn, col=col, parts=parts, bevel_w=0.012)
        make_cyl(f"{prefix}_uj_{bn}", 0.112 * scale_m, 0.112 * scale_m, 0.12 * scale_m, 10,
                 loc=(lx, -0.04 * scale_m, 0.54 * scale_m), mat=under_mat, bone=bn, col=col, parts=parts, bevel_w=0.006)
        make_sphere(f"{prefix}_poleyn_{bn}", 0.126 * scale_m, loc=(lx, -0.135 * scale_m, 0.55 * scale_m),
                    scale=(1.02, 0.82, 1.08), mat=armor_mat, bone=bn, col=col, parts=parts, segs=10, rings=7)
        make_cyl(f"{prefix}_ptrim_{bn}", 0.122 * scale_m, 0.118 * scale_m, 0.036 * scale_m, 12,
                 loc=(lx, -0.145 * scale_m, 0.55 * scale_m), rot_deg=(90, 0, 0),
                 mat=trim_mat, bone=bn, col=col, parts=parts, bevel_w=0.006)
        make_loft(f"{prefix}_thigh_{bn}", [
            {"z": 0.55 * scale_m, "rx": 0.122 * scale_m, "ry": 0.132 * scale_m, "sq": 0.78},
            {"z": 0.86 * scale_m, "rx": 0.142 * scale_m, "ry": 0.152 * scale_m, "sq": 0.76},
        ], segs=12, loc=(lx * 0.94, 0.0, 0.0), rot_deg=(-4, side * 5, 0),
            mat=dark_mat, bone=bn, col=col, parts=parts)

    # Pelvis, belt, buckle & pouches
    make_bevel_box(f"{prefix}_pelvis", (0.48 * scale_m, 0.34 * scale_m, 0.18 * scale_m),
                   loc=(0, 0, 0.86 * scale_m), mat=under_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.022)
    make_bevel_box(f"{prefix}_belt", (0.54 * scale_m, 0.38 * scale_m, 0.105 * scale_m),
                   loc=(0, -0.01 * scale_m, 0.91 * scale_m), mat=dark_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.018)
    make_bevel_box(f"{prefix}_buckle", (0.145 * scale_m, 0.088 * scale_m, 0.125 * scale_m),
                   loc=(0, -0.20 * scale_m, 0.91 * scale_m), mat=trim_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.014)
    make_skull(f"{prefix}_bskull", (0, -0.242 * scale_m, 0.912 * scale_m), 0.72 * scale_m, trim_mat, "pelvis", col, parts)
    for sx in (-0.23, 0.23):
        make_bevel_box(f"{prefix}_tasset_{sx:.2f}", (0.18 * scale_m, 0.22 * scale_m, 0.22 * scale_m),
                       loc=(sx * 1.15 * scale_m, -0.04 * scale_m, 0.80 * scale_m),
                       rot_deg=(10, -sx * 48, 0), mat=armor_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.016)
        make_bevel_box(f"{prefix}_pouch_{sx:.2f}", (0.12 * scale_m, 0.105 * scale_m, 0.14 * scale_m),
                       loc=(sx * 0.96 * scale_m, -0.17 * scale_m, 0.89 * scale_m),
                       mat=leather_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.014)
    if has_tabard:
        make_draped_cape(f"{prefix}_tabard", 0.26 * scale_m, 0.36 * scale_m, 0.56 * scale_m, -0.06 * scale_m,
                         loc=(0, -0.19 * scale_m, 0.89 * scale_m), rot_deg=(0, 0, 0),
                         mat=cloth_mat, bone="pelvis", col=col, parts=parts, folds=4, tattered=True)

    # Torso cuirass & raised collar
    cw = 0.39 if gravis else 0.35
    make_loft(f"{prefix}_ab", [
        {"z": 0.92 * scale_m, "rx": 0.22 * scale_m, "ry": 0.18 * scale_m, "sq": 0.76},
        {"z": 1.09 * scale_m, "rx": 0.27 * scale_m, "ry": 0.21 * scale_m, "sq": 0.76},
    ], segs=12, mat=under_mat, bone="torso", col=col, parts=parts)
    make_loft(f"{prefix}_chest", [
        {"z": 1.02 * scale_m, "rx": 0.28 * scale_m, "ry": 0.21 * scale_m, "oy": -0.01 * scale_m, "sq": 0.64},
        {"z": 1.24 * scale_m, "rx": cw * scale_m, "ry": 0.26 * scale_m, "oy": -0.03 * scale_m, "sq": 0.58},
        {"z": 1.46 * scale_m, "rx": (cw + 0.03) * scale_m, "ry": 0.27 * scale_m, "oy": -0.02 * scale_m, "sq": 0.58},
        {"z": 1.56 * scale_m, "rx": (cw - 0.05) * scale_m, "ry": 0.24 * scale_m, "oy": 0.0, "sq": 0.64},
    ], segs=14, mat=armor_mat, bone="torso", col=col, parts=parts)
    make_bevel_box(f"{prefix}_gorget", (0.40 * scale_m, 0.18 * scale_m, 0.11 * scale_m),
                   loc=(0, -0.17 * scale_m, 1.48 * scale_m), rot_deg=(12, 0, 0),
                   mat=armor_mat, bone="torso", col=col, parts=parts, bevel_w=0.020)
    make_bevel_box(f"{prefix}_gorget_tr", (0.42 * scale_m, 0.20 * scale_m, 0.036 * scale_m),
                   loc=(0, -0.18 * scale_m, 1.53 * scale_m), rot_deg=(12, 0, 0),
                   mat=trim_mat, bone="torso", col=col, parts=parts, bevel_w=0.008)

    # Chest Aquila winged skull
    make_eagle_wing(f"{prefix}_aq", -1, (-0.02 * scale_m, -0.285 * scale_m, 1.32 * scale_m), (6, 0, 0),
                    trim_mat, "torso", col, parts, feathers=5, span=0.28 * scale_m, height=0.14 * scale_m)
    make_eagle_wing(f"{prefix}_aq", 1, (0.02 * scale_m, -0.285 * scale_m, 1.32 * scale_m), (6, 0, 0),
                    trim_mat, "torso", col, parts, feathers=5, span=0.28 * scale_m, height=0.14 * scale_m)
    make_skull(f"{prefix}_aq_skull", (0, -0.298 * scale_m, 1.32 * scale_m), 0.72 * scale_m, trim_mat, "torso", col, parts)

    # Optional shoulder cloth mantle (Iolan / Marek / Heretic Astartes)
    if has_mantle:
        make_draped_cape(f"{prefix}_mantle_f", 0.56 * scale_m, 0.72 * scale_m, 0.30 * scale_m, -0.06 * scale_m,
                         loc=(0, -0.18 * scale_m, 1.51 * scale_m), rot_deg=(12, 0, 0),
                         mat=cloth_mat, bone="torso", col=col, parts=parts, folds=5, tattered=True)
        make_draped_cape(f"{prefix}_mantle_b", 0.60 * scale_m, 0.78 * scale_m, 0.42 * scale_m, 0.14 * scale_m,
                         loc=(0, 0.18 * scale_m, 1.52 * scale_m), rot_deg=(-8, 0, 0),
                         mat=cloth_mat, bone="torso", col=col, parts=parts, folds=6, tattered=True)

    # Twin-orb Mk.X Power Backpack
    make_bevel_box(f"{prefix}_pack", (0.44 * scale_m, 0.24 * scale_m, 0.48 * scale_m),
                   loc=(0, 0.31 * scale_m, 1.34 * scale_m), mat=armor_mat, bone="torso", col=col, parts=parts, bevel_w=0.026)
    make_bevel_box(f"{prefix}_pack_core", (0.28 * scale_m, 0.14 * scale_m, 0.26 * scale_m),
                   loc=(0, 0.42 * scale_m, 1.36 * scale_m), mat=metal_mat, bone="torso", col=col, parts=parts, bevel_w=0.016)
    for sx in (-1.0, 1.0):
        make_cyl(f"{prefix}_vent_arm_{sx:.0f}", 0.065 * scale_m, 0.060 * scale_m, 0.22 * scale_m, 10,
                 loc=(sx * 0.24 * scale_m, 0.34 * scale_m, 1.56 * scale_m), rot_deg=(-12, sx * 22, 0),
                 mat=dark_mat, bone="torso", col=col, parts=parts, bevel_w=0.008)
        make_sphere(f"{prefix}_vent_orb_{sx:.0f}", 0.115 * scale_m,
                    loc=(sx * 0.29 * scale_m, 0.36 * scale_m, 1.62 * scale_m),
                    mat=armor_mat, bone="torso", col=col, parts=parts, segs=12, rings=8)
        make_cyl(f"{prefix}_vent_nozl_{sx:.0f}", 0.056 * scale_m, 0.050 * scale_m, 0.065 * scale_m, 10,
                 loc=(sx * 0.35 * scale_m, 0.39 * scale_m, 1.62 * scale_m), rot_deg=(0, sx * 76, 0),
                 mat=metal_mat, bone="torso", col=col, parts=parts, bevel_w=0.005)
    if has_cape:
        make_draped_cape(f"{prefix}_cape", 0.72 * scale_m, 1.12 * scale_m, 1.34 * scale_m, 0.42 * scale_m,
                         loc=(0, 0.25 * scale_m, 1.52 * scale_m), rot_deg=(0, 0, 0),
                         mat=cloth_mat, bone="cape", col=col, parts=parts, folds=6, tattered=True)

    # Helmet / Hood / Skull-Visor
    hx, hy, hz = 0.0, -0.02 * scale_m, 1.51 * scale_m
    make_cyl(f"{prefix}_neck", 0.11 * scale_m, 0.10 * scale_m, 0.11 * scale_m, 10,
             loc=(hx, hy, hz - 0.02 * scale_m), mat=under_mat, bone="head", col=col, parts=parts)
    if skull_helm and bone_mat is not None:
        make_skull(f"{prefix}_skull_helm", (hx, hy - 0.02 * scale_m, hz + 0.145 * scale_m),
                   1.48 * scale_m, bone_mat, "head", col, parts, eye_mat=eye_mat)
        make_cable(f"{prefix}_sk_tube_L", [(hx + 0.08 * scale_m, hy - 0.12 * scale_m, hz + 0.06 * scale_m),
                                           (hx + 0.14 * scale_m, hy - 0.02 * scale_m, hz + 0.06 * scale_m)],
                   radius=0.015 * scale_m, mat=metal_mat, bone="head", col=col, parts=parts, corrugated=True)
        make_cable(f"{prefix}_sk_tube_R", [(hx - 0.08 * scale_m, hy - 0.12 * scale_m, hz + 0.06 * scale_m),
                                           (hx - 0.14 * scale_m, hy - 0.02 * scale_m, hz + 0.06 * scale_m)],
                   radius=0.015 * scale_m, mat=metal_mat, bone="head", col=col, parts=parts, corrugated=True)
    else:
        make_loft(f"{prefix}_helm", [
            {"z": 0.0, "rx": 0.128 * scale_m, "ry": 0.145 * scale_m, "sq": 0.78},
            {"z": 0.11 * scale_m, "rx": 0.142 * scale_m, "ry": 0.160 * scale_m, "oy": -0.012 * scale_m, "sq": 0.76},
            {"z": 0.22 * scale_m, "rx": 0.126 * scale_m, "ry": 0.142 * scale_m, "sq": 0.80},
            {"z": 0.275 * scale_m, "rx": 0.080 * scale_m, "ry": 0.095 * scale_m, "sq": 0.86},
        ], segs=14, loc=(hx, hy, hz + 0.02 * scale_m), mat=armor_mat, bone="head", col=col, parts=parts)
        make_bevel_box(f"{prefix}_brow", (0.21 * scale_m, 0.085 * scale_m, 0.042 * scale_m),
                       loc=(hx, hy - 0.132 * scale_m, hz + 0.185 * scale_m), rot_deg=(14, 0, 0),
                       mat=armor_mat, bone="head", col=col, parts=parts, bevel_w=0.010)
        make_bevel_box(f"{prefix}_snout", (0.142 * scale_m, 0.12 * scale_m, 0.118 * scale_m),
                       loc=(hx, hy - 0.13 * scale_m, hz + 0.092 * scale_m), rot_deg=(14, 0, 0),
                       mat=dark_mat, bone="head", col=col, parts=parts, bevel_w=0.016, taper_top=(0.82, 0.84))
        for vx in (-0.036, 0.0, 0.036):
            make_bevel_box(f"{prefix}_gr_{vx:.2f}", (0.014 * scale_m, 0.036 * scale_m, 0.072 * scale_m),
                           loc=(hx + vx * scale_m, hy - 0.19 * scale_m, hz + 0.088 * scale_m), rot_deg=(14, 0, 0),
                           mat=under_mat, bone="head", col=col, parts=parts, bevel_w=0.002)
        for sx in (-1.0, 1.0):
            make_bevel_box(f"{prefix}_eye_{sx:.0f}", (0.052 * scale_m, 0.034 * scale_m, 0.022 * scale_m),
                           loc=(hx + sx * 0.054 * scale_m, hy - 0.152 * scale_m, hz + 0.148 * scale_m),
                           rot_deg=(0, sx * 12, -sx * 16), mat=eye_mat, bone="head", col=col, parts=parts, bevel_w=0.003)
            make_cable(f"{prefix}_htube_{sx:.0f}", [
                (hx + sx * 0.082 * scale_m, hy - 0.145 * scale_m, hz + 0.08 * scale_m),
                (hx + sx * 0.145 * scale_m, hy - 0.065 * scale_m, hz + 0.065 * scale_m),
                (hx + sx * 0.145 * scale_m, hy + 0.04 * scale_m, hz + 0.095 * scale_m),
            ], radius=0.015 * scale_m, mat=metal_mat, bone="head", col=col, parts=parts, corrugated=True)
        if not has_hood:
            # Iconic bare Mk.X helmet ridge crest!
            make_bevel_box(f"{prefix}_helm_crest", (0.048 * scale_m, 0.25 * scale_m, 0.055 * scale_m),
                           loc=(hx, hy + 0.01 * scale_m, hz + 0.285 * scale_m), mat=armor_mat, bone="head", col=col, parts=parts, bevel_w=0.012)

    if has_hood:
        bm_h = bmesh.new()
        u_s, v_s = 14, 8
        h_grid = []
        for v in range(v_s + 1):
            fv = v / v_s
            elev = -0.24 + fv * 1.28
            z = math.sin(elev * math.pi * 0.50) * 0.235 * scale_m
            rr = math.cos(elev * math.pi * 0.40) * 0.215 * scale_m
            brow_pull = -0.115 * (fv ** 1.15) * scale_m
            row = []
            for u in range(u_s + 1):
                fu = u / u_s
                ang = (fu - 0.5) * math.radians(268.0)
                row.append(bm_h.verts.new((math.sin(ang) * rr, math.cos(ang) * rr + brow_pull, z)))
            h_grid.append(row)
        for v in range(v_s):
            for u in range(u_s):
                bm_h.faces.new((h_grid[v][u], h_grid[v][u + 1], h_grid[v + 1][u + 1], h_grid[v + 1][u]))
        finalize_part(bm_h, f"{prefix}_hood", (hx, hy - 0.005 * scale_m, hz + 0.138 * scale_m), (0, 0, 0),
                      cloth_mat, "head", col, parts, smooth=True, solidify=0.040 * scale_m, subsurf=1)

    # Domed Pauldrons seated on shoulders
    p_rad = (0.255 if gravis else 0.228) * scale_m
    make_marine_pauldron(f"{prefix}_pR", -1.0, (-sh_x - 0.04 * scale_m, 0.0, sh_z + 0.04 * scale_m),
                         armor_mat, trim_mat, under_mat, "arm_R", col, parts,
                         radius=p_rad, width=0.195 * scale_m, spiked=spiked_pauldrons, spike_mat=metal_mat)
    make_marine_pauldron(f"{prefix}_pL", 1.0, (sh_x + 0.04 * scale_m, 0.0, sh_z + 0.04 * scale_m),
                         armor_mat, trim_mat, under_mat, "arm_L", col, parts,
                         radius=p_rad, width=0.195 * scale_m, spiked=spiked_pauldrons, spike_mat=metal_mat)

    return {
        "pelvis_z": pelvis_z,
        "sh_x": sh_x,
        "sh_z": sh_z,
        "hip_x": hip_x,
        "sh_R": (-sh_x, 0.0, sh_z),
        "sh_L": (sh_x, 0.0, sh_z),
        "pack_R": (-0.24 * scale_m, 0.30 * scale_m, 1.24 * scale_m),
        "pack_L": (0.24 * scale_m, 0.30 * scale_m, 1.24 * scale_m),
    }


def make_ork_base_body(prefix, skin_mat, armor_mat, hazard_mat, steel_mat, leather_mat, bone_mat,
                       eye_mat, col, parts, scale_m=1.0, armored_legs=True, iron_helm=True,
                       bosspole=False, ammo_pack=False, chest_straps=False, brass_mat=None):
    """
    Reusable hulking Ork Boy / Loota / Nob / Warboss body anatomy matching assets/sprites/units/ork_*.png.
    Returns exact shoulder/hip/pelvis coordinates for Choppa/Slugga/Deffgun/Power Klaw!
    """
    hip_x = 0.27 * scale_m
    pelvis_z = 0.78 * scale_m
    sh_x = 0.50 * scale_m
    sh_z = 1.32 * scale_m
    leg_mat = armor_mat if armored_legs else leather_mat
    b_mat = brass_mat if brass_mat is not None else steel_mat

    for side, bn, fyaw in ((-1.0, "leg_R", -24.0), (1.0, "leg_L", 24.0)):
        lx = side * hip_x
        make_bevel_box(f"{prefix}_boot_{bn}", (0.28 * scale_m, 0.42 * scale_m, 0.14 * scale_m),
                       loc=(lx * 1.12, -0.05 * scale_m, 0.07 * scale_m), rot_deg=(0, 0, fyaw),
                       mat=armor_mat if armored_legs else leather_mat, bone=bn, col=col, parts=parts, bevel_w=0.024)
        for toe_x in (-0.08, 0.0, 0.08):
            make_cyl(f"{prefix}_bspike_{bn}_{toe_x:.2f}", 0.024 * scale_m, 0.006 * scale_m, 0.09 * scale_m, 6,
                     loc=(lx * 1.12 + toe_x * scale_m, -0.25 * scale_m, 0.07 * scale_m),
                     rot_deg=(-72, 0, fyaw), mat=steel_mat, bone=bn, col=col, parts=parts, bevel_w=0.0)
        make_organic_limb(f"{prefix}_shin_{bn}", [
            (lx * 1.10, -0.02 * scale_m, 0.10 * scale_m),
            (lx * 1.06, -0.06 * scale_m, 0.44 * scale_m),
            (lx * 0.96, 0.02 * scale_m, 0.78 * scale_m),
        ], [0.16 * scale_m, 0.17 * scale_m, 0.18 * scale_m], leg_mat, bn, col, parts, segs=10)
        make_bevel_box(f"{prefix}_knee_{bn}", (0.22 * scale_m, 0.12 * scale_m, 0.18 * scale_m),
                       loc=(lx * 1.06, -0.19 * scale_m, 0.46 * scale_m), rot_deg=(8, -side * 12, fyaw * 0.5),
                       mat=steel_mat if armored_legs else leather_mat, bone=bn, col=col, parts=parts, bevel_w=0.018)

    # Belt, loincloth/tassets & bullet pouches
    make_bevel_box(f"{prefix}_pelvis", (0.58 * scale_m, 0.40 * scale_m, 0.22 * scale_m),
                   loc=(0, 0, 0.80 * scale_m), mat=leather_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.024)
    make_bevel_box(f"{prefix}_belt", (0.64 * scale_m, 0.44 * scale_m, 0.12 * scale_m),
                   loc=(0, -0.02 * scale_m, 0.84 * scale_m), mat=leather_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.016)
    make_bevel_box(f"{prefix}_buckle", (0.19 * scale_m, 0.10 * scale_m, 0.14 * scale_m),
                   loc=(0, -0.23 * scale_m, 0.84 * scale_m), mat=steel_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.012)
    if armored_legs:
        for i in range(3):
            make_bevel_box(f"{prefix}_fauld_{i}", (0.24 * scale_m, 0.065 * scale_m, 0.15 * scale_m),
                           loc=(0, (-0.24 - i * 0.02) * scale_m, (0.76 - i * 0.12) * scale_m),
                           rot_deg=(12 + i * 4, 0, 0), mat=armor_mat if i % 2 == 0 else steel_mat,
                           bone="pelvis", col=col, parts=parts, bevel_w=0.012)
        for sx in (-1.0, 1.0):
            make_bevel_box(f"{prefix}_hip_p_{sx:.0f}", (0.22 * scale_m, 0.26 * scale_m, 0.24 * scale_m),
                           loc=(sx * 0.34 * scale_m, -0.04 * scale_m, 0.74 * scale_m),
                           rot_deg=(8, -sx * 32, 0), mat=armor_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.018)
    else:
        make_draped_cape(f"{prefix}_loin", 0.30 * scale_m, 0.42 * scale_m, 0.44 * scale_m, -0.04 * scale_m,
                         loc=(0, -0.21 * scale_m, 0.82 * scale_m), rot_deg=(0, 0, 0),
                         mat=leather_mat, bone="pelvis", col=col, parts=parts, folds=4, tattered=True)
        for bi in range(4):
            make_cyl(f"{prefix}_bbelt_{bi}", 0.020 * scale_m, 0.018 * scale_m, 0.10 * scale_m, 8,
                     loc=((0.10 + bi * 0.055) * scale_m, -0.23 * scale_m, 0.84 * scale_m),
                     mat=b_mat, bone="pelvis", col=col, parts=parts, bevel_w=0.002)

    # Massive hunched barrel torso (tucked slightly inside armored breastplate / leather vest)
    make_loft(f"{prefix}_torso", [
        {"z": 0.84 * scale_m, "rx": 0.29 * scale_m, "ry": 0.22 * scale_m, "sq": 0.72},
        {"z": 1.12 * scale_m, "rx": 0.42 * scale_m, "ry": 0.26 * scale_m, "oy": -0.02 * scale_m, "sq": 0.68},
        {"z": 1.40 * scale_m, "rx": 0.46 * scale_m, "ry": 0.27 * scale_m, "oy": -0.04 * scale_m, "sq": 0.68},
        {"z": 1.54 * scale_m, "rx": 0.35 * scale_m, "ry": 0.23 * scale_m, "oy": -0.04 * scale_m, "sq": 0.74},
    ], segs=12, mat=skin_mat if chest_straps else armor_mat, bone="torso", col=col, parts=parts)
    if chest_straps:
        make_bevel_box(f"{prefix}_vest", (0.76 * scale_m, 0.66 * scale_m, 0.54 * scale_m),
                       loc=(0, -0.01 * scale_m, 1.24 * scale_m), mat=leather_mat, bone="torso", col=col, parts=parts, bevel_w=0.036, taper_top=(1.08, 1.0))
        for sgn in (-1.0, 1.0):
            make_cable(f"{prefix}_strap_{sgn:.0f}", [
                (-sgn * 0.28 * scale_m, -0.22 * scale_m, 1.48 * scale_m),
                (0.0, -0.34 * scale_m, 1.20 * scale_m),
                (sgn * 0.28 * scale_m, -0.26 * scale_m, 0.94 * scale_m),
            ], radius=0.042 * scale_m, mat=leather_mat, bone="torso", col=col, parts=parts, corrugated=False)
    else:
        make_bevel_box(f"{prefix}_plate", (0.74 * scale_m, 0.20 * scale_m, 0.48 * scale_m),
                       loc=(0, -0.27 * scale_m, 1.24 * scale_m), rot_deg=(12, 0, 0),
                       mat=armor_mat, bone="torso", col=col, parts=parts, bevel_w=0.032, taper_top=(1.12, 0.88))
        for rx, rz in ((-0.26, 1.42), (0.26, 1.42), (-0.22, 1.06), (0.22, 1.06)):
            make_sphere(f"{prefix}_riv_{rx:.2f}_{rz:.2f}", 0.024 * scale_m,
                        loc=(rx * scale_m, -0.37 * scale_m, rz * scale_m), mat=steel_mat, bone="torso", col=col, parts=parts, segs=6, rings=5)

    # Dorsal ammo crate backpack & optional trophy skull bosspole
    if ammo_pack:
        make_bevel_box(f"{prefix}_apack", (0.64 * scale_m, 0.38 * scale_m, 0.46 * scale_m),
                       loc=(0, 0.30 * scale_m, 1.42 * scale_m), rot_deg=(-8, 0, 0),
                       mat=steel_mat, bone="torso", col=col, parts=parts, bevel_w=0.028)
        for bi in range(6):
            bx = (-0.20 + bi * 0.08) * scale_m
            make_cyl(f"{prefix}_ab_{bi}", 0.024 * scale_m, 0.022 * scale_m, 0.16 * scale_m, 8,
                     loc=(bx, 0.49 * scale_m, 1.46 * scale_m), rot_deg=(90, 0, 0),
                     mat=b_mat, bone="torso", col=col, parts=parts, bevel_w=0.002)
    if bosspole:
        make_bevel_box(f"{prefix}_bp_bar", (0.78 * scale_m, 0.08 * scale_m, 0.08 * scale_m),
                       loc=(0, 0.32 * scale_m, 2.02 * scale_m), mat=steel_mat, bone="torso", col=col, parts=parts, bevel_w=0.012)
        for sx in (-0.30, 0.30):
            make_cyl(f"{prefix}_bp_p_{sx:.2f}", 0.032 * scale_m, 0.026 * scale_m, 0.88 * scale_m, 6,
                     loc=(sx * scale_m, 0.30 * scale_m, 1.88 * scale_m), rot_deg=(12, sx * 22, 0),
                     mat=steel_mat, bone="torso", col=col, parts=parts, bevel_w=0.004)
            make_skull(f"{prefix}_bp_sk_{sx:.2f}", (sx * 1.15 * scale_m, 0.38 * scale_m, 2.24 * scale_m),
                       1.10 * scale_m, bone_mat, "torso", col, parts)
        make_skull(f"{prefix}_bp_skc", (0, 0.36 * scale_m, 2.18 * scale_m), 1.32 * scale_m, bone_mat, "torso", col, parts)

    # Hunched forward snarling Ork head, glowing red eyes, tusks, optional horned iron helm & jawplate!
    hx, hy, hz = 0.0, -0.24 * scale_m, 1.48 * scale_m
    make_sphere(f"{prefix}_head", 0.21 * scale_m, loc=(hx, hy, hz + 0.08 * scale_m),
                scale=(1.08, 1.10, 0.96), mat=skin_mat, bone="head", col=col, parts=parts, segs=12, rings=8)
    for sx in (-1.0, 1.0):
        # Pointed Ork ears
        make_cyl(f"{prefix}_ear_{sx:.0f}", 0.045 * scale_m, 0.008 * scale_m, 0.16 * scale_m, 6,
                 loc=(hx + sx * 0.23 * scale_m, hy + 0.04 * scale_m, hz + 0.08 * scale_m),
                 rot_deg=(12, sx * 76, 0), mat=skin_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
        # Glowing red eyes under heavy brow
        make_bevel_box(f"{prefix}_ebr_{sx:.0f}", (0.09 * scale_m, 0.07 * scale_m, 0.04 * scale_m),
                       loc=(hx + sx * 0.08 * scale_m, hy - 0.19 * scale_m, hz + 0.145 * scale_m),
                       rot_deg=(8, -sx * 16, 0), mat=skin_mat, bone="head", col=col, parts=parts, bevel_w=0.008)
        make_sphere(f"{prefix}_eye_{sx:.0f}", 0.030 * scale_m,
                    loc=(hx + sx * 0.08 * scale_m, hy - 0.21 * scale_m, hz + 0.11 * scale_m),
                    mat=eye_mat, bone="head", col=col, parts=parts, segs=8, rings=6)
        # Brutal lower ivory tusks
        make_cyl(f"{prefix}_tusk_{sx:.0f}", 0.034 * scale_m, 0.006 * scale_m, 0.15 * scale_m, 6,
                 loc=(hx + sx * 0.11 * scale_m, hy - 0.21 * scale_m, hz + 0.02 * scale_m),
                 rot_deg=(24, sx * 18, 0), mat=bone_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
    if iron_helm:
        make_bevel_box(f"{prefix}_jawplate", (0.34 * scale_m, 0.22 * scale_m, 0.15 * scale_m),
                       loc=(hx, hy - 0.10 * scale_m, hz - 0.02 * scale_m), rot_deg=(-8, 0, 0),
                       mat=armor_mat, bone="head", col=col, parts=parts, bevel_w=0.020, taper_top=(0.88, 0.88))
        make_cyl(f"{prefix}_helm", 0.23 * scale_m, 0.19 * scale_m, 0.18 * scale_m, 10,
                 loc=(hx, hy + 0.01 * scale_m, hz + 0.20 * scale_m), mat=armor_mat, bone="head", col=col, parts=parts, bevel_w=0.016)
        for sx in (-1.0, 1.0):
            make_organic_limb(f"{prefix}_horn_{sx:.0f}", [
                (hx + sx * 0.19 * scale_m, hy - 0.02 * scale_m, hz + 0.22 * scale_m),
                (hx + sx * 0.34 * scale_m, hy - 0.08 * scale_m, hz + 0.28 * scale_m),
                (hx + sx * 0.40 * scale_m, hy - 0.16 * scale_m, hz + 0.42 * scale_m),
            ], [0.052 * scale_m, 0.036 * scale_m, 0.008 * scale_m], bone_mat, "head", col, parts, segs=8)
    else:
        make_bevel_box(f"{prefix}_jaw", (0.28 * scale_m, 0.20 * scale_m, 0.12 * scale_m),
                       loc=(hx, hy - 0.09 * scale_m, hz - 0.02 * scale_m), rot_deg=(-12, 0, 0),
                       mat=skin_mat, bone="head", col=col, parts=parts, bevel_w=0.024)

    # Brutal Spiked Scrap Pauldrons (optional hazard stripes!)
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        pm = hazard_mat if (hazard_mat is not None and side > 0) else armor_mat
        make_marine_pauldron(f"{prefix}_p_{bn}", side, (side * (sh_x + 0.05 * scale_m), -0.04 * scale_m, sh_z + 0.08 * scale_m),
                             pm, steel_mat, leather_mat, bn, col, parts,
                             radius=0.285 * scale_m, width=0.24 * scale_m, spiked=True, spike_mat=steel_mat)

    return {
        "pelvis_z": pelvis_z,
        "sh_x": sh_x,
        "sh_z": sh_z,
        "hip_x": hip_x,
        "sh_R": (-sh_x, -0.04 * scale_m, sh_z),
        "sh_L": (sh_x, -0.04 * scale_m, sh_z),
        "pack_R": (-0.28 * scale_m, 0.28 * scale_m, 1.36 * scale_m),
        "pack_L": (0.28 * scale_m, 0.28 * scale_m, 1.36 * scale_m),
    }


# ---------------------------------------------------------------------------
# Single-Mesh Join + UV Pack + Metallic-Safe Cycles 2K Bake + GLB Export
# ---------------------------------------------------------------------------

def _wire_bake_channel(mat, hook_val, is_color=True, em_strength=1.0):
    nt = mat.node_tree
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if out is None:
        return None
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Strength"].default_value = em_strength
    if isinstance(hook_val, (tuple, list)):
        em.inputs["Color"].default_value = tuple(hook_val)
    elif isinstance(hook_val, (int, float)):
        v = float(hook_val)
        em.inputs["Color"].default_value = (v, v, v, 1.0)
    else:
        nt.links.new(hook_val, em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return em


def _bake_pass(joined_obj, mats, hooks, channel, img_name, res, colorspace, bake_type='EMIT'):
    img = bpy.data.images.new(img_name, width=res, height=res, alpha=False, float_buffer=False)
    try:
        img.colorspace_settings.name = colorspace
    except Exception:
        pass

    temp_nodes = []
    temp_tex_nodes = []
    orig_links = {}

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
        temp_tex_nodes.append((nt, tex))

        if bake_type == 'EMIT':
            hk = hooks.hooks.get(mat.name, {})
            if channel == "base_color":
                val = hk.get("base_color", (0.5, 0.5, 0.5, 1.0))
                em = _wire_bake_channel(mat, val, True, 1.0)
            elif channel == "roughness":
                val = hk.get("roughness", 0.65)
                em = _wire_bake_channel(mat, val, False, 1.0)
            elif channel == "metallic":
                val = hk.get("metallic", 0.0)
                em = _wire_bake_channel(mat, val, False, 1.0)
            elif channel == "emission":
                es = float(hk.get("emission_strength", 0.0))
                val = hk.get("emission", (0.0, 0.0, 0.0, 1.0)) if es > 0.01 else (0.0, 0.0, 0.0, 1.0)
                em = _wire_bake_channel(mat, val, True, min(1.0, es / 2.2) if es > 0.01 else 1.0)
            if em is not None:
                temp_nodes.append((nt, em))
        elif bake_type == 'NORMAL' and bsdf is not None and out is not None:
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    bpy.ops.object.select_all(action='DESELECT')
    joined_obj.select_set(True)
    bpy.context.view_layer.objects.active = joined_obj

    bpy.context.scene.render.bake.margin = 8
    bpy.context.scene.render.bake.use_clear = True
    try:
        bpy.ops.object.bake(type=bake_type, margin=8, use_clear=True)
    except Exception as ex:
        print(f"[BAKE] GPU bake fallback to CPU for {channel}: {ex}")
        prev_dev = bpy.context.scene.cycles.device
        bpy.context.scene.cycles.device = 'CPU'
        bpy.ops.object.bake(type=bake_type, margin=8, use_clear=True)
        bpy.context.scene.cycles.device = prev_dev

    # Pack baked image cleanly inside .blend/.glb buffer
    img.pack()

    # Restore original material outputs & remove temp nodes
    for nt, em in temp_nodes:
        nt.nodes.remove(em)
    for nt, tex in temp_tex_nodes:
        nt.nodes.remove(tex)
    for mat in mats:
        if mat.name in orig_links:
            nt = mat.node_tree
            out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
            if out is not None:
                nt.links.new(orig_links[mat.name], out.inputs["Surface"])

    print(f"  [BAKED] {img_name} ({res}x{res}, {channel})")
    return img


def join_rig_bake_and_export(unit_id, parts, col, hooks, pelvis_z, out_glb_path, bake_res=2048,
                             anim_profile="two_handed_rifle", sh_x=0.42, sh_z=None, hip_x=0.26):
    if sh_z is None:
        sh_z = pelvis_z + 0.44

    # 1. Apply modifiers & assign rigid bone vertex groups BEFORE join
    for obj in parts:
        apply_all_modifiers(obj)
        bone_name = str(obj.get("bone", "torso"))
        if bone_name not in obj.vertex_groups:
            vg = obj.vertex_groups.new(name=bone_name)
        else:
            vg = obj.vertex_groups[bone_name]
        if len(obj.data.vertices) > 0:
            vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')

    # 2. Join ALL sculpted pieces into ONE clean skinned mesh!
    bpy.ops.object.select_all(action='DESELECT')
    for obj in parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = f"{unit_id}_Mesh"
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    # Guarantee every vertex belongs to a bone
    if "torso" not in joined.vertex_groups:
        joined.vertex_groups.new(name="torso")
    torso_idx = joined.vertex_groups["torso"].index
    for v in joined.data.vertices:
        if not v.groups:
            joined.vertex_groups[torso_idx].add([v.index], 1.0, 'REPLACE')

    # 3. Auto Smart UV Project across single joined mesh
    bpy.ops.object.select_all(action='DESELECT')
    joined.select_set(True)
    bpy.context.view_layer.objects.active = joined
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.005, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode='OBJECT')

    # 4. Cycles RTX Metallic-Safe PBR Baking!
    mats = [slot.material for slot in joined.material_slots if slot.material is not None]
    prev_vt = bpy.context.scene.view_settings.view_transform
    bpy.context.scene.view_settings.view_transform = 'Standard'
    prev_samples = bpy.context.scene.cycles.samples
    bpy.context.scene.cycles.samples = 16

    img_albedo = _bake_pass(joined, mats, hooks, "base_color", f"{unit_id}_albedo", bake_res, 'sRGB', 'EMIT')
    img_rough = _bake_pass(joined, mats, hooks, "roughness", f"{unit_id}_rough", bake_res, 'Non-Color', 'EMIT')
    img_metal = _bake_pass(joined, mats, hooks, "metallic", f"{unit_id}_metal", bake_res, 'Non-Color', 'EMIT')
    img_emiss = _bake_pass(joined, mats, hooks, "emission", f"{unit_id}_emiss", bake_res, 'sRGB', 'EMIT')
    img_norm = _bake_pass(joined, mats, hooks, "normal", f"{unit_id}_normal", bake_res, 'Non-Color', 'NORMAL')

    bpy.context.scene.cycles.samples = prev_samples
    bpy.context.scene.view_settings.view_transform = prev_vt

    # 5. Assign ONE clean glTF-native Principled BSDF material wired to packed textures
    final_mat = bpy.data.materials.new(name=f"{unit_id}_PBR")
    final_mat.use_nodes = True
    nt = final_mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def add_tex(img, y, non_color=False):
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.location = (-280, y)
        try:
            img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
        except Exception:
            pass
        return t

    t_alb = add_tex(img_albedo, 320, False)
    t_rgh = add_tex(img_rough, 60, True)
    t_met = add_tex(img_metal, -200, True)
    t_emi = add_tex(img_emiss, -460, False)
    t_nrm = add_tex(img_norm, -740, True)
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-20, -740)
    nmap.inputs["Strength"].default_value = 1.0

    nt.links.new(t_alb.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])
    em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
    if em_sock is not None:
        nt.links.new(t_emi.outputs["Color"], em_sock)
    set_bsdf_input(bsdf, ["Emission Strength"], 2.2)
    nt.links.new(t_nrm.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    joined.data.materials.clear()
    joined.data.materials.append(final_mat)

    # 6. Create Axis-Aligned Armature (roll = 0.0, identical Y/Z shoulder pivots!)
    arm_data = bpy.data.armatures.new(f"{unit_id}_Armature")
    arm_obj = bpy.data.objects.new(f"{unit_id}_Rig", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    def add_bone(name, head, tail, parent=None):
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent is not None:
            b.parent = parent
        return b

    b_root = add_bone("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25))
    b_pelvis = add_bone("pelvis", (0.0, 0.0, pelvis_z), (0.0, 0.0, pelvis_z + 0.18), b_root)
    b_torso = add_bone("torso", (0.0, 0.0, pelvis_z + 0.18), (0.0, 0.0, pelvis_z + 0.56), b_pelvis)
    add_bone("head", (0.0, 0.0, pelvis_z + 0.56), (0.0, 0.0, pelvis_z + 0.86), b_torso)
    add_bone("arm_R", (-sh_x, 0.0, sh_z), (-sh_x, 0.0, sh_z - 0.36), b_torso)
    add_bone("arm_L", (sh_x, 0.0, sh_z), (sh_x, 0.0, sh_z - 0.36), b_torso)
    add_bone("cape", (0.0, 0.24, sh_z), (0.0, 0.24, sh_z - 0.45), b_torso)
    add_bone("leg_R", (-hip_x, 0.0, pelvis_z), (-hip_x, 0.0, 0.08), b_pelvis)
    add_bone("leg_L", (hip_x, 0.0, pelvis_z), (hip_x, 0.0, 0.08), b_pelvis)
    bpy.ops.object.mode_set(mode='OBJECT')

    joined.parent = arm_obj
    amod = joined.modifiers.new("Armature", 'ARMATURE')
    amod.object = arm_obj

    # 7. Author 9 Archetype-Tailored Skeletal NLA Animations
    author_animations(arm_obj, anim_profile=anim_profile, pelvis_z=pelvis_z)

    # 8. Export GLB (filtered kwargs for Blender 4.x/5.x compatibility)
    bpy.ops.object.select_all(action='DESELECT')
    arm_obj.select_set(True)
    joined.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    rna_keys = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    desired = {
        "filepath": out_glb_path,
        "export_format": "GLB",
        "use_selection": True,
        "export_yup": True,
        "export_apply": False,
        "export_texcoords": True,
        "export_normals": True,
        "export_tangents": False,
        "export_materials": "EXPORT",
        "export_image_format": "AUTO",
        "export_animations": True,
        "export_nla_strips": True,
        "export_nla_strips_merged_animation_name": "",
        "export_optimize_animation_size": False,
        "export_skins": True,
        "export_influence_nb": 4,
    }
    bpy.ops.export_scene.gltf(**{k: v for k, v in desired.items() if k in rna_keys})
    size_mb = os.path.getsize(out_glb_path) / (1024.0 * 1024.0) if os.path.exists(out_glb_path) else 0.0
    print(f"[EXPORTED] {out_glb_path} ({size_mb:.2f} MB, {len(joined.data.polygons)} polys, profile={anim_profile})")
    return joined, arm_obj


def _set_pose_world(pb, world_loc=None, world_rot_deg=None):
    """Apply desired world-space translation & XYZ Euler rotation to a pose bone."""
    m_rest = pb.bone.matrix_local.to_3x3()
    m_inv = m_rest.inverted()
    pb.rotation_mode = 'XYZ'
    if world_loc is not None:
        pb.location = m_inv @ Vector(world_loc)
    else:
        pb.location = Vector((0.0, 0.0, 0.0))
    if world_rot_deg is not None:
        r_world = Euler([math.radians(a) for a in world_rot_deg], 'XYZ').to_matrix()
        r_local = m_inv @ r_world @ m_rest
        pb.rotation_euler = r_local.to_euler('XYZ')
    else:
        pb.rotation_euler = Euler((0.0, 0.0, 0.0), 'XYZ')


def _add_nla_action_world(arm_obj, action_name, keyframes):
    act = bpy.data.actions.new(name=action_name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
    for frame, bone_map in sorted(keyframes.items()):
        for pb in arm_obj.pose.bones:
            loc, rot_deg = bone_map.get(pb.name, (None, None))
            _set_pose_world(pb, loc, rot_deg)
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = action_name
    track.mute = False
    strip = track.strips.new(action_name, int(min(keyframes.keys())), act)
    strip.name = action_name
    arm_obj.animation_data.action = None
    return act


def author_animations(arm_obj, anim_profile="two_handed_rifle", pelvis_z=0.88):
    """
    Authors 9 archetype-tailored skeletal NLA clips in World XYZ space:
    idle, walk, shoot, melee, cast, hit, stun, execute, death.
    Sign reference (facing -Y, +Z up, right -X, left +X):
      - torso/head/pelvis: +pitch_x leans forward (-Y), +yaw_z turns right shoulder forward.
      - arms/legs/cape: -pitch_x raises forward-up (-Y,+Z), +pitch_x swings back (+Y).
    """
    locked_two_hand = anim_profile in ("two_handed_rifle", "heavy_gun")

    # 1. IDLE (48f gentle breathing + subtle combat readiness)
    idle_mid = {
        "pelvis": ((0, 0, 0.022), None),
        "torso": (None, (2.2, 0, 0)),
        "head": (None, (-1.8, 0, 3.0)),
        "cape": (None, (5.0, 0, 0)),
    }
    if locked_two_hand:
        idle_mid["arm_R"] = (None, (-2.5, 0, 0))
        idle_mid["arm_L"] = (None, (-2.5, 0, 0))
    else:
        idle_mid["arm_R"] = (None, (-3.0, 0, 0))
        idle_mid["arm_L"] = (None, (2.5, 0, 0))
    _add_nla_action_world(arm_obj, "idle", {1: {}, 25: idle_mid, 49: {}})

    # 2. WALK (24f — locked arms for two-handed rifles so left hand never rips off!)
    if locked_two_hand:
        w1 = {"pelvis": ((0, 0, 0.04), None), "leg_L": (None, (-22, 0, 0)), "leg_R": (None, (22, 0, 0)),
              "arm_R": (None, (-4, 0, 0)), "arm_L": (None, (-4, 0, 0)),
              "torso": (None, (6, 0, 3)), "cape": (None, (18, 0, 0))}
        w2 = {"pelvis": ((0, 0, 0.04), None), "leg_L": (None, (22, 0, 0)), "leg_R": (None, (-22, 0, 0)),
              "arm_R": (None, (2, 0, 0)), "arm_L": (None, (2, 0, 0)),
              "torso": (None, (6, 0, -3)), "cape": (None, (22, 0, 0))}
    else:
        w1 = {"pelvis": ((0, 0, 0.04), None), "leg_L": (None, (-24, 0, 0)), "leg_R": (None, (24, 0, 0)),
              "arm_R": (None, (-18, 0, 0)), "arm_L": (None, (18, 0, 0)),
              "torso": (None, (5, 0, 4)), "cape": (None, (18, 0, 0))}
        w2 = {"pelvis": ((0, 0, 0.04), None), "leg_L": (None, (24, 0, 0)), "leg_R": (None, (-24, 0, 0)),
              "arm_R": (None, (18, 0, 0)), "arm_L": (None, (-18, 0, 0)),
              "torso": (None, (5, 0, -4)), "cape": (None, (22, 0, 0))}
    _add_nla_action_world(arm_obj, "walk", {1: w1, 13: w2, 25: w1})

    # 3-5 & 8. ARCHETYPE-SPECIFIC SHOOT, MELEE, CAST & EXECUTE
    default_exec = {
        1: {},
        8: {"pelvis": ((0, 0.06, 0.22), None), "torso": (None, (-12, 0, -22)), "arm_R": (None, (-116, 14, 0)), "cape": (None, (28, 0, 0))},
        14: {"pelvis": ((0, -0.22, -0.04), None), "torso": (None, (22, 0, 20)), "arm_R": (None, (36, -16, 0)), "cape": (None, (36, 0, 0))},
        18: {"pelvis": ((0, -0.18, -0.02), None), "torso": (None, (18, 0, 16)), "arm_R": (None, (28, -12, 0)), "cape": (None, (26, 0, 0))},
        28: {},
    }

    if anim_profile == "sword_and_bolter":
        shoot_kf = {
            1: {},
            5: {"torso": (None, (2, 0, -10)), "arm_L": (None, (-30, 0, 0)), "arm_R": (None, (10, 8, 0))},
            8: {"torso": (None, (-4, 0, -10)), "arm_L": ((0, 0.055, 0), (-37, 0, 0)), "arm_R": (None, (12, 8, 0))},
            10: {"torso": (None, (2, 0, -10)), "arm_L": (None, (-30, 0, 0)), "arm_R": (None, (10, 8, 0))},
            13: {"torso": (None, (-4, 0, -10)), "arm_L": ((0, 0.055, 0), (-37, 0, 0)), "arm_R": (None, (12, 8, 0))},
            17: {"torso": (None, (2, 0, -10)), "arm_L": (None, (-28, 0, 0)), "arm_R": (None, (8, 6, 0))},
            24: {},
        }
        melee_kf = {
            1: {},
            6: {"torso": (None, (-6, 0, -26)), "arm_R": (None, (-86, 18, 0)), "arm_L": (None, (-12, -10, 0)), "cape": (None, (18, 0, 0))},
            10: {"pelvis": ((0, -0.14, 0), None), "torso": (None, (14, 0, 22)), "arm_R": (None, (24, -16, 0)), "arm_L": (None, (16, -12, 0)), "cape": (None, (28, 0, 0))},
            14: {"pelvis": ((0, -0.10, 0), None), "torso": (None, (10, 0, 14)), "arm_R": (None, (16, -10, 0)), "cape": (None, (16, 0, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            10: {"torso": (None, (-8, 0, -6)), "head": (None, (-10, 0, 0)), "arm_R": (None, (-108, 12, 0)), "arm_L": (None, (-26, -8, 0)), "cape": (None, (16, 0, 0))},
            16: {"torso": (None, (-10, 0, -6)), "head": (None, (-12, 0, 0)), "arm_R": (None, (-114, 16, 0)), "arm_L": (None, (-30, -10, 0)), "cape": (None, (22, 0, 0))},
            28: {},
        }
        exec_kf = default_exec

    elif anim_profile == "two_handed_rifle":
        # Rest rifles point forward-left (+16 deg): torso yaw -16 deg aligns barrel dead ahead (-Y)!
        shoot_kf = {
            1: {},
            5: {"torso": (None, (2, 0, -16)), "arm_R": (None, (-14, 0, 0)), "arm_L": (None, (-14, 0, 0))},
            8: {"torso": (None, (-5, 0, -16)), "arm_R": ((0, 0.055, 0), (-21, 0, 0)), "arm_L": ((0, 0.055, 0), (-21, 0, 0))},
            11: {"torso": (None, (2, 0, -16)), "arm_R": (None, (-14, 0, 0)), "arm_L": (None, (-14, 0, 0))},
            14: {"torso": (None, (-5, 0, -16)), "arm_R": ((0, 0.055, 0), (-21, 0, 0)), "arm_L": ((0, 0.055, 0), (-21, 0, 0))},
            18: {"torso": (None, (2, 0, -16)), "arm_R": (None, (-12, 0, 0)), "arm_L": (None, (-12, 0, 0))},
            24: {},
        }
        melee_kf = {
            1: {},
            6: {"torso": (None, (-6, 0, -18)), "arm_R": (None, (12, 0, 0)), "arm_L": (None, (12, 0, 0))},
            11: {"pelvis": ((0, -0.14, 0), None), "torso": (None, (14, 0, -8)), "arm_R": (None, (-30, 0, 0)), "arm_L": (None, (-30, 0, 0))},
            20: {},
        }
        cast_kf = {
            1: {},
            9: {"torso": (None, (-8, 0, 0)), "head": (None, (-8, 0, 0)), "arm_R": (None, (-26, 0, 0)), "arm_L": (None, (-26, 0, 0)), "cape": (None, (14, 0, 0))},
            15: {"torso": (None, (-10, 0, 0)), "head": (None, (-12, 0, 0)), "arm_R": (None, (-32, 0, 0)), "arm_L": (None, (-32, 0, 0)), "cape": (None, (20, 0, 0))},
            26: {},
        }
        exec_kf = {
            1: {},
            8: {"pelvis": ((0, 0.05, 0.16), None), "torso": (None, (-10, 0, -18)), "arm_R": (None, (18, 0, 0)), "arm_L": (None, (18, 0, 0))},
            14: {"pelvis": ((0, -0.22, -0.02), None), "torso": (None, (20, 0, -6)), "arm_R": (None, (-42, 0, 0)), "arm_L": (None, (-42, 0, 0))},
            28: {},
        }

    elif anim_profile == "heavy_gun":
        # Heavy guns point forward-left (+14 deg): torso yaw -14 deg aligns barrels dead ahead (-Y)!
        shoot_kf = {
            1: {},
            5: {"pelvis": ((0, 0, -0.05), None), "torso": (None, (4, 0, -14)), "arm_R": (None, (-12, 0, 0)), "arm_L": (None, (-12, 0, 0))},
            7: {"pelvis": ((0, 0.02, -0.06), None), "torso": (None, (-3, 0, -14)), "arm_R": ((0, 0.06, 0), (-18, 0, 0)), "arm_L": ((0, 0.06, 0), (-18, 0, 0))},
            10: {"pelvis": ((0, 0, -0.05), None), "torso": (None, (4, 0, -14)), "arm_R": (None, (-12, 0, 0)), "arm_L": (None, (-12, 0, 0))},
            12: {"pelvis": ((0, 0.02, -0.06), None), "torso": (None, (-3, 0, -14)), "arm_R": ((0, 0.06, 0), (-18, 0, 0)), "arm_L": ((0, 0.06, 0), (-18, 0, 0))},
            15: {"pelvis": ((0, 0, -0.05), None), "torso": (None, (4, 0, -14)), "arm_R": (None, (-12, 0, 0)), "arm_L": (None, (-12, 0, 0))},
            17: {"pelvis": ((0, 0.02, -0.06), None), "torso": (None, (-3, 0, -14)), "arm_R": ((0, 0.06, 0), (-18, 0, 0)), "arm_L": ((0, 0.06, 0), (-18, 0, 0))},
            26: {},
        }
        melee_kf = {
            1: {},
            7: {"torso": (None, (-6, 0, -24)), "arm_R": (None, (14, 0, 0)), "arm_L": (None, (14, 0, 0))},
            12: {"pelvis": ((0, -0.16, 0), None), "torso": (None, (16, 0, 12)), "arm_R": (None, (-32, 0, 0)), "arm_L": (None, (-32, 0, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            8: {"pelvis": ((0, 0, -0.09), None), "torso": (None, (6, 0, -12)), "arm_R": (None, (-14, 0, 0)), "arm_L": (None, (-14, 0, 0))},
            18: {"pelvis": ((0, 0, -0.09), None), "torso": (None, (6, 0, 12)), "arm_R": (None, (-14, 0, 0)), "arm_L": (None, (-14, 0, 0))},
            28: {},
        }
        exec_kf = {
            1: {},
            8: {"pelvis": ((0, 0.04, 0.14), None), "torso": (None, (-10, 0, -22)), "arm_R": (None, (16, 0, 0)), "arm_L": (None, (16, 0, 0))},
            14: {"pelvis": ((0, -0.22, -0.04), None), "torso": (None, (22, 0, 16)), "arm_R": (None, (-40, 0, 0)), "arm_L": (None, (-40, 0, 0))},
            28: {},
        }

    elif anim_profile == "dual_melee":
        shoot_kf = {
            1: {},
            6: {"torso": (None, (-6, 0, -18)), "arm_L": (None, (32, -16, 0)), "arm_R": (None, (14, 14, 0))},
            11: {"pelvis": ((0, -0.10, 0), None), "torso": (None, (12, 0, 18)), "arm_L": (None, (-74, -6, 0)), "arm_R": (None, (18, 12, 0))},
            20: {},
        }
        melee_kf = {
            1: {},
            6: {"torso": (None, (-8, 0, 0)), "arm_R": (None, (16, 28, 0)), "arm_L": (None, (16, -28, 0)), "cape": (None, (16, 0, 0))},
            10: {"pelvis": ((0, -0.18, 0), None), "torso": (None, (16, 0, 0)), "arm_R": (None, (-58, -24, 0)), "arm_L": (None, (-58, 24, 0)), "cape": (None, (30, 0, 0))},
            14: {"pelvis": ((0, -0.14, -0.04), None), "torso": (None, (20, 0, 0)), "arm_R": (None, (16, 20, 0)), "arm_L": (None, (16, -20, 0)), "cape": (None, (20, 0, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            9: {"pelvis": ((0, 0, -0.14), None), "torso": (None, (14, 0, 0)), "arm_R": (None, (-36, -22, 0)), "arm_L": (None, (-36, 22, 0))},
            15: {"pelvis": ((0, 0, 0.04), None), "torso": (None, (-10, 0, 0)), "arm_R": (None, (-48, 38, 0)), "arm_L": (None, (-48, -38, 0)), "cape": (None, (28, 0, 0))},
            26: {},
        }
        exec_kf = {
            1: {},
            8: {"pelvis": ((0, 0.06, 0.24), None), "torso": (None, (-14, 0, 0)), "arm_R": (None, (-110, 20, 0)), "arm_L": (None, (-110, -20, 0)), "cape": (None, (32, 0, 0))},
            14: {"pelvis": ((0, -0.24, -0.05), None), "torso": (None, (24, 0, 0)), "arm_R": (None, (26, -18, 0)), "arm_L": (None, (26, 18, 0)), "cape": (None, (38, 0, 0))},
            28: {},
        }

    elif anim_profile == "staff_psyker":
        shoot_kf = {
            1: {},
            6: {"torso": (None, (-4, 0, -10)), "arm_R": (None, (-34, 8, 0)), "arm_L": (None, (-66, 0, 0))},
            10: {"torso": (None, (4, 0, -8)), "arm_R": (None, (-40, 8, 0)), "arm_L": ((0, 0.05, 0), (-74, 0, 0))},
            13: {"torso": (None, (-2, 0, -10)), "arm_R": (None, (-34, 8, 0)), "arm_L": (None, (-66, 0, 0))},
            16: {"torso": (None, (4, 0, -8)), "arm_R": (None, (-40, 8, 0)), "arm_L": ((0, 0.05, 0), (-74, 0, 0))},
            24: {},
        }
        melee_kf = {
            1: {},
            6: {"torso": (None, (-6, 0, -24)), "arm_R": (None, (-72, 20, 0)), "arm_L": (None, (-18, -14, 0))},
            11: {"pelvis": ((0, -0.14, 0), None), "torso": (None, (14, 0, 22)), "arm_R": (None, (20, -16, 0)), "arm_L": (None, (12, -10, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            9: {"torso": (None, (-10, 0, -8)), "head": (None, (-12, 0, 0)), "arm_R": (None, (-88, 12, 0)), "arm_L": (None, (-72, -10, 0)), "cape": (None, (18, 0, 0))},
            14: {"pelvis": ((0, -0.08, 0.02), None), "torso": (None, (10, 0, 6)), "head": (None, (4, 0, 0)), "arm_R": (None, (-58, 10, 0)), "arm_L": (None, (-82, 0, 0)), "cape": (None, (28, 0, 0))},
            28: {},
        }
        exec_kf = default_exec

    elif anim_profile == "choppa_and_slugga":
        shoot_kf = {
            1: {},
            5: {"torso": (None, (2, 0, -12)), "arm_L": (None, (-42, 0, 0)), "arm_R": (None, (14, 12, 0))},
            8: {"torso": (None, (-4, 0, -12)), "arm_L": ((0, 0.05, 0), (-54, 0, 0)), "arm_R": (None, (16, 12, 0))},
            11: {"torso": (None, (2, 0, -12)), "arm_L": (None, (-42, 0, 0)), "arm_R": (None, (14, 12, 0))},
            13: {"torso": (None, (-4, 0, -12)), "arm_L": ((0, 0.05, 0), (-54, 0, 0)), "arm_R": (None, (16, 12, 0))},
            24: {},
        }
        melee_kf = {
            1: {},
            6: {"torso": (None, (-8, 0, -26)), "arm_R": (None, (-96, 16, 0)), "arm_L": (None, (16, -12, 0))},
            10: {"pelvis": ((0, -0.16, 0), None), "torso": (None, (18, 0, 22)), "arm_R": (None, (30, -12, 0)), "arm_L": (None, (18, -10, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            10: {"torso": (None, (-12, 0, 0)), "head": (None, (-20, 0, 0)), "arm_R": (None, (-92, 22, 0)), "arm_L": (None, (-76, -22, 0))},
            16: {"torso": (None, (-14, 0, 0)), "head": (None, (-24, 0, 0)), "arm_R": (None, (-98, 26, 0)), "arm_L": (None, (-82, -26, 0))},
            26: {},
        }
        exec_kf = default_exec

    elif anim_profile == "heavy_right_gun_left_klaw":
        shoot_kf = {
            1: {},
            5: {"torso": (None, (2, 0, 6)), "arm_R": (None, (-24, 0, 0)), "arm_L": (None, (-10, -18, 0))},
            7: {"torso": (None, (-4, 0, 6)), "arm_R": ((0, 0.055, 0), (-31, 0, 0)), "arm_L": (None, (-8, -18, 0))},
            10: {"torso": (None, (2, 0, 6)), "arm_R": (None, (-24, 0, 0)), "arm_L": (None, (-10, -18, 0))},
            12: {"torso": (None, (-4, 0, 6)), "arm_R": ((0, 0.055, 0), (-31, 0, 0)), "arm_L": (None, (-8, -18, 0))},
            15: {"torso": (None, (2, 0, 6)), "arm_R": (None, (-24, 0, 0)), "arm_L": (None, (-10, -18, 0))},
            17: {"torso": (None, (-4, 0, 6)), "arm_R": ((0, 0.055, 0), (-31, 0, 0)), "arm_L": (None, (-8, -18, 0))},
            26: {},
        }
        melee_kf = {
            1: {},
            7: {"torso": (None, (-6, 0, 24)), "arm_L": (None, (-82, -22, 0)), "arm_R": (None, (14, 14, 0))},
            12: {"pelvis": ((0, -0.18, 0), None), "torso": (None, (16, 0, -22)), "arm_L": (None, (28, 16, 0)), "arm_R": (None, (10, 14, 0))},
            24: {},
        }
        cast_kf = {
            1: {},
            10: {"torso": (None, (-12, 0, 0)), "head": (None, (-20, 0, 0)), "arm_R": (None, (-88, 22, 0)), "arm_L": (None, (-88, -22, 0))},
            16: {"torso": (None, (-14, 0, 0)), "head": (None, (-24, 0, 0)), "arm_R": (None, (-94, 24, 0)), "arm_L": (None, (-94, -24, 0))},
            28: {},
        }
        exec_kf = {
            1: {},
            8: {"pelvis": ((0, 0.06, 0.22), None), "torso": (None, (-14, 0, 22)), "arm_L": (None, (-110, -18, 0)), "arm_R": (None, (16, 16, 0))},
            14: {"pelvis": ((0, -0.22, -0.04), None), "torso": (None, (24, 0, -20)), "arm_L": (None, (34, 16, 0)), "arm_R": (None, (18, 14, 0))},
            28: {},
        }

    else:  # "quad_melee" / "quad_melee_psyker"
        shoot_kf = {
            1: {},
            6: {"pelvis": ((0, 0.06, -0.06), None), "torso": (None, (12, 0, 0)), "arm_R": (None, (-52, 18, 0)), "arm_L": (None, (-52, -18, 0))},
            11: {"pelvis": ((0, -0.18, 0.02), None), "torso": (None, (20, 0, 0)), "arm_R": (None, (26, -14, 0)), "arm_L": (None, (26, 14, 0))},
            20: {},
        }
        melee_kf = {
            1: {},
            6: {"pelvis": ((0, 0.08, -0.10), None), "torso": (None, (14, 0, 0)), "arm_R": (None, (-78, 22, 0)), "arm_L": (None, (-78, -22, 0))},
            11: {"pelvis": ((0, -0.24, 0.06), None), "torso": (None, (22, 0, 0)), "arm_R": (None, (36, -16, 0)), "arm_L": (None, (36, 16, 0))},
            22: {},
        }
        cast_kf = {
            1: {},
            9: {"pelvis": ((0, 0, 0.08), None), "torso": (None, (-14, 0, 0)), "head": (None, (-24, 0, 0)), "arm_R": (None, (-52, 36, 0)), "arm_L": (None, (-52, -36, 0))},
            13: {"pelvis": ((0, -0.04, 0.10), None), "torso": (None, (-18, 0, 0)), "head": (None, (-28, 0, 0)), "arm_R": (None, (-58, 42, 0)), "arm_L": (None, (-58, -42, 0))},
            17: {"pelvis": ((0, 0, 0.08), None), "torso": (None, (-12, 0, 0)), "head": (None, (-20, 0, 0)), "arm_R": (None, (-50, 34, 0)), "arm_L": (None, (-50, -34, 0))},
            28: {},
        }
        exec_kf = {
            1: {},
            8: {"pelvis": ((0, 0.06, 0.24), None), "torso": (None, (-10, 0, 0)), "arm_R": (None, (-108, 20, 0)), "arm_L": (None, (-108, -20, 0))},
            14: {"pelvis": ((0, -0.26, -0.04), None), "torso": (None, (26, 0, 0)), "arm_R": (None, (38, -18, 0)), "arm_L": (None, (38, 18, 0))},
            28: {},
        }

    _add_nla_action_world(arm_obj, "shoot", shoot_kf)
    _add_nla_action_world(arm_obj, "melee", melee_kf)
    _add_nla_action_world(arm_obj, "cast", cast_kf)
    _add_nla_action_world(arm_obj, "execute", exec_kf)

    # 6. HIT (14f crisp stagger-back + flinch)
    hit_arms = (-12, 0, 0) if locked_two_hand else (18, 0, 0)
    _add_nla_action_world(arm_obj, "hit", {
        1: {},
        4: {"pelvis": ((0, 0.12, -0.04), None), "torso": (None, (-16, 0, -8)), "head": (None, (-12, 0, 10)),
            "arm_R": (None, hit_arms if locked_two_hand else (18, 14, 0)),
            "arm_L": (None, hit_arms if locked_two_hand else (18, -14, 0)), "cape": (None, (16, 0, 0))},
        14: {},
    })

    # 7. STUN (32f Chaos Gate kneeling sway)
    _add_nla_action_world(arm_obj, "stun", {
        1: {"pelvis": ((0, 0, -0.24), None), "torso": (None, (26, 0, -4)), "head": (None, (22, 0, 6)),
            "arm_R": (None, (18, 14, 0)), "arm_L": (None, (18, -14, 0)),
            "leg_R": (None, (28, 0, 0)), "leg_L": (None, (-24, 0, 0))},
        17: {"pelvis": ((0, 0, -0.28), None), "torso": (None, (30, 0, 4)), "head": (None, (26, 0, -6)),
             "arm_R": (None, (22, 18, 0)), "arm_L": (None, (22, -18, 0)),
             "leg_R": (None, (28, 0, 0)), "leg_L": (None, (-24, 0, 0))},
        33: {"pelvis": ((0, 0, -0.24), None), "torso": (None, (26, 0, -4)), "head": (None, (22, 0, 6)),
             "arm_R": (None, (18, 14, 0)), "arm_L": (None, (18, -14, 0)),
             "leg_R": (None, (28, 0, 0)), "leg_L": (None, (-24, 0, 0))},
    })

    # 9. DEATH (30f collapse cleanly backward onto ground z ~= 0.22 without sinking!)
    drop_z = -max(0.25, pelvis_z - 0.22)
    _add_nla_action_world(arm_obj, "death", {
        1: {},
        10: {"pelvis": ((0, 0.14, -0.10), (-26, 0, 0)), "torso": (None, (-16, 0, 10)),
             "arm_R": (None, (-36, 26, 0)), "arm_L": (None, (-36, -26, 0))},
        30: {"pelvis": ((0, 0.56, drop_z), (-86, 0, 6)), "torso": (None, (-4, 0, 8)),
             "arm_R": (None, (-20, 42, 0)), "arm_L": (None, (-18, -42, 0))},
    })


# ---------------------------------------------------------------------------
# 4-Angle Cycles Studio Turntable & 2x2 Action Strip Renderers
# ---------------------------------------------------------------------------

def _ensure_studio_rig(target_z=1.18, radius=4.3):
    scene = bpy.context.scene
    if scene.world is None:
        world = bpy.data.worlds.new("StudioWorld")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs["Color"].default_value = (0.045, 0.048, 0.056, 1.0)
            bg.inputs["Strength"].default_value = 0.9

    if bpy.data.objects.get("StudioPedestal") is None:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1.22, depth=0.14, location=(0, 0, -0.07))
        ped = bpy.context.active_object
        ped.name = "StudioPedestal"
        pmat = bpy.data.materials.new("PedestalMat")
        pmat.use_nodes = True
        pbsdf = pmat.node_tree.nodes.get("Principled BSDF")
        pbsdf.inputs["Base Color"].default_value = (0.10, 0.105, 0.115, 1.0)
        pbsdf.inputs["Roughness"].default_value = 0.62
        ped.data.materials.append(pmat)

    def add_area(name, loc, target, energy, color, sz):
        if bpy.data.objects.get(name) is not None:
            return
        ld = bpy.data.lights.new(name, type='AREA')
        ld.energy = energy
        ld.color = color
        ld.size = sz
        lo = bpy.data.objects.new(name, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        d = (Vector(target) - Vector(loc)).normalized()
        lo.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

    tgt = (0.0, 0.0, target_z)
    add_area("KeyLight", (-3.0, -3.6, 3.6), tgt, 260.0, (1.0, 0.90, 0.76), 2.5)
    add_area("FillLight", (4.0, -2.6, 2.2), tgt, 92.0, (0.64, 0.78, 1.0), 3.0)
    add_area("RimLight", (1.2, 4.2, 3.4), tgt, 290.0, (1.0, 0.80, 0.52), 2.2)

    cam = bpy.data.objects.get("TurntableCam")
    if cam is None:
        cd = bpy.data.cameras.new("TurntableCam")
        cd.lens = 52.0
        cam = bpy.data.objects.new("TurntableCam", cd)
        scene.collection.objects.link(cam)
    scene.camera = cam
    return cam


def render_turntable_sheet(out_png_path, target_z=1.18, radius=4.3, size=640, samples=28):
    scene = bpy.context.scene
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.samples = samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.25

    cam = _ensure_studio_rig(target_z, radius)
    tgt = (0.0, 0.0, target_z)
    angles_deg = [0.0, -38.0, -90.0, 180.0]  # Front, Hero 3/4, Right Side, Back
    quads = []
    tmp_dir = tempfile.mkdtemp(prefix="da_tt_")
    for idx, ang_d in enumerate(angles_deg):
        ang = math.radians(ang_d)
        cx = math.sin(ang) * radius
        cy = -math.cos(ang) * radius
        cz = target_z + (0.58 if idx != 2 else 0.35)
        cam.location = Vector((cx, cy, cz))
        d = (Vector(tgt) - cam.location).normalized()
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        tmp_path = os.path.join(tmp_dir, f"q{idx}.png")
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)

        img = bpy.data.images.load(tmp_path)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4))
        quads.append(arr)
        bpy.data.images.remove(img)

    top = np.concatenate([quads[0], quads[1]], axis=1)
    bot = np.concatenate([quads[2], quads[3]], axis=1)
    grid = np.concatenate([bot, top], axis=0)
    gold_col = np.array([0.78, 0.62, 0.28, 1.0], dtype=np.float32)
    grid[size - 2:size + 2, :, :] = gold_col
    grid[:, size - 2:size + 2, :] = gold_col

    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    out_img = bpy.data.images.new("TurntableSheet", width=size * 2, height=size * 2, alpha=False)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = out_png_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[TURNTABLE] Saved 2x2 studio sheet: {out_png_path}")


def render_action_strip(arm_obj, out_png_path, target_z=1.18, radius=4.2, size=512, samples=16):
    """Renders 2x2 pose proof sheet: idle f1, shoot f8, melee f10, cast f14 from hero 3/4 view."""
    if arm_obj is None or arm_obj.animation_data is None:
        return
    scene = bpy.context.scene
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.cycles.samples = samples
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = 0.25

    cam = _ensure_studio_rig(target_z, radius)
    tgt = (0.0, 0.0, target_z)
    ang = math.radians(-38.0)
    cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, target_z + 0.52))
    d = (Vector(tgt) - cam.location).normalized()
    cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()

    # Mute NLA tracks while sampling individual actions directly
    saved_mute = {}
    for tr in arm_obj.animation_data.nla_tracks:
        saved_mute[tr.name] = tr.mute
        tr.mute = True

    shots = [("idle", 1), ("shoot", 8), ("melee", 10), ("cast", 14)]
    quads = []
    tmp_dir = tempfile.mkdtemp(prefix="da_act_")
    for idx, (act_name, frame) in enumerate(shots):
        act = bpy.data.actions.get(act_name)
        arm_obj.animation_data.action = act
        scene.frame_set(frame)
        tmp_path = os.path.join(tmp_dir, f"a{idx}.png")
        scene.render.filepath = tmp_path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(tmp_path)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((size, size, 4))
        quads.append(arr)
        bpy.data.images.remove(img)

    arm_obj.animation_data.action = None
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    scene.frame_set(1)

    top = np.concatenate([quads[0], quads[1]], axis=1)
    bot = np.concatenate([quads[2], quads[3]], axis=1)
    grid = np.concatenate([bot, top], axis=0)
    cyan_col = np.array([0.28, 0.78, 0.92, 1.0], dtype=np.float32)
    grid[size - 2:size + 2, :, :] = cyan_col
    grid[:, size - 2:size + 2, :] = cyan_col

    os.makedirs(os.path.dirname(out_png_path), exist_ok=True)
    out_img = bpy.data.images.new("ActionSheet", width=size * 2, height=size * 2, alpha=False)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = out_png_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[ACTION_STRIP] Saved 2x2 action proof sheet: {out_png_path}")
