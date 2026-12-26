"""
Dark Angels: Shadow Crusade 3D — V2 Hard-Surface Xenos & Cultist Production Module
Covers ALL 7 non-Marine enemies to the EXACT same CHARACTER_ART_STANDARD.md V2 bar:
- Orks: ork_boy, ork_loota, ork_nob, ork_warboss (hulking hunched scrap-iron warriors)
- Chaos Cultist: cultist (lean grimdark hooded gas-mask rifleman)
- Tyranids: genestealer, broodlord (4-armed obsidian-indigo bio-armored apex predators)

Reuses MatRegistry, shading, UV pack, Cycles PBR bake, naming audit, and QC renderers
from blender_master_marine.py. Every asset exports 11 skeletal NLA clips (RIG_* bones),
zero default names, zero tangent warnings, and crisp weighted hard-surface normals.
"""

import math
import os
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

import blender_master_marine as mm


def _make_xenos_skin_mat(reg, name, hex_col, dark_hex, rough_base=0.62, met=0.04):
    base_col, dark_col = mm.hex_to_linear(hex_col), mm.hex_to_linear(dark_hex)
    wear_col = mm.mix_col_const(base_col, (0.72, 0.72, 0.62, 1.0), 0.25)
    mat, nt, bsdf, _, obj_co, geom, ao_sock = mm._new_mat_tree(name)
    n_m = mm._noise(nt, 6.0, 6.0, 0.62, obj_co)
    n_p = mm._noise(nt, 36.0, 8.0, 0.74, obj_co)
    col = mm._mix_rgba(nt, mm._ramp(nt, n_m, [(0.22, 0.0), (0.80, 0.36)]), base_col, dark_col)
    col = mm._mix_rgba(nt, mm._ramp(nt, ao_sock, [(0.18, 0.85), (0.78, 0.0)]), col, mm.scale_rgba(dark_col, 0.65))
    col = mm._mix_rgba(nt, mm._bevel_edge_mask(nt, geom, 0.014, n_p), col, wear_col)
    rough = mm._mix_float(nt, n_p, max(0.32, rough_base - 0.10), min(0.92, rough_base + 0.14))
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = met
    nt.links.new(mm._bump(nt, n_p, 0.16, 0.008), bsdf.inputs["Normal"])
    return reg.register(mat, col, rough, met)


def _make_hazard_mat(reg, name="MAT_Armor_Hazard"):
    y_col, b_col = mm.hex_to_linear("#B8861B"), mm.hex_to_linear("#161618")
    mat, nt, bsdf, _, obj_co, geom, ao_sock = mm._new_mat_tree(name)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = 9.0
    nt.links.new(obj_co, wave.inputs["Vector"])
    stripe = mm._ramp(nt, wave.outputs["Fac"], [(0.45, 0.0), (0.55, 1.0)])
    n_s = mm._noise(nt, 26.0, 9.0, 0.78, obj_co)
    col = mm._mix_rgba(nt, stripe, b_col, y_col)
    col = mm._mix_rgba(nt, mm._ramp(nt, ao_sock, [(0.18, 0.82), (0.78, 0.0)]), col, mm.scale_rgba(b_col, 0.6))
    col = mm._mix_rgba(nt, mm._bevel_edge_mask(nt, geom, 0.014, n_s), col, mm.hex_to_linear("#6A6D6C"))
    rough = mm._mix_float(nt, n_s, 0.36, 0.62)
    met = mm._mix_float(nt, mm._bevel_edge_mask(nt, geom, 0.014, n_s), 0.25, 0.85)
    nt.links.new(col, bsdf.inputs["Base Color"])
    nt.links.new(rough, bsdf.inputs["Roughness"])
    nt.links.new(met, bsdf.inputs["Metallic"])
    nt.links.new(mm._bump(nt, n_s, 0.14, 0.006), bsdf.inputs["Normal"])
    return reg.register(mat, col, rough, met)


def _finalize_xenos(unit_id, all_meshes, weight_reg, reg, arm_obj, total_tris, min_tris, max_tris,
                    out_glb_path, out_blend_path, qc_render_png, bake_res, cam_z=1.15, cam_r=4.65):
    print("\n" + "=" * 72)
    print(f"[XENOS/CULTIST V2] {unit_id} | {total_tris} tris (target {min_tris}-{max_tris})")
    print("=" * 72)
    assert min_tris <= total_tris <= max_tris, f"{unit_id} tris={total_tris} out of [{min_tris}, {max_tris}]"
    mm._audit_naming(all_meshes, arm_obj, reg)
    if out_blend_path:
        os.makedirs(os.path.dirname(out_blend_path), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out_blend_path)
    if out_glb_path:
        os.makedirs(os.path.dirname(out_glb_path), exist_ok=True)
        mm._export_glb(arm_obj, all_meshes, out_glb_path, total_tris)
    if qc_render_png:
        mm.render_cycles_sheet(qc_render_png, target_z=cam_z, radius=cam_r, size=640, samples=22)


def _apply_mods_and_tri(all_meshes):
    total_tris = 0
    for obj in all_meshes:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        for mod in list(obj.modifiers):
            bpy.ops.object.modifier_apply(modifier=mod.name)
        tri = obj.modifiers.new("Triangulate", 'TRIANGULATE')
        tri.quad_method, tri.ngon_method = 'BEAUTY', 'BEAUTY'
        if hasattr(tri, "keep_custom_normals"):
            tri.keep_custom_normals = True
        bpy.ops.object.modifier_apply(modifier=tri.name)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        obj.data.name = obj.name + "_Mesh"
        total_tris += sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    return total_tris


def _build_humanoid_rig_and_skin(name, col, all_meshes, weight_reg, pelvis_z, spine_z, chest_z, neck_z, head_z,
                                 hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L,
                                 sh_R, sh_L, elbow_R, elbow_L, hand_R, hand_L):
    arm_data = bpy.data.armatures.new(f"{name}_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    def ab(bn, h, t, p=None, conn=False):
        b = arm_data.edit_bones.new(bn)
        b.head, b.tail, b.roll = Vector(h), Vector(t), 0.0
        if p is not None:
            b.parent, b.use_connect = p, conn
        return b

    br = ab("RIG_Root", (0, 0, 0), (0, 0, 0.25))
    bp = ab("RIG_Pelvis", (0, 0, pelvis_z), (0, 0, spine_z), br)
    bs = ab("RIG_Spine", (0, 0, spine_z), (0, 0, chest_z), bp, True)
    bc = ab("RIG_Chest", (0, 0, chest_z), (0, 0, neck_z), bs, True)
    bnk = ab("RIG_Neck", (0, 0, neck_z), (0, 0, neck_z + 0.10), bc, True)
    ab("RIG_Head", (0, 0, neck_z + 0.10), (0, 0, head_z), bnk, True)
    bshR = ab("RIG_Shoulder_R", (sh_R.x * 0.55, sh_R.y, chest_z + 0.16), sh_R, bc)
    buaR = ab("RIG_UpperArm_R", sh_R, elbow_R, bshR, True)
    bfaR = ab("RIG_Forearm_R", elbow_R, hand_R, buaR, True)
    bhaR = ab("RIG_Hand_R", hand_R, hand_R + Vector((0, -0.14, 0)), bfaR, True)
    ab("RIG_Weapon", hand_R, hand_R + Vector((0, -0.45, 0)), bhaR)
    bshL = ab("RIG_Shoulder_L", (sh_L.x * 0.55, sh_L.y, chest_z + 0.16), sh_L, bc)
    buaL = ab("RIG_UpperArm_L", sh_L, elbow_L, bshL, True)
    bfaL = ab("RIG_Forearm_L", elbow_L, hand_L, buaL, True)
    bhaL = ab("RIG_Hand_L", hand_L, hand_L + Vector((0, -0.14, 0)), bfaL, True)
    ab("RIG_Weapon_L", hand_L, hand_L + Vector((0, -0.35, 0)), bhaL)
    bthR = ab("RIG_Thigh_R", hip_R, knee_R, bp)
    bsnR = ab("RIG_Shin_R", knee_R, ankle_R, bthR, True)
    ab("RIG_Foot_R", ankle_R, (ankle_R.x, -0.22, 0.04), bsnR, True)
    bthL = ab("RIG_Thigh_L", hip_L, knee_L, bp)
    bsnL = ab("RIG_Shin_L", knee_L, ankle_L, bthL, True)
    ab("RIG_Foot_L", ankle_L, (ankle_L.x, -0.22, 0.04), bsnL, True)
    ab("RIG_Tabard", (0, -0.20, pelvis_z), (0, -0.24, 0.45), bp)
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
            vgp, vgt = obj.vertex_groups.new(name="RIG_Pelvis"), obj.vertex_groups.new(name="RIG_Tabard")
            for v in obj.data.vertices:
                t = max(0.0, min(1.0, (z_top - v.co.z) / max(0.01, z_top - z_bot)))
                w = t * t * (3.0 - 2.0 * t)
                vgp.add([v.index], 1.0 - w, 'REPLACE')
                vgt.add([v.index], w, 'REPLACE')
        elif wspec[0] == "SMOOTH_CABLE":
            _, ps, pe = wspec
            vgc, vgw = obj.vertex_groups.new(name="RIG_Chest"), obj.vertex_groups.new(name="RIG_Weapon")
            dv = pe - ps
            d2 = max(1e-5, dv.length_squared)
            for v in obj.data.vertices:
                t = max(0.0, min(1.0, (v.co - ps).dot(dv) / d2))
                w = t * t * (3.0 - 2.0 * t)
                vgc.add([v.index], 1.0 - w, 'REPLACE')
                vgw.add([v.index], w, 'REPLACE')
    return arm_obj


def _add_organic_limb(name, points, radii, segs, mat, col, weight_reg, bone):
    """Smooth tapered organic muscle/chitin limb connecting exact joint positions with zero gaps."""
    pts = [Vector(p) for p in points]
    bm = bmesh.new()
    rings = []
    prev_n = None
    for idx, p in enumerate(pts):
        t = ((pts[1] - pts[0]) if idx == 0 else (pts[-1] - pts[-2]) if idx == len(pts) - 1
             else (pts[idx + 1] - pts[idx - 1])).normalized()
        if prev_n is None:
            n = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))).normalized()
        else:
            n = prev_n - t * prev_n.dot(t)
            n = n.normalized() if n.length > 1e-4 else t.cross(Vector((0, 1, 0))).normalized()
        b = t.cross(n).normalized()
        prev_n = n
        rr = radii[idx]
        rings.append([bm.verts.new(p + (n * math.cos(a) + b * math.sin(a)) * rr)
                      for a in [(s / segs) * math.tau for s in range(segs)]])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = 0
    bm.faces.new(tuple(reversed(rings[0]))).material_index = 0
    bm.faces.new(tuple(rings[-1])).material_index = 0
    o = mm._new_mesh_obj(name, bm, [mat], col, smooth=True, sharp_angle_deg=68.0, bevel_w=0.0, weighted_normal=False)
    weight_reg[o.name] = bone
    return o


