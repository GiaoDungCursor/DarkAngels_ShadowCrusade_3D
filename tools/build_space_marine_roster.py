"""
Dark Angels: Shadow Crusade 3D — Modular Space Marine Roster Builder (8 Units)
Upgrades all 5 remaining Dark Angels Heroes + 3 Chaos/Fallen Space Marines
to the validated azrael_varro.glb Master Space Marine standard:
  - Authentic modular hard-surface Warhammer 40k geometry (zero bare heads, zero base discs)
  - 100% raw outward .obj polygon winding preserved (NEVER recalc_face_normals on imported OBJs!)
  - Faction-accurate PBR suites (1024x1024 JPEG, 1536x1536 JPEG for Boss fallen_lord)
  - 25-bone RIG_Marine_Master skeleton, smooth spatial KDTree cluster skinning (0 edges > 0.10m)
  - Calibrated 18-clip V2 animation suite (space_marine_anims_v2.py)

Usage:
    blender --background --python-exit-code 1 --python tools/build_space_marine_roster.py
    blender --background --python-exit-code 1 --python tools/build_space_marine_roster.py -- --only=iolan,rusk
"""

import math
import os
import shutil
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
import space_marine_anims_v2 as sm_anims

FAST = os.environ.get("DA_FAST", "0") == "1"
ROOT = os.path.dirname(TOOLS_DIR)
STAGE_DIR = os.path.join(ROOT, "assets", "models", "downloaded", "tts_space_marines")
PRIMARIS_CAPTAIN_TEX = os.path.join(ROOT, "assets", "models", "downloaded", "tts_primaris_captain", "primaris_captain.jpg")
OUT_DIR = os.path.join(ROOT, "assets", "models", "custom")
SHOW_DIR = os.path.join(ROOT, "docs", "models_showcase")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SHOW_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Image & PBR helpers
# ---------------------------------------------------------------------------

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
    in_h, in_w, _ = img_rgb.shape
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


def _srgb_to_arr(hex_str: str):
    h = hex_str.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def _hex_lin_rgba(hex_str: str, alpha=1.0):
    return bmm.hex_to_linear(hex_str, alpha)


def _scrub_blue_atlas_decals(rgb: np.ndarray, tex_key: str) -> np.ndarray:
    """Erase white/foreign chapter decals (Ultramarines Omega, tactical arrows) inside known blue atlas UV boxes."""
    key = tex_key.lower()
    boxes = {
        "primaris_captain.jpg": [
            (0.16, 0.26, 0.65, 0.76),
            (0.49, 0.60, 0.31, 0.49),
            (0.56, 0.68, 0.18, 0.33),
            (0.87, 0.99, 0.31, 0.44),
        ],
        "librarian.jpg": [
            (0.23, 0.34, 0.82, 0.97),
        ],
        "intercessor_1814.jpg": [
            (0.49, 0.66, 0.00, 0.31),
            (0.79, 0.99, 0.33, 0.44),
        ],
        "heavy_intercessor.jpg": [
            (0.49, 0.66, 0.00, 0.31),
            (0.79, 0.99, 0.33, 0.44),
        ],
    }.get(key)
    if not boxes:
        return rgb

    h, w, _ = rgb.shape
    r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    sat = (mx - mn) / (mx + 1e-5)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    is_blue = (b > r * 1.30) & (b > g * 1.12) & (sat > 0.20) & (mx > 0.06)
    is_gold = (r > b * 1.45) & (g > b * 1.15) & (sat > 0.24) & (lum > 0.12)

    roi = np.zeros((h, w), dtype=np.float32)
    for u0, u1, v0, v1 in boxes:
        x0, x1 = max(0, int(u0 * w)), min(w, int(u1 * w))
        y0, y1 = max(0, int(v0 * h)), min(h, int(v1 * h))
        roi[y0:y1, x0:x1] = 1.0

    # 14-pixel box-neighborhood blue density via integral image
    pad = 14
    bp = np.pad(is_blue.astype(np.float32), pad, mode="edge")
    cs = np.cumsum(np.cumsum(bp, axis=0), axis=1)
    k = 2 * pad
    nb_blue = (cs[k:, k:] - cs[:-k, k:] - cs[k:, :-k] + cs[:-k, :-k]) / float(k * k)

    # 18-iteration normalized masked convolution blue infill
    num = rgb * is_blue[:, :, None].astype(np.float32)
    den = is_blue.astype(np.float32)
    for _ in range(18):
        b_den = _blur_mask(den, 1)
        b_num = np.stack([_blur_mask(num[:, :, c], 1) for c in range(3)], axis=-1)
        valid = b_den > 1e-4
        est = b_num / np.maximum(b_den[:, :, None], 1e-4)
        num = np.where(is_blue[:, :, None], rgb, np.where(valid[:, :, None], est, num))
        den = np.where(is_blue, 1.0, np.where(valid, 1.0, den))
    blue_infill = num / np.maximum(den[:, :, None], 1e-4)

    raw_scrub = ((~is_blue) & (~is_gold) & (lum > 0.16) & (nb_blue > 0.14)).astype(np.float32)
    m_scrub = np.clip(_blur_mask(raw_scrub, 2) * 1.8, 0.0, 1.0) * roi
    return np.clip(rgb * (1.0 - m_scrub[:, :, None]) + blue_infill * m_scrub[:, :, None], 0.0, 1.0).astype(np.float32)


def _hsv_masks(rgb: np.ndarray):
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
    m_blue = _blur_mask(
        np.clip((hue - 182.0) / 14.0, 0.0, 1.0)
        * np.clip((258.0 - hue) / 14.0, 0.0, 1.0)
        * np.clip((sat - 0.16) / 0.12, 0.0, 1.0)
        * np.clip((mx - 0.03) / 0.05, 0.0, 1.0), 2)
    m_gold = _blur_mask(
        np.clip((hue - 22.0) / 10.0, 0.0, 1.0)
        * np.clip((64.0 - hue) / 10.0, 0.0, 1.0)
        * np.clip((sat - 0.24) / 0.14, 0.0, 1.0)
        * np.clip((lum - 0.10) / 0.08, 0.0, 1.0), 1)
    h_red = np.minimum(hue, 360.0 - hue)
    m_red = _blur_mask(
        np.clip((16.0 - h_red) / 7.0, 0.0, 1.0)
        * np.clip((sat - 0.28) / 0.14, 0.0, 1.0)
        * np.clip((mx - 0.08) / 0.08, 0.0, 1.0), 1)
    m_red = np.clip(m_red * (1.0 - m_gold), 0.0, 1.0)
    m_green_lens = _blur_mask(
        np.clip((hue - 82.0) / 14.0, 0.0, 1.0)
        * np.clip((165.0 - hue) / 14.0, 0.0, 1.0)
        * np.clip((sat - 0.22) / 0.14, 0.0, 1.0)
        * np.clip((mx - 0.12) / 0.10, 0.0, 1.0), 1)
    m_white = _blur_mask(
        np.clip((0.20 - sat) / 0.10, 0.0, 1.0)
        * np.clip((lum - 0.30) / 0.12, 0.0, 1.0), 2)
    m_light_grey = _blur_mask(
        np.clip((0.22 - sat) / 0.10, 0.0, 1.0)
        * np.clip((lum - 0.06) / 0.08, 0.0, 1.0), 2)
    return dict(hue=hue, sat=sat, lum=lum, mx=mx, m_blue=m_blue, m_gold=m_gold,
                m_red=m_red, m_green_lens=m_green_lens, m_white=m_white, m_light_grey=m_light_grey)


def _shade_palette(base_hex, hi_hex, lum, lo_ref=0.08, span_ref=0.45):
    base = _srgb_to_arr(base_hex)[None, None, :]
    hi = _srgb_to_arr(hi_hex)[None, None, :]
    t = np.clip((lum - lo_ref) / span_ref, 0.0, 1.35)[:, :, None]
    return np.clip(base * (0.28 + 1.08 * t) + hi * np.clip(t - 0.65, 0.0, 0.85) * 0.50, 0.0, 1.0)


def _make_tex_mat(mname, alb_im, nrm_im, orm_im=None, emi_im=None, em_strength=3.2,
                  fixed_rough=0.42, fixed_metal=0.18, nrm_strength=0.42, double_sided=False):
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
        bsdf.inputs["Roughness"].default_value = float(fixed_rough)
        bsdf.inputs["Metallic"].default_value = float(fixed_metal)
    if emi_im is not None:
        te = nt.nodes.new("ShaderNodeTexImage")
        te.image = emi_im
        es = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if es is not None:
            nt.links.new(te.outputs["Color"], es)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = float(em_strength)
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = nrm_im
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nm.inputs["Strength"].default_value = float(nrm_strength)
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def _make_solid_mat(mname, hex_col, rough=0.35, metal=0.85, em_hex=None, em_strength=0.0, double_sided=False):
    mat = bpy.data.materials.new(mname)
    mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = _hex_lin_rgba(hex_col)
    bsdf.inputs["Roughness"].default_value = float(rough)
    bsdf.inputs["Metallic"].default_value = float(metal)
    if em_hex and em_strength > 0.0:
        es = bsdf.inputs.get("Emission Color") or bsdf.inputs.get("Emission")
        if es is not None:
            es.default_value = _hex_lin_rgba(em_hex)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = float(em_strength)
    return mat


