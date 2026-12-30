"""
Dark Angels: Shadow Crusade 3D — Master Space Marine Prototype (azrael_varro.glb)
Source: Modular 18-part authentic Warhammer 40k Primaris Captain geometry
        staged in assets/models/downloaded/tts_primaris_captain/.
Complies with Dark Angels Character Art Direction & Blender Production Standard:
- P0: Heavy ~2.38 m total (1.80 m helmet crown, heroic 7.5-head Astartes silhouette)
- P1: Modular hard-surface parts + 3D sculpted Dark Angels Winged Sword emblem
- P2: Angle-creased subdivision (40 deg) + Weighted Normals + Triangulate (~22k-26k tris)
- P3: 2048x2048 Dark Angels PBR suite (#173C2B, #101A16, #B9AA7A, #9B793D, #702C27, #555B59)
- P4: 23-bone RIG_Marine_Master skeleton, rigid plate skinning, 11 NLA clips, strict naming audit
- QC: 4 Blender proof sheets (Viewport, Cycles 4-view, Close-up 2x2, 8-clip Anims)
"""

import math
import os
import sys
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import blender_master_marine as bmm
import azrael_anims

FAST = os.environ.get("DA_FAST", "0") == "1"
ROOT = os.path.dirname(TOOLS_DIR)
SRC_DIR = os.path.join(ROOT, "assets", "models", "downloaded", "tts_primaris_captain")
SRC_OBJ = os.path.join(SRC_DIR, "primaris_captain.obj")
SRC_TEX = os.path.join(SRC_DIR, "primaris_captain.jpg")
OUT_GLB = os.path.join(ROOT, "assets", "models", "custom", "azrael_varro.glb")
SHOW_DIR = os.path.join(ROOT, "docs", "models_showcase")
os.makedirs(os.path.dirname(OUT_GLB), exist_ok=True)
os.makedirs(SHOW_DIR, exist_ok=True)


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _blur_mask(mask: np.ndarray, iters: int = 2) -> np.ndarray:
    a = mask.astype(np.float32)
    for _ in range(iters):
        p = np.pad(a, 1, mode="edge")
        a = (
            p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:]
            + 2.0 * p[1:-1, :-2] + 4.0 * p[1:-1, 1:-1] + 2.0 * p[1:-1, 2:]
            + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
        ) * (1.0 / 16.0)
    return a


def _resize_bilinear(img_rgb: np.ndarray, out_w: int, out_h: int) -> np.ndarray:
    in_h, in_w, c = img_rgb.shape
    if in_w == out_w and in_h == out_h:
        return img_rgb.copy()
    xs = np.linspace(0.0, in_w - 1.0, out_w, dtype=np.float32)
    ys = np.linspace(0.0, in_h - 1.0, out_h, dtype=np.float32)
    x0 = np.floor(xs).astype(np.int32)
    y0 = np.floor(ys).astype(np.int32)
    x1 = np.minimum(x0 + 1, in_w - 1)
    y1 = np.minimum(y0 + 1, in_h - 1)
    fx = (xs - x0)[None, :, None]
    fy = (ys - y0)[:, None, None]
    top = img_rgb[y0[:, None], x0[None, :]] * (1.0 - fx) + img_rgb[y0[:, None], x1[None, :]] * fx
    bot = img_rgb[y1[:, None], x0[None, :]] * (1.0 - fx) + img_rgb[y1[:, None], x1[None, :]] * fx
    return np.clip(top * (1.0 - fy) + bot * fy, 0.0, 1.0).astype(np.float32)


def _pack_jpg(name: str, arr3: np.ndarray, tmp_dir: str, non_color: bool = False):
    h, w, _ = arr3.shape
    p4 = np.ones((h, w, 4), dtype=np.float32)
    p4[:, :, :3] = np.clip(arr3, 0.0, 1.0)
    cs = "Non-Color" if non_color else "sRGB"
    jpg_path = os.path.join(tmp_dir, f"{name}.jpg")
    tmp_im = bpy.data.images.new(f"TMP_{name}", width=w, height=h, alpha=False)
    tmp_im.colorspace_settings.name = cs
    tmp_im.pixels.foreach_set(p4.ravel())
    tmp_im.filepath_raw = jpg_path
    tmp_im.file_format = "JPEG"
    tmp_im.save()
    bpy.data.images.remove(tmp_im)

    im = bpy.data.images.load(jpg_path)
    im.name = name
    im.colorspace_settings.name = cs
    im.pack()
    return im


def _map_part_name(raw_name: str) -> str:
    low = raw_name.lower()
    if "chapter_master" in low:
        return "ARM_TorsoAndLimbs"
    if "wargear_helmet" in low:
        return "ARM_Helmet"
    if "backpack" in low:
        return "ARM_Backpack"
    if "shoulder_pad_l" in low:
        return "ARM_Pauldron_R"  # x < 0 in -Y forward = character Right
    if "shoulder_pad_r" in low:
        return "ARM_Pauldron_L"  # x > 0 in -Y forward = character Left
    if "left_hand" in low:
        return "ARM_Gauntlet_R"  # sword grip hand at x < 0
    if "leg_plating_l" in low:
        return "ARM_Tasset_R"
    if "leg_plating_r" in low:
        return "ARM_Tasset_L"
    if "shin_guards" in low:
        return "ARM_Greaves"
    if "weapon_power_sword" in low:
        return "WPN_PowerSword"
    if "scroll_pad_3" in low:
        return "WPN_Bolter"      # actual Auto Bolt Rifle body at y=-0.89..-0.08
    if "weapon_bolter" in low:
        return "WPN_BolterMag"   # Bolter magazine box
    if "iron_halo" in low:
        return "DEC_IronHalo"
    if "loin_cloth" in low:
        return "DEC_Tabard"
    if "back_cloth" in low:
        return "DEC_Cape"
    if "ribbon" in low:
        return "DEC_HonorCords"
    if "holster" in low:
        return "DEC_Holster"
    if "sheath" in low:
        return "DEC_Scabbard"
    return f"DEC_{raw_name}"