def _bm_add_curved_blade(bm, start, fwd_dir, up_dir, length, width, thick, curve_drop=0.14, segs=6, mat_idx=0):
    """Curved tapered organic talon / scything blade starting EXACTLY at wrist socket."""
    f = Vector(fwd_dir).normalized()
    u = Vector(up_dir).normalized()
    r = f.cross(u).normalized()
    u = r.cross(f).normalized()
    orig = Vector(start)
    rings = []
    for i in range(segs + 1):
        t = i / segs
        w = max(0.004, width * (1.0 - t * 0.90) * (1.0 + 0.25 * math.sin(t * math.pi)))
        th = max(0.003, thick * (1.0 - t * 0.85))
        c = orig + f * (t * length) - u * (t * t * curve_drop * length)
        rings.append([
            bm.verts.new(c + u * (w * 0.60)),
            bm.verts.new(c + r * (th * 0.50)),
            bm.verts.new(c - u * (w * 0.40)),
            bm.verts.new(c - r * (th * 0.50)),
        ])
    for i in range(segs):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((r0[s], r0[sn], r1[sn], r1[s])).material_index = mat_idx
    bm.faces.new(tuple(reversed(rings[0]))).material_index = mat_idx
    bm.faces.new(tuple(rings[-1])).material_index = mat_idx


def _add_arm_block(name, p0, p1, r0, r1, segs, mat, col, weight_reg, bone):
    v = Vector(p1) - Vector(p0)
    ln, mid = v.length, (Vector(p0) + Vector(p1)) * 0.5
    z_ax = v.normalized()
    x_ax = (Vector((0, 1, 0)) if abs(z_ax.y) < 0.85 else Vector((1, 0, 0))).cross(z_ax).normalized()
    y_ax = z_ax.cross(x_ax).normalized()
    bm = bmesh.new()
    mm._bm_add_loft(bm, [{"z": -ln * 0.45, "rx": r0, "ry": r0 * 0.94, "sq": 0.58},
                         {"z": 0.0, "rx": (r0 + r1) * 0.56, "ry": (r0 + r1) * 0.52, "sq": 0.62},
                         {"z": ln * 0.45, "rx": r1, "ry": r1 * 0.94, "sq": 0.58}], segs=segs, mat_idx=0)
    bmesh.ops.transform(bm, matrix=Matrix.Translation(mid) @ mm.basis_matrix(x_ax, y_ax, z_ax), verts=bm.verts)
    o = mm._new_mesh_obj(name, bm, [mat], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True)
    weight_reg[o.name] = bone
    return o


# ---------------------------------------------------------------------------
# 1. ORKS V2 (ork_boy, ork_loota, ork_nob, ork_warboss)
# ---------------------------------------------------------------------------