def _build_recolored_mats(prefix: str, tex_file: str, tmp_dir: str, tex_res: int,
                          src_family: str, armor_hex: str, armor_hi_hex: str,
                          accent_hex: str, gold_hex: str, cloth_hex: str,
                          visor_hex: str, weapon_red_hex: str,
                          armor_metal=0.18, armor_rough=0.40,
                          double_sided_armor=False, weapon_tint_mode="red_casing",
                          accent_blend=0.72):
    tex_path = tex_file if os.path.isabs(tex_file) else os.path.join(STAGE_DIR, tex_file)
    src_im = bpy.data.images.load(tex_path)
    sw, sh = src_im.size[0], src_im.size[1]
    buf = np.empty(sw * sh * 4, dtype=np.float32)
    src_im.pixels.foreach_get(buf)
    bpy.data.images.remove(src_im)
    rgb = _resize_bilinear(buf.reshape((sh, sw, 4))[:, :, :3], tex_res, tex_res)
    if src_family == "blue":
        rgb = _scrub_blue_atlas_decals(rgb, os.path.basename(tex_path))
    mk = _hsv_masks(rgb)
    lum, sat = mk["lum"], mk["sat"]
    m_gold, m_red, m_lens = mk["m_gold"], mk["m_red"], mk["m_green_lens"]

    if src_family == "blue":
        m_arm = mk["m_blue"]
        lo_ref, sp_ref = 0.06, 0.38
    else:
        # white armor source (exclude bright gold & red trim)
        m_arm = np.clip(mk["m_white"] * (1.0 - m_gold) * (1.0 - m_red), 0.0, 1.0)
        lo_ref, sp_ref = 0.24, 0.56

    arm_col = _shade_palette(armor_hex, armor_hi_hex, lum, lo_ref=lo_ref, span_ref=sp_ref)
    out_rgb = rgb * (1.0 - m_arm[:, :, None]) + arm_col * m_arm[:, :, None]

    # Recolor red trim/kneepads if accent_hex specified
    if accent_hex:
        acc_col = _shade_palette(accent_hex, accent_hex, lum, lo_ref=0.06, span_ref=0.35)
        out_rgb = out_rgb * (1.0 - m_red[:, :, None] * accent_blend) + acc_col * (m_red[:, :, None] * accent_blend)

    # Enrich gold/brass filigree
    g_col = _shade_palette(gold_hex, gold_hex, lum, lo_ref=0.08, span_ref=0.30)
    out_rgb = out_rgb * (1.0 - m_gold[:, :, None] * 0.55) + g_col * (m_gold[:, :, None] * 0.55)

    # Visor / lens glow ONLY from green optical lenses (never from red purity seals/wax cords/bronze trim!)
    m_eye = _blur_mask(m_lens, 1)
    v_col = _srgb_to_arr(visor_hex)[None, None, :]
    out_rgb = out_rgb * (1.0 - m_eye[:, :, None]) + v_col * m_eye[:, :, None]

    # Shared tangent normal from luminance relief
    gy, gx = np.gradient(lum)
    nx = np.clip(-gx * 3.4, -1.0, 1.0) * 0.5 + 0.5
    ny = np.clip(-gy * 3.4, -1.0, 1.0) * 0.5 + 0.5
    nrm_rgb = np.stack([nx, ny, np.ones_like(nx)], axis=-1)
    grad_mag = np.clip(np.sqrt(gx * gx + gy * gy) * 6.0, 0.0, 1.0)

    neutral_metal = (1.0 - np.clip(m_arm + m_gold + m_red + m_eye, 0.0, 1.0)) * np.clip((0.20 - sat) / 0.12, 0.0, 1.0)
    metallic = np.clip(armor_metal * m_arm + 0.90 * m_gold + 0.84 * neutral_metal * np.clip((lum - 0.07) / 0.14, 0.0, 1.0), 0.0, 0.95)
    roughness = np.clip(armor_rough * m_arm + 0.27 * m_gold + 0.34 * neutral_metal + 0.52 * (1.0 - np.clip(m_arm + m_gold + neutral_metal, 0.0, 1.0)) - grad_mag * 0.08, 0.18, 0.90)
    ao = np.clip(0.54 + 0.46 * lum, 0.34, 1.0)
    orm_rgb = np.stack([ao, roughness, metallic], axis=-1)
    emi_rgb = v_col * m_eye[:, :, None]

    # Matte cloth map (tabard, cape)
    m_cloth = mk["m_light_grey"] if src_family == "blue" else np.clip(mk["m_white"] + mk["m_red"] * 0.8, 0.0, 1.0)
    c_col = _shade_palette(cloth_hex, cloth_hex, lum, lo_ref=0.08, span_ref=0.45)
    cloth_rgb = out_rgb * (1.0 - m_cloth[:, :, None]) + c_col * m_cloth[:, :, None]

    # Weapon casing map (preserves gunmetal barrels & gold skulls!)
    if weapon_tint_mode == "keep_steel":
        wpn_rgb = rgb.copy()
        w_casing = np.zeros_like(lum)
    else:
        w_casing = _blur_mask(
            np.clip((lum - 0.07) / 0.07, 0.0, 1.0)
            * np.clip((0.50 - lum) / 0.12, 0.0, 1.0)
            * np.clip((0.20 - sat) / 0.09, 0.0, 1.0)
            * (1.0 - m_gold) * (1.0 - m_red), 2)
        wc_col = _shade_palette(weapon_red_hex, weapon_red_hex, lum, lo_ref=0.06, span_ref=0.35)
        wpn_rgb = out_rgb * (1.0 - w_casing[:, :, None]) + wc_col * w_casing[:, :, None]
    wpn_orm = np.stack([ao, np.clip(roughness * (1.0 - w_casing) + 0.38 * w_casing, 0.20, 0.88),
                        np.clip(metallic * (1.0 - w_casing) + 0.24 * w_casing, 0.0, 0.92)], axis=-1)

    im_alb = _pack_jpg(f"TEX_{prefix}_Alb", out_rgb, tmp_dir, False)
    im_orm = _pack_jpg(f"TEX_{prefix}_ORM", orm_rgb, tmp_dir, True)
    im_nrm = _pack_jpg(f"TEX_{prefix}_Nrm", nrm_rgb, tmp_dir, True)
    im_emi = _pack_jpg(f"TEX_{prefix}_Emi", emi_rgb, tmp_dir, False)
    im_cl = _pack_jpg(f"TEX_{prefix}_Cloth", cloth_rgb, tmp_dir, False)
    im_wpn = _pack_jpg(f"TEX_{prefix}_Wpn", wpn_rgb, tmp_dir, False)
    im_worm = _pack_jpg(f"TEX_{prefix}_WORM", wpn_orm, tmp_dir, True)

    return {
        "armor": _make_tex_mat(f"MAT_{prefix}_Armor", im_alb, im_nrm, orm_im=im_orm, emi_im=im_emi, em_strength=3.0, double_sided=double_sided_armor),
        "cloth": _make_tex_mat(f"MAT_{prefix}_Cloth", im_cl, im_nrm, fixed_rough=0.86, fixed_metal=0.0, nrm_strength=0.35, double_sided=True),
        "weapon": _make_tex_mat(f"MAT_{prefix}_Weapon", im_wpn, im_nrm, orm_im=im_worm, nrm_strength=0.42, double_sided=False),
        "gold": _make_solid_mat(f"MAT_{prefix}_Gold", gold_hex, rough=0.27, metal=0.92),
        "bone": _make_solid_mat(f"MAT_{prefix}_Bone", "#C4B488", rough=0.52, metal=0.06),
        "dark_iron": _make_solid_mat(f"MAT_{prefix}_Iron", "#24262B", rough=0.36, metal=0.88),
        "steel": _make_solid_mat(f"MAT_{prefix}_Steel", "#8D969C", rough=0.22, metal=0.95),
        "undersuit": _make_solid_mat(f"MAT_{prefix}_UnderSuit", "#171B1A", rough=0.76, metal=0.08, double_sided=True),
        "green_pauldron": _make_solid_mat(f"MAT_{prefix}_DAGreen", "#173C2B", rough=0.40, metal=0.18),
        "glow": None,
        "img_nrm": im_nrm,
    }


# ---------------------------------------------------------------------------
# Geometry Processing (PRESERVE OUTWARD OBJ WINDING!)
# ---------------------------------------------------------------------------

def _subdivide_hard_surface(obj):
    """Exact azrael_varro pipeline — separates zero-thickness duplicate pairs, NEVER calls recalc_face_normals!"""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.normal_update()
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
    bad_edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.link_loops[0].vert == e.link_loops[1].vert]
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


def _finalize_proc_obj(obj):
    tri = obj.modifiers.new("Triangulate", "TRIANGULATE")
    if hasattr(tri, "keep_custom_normals"):
        tri.keep_custom_normals = True
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    for m in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    obj.data.name = f"{obj.name}_Mesh"
    obj.data.update()
    return obj