def _build_pbr_materials(tmp_dir: str) -> dict:
    src_im = bpy.data.images.load(SRC_TEX)
    sw, sh = src_im.size[0], src_im.size[1]
    buf = np.empty(sw * sh * 4, dtype=np.float32)
    src_im.pixels.foreach_get(buf)
    bpy.data.images.remove(src_im)

    rgb_src = buf.reshape((sh, sw, 4))[:, :, :3]
    # Upscale 1536x1536 -> 2048x2048 for crisp Dark Angels PBR maps
    rgb = _resize_bilinear(rgb_src, 2048, 2048)
    h, w, _ = rgb.shape
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    df = mx - mn
    sat = df / (mx + 1e-5)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    hue = np.zeros_like(r)
    mr = (mx == r) & (df > 1e-5)
    mg = (mx == g) & (df > 1e-5)
    mb = (mx == b) & (df > 1e-5)
    hue[mr] = 60.0 * (((g[mr] - b[mr]) / df[mr]) % 6.0)
    hue[mg] = 60.0 * (((b[mg] - r[mg]) / df[mg]) + 2.0)
    hue[mb] = 60.0 * (((r[mb] - g[mb]) / df[mb]) + 4.0)

    # 1. Royal-blue armor -> Dark Angels Forest Green (#173C2B) & Black Green (#101A16)
    m_blue = _blur_mask(
        np.clip((hue - 182.0) / 14.0, 0.0, 1.0)
        * np.clip((258.0 - hue) / 14.0, 0.0, 1.0)
        * np.clip((sat - 0.18) / 0.12, 0.0, 1.0)
        * np.clip((mx - 0.03) / 0.05, 0.0, 1.0),
        iters=2,
    )
    da_green = np.array([0.11, 0.27, 0.18], dtype=np.float32)[None, None, :]
    da_hi = np.array([0.29, 0.54, 0.37], dtype=np.float32)[None, None, :]
    t_shade = np.clip((lum - 0.06) / 0.38, 0.0, 1.35)[:, :, None]
    green_col = np.clip(
        da_green * (0.28 + 1.16 * t_shade) + da_hi * np.clip(t_shade - 0.65, 0.0, 0.85) * 0.55,
        0.0,
        1.0,
    )
    armor_rgb = rgb * (1.0 - m_blue[:, :, None]) + green_col * m_blue[:, :, None]

    # 2. Enrich Old Gold (#9B793D) filigree & detect red purity seals / glowing green visor lenses
    m_gold = _blur_mask(
        np.clip((hue - 22.0) / 10.0, 0.0, 1.0)
        * np.clip((64.0 - hue) / 10.0, 0.0, 1.0)
        * np.clip((sat - 0.26) / 0.14, 0.0, 1.0)
        * np.clip((lum - 0.12) / 0.08, 0.0, 1.0),
        iters=1,
    )
    gold_tint = np.array([0.74, 0.56, 0.24], dtype=np.float32)[None, None, :]
    gold_boost = np.clip(gold_tint * np.clip(lum / 0.32, 0.35, 1.35)[:, :, None], 0.0, 1.0)
    armor_rgb = armor_rgb * (1.0 - m_gold[:, :, None] * 0.35) + gold_boost * (m_gold[:, :, None] * 0.35)

    h_red = np.minimum(hue, 360.0 - hue)
    m_red = _blur_mask(
        np.clip((20.0 - h_red) / 8.0, 0.0, 1.0)
        * np.clip((sat - 0.28) / 0.14, 0.0, 1.0)
        * np.clip((mx - 0.08) / 0.08, 0.0, 1.0),
        iters=1,
    )
    m_eyes = _blur_mask(
        np.clip((hue - 82.0) / 12.0, 0.0, 1.0)
        * np.clip((165.0 - hue) / 12.0, 0.0, 1.0)
        * np.clip((sat - 0.25) / 0.15, 0.0, 1.0)
        * np.clip((mx - 0.15) / 0.10, 0.0, 1.0),
        iters=1,
    )
    eye_col = np.array([1.0, 0.16, 0.09], dtype=np.float32)[None, None, :]
    armor_rgb = armor_rgb * (1.0 - m_eyes[:, :, None]) + eye_col * m_eyes[:, :, None]

    # Build shared tangent normal map from high-pass luminance relief + subtle battle grain
    gy, gx = np.gradient(lum)
    nx = np.clip(-gx * 3.4, -1.0, 1.0) * 0.5 + 0.5
    ny = np.clip(-gy * 3.4, -1.0, 1.0) * 0.5 + 0.5
    nz = np.ones_like(nx)
    nrm_rgb = np.stack([nx, ny, nz], axis=-1)

    # Subtle edge/scratch roughness modulation
    grad_mag = np.clip(np.sqrt(gx * gx + gy * gy) * 6.5, 0.0, 1.0)
    neutral_metal = (1.0 - np.clip(m_blue + m_gold + m_red + m_eyes, 0.0, 1.0)) * np.clip((0.20 - sat) / 0.12, 0.0, 1.0)
    metallic = np.clip(
        0.16 * m_blue + 0.92 * m_gold + 0.86 * neutral_metal * np.clip((lum - 0.07) / 0.14, 0.0, 1.0),
        0.0,
        0.95,
    )
    roughness = np.clip(
        0.42 * m_blue + 0.27 * m_gold + 0.72 * m_red + 0.34 * neutral_metal + 0.36 * (1.0 - np.clip(m_blue + m_gold + m_red + neutral_metal, 0.0, 1.0))
        - grad_mag * 0.08,
        0.18,
        0.90,
    )
    ao = np.clip(0.55 + 0.45 * lum, 0.35, 1.0)
    orm_rgb = np.stack([ao, roughness, metallic], axis=-1)
    emi_rgb = eye_col * m_eyes[:, :, None]

    # 3. Aged Bone (#B9AA7A) matte cloth robes for DEC_Tabard & DEC_Cape
    m_grey_cloth = _blur_mask(
        np.clip((0.22 - sat) / 0.10, 0.0, 1.0) * np.clip((lum - 0.06) / 0.08, 0.0, 1.0),
        iters=2,
    )
    bone_base = np.array([0.78, 0.71, 0.50], dtype=np.float32)[None, None, :]
    bone_col = np.clip(bone_base * np.clip(lum / 0.36, 0.26, 1.26)[:, :, None], 0.0, 1.0)
    cloth_rgb = armor_rgb * (1.0 - m_grey_cloth[:, :, None]) + bone_col * m_grey_cloth[:, :, None]

    # 4. Iconic 1st Legion Blood Red (#702C27) Bolter receiver casing
    # Preserves gold winged skull (m_gold), red laser targeter (m_red), and bright steel muzzle/barrel (lum > 0.46)
    m_casing = _blur_mask(
        np.clip((lum - 0.08) / 0.07, 0.0, 1.0)
        * np.clip((0.46 - lum) / 0.10, 0.0, 1.0)
        * np.clip((0.20 - sat) / 0.09, 0.0, 1.0)
        * (1.0 - m_gold)
        * (1.0 - m_red),
        iters=2,
    )
    bolter_red = np.array([0.48, 0.13, 0.11], dtype=np.float32)[None, None, :]
    bolter_shade = np.clip(lum / 0.25, 0.28, 1.12)[:, :, None]
    bolter_rgb = armor_rgb * (1.0 - m_casing[:, :, None]) + np.clip(bolter_red * bolter_shade, 0.0, 1.0) * m_casing[:, :, None]
    bolter_rough = np.clip(roughness * (1.0 - m_casing) + 0.40 * m_casing, 0.20, 0.88)
    bolter_metal = np.clip(metallic * (1.0 - m_casing) + 0.20 * m_casing, 0.0, 0.92)
    bolter_orm = np.stack([ao, bolter_rough, bolter_metal], axis=-1)

    # Pack images as JPEG inside tmp_dir
    img_alb = _pack_jpg("TEX_DA_Albedo", armor_rgb, tmp_dir, non_color=False)
    img_orm = _pack_jpg("TEX_DA_ORM", orm_rgb, tmp_dir, non_color=True)
    img_nrm = _pack_jpg("TEX_DA_Normal", nrm_rgb, tmp_dir, non_color=True)
    img_emi = _pack_jpg("TEX_DA_Emissive", emi_rgb, tmp_dir, non_color=False)
    img_cloth = _pack_jpg("TEX_DA_Cloth", cloth_rgb, tmp_dir, non_color=False)
    img_bolter = _pack_jpg("TEX_DA_Bolter", bolter_rgb, tmp_dir, non_color=False)
    img_bolter_orm = _pack_jpg("TEX_DA_BolterORM", bolter_orm, tmp_dir, non_color=True)

    def make_tex_mat(mname, alb_im, orm_im=None, emi_im=None, fixed_rough=None, fixed_metal=None, nrm_strength=0.45, double_sided=False):
        mat = bpy.data.materials.new(mname)
        mat.use_nodes = True
        mat.use_backface_culling = not double_sided
        nt = mat.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        ta = nt.nodes.new("ShaderNodeTexImage")
        ta.image = alb_im
        nt.links.new(ta.outputs["Color"], bsdf.inputs["Base Color"])
        if orm_im is not None:
            to = nt.nodes.new("ShaderNodeTexImage")
            to.image = orm_im
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(to.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
        else:
            bsdf.inputs["Roughness"].default_value = float(fixed_rough if fixed_rough is not None else 0.5)
            bsdf.inputs["Metallic"].default_value = float(fixed_metal if fixed_metal is not None else 0.0)
        if emi_im is not None:
            te = nt.nodes.new("ShaderNodeTexImage")
            te.image = emi_im
            em_sock = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
            if em_sock is not None:
                nt.links.new(te.outputs["Color"], em_sock)
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 3.4
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = img_nrm
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = nrm_strength
        nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
        return mat

    mat_armor = make_tex_mat("MAT_DA_Armor", img_alb, orm_im=img_orm, emi_im=img_emi, nrm_strength=0.45, double_sided=False)
    mat_cloth = make_tex_mat("MAT_DA_Cloth", img_cloth, fixed_rough=0.86, fixed_metal=0.0, nrm_strength=0.35, double_sided=True)
    mat_bolter = make_tex_mat("MAT_DA_Bolter", img_bolter, orm_im=img_bolter_orm, nrm_strength=0.42, double_sided=False)

    mat_gold = bpy.data.materials.new("MAT_DA_GoldEmblem")
    mat_gold.use_nodes = True
    gb = mat_gold.node_tree.nodes.get("Principled BSDF")
    gb.inputs["Base Color"].default_value = (0.44, 0.28, 0.065, 1.0)  # Old Gold #9B793D linear
    gb.inputs["Metallic"].default_value = 0.92
    gb.inputs["Roughness"].default_value = 0.26

    mat_leather = bpy.data.materials.new("MAT_DA_Leather")
    mat_leather.use_nodes = True
    lb = mat_leather.node_tree.nodes.get("Principled BSDF")
    lb.inputs["Base Color"].default_value = (0.065, 0.025, 0.008, 1.0)  # Stitched dark brown #3B2012
    lb.inputs["Metallic"].default_value = 0.0
    lb.inputs["Roughness"].default_value = 0.78

    mat_undersuit = bpy.data.materials.new("MAT_DA_UnderSuit")
    mat_undersuit.use_nodes = True
    mat_undersuit.use_backface_culling = False
    ub = mat_undersuit.node_tree.nodes.get("Principled BSDF")
    ub.inputs["Base Color"].default_value = (0.022, 0.026, 0.025, 1.0)  # Ribbed black-carapace rubber
    ub.inputs["Metallic"].default_value = 0.08
    ub.inputs["Roughness"].default_value = 0.76

    return {
        "armor": mat_armor,
        "cloth": mat_cloth,
        "bolter": mat_bolter,
        "gold": mat_gold,
        "leather": mat_leather,
        "undersuit": mat_undersuit,
    }


def _build_winged_sword_emblem(pauldron_obj, mat_gold, col):
    """Build crisp 3D sculpted Dark Angels Winged Sword relief mounted flush on ARM_Pauldron_R."""
    bm = bmesh.new()
    # Local coords: emblem lies flat in X-Z plane, relief thick along -Y (outward)
    # 1. Central Calibanite Broadsword (vertical along +Z)
    bmm._bm_add_box(bm, (0.018, 0.018, 0.140), loc=(0.0, 0.0, -0.010), taper_bot=(0.15, 0.55), mat_idx=0)
    bmm._bm_add_box(bm, (0.056, 0.020, 0.016), loc=(0.0, 0.0, 0.058), taper_top=(0.90, 0.80), mat_idx=0)
    bmm._bm_add_box(bm, (0.014, 0.014, 0.044), loc=(0.0, 0.0, 0.086), mat_idx=0)
    bmm._bm_add_cyl(bm, 0.014, 0.014, 0.020, segs=8, loc=(0.0, 0.0, 0.112), rot_deg=(90.0, 0.0, 0.0), mat_idx=0)
    # 2. Symmetric 4-pair swept beveled angel feathers
    for side in (-1.0, 1.0):
        for i in range(4):
            f = i / 3.0
            span = 0.095 - f * 0.036
            fh = 0.020 - f * 0.004
            pz = 0.052 - f * 0.024
            px = side * (0.022 + span * 0.48)
            py = -0.003 + f * 0.006
            yaw = side * (18.0 + f * 6.0)
            tilt = -side * (24.0 - f * 16.0)
            bmm._bm_add_box(
                bm,
                (span, 0.015, fh),
                loc=(px, py, pz),
                rot_deg=(0.0, tilt, yaw),
                taper_top=(0.82, 0.72),
                mat_idx=0,
            )

    emblem = bmm._new_mesh_obj(
        "DEC_WingedSword",
        bm,
        [mat_gold],
        col,
        smooth=False,
        sharp_angle_deg=32.0,
        bevel_w=0.0018,
        bevel_segs=1,
        bevel_angle_deg=32.0,
        weighted_normal=True,
    )

    # Raycast onto outer face of ARM_Pauldron_R so emblem mounts 100% flush!
    bpy.context.view_layer.update()
    hit, loc, norm, _ = pauldron_obj.ray_cast(Vector((-1.50, 0.24, 1.42)), Vector((1.0, 0.0, 0.0)))
    if not hit:
        loc = Vector((-0.53, 0.24, 1.42))
        norm = Vector((-0.88, -0.10, 0.46)).normalized()
    else:
        # Smooth outward direction combining hit normal with radial outward hint
        norm = (norm + Vector((-0.55, 0.0, 0.20))).normalized()
    # Align emblem local -Y to outward normal and local +Z upward
    z_axis = (Vector((0.0, 0.0, 1.0)) - norm * norm.z).normalized()
    x_axis = (-norm).cross(z_axis).normalized()
    y_axis = -norm
    rot_m = Matrix((
        (x_axis.x, y_axis.x, z_axis.x),
        (x_axis.y, y_axis.y, z_axis.y),
        (x_axis.z, y_axis.z, z_axis.z),
    ))
    emblem.location = loc + norm * 0.008
    emblem.rotation_euler = rot_m.to_euler()
    emblem.scale = Vector((1.28, 1.28, 1.28))
    bpy.ops.object.select_all(action="DESELECT")
    emblem.select_set(True)
    bpy.context.view_layer.objects.active = emblem
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return emblem


def _build_neck_seal(mat_undersuit, col):
    """Closed undersuit collar cylinder sealing the space between helmet chin and gorget."""
    bm = bmesh.new()
    bmm._bm_add_cyl(bm, 0.106, 0.090, 0.140, segs=16, loc=(0.032, 0.220, 1.525), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    neck_obj = bmm._new_mesh_obj(
        "ARM_NeckSeal",
        bm,
        [mat_undersuit],
        col,
        smooth=True,
        sharp_angle_deg=45.0,
        weighted_normal=True,
    )
    tri = neck_obj.modifiers.new("Triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    if hasattr(tri, "keep_custom_normals"):
        tri.keep_custom_normals = True
    bpy.ops.object.select_all(action="DESELECT")
    neck_obj.select_set(True)
    bpy.context.view_layer.objects.active = neck_obj
    bpy.ops.object.modifier_apply(modifier="WeightedNormal")
    bpy.ops.object.modifier_apply(modifier=tri.name)
    neck_obj.data.name = "ARM_NeckSeal_Mesh"
    neck_obj.data.update()
    return neck_obj


def _subdivide_hard_surface(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
    # Separate true zero-thickness duplicate back-to-back face pairs (cape, tabard, thin trims)
    # by 0.7mm along their face normals before welding UV/hard-edge seams, WITHOUT recalculating
    # face normals (preserving 100% of raw outward OBJ polygon winding).
    groups = {}
    for f in bm.faces:
        key = tuple(sorted((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in f.verts))
        groups.setdefault(key, []).append(f)
    twin_v = {}
    for flist in groups.values():
        if len(flist) > 1:
            for f in flist:
                for v in f.verts:
                    twin_v[v] = twin_v.get(v, Vector((0.0, 0.0, 0.0))) + f.normal
    for v, nsum in twin_v.items():
        if nsum.length > 1e-6:
            v.co += nsum.normalized() * 0.00035
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.00015)
    bad_edges = [
        e for e in bm.edges
        if len(e.link_faces) == 2 and e.link_loops[0].vert == e.link_loops[1].vert
    ]
    if bad_edges:
        bmesh.ops.split_edges(bm, edges=bad_edges)
    bm.normal_update()
    cr_layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    ang_lim = math.radians(40.0)
    for e in bm.edges:
        if e.is_boundary or len(e.link_faces) != 2 or e.calc_face_angle(0.0) > ang_lim:
            e[cr_layer] = 1.0
            e.smooth = False
        else:
            e[cr_layer] = 0.0
            e.smooth = True
    for f in bm.faces:
        f.smooth = True
    bm.to_mesh(obj.data)
    bm.free()

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    sub.uv_smooth = "PRESERVE_BOUNDARIES"
    bpy.ops.object.modifier_apply(modifier=sub.name)

    wn = obj.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")
    wn.mode = "FACE_AREA"
    wn.weight = 65
    wn.keep_sharp = True
    bpy.ops.object.modifier_apply(modifier=wn.name)

    tri = obj.modifiers.new("Triangulate", "TRIANGULATE")
    tri.quad_method = "BEAUTY"
    tri.ngon_method = "BEAUTY"
    if hasattr(tri, "keep_custom_normals"):
        tri.keep_custom_normals = True
    bpy.ops.object.modifier_apply(modifier=tri.name)

    obj.data.update()


def _pitch_sword_guard(sword_obj, gauntlet_obj, pivot, angle_deg: float = 16.0):
    """Pitch WPN_PowerSword + ARM_Gauntlet_R forward around wrist pivot into combat guard."""
    rot = Euler((math.radians(angle_deg), 0.0, 0.0), "XYZ").to_matrix()
    for o in (sword_obj, gauntlet_obj):
        if o is None:
            continue
        for v in o.data.vertices:
            v.co = pivot + (rot @ (v.co - pivot))
        o.data.update()


def _build_armature(col):
    arm_data = bpy.data.armatures.new("RIG_Marine_Master_Data")
    arm_obj = bpy.data.objects.new("RIG_Marine_Master", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    def add_bone(name, head, tail, parent=None, connected=False):
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent is not None:
            b.parent = parent
            b.use_connect = connected
        return b

    b_root = add_bone("RIG_Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.22))
    b_pelvis = add_bone("RIG_Pelvis", (0.0, 0.12, 0.98), (0.0, 0.12, 1.12), b_root)
    b_spine = add_bone("RIG_Spine", (0.0, 0.12, 1.12), (0.0, 0.14, 1.26), b_pelvis, True)
    b_chest = add_bone("RIG_Chest", (0.0, 0.14, 1.26), (0.0, 0.18, 1.52), b_spine, True)
    b_neck = add_bone("RIG_Neck", (0.0, 0.18, 1.52), (0.02, 0.20, 1.58), b_chest, True)
    add_bone("RIG_Head", (0.02, 0.20, 1.58), (0.02, 0.20, 1.80), b_neck, True)

    # Right Arm (x < 0): Calibanite Power Sword arm
    b_sh_R = add_bone("RIG_Shoulder_R", (-0.16, 0.16, 1.48), (-0.34, 0.16, 1.48), b_chest)
    b_ua_R = add_bone("RIG_UpperArm_R", (-0.34, 0.16, 1.48), (-0.45, -0.04, 1.32), b_sh_R, True)
    b_fa_R = add_bone("RIG_Forearm_R", (-0.45, -0.04, 1.32), (-0.48, -0.30, 1.36), b_ua_R, True)
    b_ha_R = add_bone("RIG_Hand_R", (-0.48, -0.30, 1.36), (-0.48, -0.42, 1.40), b_fa_R, True)
    add_bone("RIG_Weapon", (-0.48, -0.34, 1.38), (-0.48, -0.58, 1.82), b_ha_R)

    # Left Arm (x > 0): Blood Red Auto Bolt Rifle arm
    b_sh_L = add_bone("RIG_Shoulder_L", (0.16, 0.16, 1.48), (0.36, 0.16, 1.48), b_chest)
    b_ua_L = add_bone("RIG_UpperArm_L", (0.36, 0.16, 1.48), (0.44, 0.04, 1.28), b_sh_L, True)
    b_fa_L = add_bone("RIG_Forearm_L", (0.44, 0.04, 1.28), (0.28, -0.26, 1.24), b_ua_L, True)
    b_ha_L = add_bone("RIG_Hand_L", (0.28, -0.26, 1.24), (0.22, -0.40, 1.24), b_fa_L, True)
    add_bone("RIG_Weapon_L", (0.22, -0.36, 1.24), (0.16, -0.86, 1.24), b_ha_L)

    # Legs (character center X ~ +0.05 in primaris_captain stance)
    b_th_R = add_bone("RIG_Thigh_R", (-0.18, 0.14, 0.94), (-0.26, 0.12, 0.54), b_pelvis)
    b_sn_R = add_bone("RIG_Shin_R", (-0.26, 0.12, 0.54), (-0.33, 0.18, 0.14), b_th_R, True)
    add_bone("RIG_Foot_R", (-0.33, 0.18, 0.14), (-0.35, -0.04, 0.04), b_sn_R, True)

    b_th_L = add_bone("RIG_Thigh_L", (0.22, 0.14, 0.94), (0.26, 0.12, 0.54), b_pelvis)
    b_sn_L = add_bone("RIG_Shin_L", (0.26, 0.12, 0.54), (0.33, 0.18, 0.14), b_th_L, True)
    add_bone("RIG_Foot_L", (0.33, 0.18, 0.14), (0.35, -0.04, 0.04), b_sn_L, True)

    add_bone("RIG_Tabard", (0.0, 0.10, 0.96), (0.0, 0.14, 0.30), b_pelvis)
    b_cape1 = add_bone("RIG_Cape_01", (0.0, 0.30, 1.48), (0.0, 0.34, 1.05), b_chest)
    add_bone("RIG_Cape_02", (0.0, 0.34, 1.05), (0.0, 0.37, 0.55), b_cape1, True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def _normalize_weights(w: dict) -> dict:
    items = [(k, max(0.0, float(v))) for k, v in w.items() if v > 1e-4]
    if not items:
        return {"RIG_Chest": 1.0}
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:4]
    tot = sum(v for _, v in items)
    return {k: v / tot for k, v in items} if tot > 1e-6 else {"RIG_Chest": 1.0}


def _skin_modular_parts(parts: list, arm_obj):
    bone_names = [b.name for b in arm_obj.data.bones]
    b2i = {bn: i for i, bn in enumerate(bone_names)}

    def bind_uniform(obj, weights_dict):
        obj.parent = arm_obj
        obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
        vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
        all_idx = [v.index for v in obj.data.vertices]
        for bn, wt in _normalize_weights(weights_dict).items():
            vgs[bn].add(all_idx, wt, "REPLACE")

    for obj in parts:
        nm = obj.name
        if nm == "ARM_Helmet":
            bind_uniform(obj, {"RIG_Head": 1.0})
        elif nm == "ARM_NeckSeal":
            bind_uniform(obj, {"RIG_Head": 0.5, "RIG_Chest": 0.5})
        elif nm in ("ARM_Backpack", "DEC_IronHalo", "DEC_HonorCords"):
            bind_uniform(obj, {"RIG_Chest": 1.0})
        elif nm in ("WPN_PowerSword", "ARM_Gauntlet_R"):
            bind_uniform(obj, {"RIG_Hand_R": 1.0})
        elif nm in ("ARM_Pauldron_R", "DEC_WingedSword"):
            bind_uniform(obj, {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45})
        elif nm == "ARM_Pauldron_L":
            bind_uniform(obj, {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45})
        elif nm in ("WPN_Bolter", "WPN_BolterMag"):
            bind_uniform(obj, {"RIG_Hand_L": 1.0})
        elif nm == "ARM_Tasset_R":
            bind_uniform(obj, {"RIG_Thigh_R": 0.75, "RIG_Pelvis": 0.25})
        elif nm == "ARM_Tasset_L":
            bind_uniform(obj, {"RIG_Thigh_L": 0.75, "RIG_Pelvis": 0.25})
        elif nm == "DEC_Holster":
            bind_uniform(obj, {"RIG_Pelvis": 1.0})
        elif nm == "DEC_Scabbard":
            bind_uniform(obj, {"RIG_Pelvis": 0.75, "RIG_Thigh_L": 0.25})
        elif nm == "DEC_Tabard":
            obj.parent = arm_obj
            obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
            vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
            for v in obj.data.vertices:
                t = _smoothstep(0.95, 0.45, v.co.z)
                vgs["RIG_Pelvis"].add([v.index], 1.0 - t, "REPLACE")
                if t > 1e-4:
                    vgs["RIG_Tabard"].add([v.index], t, "REPLACE")
        elif nm == "DEC_Cape":
            obj.parent = arm_obj
            obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
            vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
            for v in obj.data.vertices:
                t = _smoothstep(1.32, 0.80, v.co.z)
                if t < 0.9999:
                    vgs["RIG_Cape_01"].add([v.index], 1.0 - t, "REPLACE")
                if t > 1e-4:
                    vgs["RIG_Cape_02"].add([v.index], t, "REPLACE")
        elif nm == "ARM_Greaves":
            obj.parent = arm_obj
            obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
            vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
            for v in obj.data.vertices:
                side = "R" if v.co.x < 0.05 else "L"
                vgs[f"RIG_Shin_{side}"].add([v.index], 1.0, "REPLACE")
        elif nm == "ARM_TorsoAndLimbs":
            obj.parent = arm_obj
            obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
            vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
            verts = obj.data.vertices
            n_v = len(verts)
            kd = KDTree(n_v)
            for v in verts:
                kd.insert(v.co, v.index)
            kd.balance()
            v_to_c = np.full(n_v, -1, dtype=np.int32)
            clusters, centers = [], []
            for i in range(n_v):
                if v_to_c[i] != -1:
                    continue
                cid = len(clusters)
                hits = kd.find_range(verts[i].co, 0.003)
                cl = [idx for _, idx, _ in hits if v_to_c[idx] == -1] or [i]
                mx = my = mz = 0.0
                for idx in cl:
                    v_to_c[idx] = cid
                    co = verts[idx].co
                    mx += co.x
                    my += co.y
                    mz += co.z
                inv = 1.0 / len(cl)
                clusters.append(cl)
                centers.append((mx * inv, my * inv, mz * inv))

            n_c = len(clusters)
            W = np.zeros((n_c, len(bone_names)), dtype=np.float32)
            for cid, (x, y, z) in enumerate(centers):
                side = "R" if x < 0.05 else "L"
                w = {}
                if z > 1.54 and abs(x) < 0.24:
                    th = _smoothstep(1.54, 1.62, z)
                    w["RIG_Head"] = th
                    w["RIG_Chest"] = 1.0 - th
                elif x < -0.22 and z > 1.04:
                    arm_t = _smoothstep(-0.22, -0.35, x) * _smoothstep(1.04, 1.18, z)
                    if y < -0.22:
                        arm_w = {"RIG_Hand_R": 1.0}
                    elif y < -0.02:
                        tf = _smoothstep(-0.22, -0.02, y)
                        arm_w = {"RIG_Hand_R": 1.0 - tf, "RIG_Forearm_R": tf}
                    else:
                        tu = _smoothstep(-0.02, 0.14, y)
                        ts = _smoothstep(0.10, 0.26, y) * _smoothstep(-0.42, -0.25, x) * 0.40
                        arm_w = {
                            "RIG_Forearm_R": 1.0 - tu,
                            "RIG_UpperArm_R": tu * (1.0 - ts),
                            "RIG_Shoulder_R": tu * ts,
                        }
                    for bn, wt in arm_w.items():
                        w[bn] = wt * arm_t
                    w["RIG_Chest"] = 1.0 - arm_t
                elif x > 0.22 and z > 1.02:
                    arm_t = _smoothstep(0.22, 0.35, x) * _smoothstep(1.02, 1.16, z)
                    if y < -0.24:
                        arm_w = {"RIG_Hand_L": 1.0}
                    elif y < -0.04:
                        tf = _smoothstep(-0.24, -0.04, y)
                        arm_w = {"RIG_Hand_L": 1.0 - tf, "RIG_Forearm_L": tf}
                    else:
                        tu = _smoothstep(-0.04, 0.14, y)
                        ts = _smoothstep(0.10, 0.26, y) * _smoothstep(0.42, 0.25, x) * 0.40
                        arm_w = {
                            "RIG_Forearm_L": 1.0 - tu,
                            "RIG_UpperArm_L": tu * (1.0 - ts),
                            "RIG_Shoulder_L": tu * ts,
                        }
                    for bn, wt in arm_w.items():
                        w[bn] = wt * arm_t
                    w["RIG_Chest"] = 1.0 - arm_t
                elif z < 0.96:
                    if z < 0.10:
                        w[f"RIG_Foot_{side}"] = 1.0
                    elif z < 0.30:
                        ta = _smoothstep(0.10, 0.30, z)
                        w[f"RIG_Foot_{side}"] = 1.0 - ta
                        w[f"RIG_Shin_{side}"] = ta
                    elif z < 0.46:
                        w[f"RIG_Shin_{side}"] = 1.0
                    elif z < 0.66:
                        tk = _smoothstep(0.46, 0.66, z)
                        w[f"RIG_Shin_{side}"] = 1.0 - tk
                        w[f"RIG_Thigh_{side}"] = tk
                    elif z < 0.88:
                        w[f"RIG_Thigh_{side}"] = 1.0
                    else:
                        tp = _smoothstep(0.88, 0.96, z)
                        w[f"RIG_Thigh_{side}"] = 1.0 - tp
                        w["RIG_Pelvis"] = tp
                elif z < 1.12:
                    ts = _smoothstep(1.04, 1.14, z)
                    w["RIG_Pelvis"] = 1.0 - ts
                    w["RIG_Spine"] = ts
                elif z < 1.26:
                    tc = _smoothstep(1.14, 1.26, z)
                    w["RIG_Spine"] = 1.0 - tc
                    w["RIG_Chest"] = tc
                else:
                    w["RIG_Chest"] = 1.0

                for bn, wt in _normalize_weights(w).items():
                    W[cid, b2i[bn]] = wt

            # 10-pass vectorized Graph-Laplacian smoothing combining topological edges
            # and spatial KDTree cluster neighbors (radius 0.036 m) so disconnected shoulder/hip
            # sub-shells deform cleanly together without gaps.
            e_idx = np.empty(len(obj.data.edges) * 2, dtype=np.int32)
            obj.data.edges.foreach_get("vertices", e_idx)
            e_idx = e_idx.reshape((-1, 2))
            ca, cb = v_to_c[e_idx[:, 0]], v_to_c[e_idx[:, 1]]
            keep = ca != cb
            edge_pairs = []
            if np.any(keep):
                u = np.minimum(ca[keep], cb[keep])
                v = np.maximum(ca[keep], cb[keep])
                edge_pairs.append(np.unique(np.stack([u, v], axis=1), axis=0))
            kd_c = KDTree(n_c)
            for cid, cpos in enumerate(centers):
                kd_c.insert(Vector(cpos), cid)
            kd_c.balance()
            spatial_pairs = []
            for cid, cpos in enumerate(centers):
                for _, nb, _ in kd_c.find_range(Vector(cpos), 0.036):
                    if nb > cid:
                        spatial_pairs.append((cid, nb))
            if spatial_pairs:
                edge_pairs.append(np.array(spatial_pairs, dtype=np.int32))
            if edge_pairs:
                pairs = np.unique(np.concatenate(edge_pairs, axis=0), axis=0)
                src_c = np.concatenate([pairs[:, 0], pairs[:, 1]])
                dst_c = np.concatenate([pairs[:, 1], pairs[:, 0]])
                deg = np.bincount(src_c, minlength=n_c).astype(np.float32)[:, None]
                has_nb = deg > 0
                for _ in range(10):
                    acc = np.zeros_like(W)
                    np.add.at(acc, src_c, W[dst_c])
                    mean_nb = np.divide(acc, np.maximum(deg, 1.0))
                    W = np.where(has_nb, 0.5 * W + 0.5 * mean_nb, W)

            for cid, cl in enumerate(clusters):
                row = W[cid]
                top4 = np.argsort(row)[-4:]
                items = [(bone_names[bi], float(row[bi])) for bi in top4 if row[bi] > 1e-4]
                tot = sum(wt for _, wt in items)
                if tot > 1e-6:
                    for bn, wt in items:
                        vgs[bn].add(cl, wt / tot, "REPLACE")
        else:
            bind_uniform(obj, {"RIG_Chest": 1.0})


def _author_master_anims_v1(arm_obj):
    pbs = arm_obj.pose.bones
    rxyz = lambda d: Euler([math.radians(a) for a in d], "XYZ").to_matrix()

    def apply_pose(cfg):
        for pb in pbs:
            pb.rotation_mode = "XYZ"
            pb.location = Vector((0, 0, 0))
            pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        bmm._set_world_pose_loc(pbs["RIG_Pelvis"], Vector(cfg.get("pelvis_loc", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Pelvis"], rxyz(cfg.get("pelvis_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Spine"], rxyz(cfg.get("spine_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Chest"], rxyz(cfg.get("chest_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Head"], rxyz(cfg.get("head_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Tabard"], rxyz(cfg.get("tabard_rot", (0, 0, 0))))
        for ch in ("R", "L"):
            bmm._set_world_pose_rot(pbs[f"RIG_Thigh_{ch}"], rxyz(cfg.get(f"thigh_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Shin_{ch}"], rxyz(cfg.get(f"shin_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Foot_{ch}"], rxyz(cfg.get(f"foot_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_UpperArm_{ch}"], rxyz(cfg.get(f"ua_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Forearm_{ch}"], rxyz(cfg.get(f"fa_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Hand_{ch}"], rxyz(cfg.get(f"ha_{ch}", (0, 0, 0))))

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

    make_clip("Idle", {
        1:  {"pelvis_loc": (0, 0, 0.00), "chest_rot": (1.5, 0, 0), "head_rot": (-1.5, 0, 0)},
        24: {"pelvis_loc": (0, 0, -0.020), "chest_rot": (3.0, 0, -2.0), "head_rot": (-2.5, 0, 2.0), "tabard_rot": (4, 0, 0)},
        48: {"pelvis_loc": (0, 0, 0.00), "chest_rot": (1.5, 0, 0), "head_rot": (-1.5, 0, 0)},
    })
    make_clip("Walk", {
        1:  {"pelvis_loc": (0, 0, -0.035), "pelvis_rot": (3, 0, 4), "chest_rot": (4, 0, -3), "head_rot": (-4, 0, 3),
             "thigh_R": (16, 0, 0), "shin_R": (-8, 0, 0), "foot_R": (-6, 0, 0),
             "thigh_L": (-14, 0, 0), "shin_L": (-16, 0, 0), "foot_L": (8, 0, 0),
             "ua_R": (-10, 0, 0), "ua_L": (2, 0, 0), "tabard_rot": (12, 0, 0)},
        9:  {"pelvis_loc": (0, 0, -0.008), "pelvis_rot": (2, 0, 0), "chest_rot": (2, 0, 0),
             "thigh_R": (0, 0, 0), "shin_R": (-4, 0, 0),
             "thigh_L": (6, 0, 0), "shin_L": (-22, 0, 0), "foot_L": (10, 0, 0), "tabard_rot": (6, 0, 0)},
        17: {"pelvis_loc": (0, 0, -0.035), "pelvis_rot": (3, 0, -4), "chest_rot": (4, 0, 3), "head_rot": (-4, 0, -3),
             "thigh_R": (-14, 0, 0), "shin_R": (-16, 0, 0), "foot_R": (8, 0, 0),
             "thigh_L": (16, 0, 0), "shin_L": (-8, 0, 0), "foot_L": (-6, 0, 0),
             "ua_R": (8, 0, 0), "ua_L": (-2, 0, 0), "tabard_rot": (12, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.008), "pelvis_rot": (2, 0, 0), "chest_rot": (2, 0, 0),
             "thigh_R": (6, 0, 0), "shin_R": (-22, 0, 0), "foot_R": (10, 0, 0), "tabard_rot": (6, 0, 0)},
        33: {"pelvis_loc": (0, 0, -0.035), "pelvis_rot": (3, 0, 4), "chest_rot": (4, 0, -3), "head_rot": (-4, 0, 3),
             "thigh_R": (16, 0, 0), "shin_R": (-8, 0, 0), "foot_R": (-6, 0, 0),
             "thigh_L": (-14, 0, 0), "shin_L": (-16, 0, 0), "foot_L": (8, 0, 0),
             "ua_R": (-10, 0, 0), "ua_L": (2, 0, 0), "tabard_rot": (12, 0, 0)},
    })
    make_clip("Run", {
        1:  {"pelvis_loc": (0, 0, -0.070), "pelvis_rot": (7, 0, 6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, -6), "head_rot": (-11, 0, 6),
             "thigh_R": (24, 0, 0), "shin_R": (-14, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-26, 0, 0),
             "ua_R": (-14, 0, 0), "ua_L": (3, 0, 0), "tabard_rot": (20, 0, 0)},
        13: {"pelvis_loc": (0, 0, -0.070), "pelvis_rot": (7, 0, -6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, 6), "head_rot": (-11, 0, -6),
             "thigh_R": (-20, 0, 0), "shin_R": (-26, 0, 0), "thigh_L": (24, 0, 0), "shin_L": (-14, 0, 0),
             "ua_R": (14, 0, 0), "ua_L": (-3, 0, 0), "tabard_rot": (20, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.070), "pelvis_rot": (7, 0, 6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, -6), "head_rot": (-11, 0, 6),
             "thigh_R": (24, 0, 0), "shin_R": (-14, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-26, 0, 0),
             "ua_R": (-14, 0, 0), "ua_L": (3, 0, 0), "tabard_rot": (20, 0, 0)},
    })
    make_clip("Aim", {
        1:  {"pelvis_loc": (0, 0, -0.03), "pelvis_rot": (2, 0, -6), "spine_rot": (1, 0, -4), "chest_rot": (1, 0, -8), "head_rot": (-2, 0, 14),
             "ua_L": (0, 0, -4), "fa_L": (0, 0, -4), "ha_L": (0, 0, 0), "ua_R": (8, 0, 6)},
        24: {"pelvis_loc": (0, 0, -0.04), "pelvis_rot": (2, 0, -6), "spine_rot": (1, 0, -4), "chest_rot": (1.5, 0, -8), "head_rot": (-2.5, 0, 14),
             "ua_L": (-1, 0, -4), "fa_L": (0, 0, -4), "ha_L": (0, 0, 0), "ua_R": (8, 0, 6)},
    })
    make_clip("Shoot", {
        1:  {"pelvis_loc": (0, 0, -0.03), "pelvis_rot": (2, 0, -6), "chest_rot": (1, 0, -8), "head_rot": (-2, 0, 14),
             "ua_L": (0, 0, -4), "fa_L": (0, 0, -4), "ua_R": (8, 0, 6)},
        5:  {"pelvis_loc": (0, 0.04, -0.04), "spine_rot": (-3, 0, -4), "chest_rot": (-5, 0, -8), "head_rot": (4, 0, 14),
             "ua_L": (-7, 0, -4), "fa_L": (-4, 0, -4), "ha_L": (-3, 0, 0), "ua_R": (12, 0, 8), "tabard_rot": (-8, 0, 0)},
        18: {"pelvis_loc": (0, 0, -0.03), "pelvis_rot": (2, 0, -6), "chest_rot": (1, 0, -8), "head_rot": (-2, 0, 14),
             "ua_L": (0, 0, -4), "fa_L": (0, 0, -4), "ua_R": (8, 0, 6)},
    })
    make_clip("Melee", {
        1:  {"pelvis_loc": (0, 0, -0.02), "chest_rot": (2, 0, 0)},
        7:  {"pelvis_loc": (0, 0.03, -0.06), "pelvis_rot": (5, 0, -16), "chest_rot": (4, 0, -24), "head_rot": (-5, 0, 26),
             "ua_R": (-38, -14, 14), "fa_R": (-24, 0, 0), "ha_R": (-16, 0, -10), "ua_L": (10, 0, 10)},
        12: {"pelvis_loc": (0, -0.12, -0.09), "pelvis_rot": (14, 0, 14), "spine_rot": (9, 0, 10), "chest_rot": (12, 0, 18), "head_rot": (-16, 0, -22),
             "ua_R": (36, 12, -16), "fa_R": (26, 0, -10), "ha_R": (28, 12, -12),
             "thigh_R": (20, 0, 0), "shin_R": (-18, 0, 0), "thigh_L": (-16, 0, 0), "ua_L": (14, 0, 12), "tabard_rot": (22, 0, 0)},
        22: {"pelvis_loc": (0, 0, -0.02), "chest_rot": (2, 0, 0)},
    })
    make_clip("Cast", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        10: {"pelvis_loc": (0, 0, 0.03), "spine_rot": (-5, 0, 0), "chest_rot": (-8, 0, -8), "head_rot": (-10, 0, 8),
             "ua_R": (-34, -8, 10), "fa_R": (-14, 0, 0), "ua_L": (-24, 0, -10), "tabard_rot": (-10, 0, 0)},
        22: {"pelvis_loc": (0, 0, 0.0)},
    })
    make_clip("Hit", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        5:  {"pelvis_loc": (0, 0.07, -0.07), "pelvis_rot": (-9, 6, -9), "spine_rot": (-9, 4, 0), "chest_rot": (-12, 7, 9),
             "head_rot": (14, 0, -12), "ua_R": (14, 0, 0), "ua_L": (14, 0, 0), "tabard_rot": (-14, 0, 0)},
        20: {"pelvis_loc": (0, 0, 0.0)},
    })
    make_clip("Stun", {
        1:  {"pelvis_loc": (0, 0, -0.26), "pelvis_rot": (20, 0, 0), "spine_rot": (12, 0, 0), "chest_rot": (14, 0, -4),
             "head_rot": (20, 0, 0), "thigh_R": (50, 0, 0), "shin_R": (-56, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-68, 0, 0), "tabard_rot": (18, 0, 0)},
        20: {"pelvis_loc": (0, 0, -0.29), "pelvis_rot": (23, 0, 0), "spine_rot": (14, 0, 0), "chest_rot": (17, 0, -2),
             "head_rot": (24, 0, 4), "thigh_R": (52, 0, 0), "shin_R": (-58, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-68, 0, 0), "tabard_rot": (20, 0, 0)},
        40: {"pelvis_loc": (0, 0, -0.26), "pelvis_rot": (20, 0, 0), "spine_rot": (12, 0, 0), "chest_rot": (14, 0, -4),
             "head_rot": (20, 0, 0), "thigh_R": (50, 0, 0), "shin_R": (-56, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-68, 0, 0), "tabard_rot": (18, 0, 0)},
    })
    make_clip("Execute", {
        1:  {"pelvis_loc": (0, 0, -0.02)},
        8:  {"pelvis_loc": (0, 0.04, 0.10), "pelvis_rot": (-8, 0, -14), "chest_rot": (-14, 0, -20),
             "ua_R": (-48, -10, 12), "fa_R": (-20, 0, 0), "ua_L": (8, 0, 10)},
        16: {"pelvis_loc": (0, -0.14, -0.16), "pelvis_rot": (18, 0, 12), "spine_rot": (10, 0, 0), "chest_rot": (16, 0, 16),
             "ua_R": (42, 10, -14), "fa_R": (24, 0, -10), "ha_R": (26, 10, -10),
             "thigh_R": (36, 0, 0), "shin_R": (-40, 0, 0), "thigh_L": (-20, 0, 0), "shin_L": (-36, 0, 0), "tabard_rot": (22, 0, 0)},
        28: {"pelvis_loc": (0, 0, -0.02)},
    })
    make_clip("Death", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        8:  {"pelvis_loc": (0, 0.05, -0.18), "pelvis_rot": (-16, 5, 0), "spine_rot": (-10, 0, 0), "chest_rot": (-14, 0, 0),
             "thigh_R": (22, 0, 0), "shin_R": (-44, 0, 0), "thigh_L": (16, 0, 0), "shin_L": (-38, 0, 0)},
        22: {"pelvis_loc": (0, 0.30, -0.70), "pelvis_rot": (-80, 0, 6), "head_rot": (10, 0, -16),
             "thigh_R": (10, 0, -8), "shin_R": (-14, 0, 0), "thigh_L": (6, 0, 10), "tabard_rot": (-10, 0, 0)},
        30: {"pelvis_loc": (0, 0.32, -0.72), "pelvis_rot": (-84, 0, 6), "head_rot": (12, 0, -18),
             "thigh_R": (8, 0, -8), "shin_R": (-12, 0, 0), "thigh_L": (4, 0, 10), "tabard_rot": (-8, 0, 0)},
    })
    bpy.context.scene.frame_set(1)


def _audit_naming(arm_obj, parts):
    bad = []
    for o in [arm_obj] + parts:
        if not o.name.startswith(bmm.ALLOWED_PREFIXES):
            bad.append(f"obj:{o.name}")
        if any(s in o.name for s in bmm.DEFAULT_BAD_SUBSTRS):
            bad.append(f"default_obj:{o.name}")
        if o.type == "MESH":
            if not o.data.name.startswith(bmm.ALLOWED_PREFIXES):
                bad.append(f"mesh:{o.data.name}")
            for m in o.data.materials:
                if m is not None and not m.name.startswith("MAT_"):
                    bad.append(f"mat:{m.name}")
    for b in arm_obj.data.bones:
        if not b.name.startswith("RIG_"):
            bad.append(f"bone:{b.name}")
    if bad:
        raise RuntimeError(f"NAMING AUDIT FAILED: {bad}")
    print(f"[NAMING AUDIT PASSED] {len(parts)} meshes + {len(arm_obj.data.bones)} RIG_ bones + strict MAT_/ARM_/WPN_/DEC_ prefixes.")


def _check_anim_stretch(arm_obj, parts):
    deps = bpy.context.evaluated_depsgraph_get()
    saved_mute = {tr.name: tr.mute for tr in arm_obj.animation_data.nla_tracks}
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = True

    def eval_obj(o, act_name, fr):
        act = bpy.data.actions.get(act_name)
        arm_obj.animation_data.action = act
        if hasattr(arm_obj.animation_data, "action_slot") and act is not None and getattr(act, "slots", None):
            try:
                arm_obj.animation_data.action_slot = act.slots[0]
            except Exception:
                pass
        if bpy.context.scene.frame_current == fr:
            bpy.context.scene.frame_set(fr - 1 if fr > 0 else 1)
        bpy.context.scene.frame_set(fr)
        deps.update()
        ev = o.evaluated_get(deps)
        m = ev.to_mesh()
        co = np.empty(len(m.vertices) * 3, dtype=np.float32)
        m.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        return co.reshape((-1, 3))

    cache = {}
    for o in parts:
        if len(o.data.edges) == 0:
            continue
        e_idx = np.empty(len(o.data.edges) * 2, dtype=np.int32)
        o.data.edges.foreach_get("vertices", e_idx)
        e_idx = e_idx.reshape((-1, 2))
        v0 = eval_obj(o, "Idle", 1)
        cache[o.name] = (o, e_idx, np.linalg.norm(v0[e_idx[:, 0]] - v0[e_idx[:, 1]], axis=1))

    failures = []
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        f0, f1 = act.frame_range
        frames = sorted({int(round(f0 + (f1 - f0) * i / 5.0)) for i in range(6)})
        worst = 0.0
        worst_nm = ""
        tot_over = 0
        for fr in frames:
            for nm, (o, e_idx, base_len) in cache.items():
                v1 = eval_obj(o, act.name, fr)
                st = np.linalg.norm(v1[e_idx[:, 0]] - v1[e_idx[:, 1]], axis=1) - base_len
                mx_st = float(np.max(st))
                tot_over += int(np.sum(st > 0.10))
                if mx_st > worst:
                    worst = mx_st
                    worst_nm = o.name
        print(f"[STRETCH CHECK] {act.name:12s} f{int(f0):3d}-{int(f1):3d}: edges>0.10m={tot_over:3d} | max={worst:.3f}m ({worst_nm})")
        if tot_over > 0:
            failures.append(act.name)
    if failures:
        raise RuntimeError(f"STRETCH CHECK FAILED: {failures}")

    arm_obj.animation_data.action = None
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    bpy.context.scene.frame_set(1)


def _assert_bust_front_winding(parts):
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [(o.name, BVHTree.FromObject(o, deps)) for o in parts if o.type == "MESH"]
    cam = Vector((-0.18, -1.35, 1.66))
    tgt = Vector((0.03, 0.20, 1.64))
    fwd = (tgt - cam).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    front_hits = 0
    back_hits = 0
    back_by_obj = {}
    for iy in range(-15, 16):
        for ix in range(-15, 16):
            ro = cam + right * (ix * 0.012) + up * (iy * 0.012)
            best_d = 1e9
            best_n = None
            best_nm = None
            for nm, tr in trees:
                loc, nrm, _, d = tr.ray_cast(ro, fwd)
                if loc is not None and d < best_d:
                    best_d = d
                    best_n = nrm
                    best_nm = nm
            if best_n is None:
                continue
            if best_n.dot(fwd) < 0.0:
                front_hits += 1
            else:
                back_hits += 1
                back_by_obj[best_nm] = back_by_obj.get(best_nm, 0) + 1
    print(f"[BUST WINDING CHECK] front={front_hits} back={back_hits} back_by_obj={back_by_obj}")
    if back_hits > 0 or front_hits < 900:
        raise RuntimeError(f"BUST WINDING CHECK FAILED: front={front_hits}, back={back_hits}, back_by_obj={back_by_obj}")


def _render_helmet_backface_proof(tmp_dir: str, out_path: str):
    scene = bpy.context.scene
    pe, pv, px = scene.render.engine, scene.view_settings.view_transform, scene.view_settings.exposure
    scene.render.resolution_x, scene.render.resolution_y = 640, 640
    scene.render.image_settings.file_format = "PNG"
    cam = bmm._ensure_studio_rig(1.18, 3.85)
    angles = [
        ("fl", Vector((-0.30, -1.05, 1.66)), Vector((0.03, 0.18, 1.63))),
        ("fr", Vector((0.36, -1.05, 1.66)), Vector((0.03, 0.18, 1.63))),
    ]
    quads = []

    # Top row: Blender Workbench with strict single-sided Backface Culling ON + Texture
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "TEXTURE"
    scene.display.shading.show_backface_culling = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.0
    for tag, cloc, ctgt in angles:
        cam.location = cloc
        cam.rotation_euler = (ctgt - cloc).normalized().to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(tmp_dir, f"sm_helm_wb_{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((640, 640, 4)))
        bpy.data.images.remove(im)

    # Bottom row: Cycles PBR macro renders of the same 2 angles
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 28
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.55
    for tag, cloc, ctgt in angles:
        cam.location = cloc
        cam.rotation_euler = (ctgt - cloc).normalized().to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(tmp_dir, f"sm_helm_cy_{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((640, 640, 4)))
        bpy.data.images.remove(im)

    scene.render.engine, scene.view_settings.view_transform, scene.view_settings.exposure = pe, pv, px
    bmm._stitch_grid(quads, 2, 2, 640, (0.28, 0.85, 0.45), out_path)
    print(f"[HELMET PROOF] Saved backface-culled proof sheet: {out_path}")


def _render_closeups(tmp_dir: str, out_path: str):
    scene = bpy.context.scene
    scene.render.engine, scene.render.resolution_x, scene.render.resolution_y = "CYCLES", 640, 640
    scene.render.image_settings.file_format, scene.cycles.samples = "PNG", 24
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.55
    cam = bmm._ensure_studio_rig(1.18, 3.85)
    shots = [
        ("bust",   Vector((-0.44, -1.52, 1.72)), Vector((0.02, 0.08, 1.48))),
        ("right",  Vector((-1.55, -0.78, 1.62)), Vector((-0.26, 0.14, 1.42))),
        ("left",   Vector((1.48,  -1.18, 1.56)), Vector((0.18, -0.18, 1.32))),
        ("greaves", Vector((-0.62, -1.78, 0.72)), Vector((0.04, 0.14, 0.56))),
    ]
    quads = []
    for tag, cloc, ctgt in shots:
        cam.location = cloc
        cam.rotation_euler = (ctgt - cloc).normalized().to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(tmp_dir, f"sm_cu_{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((640, 640, 4)))
        bpy.data.images.remove(im)
    bmm._stitch_grid(quads, 2, 2, 640, (0.85, 0.68, 0.25), out_path)
    print(f"[CLOSEUP] Saved: {out_path}")


def main():
    tmp_dir = tempfile.mkdtemp(prefix="da_master_sm_")
    bmm.clear_scene()
    bmm.setup_cycles(samples=24, device_pref="CUDA")
    col = bmm.ensure_collection("RIG_azrael_varro_Col")

    # 1. Import modular 18-part Primaris Captain OBJ & delete 40mm base disc
    bpy.ops.wm.obj_import(filepath=SRC_OBJ)
    for o in list(bpy.data.objects):
        if "40mm" in o.name or "32mm" in o.name or "Cylinder" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)

    parts = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in parts:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Normalize total height to 2.38m (helmet crown ~1.80m, grounded min_z=0.0, centered X/Y)
    all_v = [v.co for o in parts for v in o.data.vertices]
    min_x, max_x = min(v.x for v in all_v), max(v.x for v in all_v)
    min_y, max_y = min(v.y for v in all_v), max(v.y for v in all_v)
    min_z, max_z = min(v.z for v in all_v), max(v.z for v in all_v)
    sc = 2.38 / max(1e-4, max_z - min_z)
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    for o in parts:
        for v in o.data.vertices:
            v.co.x = (v.co.x - cx) * sc
            v.co.y = (v.co.y - cy) * sc
            v.co.z = (v.co.z - min_z) * sc
        o.data.update()

    # Rename strictly with ARM_/WPN_/DEC_ prefixes
    by_name = {}
    for o in parts:
        new_name = _map_part_name(o.name)
        o.name = new_name
        o.data.name = f"{new_name}_Mesh"
        by_name[new_name] = o

    # 2. Pitch WPN_PowerSword + ARM_Gauntlet_R forward ~16 deg into commanding guard
    _pitch_sword_guard(by_name.get("WPN_PowerSword"), by_name.get("ARM_Gauntlet_R"), Vector((-0.48, -0.31, 1.38)), angle_deg=16.0)

    # 3. Author 2048x2048 Dark Angels PBR Material Suite
    mats = _build_pbr_materials(tmp_dir)
    for nm, o in by_name.items():
        o.data.materials.clear()
        if nm in ("DEC_Tabard", "DEC_Cape"):
            o.data.materials.append(mats["cloth"])
        elif nm == "WPN_Bolter":
            o.data.materials.append(mats["bolter"])
        elif nm == "DEC_IronHalo":
            o.data.materials.append(mats["armor"])
            o.data.materials.append(mats["gold"])
        else:
            o.data.materials.append(mats["armor"])

    # Assign solid Old Gold to tiny bottom mounting tab on DEC_IronHalo (eliminates white UV artifact behind helmet!)
    ih = by_name.get("DEC_IronHalo")
    if ih is not None:
        tab_faces = 0
        for p in ih.data.polygons:
            if p.center.z < 1.93:
                p.material_index = 1
                tab_faces += 1
        print(f"[IRON HALO] Assigned MAT_DA_GoldEmblem to {tab_faces} lower plinth faces.")

    # 4. Angle-creased subdivision (40 deg) + Weighted Normals + Triangulate
    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        valid = not o.data.validate(verbose=False)
        tris = len(o.data.polygons)
        total_tris += tris
        if not valid:
            raise RuntimeError(f"Mesh invalid after subdivide: {nm}")
    print(f"[GEOMETRY] 18 modular parts subdivided cleanly: {total_tris} tris (all valid=True)")

    # 5. Mount 3D sculpted Dark Angels Winged Sword emblem flush on ARM_Pauldron_R
    emblem = _build_winged_sword_emblem(by_name["ARM_Pauldron_R"], mats["gold"], col)
    tri_e = emblem.modifiers.new("Triangulate", "TRIANGULATE")
    if hasattr(tri_e, "keep_custom_normals"):
        tri_e.keep_custom_normals = True
    bpy.ops.object.select_all(action="DESELECT")
    emblem.select_set(True)
    bpy.context.view_layer.objects.active = emblem
    bpy.ops.object.modifier_apply(modifier="Bevel")
    bpy.ops.object.modifier_apply(modifier="WeightedNormal")
    bpy.ops.object.modifier_apply(modifier=tri_e.name)
    emblem.data.name = "DEC_WingedSword_Mesh"
    parts.append(emblem)
    total_tris += len(emblem.data.polygons)
    print(f"[EMBLEM] DEC_WingedSword mounted on ARM_Pauldron_R (+{len(emblem.data.polygons)} tris, total={total_tris} tris)")

    # 5b. Add closed undersuit neck seal cylinder between helmet chin & gorget collar
    neck_seal = _build_neck_seal(mats["undersuit"], col)
    parts.append(neck_seal)
    total_tris += len(neck_seal.data.polygons)
    print(f"[NECK SEAL] ARM_NeckSeal added (+{len(neck_seal.data.polygons)} tris, total={total_tris} tris)")

    # 5c. Enforce outward-facing polygon winding on front bust / helmet before rigging
    _assert_bust_front_winding(parts)

    # 6. Build 25-bone RIG_Marine_Master skeleton, skin smoothly & author calibrated V2 clips
    arm_obj = _build_armature(col)
    _skin_modular_parts(parts, arm_obj)
    azrael_anims.author_anims(arm_obj, parts=parts)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    azrael_anims.audit_authored_clips(arm_obj, parts)

    # 7. Export Godot 4.4 GLB
    bmm._export_glb(arm_obj, parts, OUT_GLB, total_tris)

    # 8. Render Blender Quality-Control sheets (including backface-culled helmet macro proof)
    if FAST:
        print("[FAST] Skipping QC renders")
        return
    bmm.render_viewport_sheet(os.path.join(SHOW_DIR, "master_sm_viewport.png"), target_z=1.18, radius=3.95, size=640)
    bmm.render_cycles_sheet(os.path.join(SHOW_DIR, "master_sm_cycles.png"), target_z=1.18, radius=3.95, size=640, samples=22)
    _render_helmet_backface_proof(tmp_dir, os.path.join(SHOW_DIR, "master_sm_helmet_fixed.png"))
    _render_closeups(tmp_dir, os.path.join(SHOW_DIR, "master_sm_closeup.png"))
    bmm.render_animation_contact_sheet(arm_obj, os.path.join(SHOW_DIR, "master_sm_anims.png"), target_z=1.18, radius=4.10, size=480, samples=16)


if __name__ == "__main__":
    main()