def build_ork_v2(variant="ork_boy", out_glb_path="", out_blend_path="", qc_render_png="", bake_res=1536):
    is_boss = (variant == "ork_warboss")
    is_nob = (variant == "ork_nob")
    is_loota = (variant == "ork_loota")
    s = 1.24 if is_boss else (1.08 if is_nob else 0.96)

    mm.clear_scene()
    mm.setup_cycles(samples=22, device_pref="CUDA")
    col = mm.ensure_collection(f"RIG_{variant}_Col")
    reg = mm.MatRegistry()
    steel_c = mm.hex_to_linear("#787D7B")
    mats = {
        "skin": _make_xenos_skin_mat(reg, "MAT_Skin_OrkGreen", "#3A5A24", "#18260E", 0.62, 0.02),
        "rust_red": mm._build_armor_mat(reg, "MAT_Armor_RustRed", "#6B251E", "#280C09", mm.hex_to_linear("#964236"), steel_c, 0.48, 0.25),
        "scrap": mm._build_metal_mat(reg, "MAT_Metal_ScrapIron", "#4E5250", "#1E201F", 0.44, 0.84),
        "brass": mm._build_metal_mat(reg, "MAT_Trim_OrkBrass", "#9A742C", "#422E0F", 0.36, 0.88),
        "hazard": _make_hazard_mat(reg, "MAT_Armor_Hazard"),
        "leather": mm._build_leather_mat(reg, "MAT_Leather_Harness", "#4B2A16", "#1E1008"),
        "bone": mm._build_armor_mat(reg, "MAT_Bone_Tusks", "#C7B88E", "#63573A", mm.hex_to_linear("#E4D8B4"), mm.hex_to_linear("#A6966C"), 0.56, 0.04),
        "eye_fx": mm._build_emissive_mat(reg, "MAT_FX_OrkEyes", "#FF3418" if not is_loota else "#22E4FF", "#FFB892" if not is_loota else "#C4F8FF", 2.5),
    }

    weight_reg, all_meshes = {}, []
    track = lambda o: all_meshes.append(o) or o

    pelvis_z, knee_z, ankle_z = 0.88 * s, 0.50 * s, 0.14 * s
    sh_x, sh_y, sh_z = 0.44 * s, -0.06 * s, 1.44 * s
    hip_R, hip_L = Vector((-0.24 * s, 0.0, pelvis_z)), Vector((0.24 * s, 0.0, pelvis_z))
    knee_R, knee_L = Vector((-0.26 * s, -0.06 * s, knee_z)), Vector((0.26 * s, -0.06 * s, knee_z))
    ankle_R, ankle_L = Vector((-0.29 * s, 0.01 * s, ankle_z)), Vector((0.29 * s, 0.01 * s, ankle_z))
    sh_R, sh_L = Vector((-sh_x, sh_y, sh_z)), Vector((sh_x, sh_y, sh_z))
    grip_R = Vector((-0.52 * s, -0.34 * s, 1.12 * s)) if not is_loota else Vector((-0.18 * s, -0.32 * s, 1.24 * s))
    grip_L = Vector((0.50 * s, -0.36 * s, 1.16 * s)) if not is_loota else Vector((0.18 * s, -0.58 * s, 1.24 * s))
    elbow_R = mm.solve_two_bone_ik(sh_R, grip_R, 0.34 * s, 0.34 * s, Vector((-0.90, 0.35, -0.35)))
    elbow_L = mm.solve_two_bone_ik(sh_L, grip_L, 0.34 * s, 0.34 * s, Vector((0.90, -0.25 if is_loota else 0.35, -0.40)))

    # Heavy Stompy Legs & Bolted Scrap Greaves
    for side, ch, hp, kp, ap in ((-1.0, "R", hip_R, knee_R, ankle_R), (1.0, "L", hip_L, knee_L, ankle_L)):
        bm_b = bmesh.new()
        mm._bm_add_box(bm_b, (0.28 * s, 0.42 * s, 0.14 * s), loc=(ap.x, -0.06 * s, 0.07 * s), taper_top=(0.88, 0.86), mat_idx=0)
        for tx in (-0.08, 0.0, 0.08):
            mm._bm_add_box(bm_b, (0.04 * s, 0.06 * s, 0.05 * s), loc=(ap.x + tx * s, -0.28 * s, 0.04 * s), taper_top=(0.5, 0.5), mat_idx=1)
        track(mm._new_mesh_obj(f"ARM_Boot_{ch}", bm_b, [mats["leather"], mats["scrap"]], col, smooth=False, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg[f"ARM_Boot_{ch}"] = f"RIG_Foot_{ch}"

        bm_g = bmesh.new()
        mm._bm_add_loft(bm_g, [{"z": 0.13 * s, "rx": 0.165 * s, "ry": 0.175 * s, "sq": 0.72},
                               {"z": 0.48 * s, "rx": 0.140 * s, "ry": 0.148 * s, "sq": 0.74}], segs=10, loc=(ap.x, 0, 0), mat_idx=0)
        mm._bm_add_box(bm_g, (0.18 * s, 0.06 * s, 0.24 * s), loc=(ap.x, -0.155 * s, 0.34 * s), mat_idx=1 if is_boss else 2)
        track(mm._new_mesh_obj(f"ARM_Greave_{ch}", bm_g, [mats["rust_red"] if (is_boss or is_nob) else mats["leather"], mats["hazard"], mats["scrap"]],
                               col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg[f"ARM_Greave_{ch}"] = f"RIG_Shin_{ch}"

        bm_t = bmesh.new()
        mm._bm_add_loft(bm_t, [{"z": 0.48 * s, "rx": 0.145 * s, "ry": 0.152 * s, "sq": 0.68},
                               {"z": 0.88 * s, "rx": 0.175 * s, "ry": 0.182 * s, "sq": 0.68}], segs=10, loc=(hp.x, 0, 0), mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_Thigh_{ch}", bm_t, [mats["leather"]], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
        weight_reg[f"ARM_Thigh_{ch}"] = f"RIG_Thigh_{ch}"

    # Pelvis, Heavy Belt, Jawbone Buckle & Loincloth
    bm_p = bmesh.new()
    mm._bm_add_box(bm_p, (0.62 * s, 0.40 * s, 0.24 * s), loc=(0, 0, pelvis_z + 0.04 * s), mat_idx=0)
    mm._bm_add_box(bm_p, (0.68 * s, 0.44 * s, 0.11 * s), loc=(0, -0.02 * s, pelvis_z + 0.14 * s), mat_idx=1)
    mm._bm_add_box(bm_p, (0.20 * s, 0.09 * s, 0.15 * s), loc=(0, -0.24 * s, pelvis_z + 0.14 * s), mat_idx=2)
    track(mm._new_mesh_obj("ARM_Pelvis", bm_p, [mats["rust_red"], mats["leather"], mats["brass"]], col, smooth=False, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_Pelvis"] = "RIG_Pelvis"

    bm_lt = bmesh.new()
    mm._bm_add_box(bm_lt, (0.30 * s, 0.04 * s, 0.50 * s), loc=(0, -0.23 * s, pelvis_z - 0.18 * s), rot_deg=(6, 0, 0), taper_bot=(1.18, 0.8), mat_idx=0)
    track(mm._new_mesh_obj("DEC_Loincloth", bm_lt, [mats["rust_red"] if is_boss else mats["leather"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
    weight_reg["DEC_Loincloth"] = ("SMOOTH_TABARD", pelvis_z + 0.05 * s, 0.40 * s)

    # Hulking Hunched Muscular Torso + Bolted Scrap Cuirass (zero flat cardboard box!)
    bm_c = bmesh.new()
    mm._bm_add_loft(bm_c, [
        {"z": 1.00 * s, "rx": 0.30 * s, "ry": 0.24 * s, "oy": -0.02 * s, "sq": 0.62},
        {"z": 1.24 * s, "rx": 0.42 * s, "ry": 0.32 * s, "oy": -0.06 * s, "sq": 0.68},
        {"z": 1.50 * s, "rx": 0.46 * s, "ry": 0.34 * s, "oy": -0.08 * s, "sq": 0.68},
        {"z": 1.62 * s, "rx": 0.35 * s, "ry": 0.28 * s, "oy": -0.04 * s, "sq": 0.72},
    ], segs=12, mat_idx=0 if (is_boss or is_nob or is_loota) else 1)
    # Bolted angular front breastplate slabs!
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm_c, (0.28 * s, 0.10 * s, 0.32 * s), loc=(sx * 0.16 * s, -0.35 * s, 1.38 * s), rot_deg=(12, -sx * 6, sx * 14), mat_idx=2 if is_boss else 3)
    mm._bm_add_box(bm_c, (0.42 * s, 0.22 * s, 0.38 * s), loc=(0, 0.28 * s, 1.40 * s), mat_idx=3)
    if is_loota:
        mm._bm_add_cyl(bm_c, 0.12 * s, 0.11 * s, 0.34 * s, segs=10, loc=(0, 0.42 * s, 1.42 * s), mat_idx=4)
    track(mm._new_mesh_obj("ARM_ChestArmor", bm_c, [mats["rust_red"], mats["skin"], mats["hazard"], mats["scrap"], mats["brass"]],
                           col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.006, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_ChestArmor"] = "RIG_Chest"

    # Warboss Iconic Triple-Skull Trophy Bosspole (sculpted cranium, jaw, sockets, iron spikes)!
    if is_boss or is_nob:
        bm_bp = bmesh.new()
        poles = (-0.28, 0.0, 0.28) if is_boss else (0.0,)
        for px in poles:
            mm._bm_add_cyl(bm_bp, 0.026 * s, 0.020 * s, 0.78 * s, segs=6, loc=(px * s, 0.30 * s, 1.94 * s), mat_idx=0)
            mm._bm_add_cyl(bm_bp, 0.036 * s, 0.036 * s, 0.04 * s, segs=8, loc=(px * s, 0.30 * s, 2.20 * s), mat_idx=0)
            # Skull cranium + cheekbone + jawbone + dark recess eyes
            mm._bm_add_loft(bm_bp, [
                {"z": 2.22 * s, "rx": 0.056 * s, "ry": 0.062 * s, "oy": 0.28 * s, "sq": 0.58},
                {"z": 2.30 * s, "rx": 0.082 * s, "ry": 0.084 * s, "oy": 0.30 * s, "sq": 0.42},
                {"z": 2.38 * s, "rx": 0.068 * s, "ry": 0.072 * s, "oy": 0.31 * s, "sq": 0.38},
            ], segs=8, loc=(px * s, 0.0, 0.0), mat_idx=1)
            for ex in (-0.032, 0.032):
                mm._bm_add_box(bm_bp, (0.028 * s, 0.024 * s, 0.028 * s), loc=((px + ex) * s, 0.22 * s, 2.31 * s), mat_idx=0)
            mm._bm_add_box(bm_bp, (0.068 * s, 0.042 * s, 0.038 * s), loc=(px * s, 0.23 * s, 2.24 * s), mat_idx=1)
            # Top iron spike piercing trophy skull
            mm._bm_add_cyl(bm_bp, 0.018 * s, 0.003 * s, 0.14 * s, segs=6, loc=(px * s, 0.30 * s, 2.45 * s), mat_idx=0)
        mm._bm_add_box(bm_bp, (0.68 * s if is_boss else 0.24 * s, 0.05 * s, 0.05 * s), loc=(0, 0.30 * s, 1.98 * s), mat_idx=0)
        if is_boss:
            mm._bm_add_box(bm_bp, (0.62 * s, 0.04 * s, 0.04 * s), loc=(0, 0.30 * s, 2.12 * s), mat_idx=0)
        track(mm._new_mesh_obj("DEC_Bosspole", bm_bp, [mats["scrap"], mats["bone"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
        weight_reg["DEC_Bosspole"] = "RIG_Chest"

    # Fierce Snarling Ork Head + Heavy Iron Jaw + Ivory Tusks + Horns!
    hx, hy, hz = 0.0, -0.22 * s, 1.56 * s
    bm_h = bmesh.new()
    mm._bm_add_loft(bm_h, [{"z": 0.0, "rx": 0.15 * s, "ry": 0.16 * s, "sq": 0.70},
                           {"z": 0.16 * s, "rx": 0.175 * s, "ry": 0.185 * s, "oy": -0.02 * s, "sq": 0.72},
                           {"z": 0.28 * s, "rx": 0.14 * s, "ry": 0.15 * s, "sq": 0.74}], segs=10, loc=(hx, hy, hz), mat_idx=0)
    # Heavy overhanging brow & jutting iron/ork lower jaw
    mm._bm_add_box(bm_h, (0.30 * s, 0.10 * s, 0.06 * s), loc=(hx, hy - 0.14 * s, hz + 0.18 * s), rot_deg=(12, 0, 0), mat_idx=0)
    mm._bm_add_box(bm_h, (0.28 * s, 0.14 * s, 0.10 * s), loc=(hx, hy - 0.14 * s, hz + 0.05 * s), mat_idx=1 if (is_boss or is_nob) else 0)
    # Snarling tusks!
    for sx in (-1.0, 1.0):
        mm._bm_add_cyl(bm_h, 0.024 * s, 0.005 * s, 0.13 * s, segs=6, loc=(hx + sx * 0.095 * s, hy - 0.21 * s, hz + 0.095 * s), rot_deg=(24, sx * 16, 0), mat_idx=2)
    # Iron Mega-Helm cap & curved horns on Nob/Warboss
    if is_boss or is_nob or is_loota:
        mm._bm_add_box(bm_h, (0.33 * s, 0.31 * s, 0.11 * s), loc=(hx, hy + 0.01 * s, hz + 0.25 * s), mat_idx=1)
    if is_boss:
        mm._bm_add_horn(bm_h, -1.0, (hx - 0.15 * s, hy, hz + 0.26 * s), length=0.34 * s, r_base=0.042 * s, mat_idx=2)
        mm._bm_add_horn(bm_h,  1.0, (hx + 0.15 * s, hy, hz + 0.26 * s), length=0.34 * s, r_base=0.042 * s, mat_idx=2)
    track(mm._new_mesh_obj("ARM_OrkHead", bm_h, [mats["skin"], mats["scrap"], mats["bone"]], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
    weight_reg["ARM_OrkHead"] = "RIG_Head"

    bm_ey = bmesh.new()
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm_ey, (0.056 * s if not is_loota else 0.068 * s, 0.032 * s, 0.028 * s if not is_loota else 0.040 * s),
                       loc=(hx + sx * 0.065 * s, hy - 0.175 * s, hz + 0.145 * s), mat_idx=0)
    track(mm._new_mesh_obj("FX_OrkEyes", bm_ey, [mats["eye_fx"]], col, smooth=False, weighted_normal=False))
    weight_reg["FX_OrkEyes"] = "RIG_Head"

    # Spiked Bolted Scrap Pauldrons (solid caps!)
    for side, ch, sh in ((-1.0, "R", sh_R), (1.0, "L", sh_L)):
        bm_pd = bmesh.new()
        p_mat_i = 1 if (side > 0 and (is_boss or is_nob or is_loota)) else 0
        mm._bm_add_loft(bm_pd, [{"z": sh.z - 0.16 * s, "rx": 0.22 * s, "ry": 0.24 * s, "sq": 0.65},
                                {"z": sh.z + 0.12 * s, "rx": 0.24 * s, "ry": 0.26 * s, "sq": 0.72},
                                {"z": sh.z + 0.22 * s, "rx": 0.14 * s, "ry": 0.16 * s, "sq": 0.75}],
                        segs=10, loc=(sh.x + side * 0.04 * s, sh.y, 0), mat_idx=p_mat_i)
        if is_boss or is_nob:
            for sp_y in (-0.10, 0.0, 0.10):
                mm._bm_add_cyl(bm_pd, 0.028 * s, 0.004 * s, 0.18 * s, segs=6, loc=(sh.x + side * 0.18 * s, sh.y + sp_y * s, sh.z + 0.22 * s), rot_deg=(sp_y * 80, side * 32, 0), mat_idx=2)
        track(mm._new_mesh_obj(f"ARM_Pauldron_{ch}", bm_pd, [mats["rust_red"], mats["hazard"], mats["scrap"]], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
        weight_reg[f"ARM_Pauldron_{ch}"] = f"RIG_Shoulder_{ch}"

    # Muscular Ork Arms + Forearm Bracers
    track(_add_arm_block("ARM_UpperArm_R", sh_R, elbow_R, 0.14 * s, 0.125 * s, 12, mats["skin"], col, weight_reg, "RIG_UpperArm_R"))
    track(_add_arm_block("ARM_Forearm_R", elbow_R, grip_R, 0.13 * s, 0.145 * s, 12, mats["scrap"] if is_boss else mats["skin"], col, weight_reg, "RIG_Forearm_R"))
    track(_add_arm_block("ARM_UpperArm_L", sh_L, elbow_L, 0.14 * s, 0.125 * s, 12, mats["skin"], col, weight_reg, "RIG_UpperArm_L"))
    track(_add_arm_block("ARM_Forearm_L", elbow_L, grip_L, 0.13 * s, 0.145 * s, 12, mats["scrap"] if is_boss else mats["skin"], col, weight_reg, "RIG_Forearm_L"))

    # Variant Weapons!
    if is_boss:
        # Right 6-Barrel Rotary Shoota + Routed Brass Ammo Belt into Backpack Drum!
        bm_w = bmesh.new()
        mm._bm_add_box(bm_w, (0.28 * s, 0.44 * s, 0.28 * s), loc=(grip_R.x, grip_R.y - 0.18 * s, grip_R.z), mat_idx=1)
        for bi in range(6):
            ba = bi * (math.tau / 6.0)
            mm._bm_add_cyl(bm_w, 0.032 * s, 0.030 * s, 0.62 * s, segs=8, loc=(grip_R.x + math.cos(ba) * 0.08 * s, grip_R.y - 0.64 * s, grip_R.z + math.sin(ba) * 0.08 * s), rot_deg=(90, 0, 0), mat_idx=0)
        mm._bm_add_cyl(bm_w, 0.13 * s, 0.13 * s, 0.06 * s, segs=10, loc=(grip_R.x, grip_R.y - 0.88 * s, grip_R.z), rot_deg=(90, 0, 0), mat_idx=2)
        # Side ammo feed drum attached to lower-right backpack housing
        mm._bm_add_box(bm_w, (0.18 * s, 0.22 * s, 0.22 * s), loc=(-0.22 * s, 0.30 * s, 1.32 * s), mat_idx=0)
        mm._bm_add_cyl(bm_w, 0.08 * s, 0.08 * s, 0.14 * s, segs=10, loc=(-0.32 * s, 0.30 * s, 1.32 * s), rot_deg=(0, 90, 0), mat_idx=2)
        # Continuous belt curving around outside right flank -> into receiver side!
        belt_start = Vector((grip_R.x - 0.14 * s, grip_R.y - 0.10 * s, grip_R.z - 0.08 * s))
        belt_end = Vector((-0.34 * s, 0.28 * s, 1.30 * s))
        mm._bm_add_tube(bm_w, [
            belt_start,
            Vector((-0.66 * s, -0.14 * s, 0.96 * s)),
            Vector((-0.56 * s, 0.18 * s, 1.02 * s)),
            Vector((-0.44 * s, 0.30 * s, 1.20 * s)),
            belt_end,
        ], radius=0.032 * s, segs=8, corrugated=True, mat_idx=2, collar_mat_idx=0)
        track(mm._new_mesh_obj("WPN_RotaryShoota", bm_w, [mats["scrap"], mats["rust_red"], mats["brass"]], col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg["WPN_RotaryShoota"] = "RIG_Weapon"
        # Left Hydraulic Power Klaw!
        bm_k = bmesh.new()
        mm._bm_add_box(bm_k, (0.28 * s, 0.34 * s, 0.26 * s), loc=(grip_L.x, grip_L.y - 0.12 * s, grip_L.z), mat_idx=1)
        for sx in (-1.0, 1.0):
            mm._bm_add_box(bm_k, (0.05 * s, 0.44 * s, 0.10 * s), loc=(grip_L.x + sx * 0.11 * s, grip_L.y - 0.42 * s, grip_L.z), rot_deg=(0, 0, -sx * 14), taper_top=(0.45, 0.72), mat_idx=0)
        mm._bm_add_box(bm_k, (0.09 * s, 0.40 * s, 0.05 * s), loc=(grip_L.x, grip_L.y - 0.40 * s, grip_L.z + 0.10 * s), rot_deg=(12, 0, 0), taper_top=(0.45, 0.65), mat_idx=0)
        track(mm._new_mesh_obj("WPN_PowerKlaw", bm_k, [mats["scrap"], mats["rust_red"]], col, smooth=False, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg["WPN_PowerKlaw"] = "RIG_Weapon_L"
    elif is_loota:
        # Huge cobbled two-handed Deffgun!
        bm_d = bmesh.new()
        mm._bm_add_box(bm_d, (0.24 * s, 0.86 * s, 0.28 * s), loc=(0.0, grip_R.y - 0.32 * s, grip_R.z + 0.04 * s), mat_idx=0)
        mm._bm_add_cyl(bm_d, 0.056 * s, 0.050 * s, 0.56 * s, segs=10, loc=(0.0, grip_R.y - 0.96 * s, grip_R.z + 0.06 * s), rot_deg=(90, 0, 0), mat_idx=1)
        mm._bm_add_box(bm_d, (0.26 * s, 0.14 * s, 0.22 * s), loc=(0.0, grip_R.y - 0.70 * s, grip_R.z + 0.04 * s), mat_idx=2)
        track(mm._new_mesh_obj("WPN_Deffgun", bm_d, [mats["rust_red"], mats["scrap"], mats["hazard"]], col, smooth=True, sharp_angle_deg=32.0, bevel_w=0.005, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg["WPN_Deffgun"] = "RIG_Weapon"
        bm_fx = bmesh.new()
        mm._bm_add_cyl(bm_fx, 0.052 * s, 0.052 * s, 0.28 * s, segs=8, loc=(0.0, grip_R.y - 0.48 * s, grip_R.z + 0.22 * s), rot_deg=(90, 0, 0), mat_idx=0)
        track(mm._new_mesh_obj("FX_DeffgunCoil", bm_fx, [mats["eye_fx"]], col, smooth=True, weighted_normal=False))
        weight_reg["FX_DeffgunCoil"] = "RIG_Weapon"
    else:
        # Choppa / Big Choppa (Right) + Slugga / Kustom Shoota (Left)
        bm_ch = bmesh.new()
        cl = 0.88 * s if is_nob else 0.64 * s
        mm._bm_add_cyl(bm_ch, 0.032 * s, 0.028 * s, 0.30 * s, segs=8, loc=(grip_R.x, grip_R.y, grip_R.z), mat_idx=1)
        mm._bm_add_box(bm_ch, (0.04 * s, 0.22 * s, cl), loc=(grip_R.x, grip_R.y - 0.12 * s, grip_R.z + cl * 0.48), rot_deg=(16, 0, 0), taper_top=(0.8, 1.15), mat_idx=0)
        track(mm._new_mesh_obj("WPN_BigChoppa" if is_nob else "WPN_Choppa", bm_ch, [mats["scrap"], mats["leather"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg["WPN_BigChoppa" if is_nob else "WPN_Choppa"] = "RIG_Weapon"
        bm_sg = bmesh.new()
        mm._bm_add_box(bm_sg, (0.14 * s, 0.44 * s, 0.20 * s), loc=(grip_L.x, grip_L.y - 0.18 * s, grip_L.z), mat_idx=0)
        mm._bm_add_cyl(bm_sg, 0.038 * s, 0.036 * s, 0.16 * s, segs=8, loc=(grip_L.x, grip_L.y - 0.46 * s, grip_L.z + 0.02 * s), rot_deg=(90, 0, 0), mat_idx=1)
        track(mm._new_mesh_obj("WPN_Shoota" if is_nob else "WPN_Slugga", bm_sg, [mats["rust_red"], mats["scrap"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg["WPN_Shoota" if is_nob else "WPN_Slugga"] = "RIG_Weapon_L"

    total_tris = _apply_mods_and_tri(all_meshes)
    mm._pack_shared_uv_atlas(all_meshes)
    mm._bake_shared_pbr_atlas(all_meshes, reg, variant, bake_res=bake_res)
    arm_obj = _build_humanoid_rig_and_skin(
        f"RIG_{variant}", col, all_meshes, weight_reg,
        pelvis_z, pelvis_z + 0.14 * s, pelvis_z + 0.36 * s, 1.50 * s, 1.88 * s,
        hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L,
        sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L,
    )
    mm._author_marine_animations(arm_obj, "two_handed_rifle" if is_loota else "sword_and_gun",
                                sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, 0.34 * s, 0.34 * s)
    lo, hi = (2500, 36000)
    _finalize_xenos(variant, all_meshes, weight_reg, reg, arm_obj, total_tris, lo, hi,
                    out_glb_path, out_blend_path, qc_render_png, bake_res, cam_z=1.08 * s, cam_r=4.65 * s)


# ---------------------------------------------------------------------------
# 2. CHAOS CULTIST V2 (lean grimdark hooded gas-mask rifleman)
# ---------------------------------------------------------------------------

def build_cultist_v2(out_glb_path="", out_blend_path="", qc_render_png="", bake_res=1536):
    mm.clear_scene()
    mm.setup_cycles(samples=22, device_pref="CUDA")
    col = mm.ensure_collection("RIG_cultist_Col")
    reg = mm.MatRegistry()
    mats = {
        "robe": mm._build_cloth_mat(reg, "MAT_Cloth_CultRobe", "#541C1B", "#220A0A", "#1C1414", 0.90),
        "leather": mm._build_leather_mat(reg, "MAT_Leather_Rig", "#3E2314", "#1A0D06"),
        "iron": mm._build_metal_mat(reg, "MAT_Metal_RustIron", "#4A4E4D", "#1B1D1D", 0.44, 0.85),
        "brass": mm._build_metal_mat(reg, "MAT_Trim_Brass", "#88662B", "#3A2A10", 0.38, 0.88),
        "skin": _make_xenos_skin_mat(reg, "MAT_Skin_Pale", "#9E8B7B", "#524338", 0.68, 0.0),
        "eye_fx": mm._build_emissive_mat(reg, "MAT_FX_GasmaskEyes", "#2EF25C", "#C8FFD4", 2.4),
    }
    weight_reg, all_meshes = {}, []
    track = lambda o: all_meshes.append(o) or o

    pelvis_z, knee_z, ankle_z = 0.96, 0.54, 0.12
    sh_R, sh_L = Vector((-0.24, -0.02, 1.46)), Vector((0.24, -0.02, 1.46))
    hip_R, hip_L = Vector((-0.14, 0, pelvis_z)), Vector((0.14, 0, pelvis_z))
    knee_R, knee_L = Vector((-0.15, -0.02, knee_z)), Vector((0.15, -0.02, knee_z))
    ankle_R, ankle_L = Vector((-0.17, 0.01, ankle_z)), Vector((0.17, 0.01, ankle_z))
    gun_fwd = Vector((0.46, -0.89, 0.02)).normalized()
    grip_R = Vector((-0.10, -0.24, 1.24))
    _, wx, wy, wz, wrot, wpt = mm.weapon_frame(grip_R, gun_fwd)
    grip_L = wpt(0.0, 0.30, -0.01)
    elbow_R = mm.solve_two_bone_ik(sh_R, grip_R, 0.30, 0.30, Vector((-0.85, 0.40, -0.45)))
    elbow_L = mm.solve_two_bone_ik(sh_L, grip_L, 0.30, 0.30, Vector((0.75, -0.30, -0.55)))

    for side, ch, hp, ap in ((-1.0, "R", hip_R, ankle_R), (1.0, "L", hip_L, ankle_L)):
        bm_b = bmesh.new()
        mm._bm_add_box(bm_b, (0.14, 0.28, 0.12), loc=(ap.x, -0.05, 0.06), mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_Boot_{ch}", bm_b, [mats["leather"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
        weight_reg[f"ARM_Boot_{ch}"] = f"RIG_Foot_{ch}"
        bm_l = bmesh.new()
        mm._bm_add_loft(bm_l, [{"z": 0.12, "rx": 0.09, "ry": 0.10, "sq": 0.55}, {"z": 0.96, "rx": 0.11, "ry": 0.12, "sq": 0.55}], segs=10, loc=(hp.x, 0, 0), mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_Leg_{ch}", bm_l, [mats["leather"]], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
        weight_reg[f"ARM_Leg_{ch}"] = f"RIG_Thigh_{ch}"

    # Angular Tattered Cultist Coat + Leather Harness Rig
    bm_ct = bmesh.new()
    mm._bm_add_loft(bm_ct, [{"z": 0.36, "rx": 0.30, "ry": 0.26, "sq": 0.58},
                            {"z": 0.98, "rx": 0.21, "ry": 0.17, "sq": 0.62},
                            {"z": 1.48, "rx": 0.26, "ry": 0.19, "sq": 0.64}], segs=12, mat_idx=0)
    track(mm._new_mesh_obj("DEC_CultistRobe", bm_ct, [mats["robe"]], col, smooth=True, sharp_angle_deg=42.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=38.0, weighted_normal=True))
    weight_reg["DEC_CultistRobe"] = ("SMOOTH_TABARD", 1.00, 0.36)

    bm_rg = bmesh.new()
    mm._bm_add_box(bm_rg, (0.44, 0.34, 0.08), loc=(0, -0.01, 1.00), mat_idx=0)
    for px in (-0.14, 0.14):
        mm._bm_add_box(bm_rg, (0.09, 0.08, 0.12), loc=(px, -0.18, 0.98), mat_idx=0)
        mm._bm_add_box(bm_rg, (0.06, 0.36, 0.42), loc=(px, 0.0, 1.24), mat_idx=0)
    track(mm._new_mesh_obj("ARM_ChestRig", bm_rg, [mats["leather"]], col, smooth=False, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["ARM_ChestRig"] = "RIG_Chest"

    # Pointed Hood + Iron Gas Mask + Filter Canister
    bm_hd = bmesh.new()
    mm._bm_add_loft(bm_hd, [{"z": 1.50, "rx": 0.12, "ry": 0.13, "sq": 0.65}, {"z": 1.72, "rx": 0.14, "ry": 0.15, "sq": 0.65}, {"z": 1.88, "rx": 0.05, "ry": 0.06, "sq": 0.65}], segs=10, mat_idx=0)
    mm._bm_add_box(bm_hd, (0.16, 0.14, 0.16), loc=(0, -0.06, 1.66), mat_idx=1)
    mm._bm_add_cyl(bm_hd, 0.048, 0.044, 0.11, segs=10, loc=(0, -0.17, 1.60), rot_deg=(72, 0, 0), mat_idx=2)
    track(mm._new_mesh_obj("ARM_CultistMask", bm_hd, [mats["robe"], mats["iron"], mats["brass"]], col, smooth=True, sharp_angle_deg=34.0, bevel_w=0.004, bevel_segs=1, bevel_angle_deg=36.0, weighted_normal=True))
    weight_reg["ARM_CultistMask"] = "RIG_Head"

    bm_ey = bmesh.new()
    for sx in (-1.0, 1.0):
        mm._bm_add_cyl(bm_ey, 0.026, 0.024, 0.022, segs=8, loc=(sx * 0.044, -0.135, 1.695), rot_deg=(90, 0, 0), mat_idx=0)
    track(mm._new_mesh_obj("FX_CultistEyes", bm_ey, [mats["eye_fx"]], col, smooth=False, weighted_normal=False))
    weight_reg["FX_CultistEyes"] = "RIG_Head"

    track(_add_arm_block("ARM_UpperArm_R", sh_R, elbow_R, 0.078, 0.068, 8, mats["robe"], col, weight_reg, "RIG_UpperArm_R"))
    track(_add_arm_block("ARM_Forearm_R", elbow_R, grip_R, 0.068, 0.062, 8, mats["leather"], col, weight_reg, "RIG_Forearm_R"))
    track(_add_arm_block("ARM_UpperArm_L", sh_L, elbow_L, 0.078, 0.068, 8, mats["robe"], col, weight_reg, "RIG_UpperArm_L"))
    track(_add_arm_block("ARM_Forearm_L", elbow_L, grip_L, 0.068, 0.062, 8, mats["leather"], col, weight_reg, "RIG_Forearm_L"))

    # Rusty Chaos Autogun
    bm_g = bmesh.new()
    brl_r = tuple(math.degrees(a) for a in mm.basis_matrix(wx, -wz, wy).to_euler('XYZ'))
    mm._bm_add_box(bm_g, (0.068, 0.56, 0.115), loc=wpt(0, 0.18, 0.05), rot_deg=wrot, mat_idx=0)
    mm._bm_add_box(bm_g, (0.048, 0.082, 0.185), loc=wpt(0, 0.22, -0.07), rot_deg=wrot, mat_idx=1)
    mm._bm_add_cyl(bm_g, 0.022, 0.020, 0.34, segs=8, loc=wpt(0, 0.62, 0.06), rot_deg=brl_r, mat_idx=0)
    mm._bm_add_box(bm_g, (0.020, 0.18, 0.032), loc=wpt(0, 0.66, 0.005), rot_deg=wrot, taper_top=(0.4, 0.8), mat_idx=1)
    track(mm._new_mesh_obj("WPN_Autogun", bm_g, [mats["iron"], mats["brass"]], col, smooth=False, bevel_w=0.003, bevel_segs=1, bevel_angle_deg=34.0, weighted_normal=True))
    weight_reg["WPN_Autogun"] = "RIG_Weapon"

    total_tris = _apply_mods_and_tri(all_meshes)
    mm._pack_shared_uv_atlas(all_meshes)
    mm._bake_shared_pbr_atlas(all_meshes, reg, "cultist", bake_res=bake_res)
    arm_obj = _build_humanoid_rig_and_skin(
        "RIG_cultist", col, all_meshes, weight_reg,
        pelvis_z, 1.12, 1.32, 1.50, 1.88,
        hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L,
        sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L,
    )
    mm._author_marine_animations(arm_obj, "two_handed_rifle", sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, 0.30, 0.30)
    _finalize_xenos("cultist", all_meshes, weight_reg, reg, arm_obj, total_tris, 1200, 22000,
                    out_glb_path, out_blend_path, qc_render_png, bake_res, cam_z=0.96, cam_r=3.9)


# ---------------------------------------------------------------------------
# 3. TYRANIDS V2 (4-armed chitinous Genestealer & Broodlord Patriarch!)
# ---------------------------------------------------------------------------

def build_tyranid_v2(is_broodlord=False, out_glb_path="", out_blend_path="", qc_render_png="", bake_res=1536):
    unit_id = "broodlord" if is_broodlord else "genestealer"
    s = 1.34 if is_broodlord else 1.0
    mm.clear_scene()
    mm.setup_cycles(samples=22, device_pref="CUDA")
    col = mm.ensure_collection(f"RIG_{unit_id}_Col")
    reg = mm.MatRegistry()
    mats = {
        "chitin": mm._build_armor_mat(reg, "MAT_Armor_Chitin", "#20173A", "#0B0816", mm.hex_to_linear("#4B3678"), mm.hex_to_linear("#645096"), 0.30, 0.24),
        "flesh": _make_xenos_skin_mat(reg, "MAT_Skin_Tyranid", "#5C416E", "#281933", 0.56, 0.04),
        "claw": mm._build_armor_mat(reg, "MAT_Weapon_BloodClaw", "#7A2024", "#2E090C", mm.hex_to_linear("#C44A48"), mm.hex_to_linear("#E49A88"), 0.34, 0.14),
        "bone": mm._build_armor_mat(reg, "MAT_Bone_Fangs", "#C8B890", "#645A40", mm.hex_to_linear("#EAE0C2"), mm.hex_to_linear("#A69672"), 0.54, 0.04),
        "fx": mm._build_emissive_mat(reg, "MAT_FX_PsychicGlow", "#28F286" if is_broodlord else "#FF2CC8", "#D0FFE4" if is_broodlord else "#FFC4EE", 2.6),
    }
    weight_reg, all_meshes = {}, []
    track = lambda o: all_meshes.append(o) or o

    pelvis_z = 0.90 * s
    hip_R, hip_L = Vector((-0.20 * s, 0.04 * s, pelvis_z)), Vector((0.20 * s, 0.04 * s, pelvis_z))
    knee_R, knee_L = Vector((-0.29 * s, -0.22 * s, 0.58 * s)), Vector((0.29 * s, -0.22 * s, 0.58 * s))
    hock_R, hock_L = Vector((-0.28 * s, 0.15 * s, 0.30 * s)), Vector((0.28 * s, 0.15 * s, 0.30 * s))
    ankle_R, ankle_L = Vector((-0.28 * s, -0.02 * s, 0.06 * s)), Vector((0.28 * s, -0.02 * s, 0.06 * s))

    # Connected Organic Digitigrade Predator Legs + Chitin Hip/Knee Guards!
    for side, ch, hp, kp, hk, ap in ((-1.0, "R", hip_R, knee_R, hock_R, ankle_R), (1.0, "L", hip_L, knee_L, hock_L, ankle_L)):
        # Thigh embeds cleanly into wide contoured pelvis socket with chitin hip cap
        hp_in = Vector((hp.x * 0.65, hp.y - 0.02 * s, hp.z + 0.05 * s))
        track(_add_organic_limb(f"ARM_Thigh_{ch}", [hp_in, hp, hp.lerp(kp, 0.52), kp], [0.16 * s, 0.165 * s, 0.145 * s, 0.105 * s], 12, mats["flesh"], col, weight_reg, f"RIG_Thigh_{ch}"))
        bm_kg = bmesh.new()
        mm._bm_add_loft(bm_kg, [
            {"z": -0.05 * s, "rx": 0.13 * s, "ry": 0.08 * s, "sq": 0.35},
            {"z": 0.08 * s, "rx": 0.15 * s, "ry": 0.10 * s, "sq": 0.38},
            {"z": 0.18 * s, "rx": 0.09 * s, "ry": 0.06 * s, "sq": 0.42},
        ], segs=10, loc=(hp.x + side * 0.06 * s, hp.y - 0.02 * s, hp.z - 0.02 * s), mat_idx=0)
        # Knee chitin shield & rear hock spur
        mm._bm_add_loft(bm_kg, [
            {"z": kp.z - 0.07 * s, "rx": 0.105 * s, "ry": 0.09 * s, "oy": kp.y - 0.05 * s, "sq": 0.35},
            {"z": kp.z + 0.08 * s, "rx": 0.115 * s, "ry": 0.08 * s, "oy": kp.y - 0.03 * s, "sq": 0.38},
        ], segs=10, loc=(kp.x, 0.0, 0.0), mat_idx=0)
        _bm_add_curved_blade(bm_kg, hk, (0, 0.85, 0.52), (0, -0.52, 0.85),
                             length=0.14 * s, width=0.046 * s, thick=0.032 * s, curve_drop=0.22, segs=3, mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_LegCarapace_{ch}", bm_kg, [mats["chitin"]], col, smooth=True, sharp_angle_deg=58.0, weighted_normal=False))
        weight_reg[f"ARM_LegCarapace_{ch}"] = f"RIG_Thigh_{ch}"

        track(_add_organic_limb(f"ARM_Shin_{ch}", [kp, kp.lerp(hk, 0.5), hk, ap], [0.105 * s, 0.086 * s, 0.078 * s, 0.082 * s], 12, mats["chitin"], col, weight_reg, f"RIG_Shin_{ch}"))
        bm_f = bmesh.new()
        mm._bm_add_box(bm_f, (0.20 * s, 0.22 * s, 0.08 * s), loc=(ap.x, ap.y - 0.02 * s, 0.04 * s), taper_top=(0.82, 0.85), mat_idx=1)
        for ox, yaw in ((-0.075, -18), (0.0, 0), (0.075, 18)):
            _bm_add_curved_blade(bm_f, (ap.x + ox * s, ap.y - 0.08 * s, 0.048 * s),
                                 (math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), -0.10), (0, 0, 1),
                                 length=0.22 * s, width=0.052 * s, thick=0.040 * s, curve_drop=0.22, segs=4, mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_Foot_{ch}", bm_f, [mats["claw"], mats["chitin"]], col, smooth=True, sharp_angle_deg=55.0, weighted_normal=False))
        weight_reg[f"ARM_Foot_{ch}"] = f"RIG_Foot_{ch}"

    # Hunched Organic Thorax + Broad Pelvis + Overlapping Swept Chitin Carapace Shields
    bm_t = bmesh.new()
    mm._bm_add_loft(bm_t, [{"z": 0.78 * s, "rx": 0.26 * s, "ry": 0.24 * s, "oy": 0.06 * s, "sq": 0.22},
                           {"z": 1.00 * s, "rx": 0.25 * s, "ry": 0.26 * s, "oy": 0.00 * s, "sq": 0.26},
                           {"z": 1.24 * s, "rx": 0.33 * s, "ry": 0.32 * s, "oy": -0.10 * s, "sq": 0.30},
                           {"z": 1.48 * s, "rx": 0.34 * s, "ry": 0.28 * s, "oy": -0.20 * s, "sq": 0.34},
                           {"z": 1.62 * s, "rx": 0.17 * s, "ry": 0.19 * s, "oy": -0.28 * s, "sq": 0.30}], segs=12, mat_idx=1)
    for oz, oy, rx in ((0.96, 0.14, 0.26), (1.16, 0.08, 0.32), (1.36, -0.02, 0.35), (1.52, -0.14, 0.28)):
        mm._bm_add_loft(bm_t, [{"z": oz * s, "rx": rx * 1.08 * s, "ry": 0.15 * s, "oy": oy * s, "sq": 0.35},
                               {"z": (oz + 0.15) * s, "rx": rx * 0.72 * s, "ry": 0.12 * s, "oy": (oy - 0.06) * s, "sq": 0.40}],
                        segs=12, mat_idx=0)
        _bm_add_curved_blade(bm_t, (0, (oy + 0.08) * s, (oz + 0.08) * s), (0, 0.80, 0.60), (0, -0.60, 0.80),
                             length=(0.40 if is_broodlord else 0.24) * s, width=0.072 * s, thick=0.044 * s, curve_drop=0.26, segs=5, mat_idx=2)
    track(mm._new_mesh_obj("ARM_Thorax", bm_t, [mats["chitin"], mats["flesh"], mats["claw"]], col, smooth=True, sharp_angle_deg=60.0, weighted_normal=False))
    weight_reg["ARM_Thorax"] = "RIG_Chest"

    # Smooth tapered organic predator tail embedded firmly into pelvis + dorsal tail ridge spines
    tail_pts = [(0, 0.08 * s, 0.88 * s), (0, 0.38 * s, 0.78 * s), (0, 0.72 * s, 0.58 * s), (0, 1.02 * s, 0.50 * s), (0, 1.28 * s, 0.68 * s)]
    tail_r = [0.165 * s, 0.125 * s, 0.088 * s, 0.052 * s, 0.015 * s]
    track(_add_organic_limb("ARM_Tail", tail_pts, tail_r, 12, mats["chitin"], col, weight_reg, "RIG_Pelvis"))

    # Sleek Elongated Alien Genestealer/Broodlord Skull (NO flat rectangular box!)
    hx, hy, hz = 0.0, -0.34 * s, 1.48 * s
    bm_h = bmesh.new()
    # Multi-station organic swept cranium from tapered snout (-0.36) -> vaulted domed crest (+0.26)
    skull_pts = [
        (hx, hy - 0.34 * s, hz + 0.06 * s),
        (hx, hy - 0.18 * s, hz + 0.13 * s),
        (hx, hy + 0.00 * s, hz + 0.18 * s),
        (hx, hy + 0.18 * s, hz + 0.22 * s),
        (hx, hy + 0.34 * s, hz + 0.18 * s),
    ]
    skull_r = [0.065 * s, 0.145 * s, 0.182 * s, 0.155 * s, 0.058 * s]
    s_rings = []
    for idx, p in enumerate(skull_pts):
        rr = skull_r[idx]
        rx_s, rz_s = rr * 0.92, rr * (0.72 if idx == 0 else 0.88)
        s_rings.append([bm_h.verts.new((p[0] + math.cos(a) * rx_s, p[1], p[2] + math.sin(a) * rz_s))
                        for a in [(k / 12) * math.tau for k in range(12)]])
    for i in range(len(s_rings) - 1):
        r0, r1 = s_rings[i], s_rings[i + 1]
        for k in range(12):
            kn = (k + 1) % 12
            bm_h.faces.new((r0[kn], r0[k], r1[k], r1[kn])).material_index = 0 if math.sin(((k + 0.5) / 12) * math.tau) > -0.15 else 1
    bm_h.faces.new(tuple(s_rings[0])).material_index = 1
    bm_h.faces.new(tuple(reversed(s_rings[-1]))).material_index = 0

    # Tapered lower predator jawbone + curved fangs + cheek mandibles
    _bm_add_curved_blade(bm_h, (hx, hy - 0.08 * s, hz + 0.02 * s), (0, -0.98, -0.14), (0, 0, 1),
                         length=0.26 * s, width=0.065 * s, thick=0.14 * s, curve_drop=0.04, segs=4, mat_idx=1)
    for fx in (-0.055, -0.020, 0.020, 0.055):
        _bm_add_curved_blade(bm_h, (hx + fx * s, hy - 0.27 * s, hz + 0.065 * s), (0, -0.22, -0.97), (0, -1, 0),
                             length=0.068 * s, width=0.016 * s, thick=0.012 * s, curve_drop=0.12, segs=3, mat_idx=2)
    for sx in (-1.0, 1.0):
        _bm_add_curved_blade(bm_h, (hx + sx * 0.095 * s, hy - 0.14 * s, hz + 0.06 * s), (sx * 0.18, -0.94, -0.24), (0, 0, 1),
                             length=0.20 * s, width=0.028 * s, thick=0.020 * s, curve_drop=0.32, segs=4, mat_idx=1)
    if is_broodlord:
        for sx in (-1.0, 1.0):
            mm._bm_add_horn(bm_h, sx, (hx + sx * 0.12 * s, hy + 0.04 * s, hz + 0.24 * s), length=0.40 * s, r_base=0.036 * s, mat_idx=0)
    track(mm._new_mesh_obj("ARM_TyranidHead", bm_h, [mats["chitin"], mats["flesh"], mats["bone"]], col, smooth=True, sharp_angle_deg=60.0, weighted_normal=False))
    weight_reg["ARM_TyranidHead"] = "RIG_Head"

    # Recessed Alien Eyes + Psychic Neural Crest Fissures (NOT a floating slab!)
    bm_fx = bmesh.new()
    for sx in (-1.0, 1.0):
        mm._bm_add_box(bm_fx, (0.040 * s, 0.056 * s, 0.018 * s), loc=(hx + sx * 0.105 * s, hy - 0.19 * s, hz + 0.125 * s), rot_deg=(0, sx * 22, -sx * 32), mat_idx=0)
    if is_broodlord:
        for cy, cz, w_f in ((-0.08, 0.27, 0.055), (0.02, 0.31, 0.072), (0.12, 0.33, 0.065), (0.22, 0.31, 0.046)):
            mm._bm_add_box(bm_fx, (w_f * 2.0 * s, 0.034 * s, 0.028 * s), loc=(hx, hy + cy * s, hz + cz * s), rot_deg=(-12, 0, 0), taper_top=(0.7, 0.7), mat_idx=0)
    track(mm._new_mesh_obj("FX_TyranidGlow", bm_fx, [mats["fx"]], col, smooth=True, sharp_angle_deg=65.0, weighted_normal=False))
    weight_reg["FX_TyranidGlow"] = "RIG_Head"

    # 4 Articulated Predator Arms + Chitin Shoulder Shields + Forward-Sweeping Scything Talons!
    sh_UR, sh_UL = Vector((-0.24 * s, -0.10 * s, 1.40 * s)), Vector((0.24 * s, -0.10 * s, 1.40 * s))
    el_UR, el_UL = Vector((-0.52 * s, 0.04 * s, 1.38 * s)), Vector((0.52 * s, 0.04 * s, 1.38 * s))
    ha_UR, ha_UL = Vector((-0.44 * s, -0.44 * s, 1.30 * s)), Vector((0.44 * s, -0.44 * s, 1.30 * s))
    sh_LR, sh_LL = Vector((-0.22 * s, -0.14 * s, 1.16 * s)), Vector((0.22 * s, -0.14 * s, 1.16 * s))
    el_LR, el_LL = Vector((-0.46 * s, -0.06 * s, 1.04 * s)), Vector((0.46 * s, -0.06 * s, 1.04 * s))
    ha_LR, ha_LL = Vector((-0.36 * s, -0.46 * s, 1.04 * s)), Vector((0.36 * s, -0.46 * s, 1.04 * s))

    for side, ch, su, eu, hu, sl, el, hl in ((-1.0, "R", sh_UR, el_UR, ha_UR, sh_LR, el_LR, ha_LR), (1.0, "L", sh_UL, el_UL, ha_UL, sh_LL, el_LL, ha_LL)):
        track(_add_organic_limb(f"ARM_UpperArm_{ch}", [su, su.lerp(eu, 0.5), eu, eu.lerp(hu, 0.55), hu],
                                [0.125 * s, 0.115 * s, 0.098 * s, 0.102 * s, 0.072 * s], 12, mats["flesh"], col, weight_reg, f"RIG_UpperArm_{ch}"))
        # Swept chitin shoulder armor plate bridging upper arm to thorax (zero sausage seam!)
        bm_sp = bmesh.new()
        mm._bm_add_loft(bm_sp, [
            {"z": su.z - 0.04 * s, "rx": 0.15 * s, "ry": 0.16 * s, "sq": 0.36},
            {"z": su.z + 0.12 * s, "rx": 0.16 * s, "ry": 0.15 * s, "sq": 0.40},
            {"z": su.z + 0.18 * s, "rx": 0.09 * s, "ry": 0.09 * s, "sq": 0.45},
        ], segs=10, loc=(su.x + side * 0.10 * s, su.y + 0.02 * s, 0.0), mat_idx=0)
        track(mm._new_mesh_obj(f"ARM_CarapaceSh_{ch}", bm_sp, [mats["chitin"]], col, smooth=True, sharp_angle_deg=58.0, weighted_normal=False))
        weight_reg[f"ARM_CarapaceSh_{ch}"] = f"RIG_Shoulder_{ch}"

        bm_cl = bmesh.new()
        _bm_add_curved_blade(bm_cl, hu, (-side * 0.22, -0.92, -0.32), (0, 0, 1),
                             length=0.72 * s, width=0.125 * s, thick=0.048 * s, curve_drop=0.34, segs=7, mat_idx=0)
        # Small rear spur blade along forearm crest
        _bm_add_curved_blade(bm_cl, eu, (side * 0.20, 0.85, 0.48), (0, -0.48, 0.85),
                             length=0.22 * s, width=0.055 * s, thick=0.032 * s, curve_drop=0.22, segs=4, mat_idx=1)
        track(mm._new_mesh_obj(f"WPN_ScythingTalon_{ch}", bm_cl, [mats["claw"], mats["chitin"]], col, smooth=True, sharp_angle_deg=48.0, weighted_normal=False))
        weight_reg[f"WPN_ScythingTalon_{ch}"] = f"RIG_Hand_{ch}"

        track(_add_organic_limb(f"ARM_LowerArm_{ch}", [sl, sl.lerp(el, 0.5), el, el.lerp(hl, 0.5), hl],
                                [0.098 * s, 0.088 * s, 0.076 * s, 0.078 * s, 0.062 * s], 12, mats["chitin"], col, weight_reg, f"RIG_UpperArm_{ch}"))
        bm_rc = bmesh.new()
        for ox in (-0.04, 0.0, 0.04):
            _bm_add_curved_blade(bm_rc, hl + Vector((ox * s, 0, 0)), (ox * 0.6, -0.94, -0.18), (0, 0, 1),
                                 length=0.38 * s, width=0.042 * s, thick=0.028 * s, curve_drop=0.28, segs=5, mat_idx=0)
        track(mm._new_mesh_obj(f"WPN_RendingClaw_{ch}", bm_rc, [mats["claw"]], col, smooth=True, sharp_angle_deg=48.0, weighted_normal=False))
        weight_reg[f"WPN_RendingClaw_{ch}"] = f"RIG_Hand_{ch}"

    total_tris = _apply_mods_and_tri(all_meshes)
    mm._pack_shared_uv_atlas(all_meshes)
    mm._bake_shared_pbr_atlas(all_meshes, reg, unit_id, bake_res=bake_res)
    arm_obj = _build_humanoid_rig_and_skin(
        f"RIG_{unit_id}", col, all_meshes, weight_reg,
        pelvis_z, pelvis_z + 0.14 * s, pelvis_z + 0.32 * s, 1.44 * s, 1.78 * s,
        hip_R, hip_L, knee_R, knee_L, ankle_R, ankle_L,
        sh_UR, sh_UL, el_UR, el_UL, ha_UR, ha_UL,
    )
    mm._author_marine_animations(arm_obj, "dual_claws", sh_UR, sh_UL, el_UR, el_UL, ha_UR, ha_UL, 0.32 * s, 0.38 * s)
    _finalize_xenos(unit_id, all_meshes, weight_reg, reg, arm_obj, total_tris, 1800, 36000,
                    out_glb_path, out_blend_path, qc_render_png, bake_res, cam_z=0.98 * s, cam_r=4.65 * s)
