import os
import sys
import math
import bpy
import bmesh
from mathutils import Vector, Euler

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import blender_master_marine as bmm


ROOT = os.path.dirname(TOOLS_DIR)
SRC_GLB = os.path.join(ROOT, "assets", "models", "downloaded", "morning_star_69k", "trooper_leader.glb")
OUT_GLB = os.path.join(ROOT, "assets", "models", "downloaded", "proto_dark_angel_leader.glb")
OUT_BLEND = os.path.join(ROOT, "assets", "models", "downloaded", "proto_dark_angel_leader.blend")
QC_TURNTABLE = os.path.join(ROOT, "docs", "downloaded_preview", "proto_leader_turntable.png")
QC_ANIMS = os.path.join(ROOT, "docs", "downloaded_preview", "proto_leader_anims.png")

TARGET_HEIGHT = 2.30
DECIMATE_TRIS_TARGET = 22000


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _normalize_weights(weights: dict) -> dict:
    # Keep top 4 influences and normalize strictly to 1.0
    items = [(k, max(0.0, float(v))) for k, v in weights.items() if v > 1e-4]
    if not items:
        return {"RIG_Chest": 1.0}
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:4]
    total = sum(v for _, v in items)
    if total <= 1e-6:
        return {"RIG_Chest": 1.0}
    return {k: v / total for k, v in items}


def _assign_anatomical_weights(obj, arm_obj):
    # Create vertex groups for all bones in RIG_Marine_Master
    vgs = {b.name: obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}

    # Joint bands measured from normalized trooper_leader.glb (height = 2.30 m, -Y front, +Y back)
    for v in obj.data.vertices:
        x, y, z = v.co.x, v.co.y, v.co.z
        ax = abs(x)
        side = "R" if x < 0.0 else "L"
        w = {}

        # 1. Backpack (rigid on chest)
        if z >= 1.32 and y > 0.28 and ax < 0.40:
            w["RIG_Chest"] = 1.0

        # 2. Rear cape draping below backpack (smooth blend chest -> tabard -> free swing)
        elif z < 1.32 and y > 0.21:
            t_cape = _smoothstep(1.30, 0.90, z)
            w["RIG_Chest"] = 1.0 - t_cape
            w["RIG_Tabard"] = t_cape

        # 3. Helmet / Head & aerial (smooth neck transition at z=1.72..1.80)
        elif z >= 1.72 and ax < 0.24 and y < 0.30:
            t_hd = _smoothstep(1.70, 1.80, z)
            w["RIG_Head"] = t_hd
            w["RIG_Chest"] = 1.0 - t_hd

        # 4. Arms, pauldrons, hands & hanging dual chainswords
        #    (Exact blade-plane rule down to z=0.04 so ZERO blade tips stick to boots/shins!)
        elif (
            (1.32 <= z <= 1.82 and ax > 0.33 and y < 0.32)
            or (0.90 <= z < 1.32 and ax > 0.38 and y < 0.28)
            or (0.58 <= z < 0.90 and ((ax > 0.415 and y < 0.26) or (ax > 0.37 and y < -0.16)))
            or (0.42 <= z < 0.58 and ((ax > 0.43 and y < 0.05) or (ax > 0.38 and y < -0.18)))
            or (0.04 <= z < 0.42 and ax > 0.435 and y < (-0.28 + (z - 0.12) * 0.55))
        ):
            # Pauldron / shoulder cap -> upper arm; forearm/elbow -> Forearm; hand + chainsword -> 100% Hand
            if z < 0.92:
                w[f"RIG_Hand_{side}"] = 1.0
            elif z < 1.24:
                t_fh = _smoothstep(0.90, 0.98, z)
                w[f"RIG_Hand_{side}"] = 1.0 - t_fh
                w[f"RIG_Forearm_{side}"] = t_fh
            elif z < 1.56:
                t_uf = _smoothstep(1.18, 1.30, z)
                w[f"RIG_Forearm_{side}"] = 1.0 - t_uf
                w[f"RIG_UpperArm_{side}"] = t_uf
            else:
                t_sh = _smoothstep(1.56, 1.74, z)
                # Blend pauldron base gently with shoulder/upper arm so raising arm looks heroic
                w[f"RIG_UpperArm_{side}"] = 1.0 - t_sh * 0.45
                w[f"RIG_Chest"] = t_sh * 0.45

        # 5. Front tabard hanging between the thighs/shins
        elif 0.30 <= z <= 1.08 and ax < 0.16 and y < -0.15:
            t_tb = _smoothstep(1.06, 0.80, z)
            w["RIG_Pelvis"] = 1.0 - t_tb
            w["RIG_Tabard"] = t_tb

        # 6. Legs, knees, boots (z < 1.06)
        elif z < 1.06:
            if z < 0.18:
                w[f"RIG_Foot_{side}"] = 1.0
            elif z < 0.28:
                t_af = _smoothstep(0.18, 0.28, z)
                w[f"RIG_Foot_{side}"] = 1.0 - t_af
                w[f"RIG_Shin_{side}"] = t_af
            elif z < 0.56:
                w[f"RIG_Shin_{side}"] = 1.0
            elif z < 0.68:
                t_kn = _smoothstep(0.54, 0.68, z)
                w[f"RIG_Shin_{side}"] = 1.0 - t_kn
                w[f"RIG_Thigh_{side}"] = t_kn
            elif z < 0.94:
                w[f"RIG_Thigh_{side}"] = 1.0
            else:
                t_hp = _smoothstep(0.92, 1.06, z)
                w[f"RIG_Thigh_{side}"] = 1.0 - t_hp
                w["RIG_Pelvis"] = t_hp

        # 7. Torso / Abdomen / Waist belt
        elif z < 1.18:
            t_sp = _smoothstep(1.08, 1.18, z)
            w["RIG_Pelvis"] = 1.0 - t_sp
            w["RIG_Spine"] = t_sp
        elif z < 1.32:
            t_ch = _smoothstep(1.20, 1.32, z)
            w["RIG_Spine"] = 1.0 - t_ch
            w["RIG_Chest"] = t_ch
        else:
            w["RIG_Chest"] = 1.0

        nw = _normalize_weights(w)
        for bname, wt in nw.items():
            vgs[bname].add([v.index], wt, "REPLACE")