def _build_neck_seal(mat_undersuit, col, loc=(0.0, 0.04, 1.50), r_bot=0.105, r_top=0.090, h=0.15):
    bm = bmesh.new()
    bmm._bm_add_cyl(bm, r_bot, r_top, h, segs=14, loc=loc, mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj("ARM_NeckSeal", bm, [mat_undersuit], col, smooth=True, sharp_angle_deg=45.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _build_monastic_hood(mat_cloth, col, helm_obj):
    """Build solid watertight 3D Dark Angels monastic cowl around ARM_Helmet, leaving front -Y visor clear."""
    b0, b1 = _obj_bbox(helm_obj)
    hc = (b0 + b1) * 0.5
    hx = max(0.11, (b1.x - b0.x) * 0.5)
    hy = max(0.12, (b1.y - b0.y) * 0.5)
    hz = max(0.12, (b1.z - b0.z) * 0.5)
    bm = bmesh.new()
    # 1. Crown roof plate (slight forward peak framing brow)
    bmm._bm_add_box(bm, (hx * 2.18, hy * 2.02, 0.048),
                    loc=(hc.x, hc.y + 0.025, hc.z + hz + 0.022),
                    rot_deg=(-8.0, 0.0, 0.0), taper_top=(0.86, 0.90), mat_idx=0)
    # 2-3. Upper angled shoulder folds
    for sd in (-1.0, 1.0):
        bmm._bm_add_box(bm, (0.088, hy * 1.98, 0.048),
                        loc=(hc.x + sd * (hx * 0.96), hc.y + 0.025, hc.z + hz * 0.92),
                        rot_deg=(-6.0, sd * 44.0, 0.0), mat_idx=0)
    # 4-5. Side cowl cheeks (stops well behind front visor rim at hc.y - hy * 0.62)
    for sd in (-1.0, 1.0):
        bmm._bm_add_box(bm, (0.048, hy * 1.78, hz * 2.08),
                        loc=(hc.x + sd * (hx + 0.026), hc.y + 0.040, hc.z - 0.008),
                        rot_deg=(0.0, sd * -4.0, sd * -8.0), mat_idx=0)
    # 6. Rear backplate
    bmm._bm_add_box(bm, (hx * 2.26, 0.052, hz * 2.14),
                    loc=(hc.x, hc.y + hy + 0.026, hc.z + 0.012),
                    rot_deg=(6.0, 0.0, 0.0), mat_idx=0)
    # 7. Lower rear neck drape resting onto gorget/backpack
    bmm._bm_add_box(bm, (hx * 2.12, 0.050, 0.160),
                    loc=(hc.x, hc.y + hy + 0.048, hc.z - hz - 0.025),
                    rot_deg=(-16.0, 0.0, 0.0), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj("DEC_MonasticHood", bm, [mat_cloth], col, smooth=False,
                          sharp_angle_deg=36.0, bevel_w=0.005, bevel_segs=1,
                          bevel_angle_deg=34.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _build_front_tabard(mat_cloth, col, mid_x: float, mid_y: float):
    """Build 8-segment watertight front Dark Angels tabard (edges < 0.09m for zero-stretch skinning)."""
    bm = bmesh.new()
    n_seg = 8
    z_top, z_bot = 0.96, 0.34
    seg_h = (z_top - z_bot) / n_seg
    for i in range(n_seg):
        f = i / max(1, n_seg - 1)
        zc = z_top - (i + 0.5) * seg_h
        w = 0.21 + 0.03 * f
        yc = mid_y - 0.205 - 0.032 * f
        bmm._bm_add_box(bm, (w, 0.024, seg_h + 0.008),
                        loc=(mid_x, yc, zc), rot_deg=(4.0, 0.0, 0.0), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj("DEC_Tabard", bm, [mat_cloth], col, smooth=False,
                          sharp_angle_deg=36.0, bevel_w=0.002, bevel_segs=1,
                          bevel_angle_deg=36.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _mount_emblem_on_pauldron(pauldron_obj, mat, col, name="DEC_WingedSword", side_x=-1.0, scale=1.22):
    """Build 3D sculpted Dark Angels Winged Sword emblem and raycast-mount onto outer pauldron."""
    bm = bmesh.new()
    bmm._bm_add_box(bm, (0.018, 0.018, 0.140), loc=(0.0, 0.0, -0.010), taper_bot=(0.15, 0.55), mat_idx=0)
    bmm._bm_add_box(bm, (0.056, 0.020, 0.016), loc=(0.0, 0.0, 0.058), taper_top=(0.90, 0.80), mat_idx=0)
    bmm._bm_add_box(bm, (0.014, 0.014, 0.044), loc=(0.0, 0.0, 0.086), mat_idx=0)
    bmm._bm_add_cyl(bm, 0.014, 0.014, 0.020, segs=8, loc=(0.0, 0.0, 0.112), rot_deg=(90.0, 0.0, 0.0), mat_idx=0)
    for sd in (-1.0, 1.0):
        for i in range(4):
            f = i / 3.0
            span = 0.095 - f * 0.036
            fh = 0.020 - f * 0.004
            pz = 0.052 - f * 0.024
            px = sd * (0.022 + span * 0.48)
            py = -0.003 + f * 0.006
            bmm._bm_add_box(bm, (span, 0.015, fh), loc=(px, py, pz),
                            rot_deg=(0.0, -sd * (24.0 - f * 16.0), sd * (18.0 + f * 6.0)),
                            taper_top=(0.82, 0.72), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    emb = bmm._new_mesh_obj(name, bm, [mat], col, smooth=False, sharp_angle_deg=32.0,
                            bevel_w=0.0016, bevel_segs=1, bevel_angle_deg=32.0, weighted_normal=True)
    bpy.context.view_layer.update()
    pvs = [v.co for v in pauldron_obj.data.vertices]
    pc = Vector((sum(v.x for v in pvs) / len(pvs), sum(v.y for v in pvs) / len(pvs), sum(v.z for v in pvs) / len(pvs)))
    ray_origin = Vector((side_x * 1.50, pc.y, pc.z + 0.02))
    ray_dir = Vector((-side_x, 0.0, 0.0))
    hit, loc, norm, _ = pauldron_obj.ray_cast(ray_origin, ray_dir)
    if not hit:
        loc = Vector((min(v.x for v in pvs) if side_x < 0 else max(v.x for v in pvs), pc.y, pc.z))
        norm = Vector((side_x * 0.88, -0.08, 0.44)).normalized()
    else:
        norm = (norm + Vector((side_x * 0.55, 0.0, 0.22))).normalized()
    if norm.x * side_x < 0.0:
        norm = -norm
    z_axis = (Vector((0.0, 0.0, 1.0)) - norm * norm.z).normalized()
    x_axis = (-norm).cross(z_axis).normalized()
    y_axis = -norm
    emb.location = loc + norm * 0.009
    emb.rotation_euler = Matrix(((x_axis.x, y_axis.x, z_axis.x),
                                 (x_axis.y, y_axis.y, z_axis.y),
                                 (x_axis.z, y_axis.z, z_axis.z))).to_euler()
    emb.scale = Vector((scale, scale, scale))
    bpy.ops.object.select_all(action="DESELECT")
    emb.select_set(True)
    bpy.context.view_layer.objects.active = emb
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return _finalize_proc_obj(emb)


def _add_curved_horn_pair(name, mat, col, helm_center, helm_r=0.11, span_x=0.12, height=0.22,
                          sweep_y=-0.06, thick=0.028, wings=False):
    bm = bmesh.new()
    for sd in (-1.0, 1.0):
        if wings:
            # Swept Ravenwing / Fallen Winged Helm crests
            for i in range(5):
                f = i / 4.0
                ln = 0.20 - f * 0.055
                bmm._bm_add_box(
                    bm, (0.024, ln, 0.044 - f * 0.008),
                    loc=(helm_center.x + sd * (helm_r + 0.03 + f * 0.02),
                         helm_center.y + 0.04 + f * 0.075,
                         helm_center.z + 0.06 + (1.0 - f) * 0.14),
                    rot_deg=(-36.0 + f * 8.0, sd * (-16.0 - f * 5.0), sd * (12.0 + f * 6.0)),
                    taper_top=(0.65, 0.22), mat_idx=0,
                )
        else:
            # Curved tapered Chaos horn (5 segments)
            pts = [
                helm_center + Vector((sd * span_x * 0.72, -0.02, 0.08)),
                helm_center + Vector((sd * (span_x + 0.03), sweep_y * 0.2, 0.08 + height * 0.30)),
                helm_center + Vector((sd * (span_x + 0.06), sweep_y * 0.6, 0.08 + height * 0.62)),
                helm_center + Vector((sd * (span_x + 0.02), sweep_y * 1.1, 0.08 + height * 0.90)),
                helm_center + Vector((sd * (span_x - 0.02), sweep_y * 1.5, 0.08 + height * 1.08)),
            ]
            for i in range(len(pts) - 1):
                p0, p1 = pts[i], pts[i + 1]
                dv = p1 - p0
                mid = (p0 + p1) * 0.5
                r0 = thick * (1.0 - i * 0.20)
                r1 = thick * (1.0 - (i + 1) * 0.22)
                rot = Vector((0, 0, 1)).rotation_difference(dv.normalized()).to_euler()
                bmm._bm_add_cyl(bm, r0, max(0.005, r1), dv.length * 1.08, segs=8, loc=mid,
                                rot_deg=tuple(math.degrees(a) for a in rot), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj(name, bm, [mat], col, smooth=True, sharp_angle_deg=42.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _add_chaos_backpack_rack(name, mat_iron, mat_brass, mat_bone, col, bp_top_center, has_star=False):
    bm = bmesh.new()
    for sd in (-1.0, 1.0):
        bx = bp_top_center.x + sd * 0.20
        by = bp_top_center.y + 0.02
        bz = bp_top_center.z
        bmm._bm_add_cyl(bm, 0.022, 0.006, 0.42, segs=8, loc=(bx, by + 0.02, bz + 0.16),
                        rot_deg=(10.0, sd * -12.0, 0.0), mat_idx=0)
        # Trophy cross-bar & impaled skull-orb
        bmm._bm_add_box(bm, (0.14, 0.024, 0.024), loc=(bx, by + 0.02, bz + 0.20), mat_idx=1)
        bmm._bm_add_cyl(bm, 0.036, 0.030, 0.068, segs=8, loc=(bx + sd * 0.04, by + 0.01, bz + 0.26), mat_idx=2)
    if has_star:
        # Eight-pointed Chaos Star emblem crowning Havoc rack
        sc = bp_top_center + Vector((0.0, 0.04, 0.24))
        bmm._bm_add_cyl(bm, 0.105, 0.105, 0.024, segs=12, loc=sc, rot_deg=(90.0, 0.0, 0.0), mat_idx=1)
        for k in range(8):
            ang = k * (math.pi / 4.0)
            dv = Vector((math.cos(ang), 0.0, math.sin(ang)))
            ln = 0.20 if k % 2 == 0 else 0.15
            rot = Vector((0, 0, 1)).rotation_difference(dv).to_euler()
            bmm._bm_add_cyl(bm, 0.019, 0.003, ln, segs=6, loc=sc + dv * (ln * 0.52),
                            rot_deg=tuple(math.degrees(a) for a in rot), mat_idx=1)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj(name, bm, [mat_iron, mat_brass, mat_bone], col, smooth=False,
                          sharp_angle_deg=35.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _add_pauldron_spikes(name, mat_brass, col, pauldrons):
    bm = bmesh.new()
    for p_obj, side_x in pauldrons:
        pvs = [v.co for v in p_obj.data.vertices]
        pc = Vector((sum(v.x for v in pvs) / len(pvs), sum(v.y for v in pvs) / len(pvs), sum(v.z for v in pvs) / len(pvs)))
        top_z = max(v.z for v in pvs)
        for dy in (-0.08, 0.06):
            bmm._bm_add_cyl(bm, 0.020, 0.004, 0.16, segs=6,
                            loc=(pc.x + side_x * 0.10, pc.y + dy, top_z + 0.02),
                            rot_deg=(dy * 80.0, side_x * 32.0, 0.0), mat_idx=0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj(name, bm, [mat_brass], col, smooth=False, sharp_angle_deg=35.0, weighted_normal=True)
    return _finalize_proc_obj(o)


def _add_havoc_lascannon_extension(heavy_bolter_obj, mat_iron, mat_brass, mat_glow, col):
    """Attach a blazing twin-rail Warp-Magenta Chaos Lascannon muzzle & coil pack forward of Heavy Bolter."""
    pts = np.array([[v.co.x, v.co.y, v.co.z] for v in heavy_bolter_obj.data.vertices], dtype=np.float32)
    c = pts.mean(axis=0)
    _, _, vt = np.linalg.svd(pts - c, full_matrices=False)
    d = vt[0]
    if d[1] > 0.0:
        d = -d
    proj = (pts - c) @ d
    muzzle = Vector(pts[int(np.argmax(proj))])
    fwd = Vector(d).normalized()
    up_h = Vector((0, 0, 1))
    right = fwd.cross(up_h).normalized()
    up = right.cross(fwd).normalized()
    rot_m = Matrix(((right.x, fwd.x, up.x), (right.y, fwd.y, up.y), (right.z, fwd.z, up.z)))
    rdeg = tuple(math.degrees(a) for a in rot_m.to_euler("XYZ"))

    bm = bmesh.new()
    # Shroud & twin rails extending 0.44m along fwd
    bmm._bm_add_box(bm, (0.14, 0.44, 0.17), loc=muzzle + fwd * 0.18, rot_deg=rdeg, mat_idx=0)
    # Glowing magenta warp core bar running along the outer side & top
    bmm._bm_add_box(bm, (0.155, 0.30, 0.055), loc=muzzle + fwd * 0.16 + up * 0.015, rot_deg=rdeg, mat_idx=2)
    # Twin long cylindrical brass/iron barrels + muzzle vents
    for sz in (-0.042, 0.042):
        bl = muzzle + fwd * 0.44 + up * sz
        bmm._bm_add_cyl(bm, 0.028, 0.024, 0.36, segs=8, loc=bl,
                        rot_deg=tuple(math.degrees(a) for a in Vector((0, 0, 1)).rotation_difference(fwd).to_euler()),
                        mat_idx=1)
        bmm._bm_add_cyl(bm, 0.036, 0.032, 0.09, segs=8, loc=bl + fwd * 0.18,
                        rot_deg=tuple(math.degrees(a) for a in Vector((0, 0, 1)).rotation_difference(fwd).to_euler()),
                        mat_idx=0)
        bmm._bm_add_cyl(bm, 0.016, 0.016, 0.03, segs=8, loc=bl + fwd * 0.225,
                        rot_deg=tuple(math.degrees(a) for a in Vector((0, 0, 1)).rotation_difference(fwd).to_euler()),
                        mat_idx=2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    o = bmm._new_mesh_obj("WPN_ChaosLascannon", bm, [mat_iron, mat_brass, mat_glow], col,
                          smooth=False, sharp_angle_deg=35.0, weighted_normal=True)
    return _finalize_proc_obj(o)


# ---------------------------------------------------------------------------
# Import & Normalization Helpers
# ---------------------------------------------------------------------------

def _import_clean_obj(filename: str, col, pre_rot_z_deg: float = 0.0, drop_substrs=()):
    prev = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=os.path.join(STAGE_DIR, filename))
    imported = [o for o in bpy.data.objects if o not in prev and o.type == "MESH"]
    kept = []
    for o in imported:
        low = o.name.lower()
        if ("cylinder" in low or "32mm" in low or "40mm" in low
                or any(ds.lower() in low for ds in drop_substrs)):
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        for c in list(o.users_collection):
            c.objects.unlink(o)
        col.objects.link(o)
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        if abs(pre_rot_z_deg) > 1e-4:
            rm = Euler((0.0, 0.0, math.radians(pre_rot_z_deg)), "XYZ").to_matrix()
            for v in o.data.vertices:
                v.co = rm @ v.co
            o.data.update()
        kept.append(o)
    return kept


def _normalize_body(parts, body_target_h=1.84, exclude_from_height=("sword", "chainsword", "halo")):
    all_v = [v.co for o in parts for v in o.data.vertices]
    min_z = min(v.z for v in all_v)
    body_objs = [o for o in parts if not any(k in o.name.lower() for k in exclude_from_height)]
    bv = [v.co for o in body_objs for v in o.data.vertices]
    b_max_z = max(v.z for v in bv)
    cx = (min(v.x for v in bv) + max(v.x for v in bv)) * 0.5
    cy = (min(v.y for v in bv) + max(v.y for v in bv)) * 0.5
    sc = body_target_h / max(1e-4, b_max_z - min_z)
    for o in parts:
        for v in o.data.vertices:
            v.co.x = (v.co.x - cx) * sc
            v.co.y = (v.co.y - cy) * sc
            v.co.z = (v.co.z - min_z) * sc
        o.data.update()
    return sc


def _transform_obj_verts(obj, target_center=None, target_height=None, rot_deg=(0.0, 0.0, 0.0)):
    vs = [v.co for v in obj.data.vertices]
    c = Vector((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs), sum(v.z for v in vs) / len(vs)))
    h = max(1e-4, max(v.z for v in vs) - min(v.z for v in vs))
    sc = (target_height / h) if target_height is not None else 1.0
    rm = Euler([math.radians(a) for a in rot_deg], "XYZ").to_matrix()
    tc = Vector(target_center) if target_center is not None else c
    for v in obj.data.vertices:
        v.co = tc + (rm @ ((v.co - c) * sc))
    obj.data.update()


def _split_high_verts_to_obj(obj, z_thresh: float, new_name: str, col):
    """Split disconnected upper lamp/scanner faces above z_thresh into DEC_Crest_* object."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    high_faces = [f for f in bm.faces if f.calc_center_median().z > z_thresh]
    if not high_faces or len(high_faces) == len(bm.faces):
        bm.free()
        return None
    bm_hi = bm.copy()
    del_lo = [f for f in bm_hi.faces if f.calc_center_median().z <= z_thresh]
    bmesh.ops.delete(bm_hi, geom=del_lo, context="FACES")
    bm_lo_del = [f for f in bm.faces if f.calc_center_median().z > z_thresh]
    bmesh.ops.delete(bm, geom=bm_lo_del, context="FACES")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    m_hi = bpy.data.meshes.new(f"{new_name}_Mesh")
    bm_hi.to_mesh(m_hi)
    bm_hi.free()
    o_hi = bpy.data.objects.new(new_name, m_hi)
    for m in obj.data.materials:
        o_hi.data.materials.append(m)
    col.objects.link(o_hi)
    return o_hi


def _obj_bbox(obj):
    vs = [v.co for v in obj.data.vertices]
    return (
        Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))),
        Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs))),
    )


def _obj_center(obj):
    b0, b1 = _obj_bbox(obj)
    return (b0 + b1) * 0.5


# ---------------------------------------------------------------------------
# Skeleton, Adaptive Landmarks & Skinning
# ---------------------------------------------------------------------------

def _build_adaptive_armature(col, by_name: dict):
    helm = by_name.get("ARM_Helmet")
    h_c = _obj_center(helm) if helm else Vector((0.0, 0.02, 1.65))
    h_top = _obj_bbox(helm)[1].z if helm else 1.82
    pR = by_name.get("ARM_Pauldron_R")
    pL = by_name.get("ARM_Pauldron_L")
    pR_c = _obj_center(pR) if pR else Vector((-0.34, 0.02, 1.44))
    pL_c = _obj_center(pL) if pL else Vector((0.34, 0.02, 1.44))
    sh_z = min(max(1.30, (pR_c.z + pL_c.z) * 0.5 + 0.03), 1.54)
    mid_y = (pR_c.y + pL_c.y) * 0.5
    mid_x = max(-0.08, min(0.08, (pR_c.x + pL_c.x) * 0.5))

    arm_data = bpy.data.armatures.new("RIG_Marine_Master_Data")
    arm_obj = bpy.data.objects.new("RIG_Marine_Master", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    def add_b(name, head, tail, parent=None, conn=False):
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.roll = 0.0
        if parent:
            b.parent = parent
            b.use_connect = conn
        return b

    b_root = add_b("RIG_Root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.22))
    b_pelvis = add_b("RIG_Pelvis", (mid_x, mid_y, 0.96), (mid_x, mid_y, 1.12), b_root)
    b_spine = add_b("RIG_Spine", (mid_x, mid_y, 1.12), (mid_x, mid_y, 1.26), b_pelvis, True)
    b_chest = add_b("RIG_Chest", (mid_x, mid_y, 1.26), (h_c.x, h_c.y, max(1.46, sh_z + 0.04)), b_spine, True)
    b_neck = add_b("RIG_Neck", (h_c.x, h_c.y, max(1.46, sh_z + 0.04)), (h_c.x, h_c.y, max(1.52, h_c.z - 0.06)), b_chest, True)
    add_b("RIG_Head", (h_c.x, h_c.y, max(1.52, h_c.z - 0.06)), (h_c.x, h_c.y, h_top), b_neck, True)

    b_sh_R = add_b("RIG_Shoulder_R", (mid_x - 0.14, mid_y, sh_z), (pR_c.x + 0.06, pR_c.y, sh_z), b_chest)
    b_ua_R = add_b("RIG_UpperArm_R", (pR_c.x + 0.06, pR_c.y, sh_z), (pR_c.x - 0.08, pR_c.y - 0.16, sh_z - 0.18), b_sh_R, True)
    b_fa_R = add_b("RIG_Forearm_R", (pR_c.x - 0.08, pR_c.y - 0.16, sh_z - 0.18), (pR_c.x - 0.10, pR_c.y - 0.36, sh_z - 0.14), b_ua_R, True)
    b_ha_R = add_b("RIG_Hand_R", (pR_c.x - 0.10, pR_c.y - 0.36, sh_z - 0.14), (pR_c.x - 0.10, pR_c.y - 0.48, sh_z - 0.12), b_fa_R, True)
    add_b("RIG_Weapon", (pR_c.x - 0.10, pR_c.y - 0.40, sh_z - 0.13), (pR_c.x - 0.10, pR_c.y - 0.65, sh_z + 0.25), b_ha_R)

    b_sh_L = add_b("RIG_Shoulder_L", (mid_x + 0.14, mid_y, sh_z), (pL_c.x - 0.06, pL_c.y, sh_z), b_chest)
    b_ua_L = add_b("RIG_UpperArm_L", (pL_c.x - 0.06, pL_c.y, sh_z), (pL_c.x + 0.08, pL_c.y - 0.14, sh_z - 0.18), b_sh_L, True)
    b_fa_L = add_b("RIG_Forearm_L", (pL_c.x + 0.08, pL_c.y - 0.14, sh_z - 0.18), (pL_c.x - 0.04, pL_c.y - 0.36, sh_z - 0.16), b_ua_L, True)
    b_ha_L = add_b("RIG_Hand_L", (pL_c.x - 0.04, pL_c.y - 0.36, sh_z - 0.16), (pL_c.x - 0.08, pL_c.y - 0.48, sh_z - 0.16), b_fa_L, True)
    add_b("RIG_Weapon_L", (pL_c.x - 0.06, pL_c.y - 0.42, sh_z - 0.16), (pL_c.x - 0.10, pL_c.y - 0.85, sh_z - 0.16), b_ha_L)

    b_th_R = add_b("RIG_Thigh_R", (mid_x - 0.19, mid_y, 0.92), (mid_x - 0.25, mid_y - 0.08, 0.51), b_pelvis)
    b_sn_R = add_b("RIG_Shin_R", (mid_x - 0.25, mid_y - 0.08, 0.51), (mid_x - 0.31, mid_y + 0.02, 0.14), b_th_R, True)
    add_b("RIG_Foot_R", (mid_x - 0.31, mid_y + 0.02, 0.14), (mid_x - 0.33, mid_y - 0.18, 0.04), b_sn_R, True)

    b_th_L = add_b("RIG_Thigh_L", (mid_x + 0.19, mid_y, 0.92), (mid_x + 0.25, mid_y - 0.08, 0.51), b_pelvis)
    b_sn_L = add_b("RIG_Shin_L", (mid_x + 0.25, mid_y - 0.08, 0.51), (mid_x + 0.31, mid_y + 0.02, 0.14), b_th_L, True)
    add_b("RIG_Foot_L", (mid_x + 0.31, mid_y + 0.02, 0.14), (mid_x + 0.33, mid_y - 0.18, 0.04), b_sn_L, True)

    add_b("RIG_Tabard", (mid_x, mid_y - 0.08, 0.94), (mid_x, mid_y - 0.04, 0.28), b_pelvis)
    b_c1 = add_b("RIG_Cape_01", (mid_x, mid_y + 0.18, 1.44), (mid_x, mid_y + 0.24, 1.00), b_chest)
    add_b("RIG_Cape_02", (mid_x, mid_y + 0.24, 1.00), (mid_x, mid_y + 0.28, 0.48), b_c1, True)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj, mid_x, mid_y, h_c


def _smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-6:
        return 1.0 if x >= e1 else 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _normalize_weights(w):
    items = [(k, max(0.0, float(v))) for k, v in w.items() if v > 1e-4]
    if not items:
        return {"RIG_Chest": 1.0}
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:4]
    tot = sum(v for _, v in items)
    return {k: v / tot for k, v in items} if tot > 1e-6 else {"RIG_Chest": 1.0}


def _skin_parts(parts, arm_obj, rigid_map: dict, mid_x: float, mid_y: float, h_c: Vector, locked_two_hand: bool):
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
        if nm in rigid_map:
            bind_uniform(obj, rigid_map[nm])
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
                t = _smoothstep(1.30, 0.78, v.co.z)
                if t < 0.9999:
                    vgs["RIG_Cape_01"].add([v.index], 1.0 - t, "REPLACE")
                if t > 1e-4:
                    vgs["RIG_Cape_02"].add([v.index], t, "REPLACE")
        elif nm in ("ARM_Greaves", "ARM_Feet"):
            obj.parent = arm_obj
            obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
            vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
            b_pre = "RIG_Shin_" if nm == "ARM_Greaves" else "RIG_Foot_"
            for v in obj.data.vertices:
                side = "R" if v.co.x < mid_x else "L"
                vgs[f"{b_pre}{side}"].add([v.index], 1.0, "REPLACE")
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
                    mx += co.x; my += co.y; mz += co.z
                inv = 1.0 / len(cl)
                clusters.append(cl)
                centers.append((mx * inv, my * inv, mz * inv))

            n_c = len(clusters)
            W = np.zeros((n_c, len(bone_names)), dtype=np.float32)
            for cid, (x, y, z) in enumerate(centers):
                lx = x - mid_x
                side = "R" if lx < 0.0 else "L"
                w = {}
                if z > 1.08 and y > mid_y + 0.15:
                    # Merged backpack behind torso: strictly rigid to RIG_Chest
                    w["RIG_Chest"] = 1.0
                elif z > 1.52 and math.hypot(x - h_c.x, y - h_c.y) < 0.19:
                    th = _smoothstep(1.52, 1.60, z)
                    w["RIG_Head"] = th
                    w["RIG_Chest"] = 1.0 - th
                elif locked_two_hand and z > 0.88 and y < mid_y - 0.16:
                    # Locked 2H front rifle/hands: strictly rigid to RIG_Chest
                    w["RIG_Chest"] = 1.0
                elif (not locked_two_hand) and lx < -0.22 and (z > 1.02 or (y < mid_y - 0.30 and z > 0.90)):
                    arm_t = _smoothstep(-0.22, -0.30, lx) * _smoothstep(0.90 if y < mid_y - 0.30 else 1.02, 0.96 if y < mid_y - 0.30 else 1.12, z)
                    if y < -0.22:
                        arm_w = {"RIG_Hand_R": 1.0}
                    elif y < -0.02:
                        tf = _smoothstep(-0.22, -0.02, y)
                        arm_w = {"RIG_Hand_R": 1.0 - tf, "RIG_Forearm_R": tf}
                    else:
                        tu = _smoothstep(-0.02, 0.14, y)
                        ts = _smoothstep(0.10, 0.26, y) * _smoothstep(-0.42, -0.25, lx) * 0.40
                        arm_w = {"RIG_Forearm_R": 1.0 - tu, "RIG_UpperArm_R": tu * (1.0 - ts), "RIG_Shoulder_R": tu * ts}
                    for bn, wt in arm_w.items():
                        w[bn] = wt * arm_t
                    w["RIG_Chest"] = 1.0 - arm_t
                elif (not locked_two_hand) and ((lx > 0.22 and (z > 1.02 or (y < mid_y - 0.30 and z > 0.90))) or (lx > 0.16 and y < mid_y - 0.42 and z > 0.98)):
                    arm_t = 1.0 if (lx > 0.16 and y < mid_y - 0.42 and z > 0.98) else (_smoothstep(0.22, 0.30, lx) * _smoothstep(0.90 if y < mid_y - 0.30 else 1.02, 0.96 if y < mid_y - 0.30 else 1.12, z))
                    if y < -0.24:
                        arm_w = {"RIG_Hand_L": 1.0}
                    elif y < -0.04:
                        tf = _smoothstep(-0.24, -0.04, y)
                        arm_w = {"RIG_Hand_L": 1.0 - tf, "RIG_Forearm_L": tf}
                    else:
                        tu = _smoothstep(-0.04, 0.14, y)
                        ts = _smoothstep(0.10, 0.26, y) * _smoothstep(0.42, 0.25, lx) * 0.40
                        arm_w = {"RIG_Forearm_L": 1.0 - tu, "RIG_UpperArm_L": tu * (1.0 - ts), "RIG_Shoulder_L": tu * ts}
                    for bn, wt in arm_w.items():
                        w[bn] = wt * arm_t
                    w["RIG_Chest"] = 1.0 - arm_t
                elif z < 0.96:
                    if z < 0.08:
                        w[f"RIG_Foot_{side}"] = 1.0
                    elif z < 0.24:
                        ta = _smoothstep(0.08, 0.24, z)
                        w[f"RIG_Foot_{side}"] = 1.0 - ta
                        w[f"RIG_Shin_{side}"] = ta
                    elif z < 0.34:
                        w[f"RIG_Shin_{side}"] = 1.0
                    elif z < 0.70:
                        tk = _smoothstep(0.34, 0.70, z)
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

            # 10-pass Graph-Laplacian + KDTree (0.036m) spatial cluster smoothing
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
            sp_pairs = []
            for cid, cpos in enumerate(centers):
                for _, nb, _ in kd_c.find_range(Vector(cpos), 0.036):
                    if nb > cid:
                        sp_pairs.append((cid, nb))
            if sp_pairs:
                edge_pairs.append(np.array(sp_pairs, dtype=np.int32))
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


# ---------------------------------------------------------------------------
# Audits (Naming, Bust Winding, Stretch)
# ---------------------------------------------------------------------------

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
    print(f"[NAMING OK] {len(parts)} meshes, {len(arm_obj.data.bones)} RIG_ bones")


def _assert_bust_front_winding(parts, unit_id: str):
    helm = next((o for o in parts if o.name == "ARM_Helmet"), None)
    tgt = _obj_center(helm) if helm else Vector((0.0, 0.0, 1.62))
    cam = tgt + Vector((0.0, -1.65, 0.02))
    fwd = (tgt - cam).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd).normalized()
    deps = bpy.context.evaluated_depsgraph_get()
    trees = [(o.name, BVHTree.FromObject(o, deps)) for o in parts if o.type == "MESH" and not o.name.startswith("DEC_Tabard") and not o.name.startswith("DEC_Cape")]
    front_h = 0
    back_h = 0
    back_by_obj = {}
    helm_back = 0
    for iy in range(-12, 13):
        for ix in range(-12, 13):
            ro = cam + right * (ix * 0.012) + up * (iy * 0.012)
            bd, bn, bnm = 1e9, None, None
            for nm, tr in trees:
                loc, nrm, _, d = tr.ray_cast(ro, fwd)
                if loc is not None and d < bd:
                    bd, bn, bnm = d, nrm, nm
            if bn is None:
                continue
            if bn.dot(fwd) < 0.0:
                front_h += 1
            else:
                back_h += 1
                back_by_obj[bnm] = back_by_obj.get(bnm, 0) + 1
                if bnm == "ARM_Helmet":
                    helm_back += 1
    print(f"[WINDING] {unit_id}: front={front_h} back={back_h} helm_back={helm_back} back_by_obj={back_by_obj}")
    if helm_back > 0 or back_h > 4 or front_h < 250:
        raise RuntimeError(f"BUST WINDING CHECK FAILED ({unit_id}): front={front_h} back={back_h} {back_by_obj}")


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
        if tot_over > 0:
            print(f"[STRETCH FAIL] {act.name:12s} edges>0.10m={tot_over} max={worst:.3f}m ({worst_nm})")
            failures.append(f"{act.name}:{tot_over}:{worst:.3f}m({worst_nm})")
    if failures:
        raise RuntimeError(f"STRETCH CHECK FAILED: {failures}")
    print(f"[STRETCH OK] 0 edges > 0.10m across all {len(bpy.data.actions)} clips")
    arm_obj.animation_data.action = None
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    bpy.context.scene.frame_set(1)


# ---------------------------------------------------------------------------
# Per-Unit Builders (8 Space Marines)
# ---------------------------------------------------------------------------

def _rename_part(o, new_name):
    o.name = new_name
    o.data.name = f"{new_name}_Mesh"
    return o


def _build_two_hand_unit(unit_id: str, obj_file: str, tex_file: str, pre_rot_z: float,
                         src_family: str, armor_hex: str, armor_hi: str, accent_hex: str,
                         gold_hex: str, cloth_hex: str, visor_hex: str, wpn_red: str,
                         prefix: str, is_plasma=False, is_chaos=False, is_havoc=False,
                         has_hood=False, pauldron_emb_mat="bone", tmp_dir=""):
    bmm.clear_scene()
    col = bmm.ensure_collection(f"RIG_{unit_id}_Col")
    parts = _import_clean_obj(obj_file, col, pre_rot_z_deg=pre_rot_z)
    _normalize_body(parts, body_target_h=1.84, exclude_from_height=("halo", "sword"))

    mats = _build_recolored_mats(
        prefix, tex_file, tmp_dir, tex_res=1024, src_family=src_family,
        armor_hex=armor_hex, armor_hi_hex=armor_hi, accent_hex=accent_hex,
        gold_hex=gold_hex, cloth_hex=cloth_hex, visor_hex=visor_hex, weapon_red_hex=wpn_red,
        armor_metal=0.22 if is_chaos else 0.18, armor_rough=0.40,
    )
    mat_plasma = _make_solid_mat(f"MAT_{prefix}_Plasma", "#1EE8FF", rough=0.18, metal=0.05, em_hex="#1EE8FF", em_strength=3.8) if is_plasma else None
    mat_warp = _make_solid_mat(f"MAT_{prefix}_WarpGlow", "#F228C8", rough=0.16, metal=0.05, em_hex="#F228C8", em_strength=3.8) if is_havoc else None

    by_name = {}
    ranged_name = None
    coil_idx = 0
    for o in parts:
        low = o.name.lower()
        if "scroll_pad_3_mesh.031" in low or "scroll_pad_3_mesh.007" in low or "scroll_pad_3_mesh.016" in low:
            nm = "ARM_Pauldron_R"
        elif "scroll_pad_3_mesh.033" in low or "scroll_pad_3_mesh.008" in low and "001" not in low or "scroll_pad_3_mesh.017" in low:
            nm = "ARM_Pauldron_L"
        elif "scroll_pad_3_mesh.008_scroll_pad_3" in low:
            nm = "ARM_Backpack"
        elif "polysurface522.002" in low:
            nm = "ARM_Helmet"
        elif "polysurface522.000" in low:
            nm = "DEC_VisorTrim"
        elif "polysurface522.003" in low:
            nm = "DEC_BeltTabard"
        elif "weapon_heavy_bolter" in low:
            nm = "WPN_HeavyBolter"
            ranged_name = nm
        elif "weapon_plasma_cannon_mesh.001" in low:
            nm = "WPN_PlasmaIncinerator"
            ranged_name = nm
        elif "weapon_plasma_cannon" in low:
            coil_idx += 1
            nm = f"DEC_PlasmaPack_{coil_idx}"
        elif "weapon_sniper_rifle" in low:
            nm = "WPN_PlasmaCoils"
        elif "weapon_bolter_mesh.001" in low:
            nm = "WPN_BolterMag"
        elif "weapon_bolter_mesh.000" in low:
            nm = "WPN_HeavyBolterMag"
        elif "scroll_pad_3_mesh.032" in low or "scroll_pad_3_mesh.009" in low or "scroll_pad_3_mesh.018" in low:
            nm = "ARM_TorsoAndLimbs"
        else:
            nm = f"DEC_{low[:18].replace('.', '_')}"
        # Keep unique names
        while nm in by_name:
            nm += "_B"
        _rename_part(o, nm)
        by_name[nm] = o
        o.data.materials.clear()
        if nm == "WPN_PlasmaCoils" and mat_plasma:
            o.data.materials.append(mat_plasma)
        elif nm in ("WPN_PlasmaIncinerator", "WPN_HeavyBolter", "WPN_HeavyBolterMag", "WPN_BolterMag"):
            o.data.materials.append(mats["weapon"])
        elif nm == "DEC_BeltTabard":
            o.data.materials.append(mats["cloth"])
        else:
            o.data.materials.append(mats["armor"])

    # Subdivide all imported parts WITHOUT recalculating normals
    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        total_tris += len(o.data.polygons)

    # Neck seal under helmet/collar
    h_obj = by_name.get("ARM_Helmet")
    neck_loc = (_obj_center(h_obj) - Vector((0, 0, 0.14))) if h_obj else Vector((0.0, 0.02, 1.50))
    ns = _build_neck_seal(mats["undersuit"], col, loc=neck_loc, r_bot=0.115, r_top=0.095, h=0.15)
    parts.append(ns); by_name[ns.name] = ns; total_tris += len(ns.data.polygons)

    rigid_map = {
        "ARM_Helmet": {"RIG_Head": 1.0},
        "ARM_NeckSeal": {"RIG_Head": 0.5, "RIG_Chest": 0.5},
    }
    if "DEC_VisorTrim" in by_name:
        rigid_map["DEC_VisorTrim"] = {"RIG_Head": 1.0}

    # Faction 3D ornaments
    if not is_chaos:
        emb_mat = mats[pauldron_emb_mat]
        if "ARM_Pauldron_R" in by_name:
            emb = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_R"], emb_mat, col, name="DEC_WingedSword", side_x=-1.0, scale=1.20)
            parts.append(emb); by_name[emb.name] = emb; rigid_map[emb.name] = {"RIG_Chest": 1.0}; total_tris += len(emb.data.polygons)
        if "ARM_Pauldron_L" in by_name:
            emb_l = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_L"], emb_mat, col, name="DEC_WingedSword_L", side_x=+1.0, scale=1.20)
            parts.append(emb_l); by_name[emb_l.name] = emb_l; rigid_map[emb_l.name] = {"RIG_Chest": 1.0}; total_tris += len(emb_l.data.polygons)
        if has_hood and "ARM_Helmet" in by_name:
            hood = _build_monastic_hood(mats["bone"], col, by_name["ARM_Helmet"])
            parts.append(hood); by_name[hood.name] = hood; rigid_map[hood.name] = {"RIG_Head": 1.0}; total_tris += len(hood.data.polygons)
    if is_chaos:
        helm_c = _obj_center(h_obj) if h_obj else Vector((0.0, 0.02, 1.62))
        horns = _add_curved_horn_pair("DEC_Crest_HavocHorns" if is_havoc else "DEC_Crest_ChaosHorns",
                                      mats["bone"], col, helm_c, span_x=0.11, height=0.26 if is_havoc else 0.22,
                                      sweep_y=-0.08, thick=0.030 if is_havoc else 0.025)
        parts.append(horns); by_name[horns.name] = horns; rigid_map[horns.name] = {"RIG_Head": 1.0}; total_tris += len(horns.data.polygons)
        bp_obj = by_name.get("ARM_Backpack")
        bp_top = Vector((0.0, 0.34, 1.72)) if bp_obj is None else Vector((_obj_center(bp_obj).x, _obj_center(bp_obj).y, _obj_bbox(bp_obj)[1].z - 0.08))
        rack = _add_chaos_backpack_rack("DEC_Crest_HavocRack" if is_havoc else "DEC_Crest_ChaosRack",
                                        mats["dark_iron"], mats["gold"], mats["bone"], col, bp_top, has_star=is_havoc)
        parts.append(rack); by_name[rack.name] = rack; rigid_map[rack.name] = {"RIG_Chest": 1.0}; total_tris += len(rack.data.polygons)
        pl = [(by_name["ARM_Pauldron_R"], -1.0), (by_name["ARM_Pauldron_L"], 1.0)]
        spk = _add_pauldron_spikes("DEC_ChaosSpikes", mats["gold"], col, [p for p in pl if p[0] is not None])
        parts.append(spk); by_name[spk.name] = spk; rigid_map[spk.name] = {"RIG_Chest": 1.0}; total_tris += len(spk.data.polygons)
    if is_havoc and "WPN_HeavyBolter" in by_name:
        las = _add_havoc_lascannon_extension(by_name["WPN_HeavyBolter"], mats["dark_iron"], mats["gold"], mat_warp, col)
        parts.append(las); by_name[las.name] = las; rigid_map[las.name] = {"RIG_Chest": 1.0}; total_tris += len(las.data.polygons)

    # For intercessor_1814 (heretic_astartes), the rifle is embedded in ARM_TorsoAndLimbs (only mag box is separate).
    probe_ranged = ranged_name if ranged_name not in ("WPN_BolterMag", "WPN_HeavyBolterMag") else None
    arm_obj, mid_x, mid_y, h_c = _build_adaptive_armature(col, by_name)
    _skin_parts(parts, arm_obj, rigid_map, mid_x, mid_y, h_c, locked_two_hand=True)

    _assert_bust_front_winding(parts, unit_id)
    sm_anims.author_anims(arm_obj, "two_hand_rifle", parts, ranged_obj_name=probe_ranged, blade_obj_name=None,
                          ranged_prefer="neg_y", has_salute=False,
                          default_aim_yaw_deg=35.0 if unit_id == "heretic_astartes" else 0.0)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    sm_anims.audit_authored_clips(arm_obj, parts, "two_hand_rifle", ranged_obj_name=probe_ranged,
                                  blade_obj_name=None, check_salute=False)
    out_glb = os.path.join(OUT_DIR, f"{unit_id}.glb")
    bmm._export_glb(arm_obj, parts, out_glb, total_tris)
    return total_tris


def _build_marek(tmp_dir: str):
    unit_id, prefix = "marek", "MR"
    bmm.clear_scene()
    col = bmm.ensure_collection(f"RIG_{unit_id}_Col")
    parts = _import_clean_obj("bladeguard.obj", col,
                              drop_substrs=("storm_shield", "weapon_power_sword", "backpack_backpack", "iron_halo"))
    _normalize_body(parts, body_target_h=1.84, exclude_from_height=("halo", "sword"))

    mats = _build_recolored_mats(
        prefix, PRIMARIS_CAPTAIN_TEX, tmp_dir, tex_res=1024, src_family="blue",
        armor_hex="#CFC298", armor_hi_hex="#F2EAD2", accent_hex="#173C2B",
        gold_hex="#9B793D", cloth_hex="#173C2B", visor_hex="#22F296", weapon_red_hex="#702C27",
        armor_metal=0.08, armor_rough=0.46,
    )
    pauldron_green_mats = _build_recolored_mats(
        "MRG", PRIMARIS_CAPTAIN_TEX, tmp_dir, tex_res=512, src_family="blue",
        armor_hex="#173C2B", armor_hi_hex="#3A7455", accent_hex="#173C2B",
        gold_hex="#9B793D", cloth_hex="#173C2B", visor_hex="#22F296", weapon_red_hex="#702C27",
        armor_metal=0.18, armor_rough=0.40,
    )
    apo_mats = _build_recolored_mats(
        "MRA", "dw_apothecary.jpg", tmp_dir, tex_res=1024, src_family="white",
        armor_hex="#CFC298", armor_hi_hex="#F2EAD2", accent_hex="#173C2B",
        gold_hex="#9B793D", cloth_hex="#173C2B", visor_hex="#24F298", weapon_red_hex="#173C2B",
        armor_metal=0.14, armor_rough=0.42, weapon_tint_mode="keep_steel", accent_blend=0.95,
    )

    by_name = {}
    for o in parts:
        low = o.name.lower()
        if "chapter_master" in low:
            nm = "ARM_TorsoAndLimbs"
        elif "wargear_helmet" in low:
            nm = "ARM_Helmet"
        elif "shoulder_pad_l_shoulder_pad_l_mesh.001" in low:
            nm = "ARM_Pauldron_R"
        elif "shoulder_pad_l_shoulder_pad_l_mesh.000" in low:
            nm = "ARM_Pauldron_L"
        elif "left_hand" in low:
            nm = "ARM_Gauntlet_R"
        elif "leg_plating_l" in low:
            nm = "ARM_Tasset_R"
        elif "leg_plating_r" in low:
            nm = "ARM_Tasset_L"
        elif "shin_guards" in low:
            nm = "ARM_Greaves"
        elif "loin_cloth" in low:
            nm = "DEC_Tabard"
        elif "back_cloth" in low:
            nm = "DEC_Cape"
        elif "holster" in low:
            nm = "DEC_Holster"
        elif "sheath" in low:
            nm = "DEC_Scabbard"
        else:
            nm = f"DEC_{low[:16].replace('.', '_')}"
        _rename_part(o, nm)
        by_name[nm] = o
        o.data.materials.clear()
        if nm in ("DEC_Tabard", "DEC_Cape"):
            o.data.materials.append(mats["cloth"])
        elif nm == "ARM_Pauldron_L":
            o.data.materials.append(pauldron_green_mats["armor"])
        else:
            o.data.materials.append(mats["armor"])

    # Graft Apothecary backpack (split lamp above 1.90m into DEC_Crest_ApothecaryLamp!)
    apo_raw = _import_clean_obj("dw_apothecary.obj", col)
    bp_obj = next(o for o in apo_raw if "apothecary_backpack" in o.name.lower())
    nar_obj = next(o for o in apo_raw if "wargear_narthecium" in o.name.lower())
    for o in apo_raw:
        if o not in (bp_obj, nar_obj):
            bpy.data.objects.remove(o, do_unlink=True)
    _rename_part(bp_obj, "ARM_ApothecaryBackpack")
    _transform_obj_verts(bp_obj, target_center=(0.0, 0.34, 1.66), target_height=0.88)
    bp_obj.data.materials.clear(); bp_obj.data.materials.append(apo_mats["armor"])
    lamp_obj = _split_high_verts_to_obj(bp_obj, 1.88, "DEC_Crest_ApothecaryLamp", col)
    parts.append(bp_obj); by_name[bp_obj.name] = bp_obj
    if lamp_obj is not None:
        parts.append(lamp_obj); by_name[lamp_obj.name] = lamp_obj

    # Graft Narthecium onto Left Forearm (x > 0)
    _rename_part(nar_obj, "WPN_Narthecium")
    _transform_obj_verts(nar_obj, target_center=(0.44, -0.26, 1.24), target_height=0.44, rot_deg=(0.0, 0.0, -8.0))
    nar_obj.data.materials.clear(); nar_obj.data.materials.append(apo_mats["weapon"])
    parts.append(nar_obj); by_name[nar_obj.name] = nar_obj

    # Graft Reductor Pistol into Right Hand (ARM_Gauntlet_R, pointing forward -Y!)
    lib_raw = _import_clean_obj("librarian.obj", col)
    pist_obj = next(o for o in lib_raw if "marine_boltpistol" in o.name.lower())
    for o in lib_raw:
        if o != pist_obj:
            bpy.data.objects.remove(o, do_unlink=True)
    _rename_part(pist_obj, "WPN_ReductorPistol")
    gR_c = _obj_center(by_name["ARM_Gauntlet_R"])
    # Librarian bolt pistol points [0.07, -0.34, +0.94] -> pitch +70 deg around X levels barrel along -Y!
    _transform_obj_verts(pist_obj, target_center=(gR_c.x - 0.02, gR_c.y - 0.14, gR_c.z + 0.02),
                         target_height=0.40, rot_deg=(70.0, 0.0, 0.0))
    pist_obj.data.materials.clear(); pist_obj.data.materials.append(mats["weapon"])
    parts.append(pist_obj); by_name[pist_obj.name] = pist_obj

    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        total_tris += len(o.data.polygons)

    h_c = _obj_center(by_name["ARM_Helmet"])
    ns = _build_neck_seal(mats["undersuit"], col, loc=(h_c.x, h_c.y + 0.02, h_c.z - 0.14))
    parts.append(ns); by_name[ns.name] = ns; total_tris += len(ns.data.polygons)
    emb = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_R"], mats["green_pauldron"], col, name="DEC_WingedSword", side_x=-1.0, scale=1.22)
    parts.append(emb); by_name[emb.name] = emb; total_tris += len(emb.data.polygons)
    emb_l = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_L"], mats["bone"], col, name="DEC_WingedSword_L", side_x=+1.0, scale=1.22)
    parts.append(emb_l); by_name[emb_l.name] = emb_l; total_tris += len(emb_l.data.polygons)

    arm_obj, mid_x, mid_y, h_c = _build_adaptive_armature(col, by_name)
    rigid_map = {
        "ARM_Helmet": {"RIG_Head": 1.0},
        "ARM_NeckSeal": {"RIG_Head": 0.5, "RIG_Chest": 0.5},
        "ARM_ApothecaryBackpack": {"RIG_Chest": 1.0},
        "DEC_Crest_ApothecaryLamp": {"RIG_Chest": 1.0},
        "ARM_Pauldron_R": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "ARM_Pauldron_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "ARM_Gauntlet_R": {"RIG_Hand_R": 1.0},
        "WPN_ReductorPistol": {"RIG_Hand_R": 1.0},
        "WPN_Narthecium": {"RIG_Forearm_L": 1.0},
        "ARM_Tasset_R": {"RIG_Thigh_R": 0.75, "RIG_Pelvis": 0.25},
        "ARM_Tasset_L": {"RIG_Thigh_L": 0.75, "RIG_Pelvis": 0.25},
        "DEC_Holster": {"RIG_Pelvis": 1.0},
        "DEC_Scabbard": {"RIG_Pelvis": 0.75, "RIG_Thigh_L": 0.25},
    }
    _skin_parts(parts, arm_obj, rigid_map, mid_x, mid_y, h_c, locked_two_hand=False)
    _assert_bust_front_winding(parts, unit_id)
    sm_anims.author_anims(arm_obj, "pistol_right_blade_left", parts,
                          ranged_obj_name="WPN_ReductorPistol", blade_obj_name=None,
                          ranged_prefer="neg_y", has_salute=False, weapon_is_shield_or_short=True)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    sm_anims.audit_authored_clips(arm_obj, parts, "pistol_right_blade_left",
                                  ranged_obj_name="WPN_ReductorPistol", blade_obj_name=None, check_salute=False)
    bmm._export_glb(arm_obj, parts, os.path.join(OUT_DIR, f"{unit_id}.glb"), total_tris)
    return total_tris


def _build_rusk(tmp_dir: str):
    unit_id, prefix = "rusk", "RK"
    bmm.clear_scene()
    col = bmm.ensure_collection(f"RIG_{unit_id}_Col")
    parts = _import_clean_obj("assault_intercessor.obj", col, drop_substrs=("head_3",))
    _normalize_body(parts, body_target_h=1.80, exclude_from_height=("chainsword", "plasma_rifle"))

    mats = _build_recolored_mats(
        prefix, "intercessor_1814.jpg", tmp_dir, tex_res=1024, src_family="blue",
        armor_hex="#121718", armor_hi_hex="#3A4648", accent_hex="#702C27",
        gold_hex="#9B793D", cloth_hex="#173C2B", visor_hex="#FF2820", weapon_red_hex="#702C27",
        armor_metal=0.28, armor_rough=0.36,
    )
    bg_mats = _build_recolored_mats(
        "RKH", PRIMARIS_CAPTAIN_TEX, tmp_dir, tex_res=512, src_family="blue",
        armor_hex="#121718", armor_hi_hex="#3A4648", accent_hex="#702C27",
        gold_hex="#9B793D", cloth_hex="#173C2B", visor_hex="#FF2820", weapon_red_hex="#702C27",
        armor_metal=0.28, armor_rough=0.36,
    )

    by_name = {}
    for o in parts:
        low = o.name.lower()
        if "scroll_pad_3_mesh.040" in low:
            nm = "ARM_Pauldron_R"
        elif "scroll_pad_3_mesh.039" in low:
            nm = "ARM_Pauldron_L"
        elif "scroll_pad_3_mesh.037" in low:
            nm = "ARM_TorsoAndLimbs"
        elif "scroll_pad_3_mesh.000" in low:
            nm = "ARM_Gauntlet_L"
        elif "chainsword_blade" in low:
            nm = "WPN_ChainswordBlade"
        elif "weapon_chainsword" in low:
            nm = "WPN_Chainsword"
        elif "weapon_plasma_rifle" in low:
            nm = "WPN_PlasmaPistol"
        elif "sword_sheath" in low:
            nm = "DEC_Scabbard"
        else:
            nm = f"DEC_{low[:16].replace('.', '_')}"
        _rename_part(o, nm)
        by_name[nm] = o
        o.data.materials.clear()
        if nm == "WPN_ChainswordBlade":
            o.data.materials.append(mats["steel"])
        elif nm in ("WPN_Chainsword", "WPN_PlasmaPistol"):
            o.data.materials.append(mats["weapon"])
        else:
            o.data.materials.append(mats["armor"])

    # Graft helmet from bladeguard.obj onto Rusk's neck! (No bare head!)
    bg_raw = _import_clean_obj("bladeguard.obj", col)
    helm_obj = next(o for o in bg_raw if "wargear_helmet" in o.name.lower())
    for o in bg_raw:
        if o != helm_obj:
            bpy.data.objects.remove(o, do_unlink=True)
    _rename_part(helm_obj, "ARM_Helmet")
    # Center between pauldrons, right above chest gorget
    pR_c = _obj_center(by_name["ARM_Pauldron_R"])
    pL_c = _obj_center(by_name["ARM_Pauldron_L"])
    neck_c = Vector(((pR_c.x + pL_c.x) * 0.5, (pR_c.y + pL_c.y) * 0.5 - 0.04, max(pR_c.z, pL_c.z) + 0.24))
    _transform_obj_verts(helm_obj, target_center=neck_c, target_height=0.28)
    helm_obj.data.materials.clear(); helm_obj.data.materials.append(bg_mats["armor"])
    parts.append(helm_obj); by_name[helm_obj.name] = helm_obj

    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        total_tris += len(o.data.polygons)

    ns = _build_neck_seal(mats["undersuit"], col, loc=(neck_c.x, neck_c.y + 0.02, neck_c.z - 0.14))
    parts.append(ns); by_name[ns.name] = ns; total_tris += len(ns.data.polygons)
    wings = _add_curved_horn_pair("DEC_Crest_RavenWings", mats["bone"], col, neck_c, helm_r=0.105, wings=True)
    parts.append(wings); by_name[wings.name] = wings; total_tris += len(wings.data.polygons)
    emb = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_R"], mats["bone"], col, name="DEC_WingedSword", side_x=-1.0, scale=1.20)
    parts.append(emb); by_name[emb.name] = emb; total_tris += len(emb.data.polygons)
    emb_l = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_L"], mats["bone"], col, name="DEC_WingedSword_L", side_x=+1.0, scale=1.20)
    parts.append(emb_l); by_name[emb_l.name] = emb_l; total_tris += len(emb_l.data.polygons)

    # Rotate chainsword + blade slightly lower/forward so pose looks aggressive & rests flat on Death
    arm_obj, mid_x, mid_y, h_c = _build_adaptive_armature(col, by_name)
    tabard = _build_front_tabard(mats["green_pauldron"], col, mid_x, mid_y)
    parts.append(tabard); by_name[tabard.name] = tabard; total_tris += len(tabard.data.polygons)
    rigid_map = {
        "ARM_Helmet": {"RIG_Head": 1.0},
        "DEC_Crest_RavenWings": {"RIG_Head": 1.0},
        "ARM_NeckSeal": {"RIG_Head": 0.5, "RIG_Chest": 0.5},
        "ARM_Pauldron_R": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "ARM_Pauldron_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "WPN_PlasmaPistol": {"RIG_Hand_R": 1.0},
        "ARM_Gauntlet_L": {"RIG_Hand_L": 1.0},
        "WPN_Chainsword": {"RIG_Hand_L": 1.0},
        "WPN_ChainswordBlade": {"RIG_Hand_L": 1.0},
        "DEC_Scabbard": {"RIG_Pelvis": 1.0},
    }
    _skin_parts(parts, arm_obj, rigid_map, mid_x, mid_y, h_c, locked_two_hand=False)
    _assert_bust_front_winding(parts, unit_id)
    sm_anims.author_anims(arm_obj, "pistol_right_blade_left", parts,
                          ranged_obj_name="WPN_PlasmaPistol", blade_obj_name="WPN_Chainsword",
                          ranged_prefer="neg_y", blade_prefer="pos_z", has_salute=True)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    sm_anims.audit_authored_clips(arm_obj, parts, "pistol_right_blade_left",
                                  ranged_obj_name="WPN_PlasmaPistol", blade_obj_name="WPN_Chainsword",
                                  ranged_prefer="neg_y", blade_prefer="pos_z", check_salute=True)
    bmm._export_glb(arm_obj, parts, os.path.join(OUT_DIR, f"{unit_id}.glb"), total_tris)
    return total_tris


def _build_galen(tmp_dir: str):
    unit_id, prefix = "galen", "GL"
    bmm.clear_scene()
    col = bmm.ensure_collection(f"RIG_{unit_id}_Col")
    parts = _import_clean_obj("librarian.obj", col)
    _normalize_body(parts, body_target_h=1.84, exclude_from_height=("sword", "boltpistol"))

    mats = _build_recolored_mats(
        prefix, "librarian.jpg", tmp_dir, tex_res=1024, src_family="blue",
        armor_hex="#143828", armor_hi_hex="#356E52", accent_hex="#702C27",
        gold_hex="#A6833E", cloth_hex="#B9AA7A", visor_hex="#28E8FF", weapon_red_hex="#702C27",
        armor_metal=0.18, armor_rough=0.40, double_sided_armor=True,
    )
    mat_force = _make_solid_mat(f"MAT_{prefix}_ForceBlade", "#28E8FF", rough=0.14, metal=0.20,
                                em_hex="#28E8FF", em_strength=3.6, double_sided=True)

    by_name = {}
    for o in parts:
        low = o.name.lower()
        if "librarian_head" in low:
            nm = "ARM_TorsoAndLimbs"
        elif "helmet_helmet" in low:
            nm = "ARM_Helmet"
        elif "backpack" in low:
            nm = "ARM_Backpack"
        elif "feet_feet" in low:
            nm = "ARM_Feet"
        elif "shoulder_pad_l" in low:
            nm = "ARM_Pauldron_R"
        elif "shoulder_pad_r" in low:
            nm = "ARM_Pauldron_L"
        elif "loin_cloth" in low:
            nm = "DEC_Tabard"
        elif "back_cloth" in low:
            nm = "DEC_Cape"
        elif "boltpistol" in low:
            nm = "WPN_BoltPistol"
        elif "power_sword" in low:
            nm = "WPN_ForceSword"
        else:
            nm = f"DEC_{low[:16].replace('.', '_')}"
        _rename_part(o, nm)
        by_name[nm] = o
        o.data.materials.clear()
        if nm in ("DEC_Tabard", "DEC_Cape"):
            o.data.materials.append(mats["cloth"])
        elif nm == "WPN_BoltPistol":
            o.data.materials.append(mats["weapon"])
        elif nm == "WPN_ForceSword":
            o.data.materials.append(mats["gold"])
            o.data.materials.append(mat_force)
            for p in o.data.polygons:
                if p.center.z > 1.48:
                    p.material_index = 1
        else:
            o.data.materials.append(mats["armor"])

    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        total_tris += len(o.data.polygons)

    h_c = _obj_center(by_name["ARM_Helmet"])
    ns = _build_neck_seal(mats["undersuit"], col, loc=(h_c.x, h_c.y + 0.02, h_c.z - 0.14))
    parts.append(ns); by_name[ns.name] = ns; total_tris += len(ns.data.polygons)
    hood = _build_monastic_hood(mats["bone"], col, by_name["ARM_Helmet"])
    parts.append(hood); by_name[hood.name] = hood; total_tris += len(hood.data.polygons)
    emb = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_R"], mats["gold"], col, name="DEC_WingedSword", side_x=-1.0, scale=1.20)
    parts.append(emb); by_name[emb.name] = emb; total_tris += len(emb.data.polygons)
    emb_l = _mount_emblem_on_pauldron(by_name["ARM_Pauldron_L"], mats["gold"], col, name="DEC_WingedSword_L", side_x=+1.0, scale=1.20)
    parts.append(emb_l); by_name[emb_l.name] = emb_l; total_tris += len(emb_l.data.polygons)

    arm_obj, mid_x, mid_y, h_c = _build_adaptive_armature(col, by_name)
    rigid_map = {
        "ARM_Helmet": {"RIG_Head": 1.0},
        "DEC_MonasticHood": {"RIG_Head": 1.0},
        "ARM_NeckSeal": {"RIG_Head": 0.5, "RIG_Chest": 0.5},
        "ARM_Backpack": {"RIG_Chest": 1.0},
        "ARM_Pauldron_R": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "ARM_Pauldron_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "DEC_WingedSword_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "WPN_ForceSword": {"RIG_Hand_R": 1.0},
        "WPN_BoltPistol": {"RIG_Hand_L": 1.0},
    }
    _skin_parts(parts, arm_obj, rigid_map, mid_x, mid_y, h_c, locked_two_hand=False)
    _assert_bust_front_winding(parts, unit_id)
    sm_anims.author_anims(arm_obj, "pistol_left_sword_right", parts,
                          ranged_obj_name="WPN_BoltPistol", blade_obj_name="WPN_ForceSword",
                          ranged_prefer="neg_y", blade_prefer="pos_z", has_salute=True)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    sm_anims.audit_authored_clips(arm_obj, parts, "pistol_left_sword_right",
                                  ranged_obj_name="WPN_BoltPistol", blade_obj_name="WPN_ForceSword",
                                  ranged_prefer="neg_y", blade_prefer="pos_z", check_salute=True)
    bmm._export_glb(arm_obj, parts, os.path.join(OUT_DIR, f"{unit_id}.glb"), total_tris)
    return total_tris


def _build_fallen_lord(tmp_dir: str):
    unit_id, prefix = "fallen_lord", "FL"
    bmm.clear_scene()
    col = bmm.ensure_collection(f"RIG_{unit_id}_Col")
    parts = _import_clean_obj("gravis_captain.obj", col)
    _normalize_body(parts, body_target_h=1.84, exclude_from_height=("halo", "sword", "ribbon_mesh.002"))

    mats = _build_recolored_mats(
        prefix, PRIMARIS_CAPTAIN_TEX, tmp_dir, tex_res=1536, src_family="blue",
        armor_hex="#14141B", armor_hi_hex="#46485A", accent_hex="#761C20",
        gold_hex="#987232", cloth_hex="#5A1418", visor_hex="#F424CC", weapon_red_hex="#681418",
        armor_metal=0.28, armor_rough=0.36,
    )
    mat_warp_blade = _make_solid_mat(f"MAT_{prefix}_WarpBlade", "#F424CC", rough=0.14, metal=0.22,
                                     em_hex="#F424CC", em_strength=3.8, double_sided=True)

    by_name = {}
    for o in parts:
        low = o.name.lower()
        if "chapter_master" in low:
            nm = "ARM_TorsoAndLimbs"
        elif "wargear_helmet" in low:
            nm = "ARM_Helmet"
        elif "backpack" in low:
            nm = "ARM_Backpack"
        elif "shoulder_pad_l" in low:
            nm = "ARM_Pauldron_R"
        elif "shoulder_pad_r" in low:
            nm = "ARM_Pauldron_L"
        elif "left_hand" in low:
            nm = "ARM_Gauntlet_R"
        elif "leg_plating_l" in low:
            nm = "ARM_Tasset_R"
        elif "leg_plating_r" in low:
            nm = "ARM_Tasset_L"
        elif "shin_guards" in low:
            nm = "ARM_Greaves"
        elif "weapon_power_sword" in low:
            nm = "WPN_PowerSword"
        elif "weapon_wrist_bolter" in low:
            nm = "WPN_WristBolter"
        elif "weapon_storm_bolter_belt" in low:
            nm = "WPN_BolterBelt"
        elif "weapon_power_fist" in low:
            nm = "WPN_PowerFist"
        elif "iron_halo" in low:
            nm = "DEC_IronHalo"
        elif "loin_cloth" in low:
            nm = "DEC_Tabard"
        elif "back_cloth" in low:
            nm = "DEC_Cape"
        elif "ribbon_mesh.001" in low:
            nm = "DEC_HonorCords"
        elif "ribbon_mesh.002" in low:
            nm = "DEC_Crest_HaloRibbon"
        elif "holster" in low:
            nm = "DEC_Holster"
        elif "sheath" in low:
            nm = "DEC_Scabbard"
        else:
            nm = f"DEC_{low[:16].replace('.', '_')}"
        _rename_part(o, nm)
        by_name[nm] = o
        o.data.materials.clear()
        if nm in ("DEC_Tabard", "DEC_Cape"):
            o.data.materials.append(mats["cloth"])
        elif nm in ("WPN_WristBolter", "WPN_PowerFist"):
            o.data.materials.append(mats["weapon"])
        elif nm == "WPN_PowerSword":
            o.data.materials.append(mats["gold"])
            o.data.materials.append(mat_warp_blade)
            for p in o.data.polygons:
                if p.center.z > 1.56:
                    p.material_index = 1
        elif nm == "DEC_IronHalo":
            o.data.materials.append(mats["armor"])
            o.data.materials.append(mats["gold"])
            for p in o.data.polygons:
                if p.center.z < 1.66:
                    p.material_index = 1
        else:
            o.data.materials.append(mats["armor"])

    # Pitch Power Sword + Gauntlet R forward ~18 deg into menacing Fallen Lord guard
    sw = by_name["WPN_PowerSword"]
    gr = by_name["ARM_Gauntlet_R"]
    piv = _obj_center(gr)
    rm = Euler((math.radians(18.0), 0.0, 0.0), "XYZ").to_matrix()
    for o in (sw, gr):
        for v in o.data.vertices:
            v.co = piv + (rm @ (v.co - piv))
        o.data.update()

    total_tris = 0
    for nm, o in sorted(by_name.items()):
        _subdivide_hard_surface(o)
        total_tris += len(o.data.polygons)

    h_c = _obj_center(by_name["ARM_Helmet"])
    ns = _build_neck_seal(mats["undersuit"], col, loc=(h_c.x, h_c.y + 0.02, h_c.z - 0.14))
    parts.append(ns); by_name[ns.name] = ns; total_tris += len(ns.data.polygons)
    wings = _add_curved_horn_pair("DEC_Crest_FallenWings", mats["gold"], col, h_c, helm_r=0.115, wings=True)
    parts.append(wings); by_name[wings.name] = wings; total_tris += len(wings.data.polygons)
    spk = _add_pauldron_spikes("DEC_ChaosSpikes", mats["gold"], col,
                               [(by_name["ARM_Pauldron_R"], -1.0), (by_name["ARM_Pauldron_L"], 1.0)])
    parts.append(spk); by_name[spk.name] = spk; total_tris += len(spk.data.polygons)

    arm_obj, mid_x, mid_y, h_c = _build_adaptive_armature(col, by_name)
    rigid_map = {
        "ARM_Helmet": {"RIG_Head": 1.0},
        "DEC_Crest_FallenWings": {"RIG_Head": 1.0},
        "ARM_NeckSeal": {"RIG_Head": 0.5, "RIG_Chest": 0.5},
        "ARM_Backpack": {"RIG_Chest": 1.0},
        "DEC_IronHalo": {"RIG_Chest": 1.0},
        "DEC_Crest_HaloRibbon": {"RIG_Chest": 1.0},
        "DEC_HonorCords": {"RIG_Chest": 1.0},
        "ARM_Pauldron_R": {"RIG_UpperArm_R": 0.55, "RIG_Chest": 0.45},
        "ARM_Pauldron_L": {"RIG_UpperArm_L": 0.55, "RIG_Chest": 0.45},
        "DEC_ChaosSpikes": {"RIG_Chest": 1.0},
        "ARM_Gauntlet_R": {"RIG_Hand_R": 1.0},
        "WPN_PowerSword": {"RIG_Hand_R": 1.0},
        "WPN_WristBolter": {"RIG_Hand_L": 1.0},
        "WPN_PowerFist": {"RIG_Hand_L": 1.0},
        "WPN_BolterBelt": {"RIG_Forearm_L": 0.6, "RIG_Chest": 0.4},
        "ARM_Tasset_R": {"RIG_Thigh_R": 0.75, "RIG_Pelvis": 0.25},
        "ARM_Tasset_L": {"RIG_Thigh_L": 0.75, "RIG_Pelvis": 0.25},
        "DEC_Holster": {"RIG_Pelvis": 1.0},
        "DEC_Scabbard": {"RIG_Pelvis": 0.75, "RIG_Thigh_L": 0.25},
    }
    _skin_parts(parts, arm_obj, rigid_map, mid_x, mid_y, h_c, locked_two_hand=False)
    _assert_bust_front_winding(parts, unit_id)
    sm_anims.author_anims(arm_obj, "lord_fist_left_sword_right", parts,
                          ranged_obj_name="WPN_WristBolter", blade_obj_name="WPN_PowerSword",
                          ranged_prefer="neg_y", blade_prefer="pos_z", has_salute=True)
    _audit_naming(arm_obj, parts)
    _check_anim_stretch(arm_obj, parts)
    sm_anims.audit_authored_clips(arm_obj, parts, "lord_fist_left_sword_right",
                                  ranged_obj_name="WPN_WristBolter", blade_obj_name="WPN_PowerSword",
                                  ranged_prefer="neg_y", blade_prefer="pos_z", check_salute=True)
    bmm._export_glb(arm_obj, parts, os.path.join(OUT_DIR, f"{unit_id}.glb"), total_tris)
    return total_tris


BUILDERS = {
    "iolan": lambda td: _build_two_hand_unit(
        "iolan", "hellblaster.obj", "intercessor_1814.jpg", +44.0, "blue",
        "#173C2B", "#3A7455", "#702C27", "#9B793D", "#B9AA7A", "#1EE8FF", "#702C27", "IO",
        is_plasma=True, has_hood=True, pauldron_emb_mat="bone", tmp_dir=td),
    "marek": _build_marek,
    "rusk": _build_rusk,
    "soren": lambda td: _build_two_hand_unit(
        "soren", "heavy_intercessor.obj", "heavy_intercessor.jpg", -46.0, "blue",
        "#173C2B", "#3A7455", "#702C27", "#9B793D", "#B9AA7A", "#FF2418", "#702C27", "SR",
        pauldron_emb_mat="gold", tmp_dir=td),
    "galen": _build_galen,
    "heretic_astartes": lambda td: _build_two_hand_unit(
        "heretic_astartes", "intercessor_1814.obj", "intercessor_1814.jpg", +44.0, "blue",
        "#4E151B", "#8E3438", "#17151A", "#966E2E", "#3A1416", "#FF2810", "#1E1C22", "HA", is_chaos=True, tmp_dir=td),
    "chaos_havoc": lambda td: _build_two_hand_unit(
        "chaos_havoc", "heavy_intercessor.obj", "heavy_intercessor.jpg", -46.0, "blue",
        "#2C1222", "#6A2E4C", "#1A1A20", "#98702E", "#2D121E", "#F228C8", "#1B1B22", "CH", is_chaos=True, is_havoc=True, tmp_dir=td),
    "fallen_lord": _build_fallen_lord,
}


# ---------------------------------------------------------------------------
# Combined Showcase & Backface-Culled Bust QC Sheets
# ---------------------------------------------------------------------------

def _render_glb_grid(unit_ids, cols, rows, cell_sz, out_path, cam_pos, cam_tgt,
                     workbench_backface=False, border_rgb=(0.82, 0.65, 0.24), tmp_dir=""):
    quads = []
    for uid in unit_ids:
        glb = os.path.join(OUT_DIR, f"{uid}.glb")
        bmm.clear_scene()
        bpy.ops.import_scene.gltf(filepath=glb)
        scene = bpy.context.scene
        scene.render.resolution_x, scene.render.resolution_y = cell_sz, cell_sz
        scene.render.image_settings.file_format = "PNG"
        cam = bmm._ensure_studio_rig(cam_tgt.z, 3.9)
        cam.location = cam_pos
        cam.rotation_euler = (cam_tgt - cam_pos).normalized().to_track_quat("-Z", "Y").to_euler()
        if workbench_backface:
            scene.render.engine = "BLENDER_WORKBENCH"
            sh = scene.display.shading
            sh.light, sh.color_type = "STUDIO", "TEXTURE"
            sh.show_backface_culling = True
            sh.show_cavity = True
            sh.cavity_type = "BOTH"
            scene.view_settings.view_transform = "Standard"
            scene.view_settings.exposure = 0.0
        else:
            bmm.setup_cycles(samples=20, device_pref="CUDA")
            scene.render.engine = "CYCLES"
            try:
                scene.view_settings.view_transform = "AgX"
            except Exception:
                scene.view_settings.view_transform = "Filmic"
            scene.view_settings.exposure = 0.55
        fp = os.path.join(tmp_dir, f"grid_{uid}_{'wb' if workbench_backface else 'cy'}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((cell_sz, cell_sz, 4)))
        bpy.data.images.remove(im)
    bmm._stitch_grid(quads, cols, rows, cell_sz, border_rgb, out_path)
    print(f"[SHOWCASE] Saved {out_path}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    only = None
    sheets_only = False
    for a in argv:
        if a.startswith("--only="):
            only = [x.strip() for x in a[7:].split(",") if x.strip()]
        elif a == "--sheets-only":
            sheets_only = True

    tmp_dir = tempfile.mkdtemp(prefix="da_sm_roster_")
    try:
        if not sheets_only:
            targets = only if only else list(BUILDERS.keys())
            for uid in targets:
                if uid not in BUILDERS:
                    raise RuntimeError(f"Unknown unit id: {uid}")
                print(f"\n================ BUILDING {uid.upper()} ================")
                tris = BUILDERS[uid](tmp_dir)
                sz = os.path.getsize(os.path.join(OUT_DIR, f"{uid}.glb")) / (1024.0 * 1024.0)
                print(f"[DONE] {uid}.glb -> {tris} tris, {sz:.2f} MB")
        if not FAST and (sheets_only or only is None):
            _render_glb_grid(
                ["azrael_varro", "iolan", "marek", "rusk", "soren", "galen"],
                3, 2, 560, os.path.join(SHOW_DIR, "space_marines_v2_heroes.png"),
                Vector((-1.55, -3.55, 1.85)), Vector((0.0, 0.0, 1.05)),
                workbench_backface=False, border_rgb=(0.82, 0.65, 0.24), tmp_dir=tmp_dir,
            )
            _render_glb_grid(
                ["heretic_astartes", "chaos_havoc", "fallen_lord"],
                3, 1, 600, os.path.join(SHOW_DIR, "space_marines_v2_chaos.png"),
                Vector((-1.55, -3.75, 1.95)), Vector((0.0, 0.0, 1.12)),
                workbench_backface=False, border_rgb=(0.86, 0.24, 0.56), tmp_dir=tmp_dir,
            )
            _render_glb_grid(
                ["iolan", "marek", "rusk", "soren", "galen", "heretic_astartes", "chaos_havoc", "fallen_lord"],
                4, 2, 480, os.path.join(SHOW_DIR, "space_marines_v2_backface_qc.png"),
                Vector((-0.28, -1.25, 1.66)), Vector((0.0, 0.05, 1.56)),
                workbench_backface=True, border_rgb=(0.28, 0.85, 0.45), tmp_dir=tmp_dir,
            )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