def build_proto_leader():
    bmm.clear_scene()
    bmm.setup_cycles(samples=20, device_pref="CUDA")
    col = bmm.ensure_collection("RIG_DarkAngel_Leader_Col")

    # 1. Import community WH40k trooper_leader.glb (preserving original PBR textures & UVs!)
    bpy.ops.import_scene.gltf(filepath=SRC_GLB)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    assert meshes, "No mesh found in source GLB!"
    obj = meshes[0]
    obj.name = "ARM_DarkAngel_Leader"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # 2. Center X/Y, seat lowest vertex at Z = 0, scale to canonical 2.30 m Space Marine height
    vs = [v.co for v in obj.data.vertices]
    min_x, max_x = min(v.x for v in vs), max(v.x for v in vs)
    min_y, max_y = min(v.y for v in vs), max(v.y for v in vs)
    min_z, max_z = min(v.z for v in vs), max(v.z for v in vs)
    raw_h = max(1e-4, max_z - min_z)
    scale = TARGET_HEIGHT / raw_h
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    for v in obj.data.vertices:
        v.co.x = (v.co.x - cx) * scale
        v.co.y = (v.co.y - cy) * scale
        v.co.z = (v.co.z - min_z) * scale
    obj.data.update()

    # Keep original weathered Dark Green & Gold PBR textures! Rename material cleanly.
    for mi, mat in enumerate(obj.data.materials):
        if mat is not None:
            mat.name = "MAT_ARM_DarkAngel_Leader" if mi == 0 else f"MAT_ARM_DarkAngel_Leader_{mi}"
            # Mild roughness sanity check so metal/armor reads crisply under Godot 4 lighting
            if mat.use_nodes and mat.node_tree:
                for n in mat.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED":
                        if "Specular IOR Level" in n.inputs:
                            n.inputs["Specular IOR Level"].default_value = 0.52

    raw_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    print(f"[PROTO] Imported {obj.name}: {raw_tris} tris, uvs={[u.name for u in obj.data.uv_layers]}, scale={scale:.4f}")

    # 3. Decimate cleanly to ~22k tris preserving UVs
    ratio = min(1.0, float(DECIMATE_TRIS_TARGET) / float(max(1, raw_tris)))
    dec = obj.modifiers.new("Decimate_GameBudget", "DECIMATE")
    dec.decimate_type = "COLLAPSE"
    dec.ratio = ratio
    dec.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=dec.name)

    tri = obj.modifiers.new("Triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    if hasattr(tri, "keep_custom_normals"):
        tri.keep_custom_normals = True
    bpy.ops.object.modifier_apply(modifier=tri.name)

    # Clean degenerate micro-faces produced by decimation
    bm_clean = bmesh.new()
    bm_clean.from_mesh(obj.data)
    bmesh.ops.dissolve_degenerate(bm_clean, dist=1e-5, edges=bm_clean.edges[:])
    bm_clean.to_mesh(obj.data)
    bm_clean.free()

    # Smooth polygons so weathered PBR armor curvature shades cleanly
    if len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
    obj.data.name = "ARM_DarkAngel_Leader_Mesh"
    obj.data.update()

    total_tris = sum(max(0, len(p.vertices) - 2) for p in obj.data.polygons)
    print(f"[PROTO] After decimation: {total_tris} tris (ratio={ratio:.3f}, uvs={[u.name for u in obj.data.uv_layers]})")

    # 4. Build matched 23-bone RIG_Marine_Master skeleton
    arm_data = bpy.data.armatures.new("RIG_Marine_Master_Data")
    arm_obj = bpy.data.objects.new("RIG_Marine_Master", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    def add_bone(name, head, tail, parent=None, connected=False):
        b = arm_data.edit_bones.new(name)
        b.head, b.tail, b.roll = Vector(head), Vector(tail), 0.0
        if parent is not None:
            b.parent = parent
            b.use_connect = connected
        return b

    pelvis_z = 1.04
    hip_R, hip_L = Vector((-0.21, 0.02, 1.00)), Vector((0.21, 0.02, 1.00))
    knee_R, knee_L = Vector((-0.25, -0.01, 0.58)), Vector((0.25, -0.01, 0.58))
    ankle_R, ankle_L = Vector((-0.28, 0.02, 0.14)), Vector((0.28, 0.02, 0.14))
    sh_R, sh_L = Vector((-0.36, 0.04, 1.56)), Vector((0.36, 0.04, 1.56))
    elbow_R, elbow_L = Vector((-0.50, 0.04, 1.18)), Vector((0.50, 0.04, 1.18))
    grip_R, grip_L = Vector((-0.52, -0.06, 0.88)), Vector((0.52, -0.06, 0.88))

    b_root = add_bone("RIG_Root", (0, 0, 0), (0, 0, 0.25))
    b_pelvis = add_bone("RIG_Pelvis", (0, 0, pelvis_z), (0, 0, 1.16), b_root)
    b_spine = add_bone("RIG_Spine", (0, 0.01, 1.16), (0, 0.02, 1.32), b_pelvis, True)
    b_chest = add_bone("RIG_Chest", (0, 0.02, 1.32), (0, 0.04, 1.72), b_spine, True)
    b_neck = add_bone("RIG_Neck", (0, 0.04, 1.72), (0, 0.03, 1.79), b_chest, True)
    add_bone("RIG_Head", (0, 0.03, 1.79), (0, 0.02, 2.08), b_neck, True)

    b_sh_R = add_bone("RIG_Shoulder_R", (-0.20, 0.04, 1.58), sh_R, b_chest)
    b_ua_R = add_bone("RIG_UpperArm_R", sh_R, elbow_R, b_sh_R, True)
    b_fa_R = add_bone("RIG_Forearm_R", elbow_R, grip_R, b_ua_R, True)
    b_ha_R = add_bone("RIG_Hand_R", grip_R, grip_R + Vector((0, -0.14, -0.06)), b_fa_R, True)
    add_bone("RIG_Weapon", grip_R, grip_R + Vector((0, -0.45, -0.18)), b_ha_R)

    b_sh_L = add_bone("RIG_Shoulder_L", (0.20, 0.04, 1.58), sh_L, b_chest)
    b_ua_L = add_bone("RIG_UpperArm_L", sh_L, elbow_L, b_sh_L, True)
    b_fa_L = add_bone("RIG_Forearm_L", elbow_L, grip_L, b_ua_L, True)
    b_ha_L = add_bone("RIG_Hand_L", grip_L, grip_L + Vector((0, -0.14, -0.06)), b_fa_L, True)
    add_bone("RIG_Weapon_L", grip_L, grip_L + Vector((0, -0.45, -0.18)), b_ha_L)

    b_th_R = add_bone("RIG_Thigh_R", hip_R, knee_R, b_pelvis)
    b_sn_R = add_bone("RIG_Shin_R", knee_R, ankle_R, b_th_R, True)
    add_bone("RIG_Foot_R", ankle_R, (ankle_R.x - 0.03, -0.26, 0.04), b_sn_R, True)

    b_th_L = add_bone("RIG_Thigh_L", hip_L, knee_L, b_pelvis)
    b_sn_L = add_bone("RIG_Shin_L", knee_L, ankle_L, b_th_L, True)
    add_bone("RIG_Foot_L", ankle_L, (ankle_L.x + 0.03, -0.26, 0.04), b_sn_L, True)

    add_bone("RIG_Tabard", (0, 0.28, 1.24), (0, 0.36, 0.42), b_pelvis)
    bpy.ops.object.mode_set(mode="OBJECT")

    # 5. Bind mesh to armature with strict tear-free anatomical weights
    obj.parent = arm_obj
    arm_mod = obj.modifiers.new("RIG_Armature", "ARMATURE")
    arm_mod.object = arm_obj
    _assign_anatomical_weights(obj, arm_obj)

    # Verify normalized weights
    bad_verts = 0
    for v in obj.data.vertices:
        s = sum(g.weight for g in v.groups)
        if abs(s - 1.0) > 0.02 or len(v.groups) > 4:
            bad_verts += 1
    print(f"[PROTO] Weight check: {len(obj.data.vertices)} verts, bad_verts={bad_verts}")

    # 6. Author all 11 gameplay clips (dual_claws profile fits dual chainswords hanging at sides!)
    l_upper = (elbow_R - sh_R).length
    l_fore = (grip_R - elbow_R).length
    bmm._author_marine_animations(arm_obj, "dual_claws", sh_R, sh_L, elbow_R, elbow_L, grip_R, grip_L, l_upper, l_fore)

    # Ensure no leftover default names anywhere
    os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
    os.makedirs(os.path.dirname(QC_TURNTABLE), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    bmm._export_glb(arm_obj, [obj], OUT_GLB, total_tris)

    # 7. Render Cycles 2x2 turntable & 4x2 animation contact sheet
    bmm.render_cycles_sheet(QC_TURNTABLE, target_z=1.08, radius=4.25, size=600, samples=18)
    bmm.render_animation_contact_sheet(arm_obj, QC_ANIMS, target_z=1.08, radius=4.55, size=440, samples=12)


if __name__ == "__main__":
    build_proto_leader()
