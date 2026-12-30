import os
import sys
import math
import tempfile
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler
from mathutils.kdtree import KDTree

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
if TOOLS_DIR not in sys.path:
    sys.path.insert(0, TOOLS_DIR)

import blender_master_marine as bmm

ROOT = os.path.dirname(TOOLS_DIR)
SRC_DIR = os.path.join(ROOT, "assets", "models", "downloaded", "morning_star_69k")
OUT_DIR = os.path.join(ROOT, "assets", "models", "custom")
SHOW_DIR = os.path.join(ROOT, "docs", "models_showcase")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(SHOW_DIR, exist_ok=True)

# 13 upgraded units (keeping V2 broodlord.glb, genestealer.glb, cultist.glb)
UNIT_SPECS = [
    # Heroes (6)
    {"id": "azrael_varro",     "src": "trooper_leader.glb", "tint": "deathwing_bone",   "mode": "dual_melee",  "height": 2.45, "tris": 22000},
    {"id": "iolan",            "src": "power_trooper.glb",  "tint": "greenwing",        "mode": "rifle_torso", "height": 2.30, "tris": 21500},
    {"id": "soren",            "src": "trooper_heavy.glb",  "tint": "greenwing",        "mode": "rifle_torso", "height": 2.40, "tris": 21500},
    {"id": "rusk",             "src": "trooper_leader.glb", "tint": "ravenwing_black",  "mode": "dual_melee",  "height": 2.30, "tris": 22000},
    {"id": "marek",            "src": "power_trooper.glb",  "tint": "apothecary_white", "mode": "rifle_torso", "height": 2.30, "tris": 21500},
    {"id": "galen",            "src": "trooper_leader.glb", "tint": "librarian_blue",   "mode": "dual_melee",  "height": 2.34, "tris": 22000},
    # Orks (4)
    {"id": "ork_warboss",      "src": "ork_mega_nob.glb",   "tint": "raw",              "mode": "ork_klaws",   "height": 2.85, "tris": 21000},
    {"id": "ork_nob",          "src": "nob_double_klaw.glb","tint": "raw",              "mode": "ork_klaws",   "height": 2.45, "tris": 19500},
    {"id": "ork_loota",        "src": "plasma_ork.glb",     "tint": "raw",              "mode": "rifle_torso", "height": 2.10, "tris": 18500},
    {"id": "ork_boy",          "src": "ork_cyber_boy.glb",  "tint": "raw",              "mode": "rifle_torso", "height": 2.00, "tris": 18500},
    # Chaos (3)
    {"id": "fallen_lord",      "src": "trooper_leader.glb", "tint": "fallen_black",     "mode": "dual_melee",  "height": 2.60, "tris": 22000},
    {"id": "chaos_havoc",      "src": "trooper_heavy.glb",  "tint": "chaos_crimson",    "mode": "rifle_torso", "height": 2.38, "tris": 21500},
    {"id": "heretic_astartes", "src": "power_trooper.glb",  "tint": "chaos_crimson",    "mode": "rifle_torso", "height": 2.28, "tris": 21000},
]

# Selective palette recolor targets (RGB 0..1 sRGB-ish multipliers mapped via luminance!)
TINT_PRESETS = {
    "deathwing_bone":   {"armor": (0.82, 0.75, 0.54), "visor": None,               "contrast": 1.08},
    "apothecary_white": {"armor": (0.88, 0.87, 0.83), "visor": (0.14, 0.90, 0.95), "contrast": 1.06},
    "ravenwing_black":  {"armor": (0.16, 0.19, 0.24), "visor": (0.98, 0.18, 0.14), "contrast": 1.15},
    "librarian_blue":   {"armor": (0.18, 0.36, 0.76), "visor": (0.18, 0.94, 1.00), "contrast": 1.10},
    "fallen_black":     {"armor": (0.12, 0.11, 0.16), "visor": (1.00, 0.18, 0.84), "contrast": 1.18},
    "chaos_crimson":    {"armor": (0.58, 0.13, 0.17), "visor": (1.00, 0.20, 0.86), "contrast": 1.12},
}


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    if abs(edge1 - edge0) < 1e-6:
        return 1.0 if x >= edge1 else 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _find_albedo_image(mat):
    if mat is None or not getattr(mat, "node_tree", None):
        return None
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is not None:
        stack = [bsdf.inputs["Base Color"]]
        seen = set()
        while stack:
            sock = stack.pop()
            if sock in seen:
                continue
            seen.add(sock)
            for lk in sock.links:
                fn = lk.from_node
                if fn.type == "TEX_IMAGE" and fn.image is not None:
                    return fn.image
                for inp in fn.inputs:
                    if inp.links:
                        stack.append(inp)
    # Fallback: largest image in material nodes
    imgs = [n.image for n in nt.nodes if n.type == "TEX_IMAGE" and n.image is not None]
    if imgs:
        imgs.sort(key=lambda im: im.size[0] * im.size[1], reverse=True)
        return imgs[0]
    return None


def _blur_mask(mask: np.ndarray, iters: int = 4) -> np.ndarray:
    a = mask.astype(np.float32)
    for _ in range(iters):
        p = np.pad(a, 1, mode="edge")
        a = (
            p[:-2, :-2] + 2.0 * p[:-2, 1:-1] + p[:-2, 2:]
            + 2.0 * p[1:-1, :-2] + 4.0 * p[1:-1, 1:-1] + 2.0 * p[1:-1, 2:]
            + p[2:, :-2] + 2.0 * p[2:, 1:-1] + p[2:, 2:]
        ) * (1.0 / 16.0)
    return a


def _recolor_albedo(mat, tint_id: str, unit_id: str, tmp_dir: str):
    if tint_id == "raw" or mat is None:
        return
    img = _find_albedo_image(mat)
    if img is None:
        return
    w, h = img.size[0], img.size[1]
    orig_cs = img.colorspace_settings.name
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    px = buf.reshape((h, w, 4))
    rgb = px[:, :, :3].copy()

    if tint_id == "greenwing":
        # Subtle contrast deepen so Dark Forest Green pops in Vulkan & WebGL2
        rgb = np.clip((rgb - 0.5) * 1.05 + 0.49, 0.0, 1.0)
    elif tint_id in TINT_PRESETS:
        cfg = TINT_PRESETS[tint_id]
        r, g, b = rgb[:, :, 0], rgb[:, :, 1], rgb[:, :, 2]
        mx = np.maximum(np.maximum(r, g), b)
        mn = np.minimum(np.minimum(r, g), b)
        df = mx - mn
        sat = df / (mx + 1e-5)
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

        hue = np.zeros_like(r)
        m_r = (mx == r) & (df > 1e-5)
        m_g = (mx == g) & (df > 1e-5)
        m_b = (mx == b) & (df > 1e-5)
        hue[m_r] = 60.0 * (((g[m_r] - b[m_r]) / df[m_r]) % 6.0)
        hue[m_g] = 60.0 * (((b[m_g] - r[m_g]) / df[m_g]) + 2.0)
        hue[m_b] = 60.0 * (((r[m_b] - g[m_b]) / df[m_b]) + 4.0)

        # Smooth HSV olive/forest-green armor band [56..180 deg] catching BOTH lit & dark shadowed plates
        # Protects red visor/copper/leather/gold (<56 deg), cool steel buckle (>190 deg), and grey tabard (sat < 0.07)
        m_hue_lo = np.clip((hue - 56.0) / 10.0, 0.0, 1.0)
        m_hue_hi = np.clip((180.0 - hue) / 18.0, 0.0, 1.0)
        m_sat = np.clip((sat - 0.07) / 0.09, 0.0, 1.0)
        m_val = np.clip((mx - 0.015) / 0.035, 0.0, 1.0)
        armor_mask = _blur_mask(m_hue_lo * m_hue_hi * m_sat * m_val, iters=3)[:, :, None]

        # Preserve battle damage / scratches / AO shading by scaling target armor color with normalized luminance!
        tr, tg, tb = cfg["armor"]
        target_col = np.array([tr, tg, tb], dtype=np.float32)[None, None, :]
        shade = np.clip(np.power(np.clip(lum / 0.20, 0.0, 2.5), 0.72), 0.16, 1.32)[:, :, None]
        recolored = np.clip(target_col * shade, 0.0, 1.0)
        rgb = rgb * (1.0 - armor_mask) + recolored * armor_mask

        # For Fallen Lord, cool/tarnish bright yellow-gold chest emblem smoothly to antique brass
        if tint_id == "fallen_black":
            m_gold = _blur_mask(
                np.clip((r - g * 1.04) / 0.08, 0.0, 1.0)
                * np.clip((g - b * 1.22) / 0.12, 0.0, 1.0)
                * np.clip((lum - 0.12) / 0.08, 0.0, 1.0),
                iters=2,
            )[:, :, None]
            tarnish = np.array([0.62, 0.46, 0.22], dtype=np.float32)[None, None, :]
            rgb = rgb * (1.0 - m_gold * 0.55) + (tarnish * np.clip(lum / 0.35, 0.35, 1.3)[:, :, None]) * (m_gold * 0.55)

        # Shift glowing red visor lenses smoothly when preset requests it
        if cfg["visor"] is not None:
            vr, vg, vb = cfg["visor"]
            vm = _blur_mask(np.clip((r - np.maximum(g, b) * 1.45 - 0.12) / 0.22, 0.0, 1.0), iters=1)[:, :, None]
            v_shade = np.clip(r / 0.65, 0.6, 1.5)[:, :, None]
            v_col = np.clip(np.array([vr, vg, vb], dtype=np.float32)[None, None, :] * v_shade, 0.0, 1.0)
            rgb = rgb * (1.0 - vm) + v_col * vm

        ct = float(cfg["contrast"])
        rgb = np.clip((rgb - 0.5) * ct + 0.5, 0.0, 1.0)

    px[:, :, :3] = rgb
    px[:, :, 3] = 1.0
    jpg_path = os.path.join(tmp_dir, f"tex_{unit_id}.jpg")
    tmp_img = bpy.data.images.new(name=f"TMP_{unit_id}_Albedo", width=w, height=h, alpha=False)
    tmp_img.colorspace_settings.name = orig_cs
    tmp_img.pixels.foreach_set(px.ravel())
    tmp_img.filepath_raw = jpg_path
    tmp_img.file_format = "JPEG"
    tmp_img.save()
    bpy.data.images.remove(tmp_img)

    packed_img = bpy.data.images.load(jpg_path)
    packed_img.name = f"TEX_{unit_id}_Albedo"
    packed_img.colorspace_settings.name = orig_cs
    packed_img.pack()
    # Swap reference on material image texture node
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == "TEX_IMAGE" and n.image == img:
            n.image = packed_img


def _normalize_weights(w: dict) -> dict:
    items = [(k, max(0.0, float(v))) for k, v in w.items() if v > 1e-4]
    if not items:
        return {"RIG_Chest": 1.0}
    items.sort(key=lambda kv: kv[1], reverse=True)
    items = items[:4]
    tot = sum(v for _, v in items)
    return {k: v / tot for k, v in items} if tot > 1e-6 else {"RIG_Chest": 1.0}


def _eval_weights(x: float, y: float, z: float, mode: str, height: float, sc: float) -> dict:
    ax = abs(x)
    fz = z / height
    side = "R" if x < 0.0 else "L"
    w = {}

    if mode == "dual_melee":
        # Normalized coords scaled by sc (= height/2.30) from verified trooper_leader cross-sections
        # Fused lower cape/tabard moves smoothly with pelvis/legs (NO RIG_Tabard boot tears!)
        sx, sy, sz = ax / sc, y / sc, z / sc
        if sz >= 1.72 and sx < 0.26 and sy < 0.36:
            th = _smoothstep(1.70, 1.82, sz)
            w["RIG_Head"] = th
            w["RIG_Chest"] = 1.0 - th
        elif (
            (1.30 <= sz <= 1.84 and sx > 0.33)
            or (0.90 <= sz < 1.30 and sx > 0.37)
            or (0.55 <= sz < 0.96 and ((sx > 0.40 and sy < 0.34) or (sx > 0.34 and sy < -0.14)))
            or (0.42 <= sz < 0.58 and ((sx > 0.42 and sy < 0.14) or (sx > 0.36 and sy < -0.16)))
            or (0.04 <= sz < 0.42 and sx > 0.425 and sy < (-0.28 + (sz - 0.12) * 0.55))
        ):
            if sz < 0.94:
                w[f"RIG_Hand_{side}"] = 1.0
            elif sz < 1.24:
                tf = _smoothstep(0.92, 1.04, sz)
                w[f"RIG_Hand_{side}"] = 1.0 - tf
                w[f"RIG_Forearm_{side}"] = tf
            elif sz < 1.56:
                tu = _smoothstep(1.18, 1.34, sz)
                w[f"RIG_Forearm_{side}"] = 1.0 - tu
                w[f"RIG_UpperArm_{side}"] = tu
            else:
                ts = _smoothstep(1.54, 1.76, sz)
                w[f"RIG_UpperArm_{side}"] = 1.0 - ts * 0.45
                w["RIG_Chest"] = ts * 0.45
        elif sz < 1.06:
            if sz < 0.18:
                w[f"RIG_Foot_{side}"] = 1.0
            elif sz < 0.28:
                ta = _smoothstep(0.18, 0.28, sz)
                w[f"RIG_Foot_{side}"] = 1.0 - ta
                w[f"RIG_Shin_{side}"] = ta
            elif sz < 0.56:
                w[f"RIG_Shin_{side}"] = 1.0
            elif sz < 0.68:
                tk = _smoothstep(0.54, 0.68, sz)
                w[f"RIG_Shin_{side}"] = 1.0 - tk
                w[f"RIG_Thigh_{side}"] = tk
            elif sz < 0.94:
                w[f"RIG_Thigh_{side}"] = 1.0
            else:
                thp = _smoothstep(0.90, 1.06, sz)
                w[f"RIG_Thigh_{side}"] = 1.0 - thp
                w["RIG_Pelvis"] = thp
        elif sz < 1.18:
            tsp = _smoothstep(1.06, 1.18, sz)
            w["RIG_Pelvis"] = 1.0 - tsp
            w["RIG_Spine"] = tsp
        elif sz < 1.32:
            tch = _smoothstep(1.18, 1.32, sz)
            w["RIG_Spine"] = 1.0 - tch
            w["RIG_Chest"] = tch
        else:
            w["RIG_Chest"] = 1.0

    elif mode == "ork_klaws":
        # Hunched mega-ork with wide outer klaw arms (ork_mega_nob / nob_double_klaw)
        if fz < 0.34:
            # Legs / boots (keep outer klaw tips above fz=0.30 detached!)
            if fz >= 0.27 and ax > 0.34 * height:
                w[f"RIG_Hand_{side}"] = 1.0
            elif fz < 0.08:
                w[f"RIG_Foot_{side}"] = 1.0
            elif fz < 0.14:
                ta = _smoothstep(0.08, 0.14, fz)
                w[f"RIG_Foot_{side}"] = 1.0 - ta
                w[f"RIG_Shin_{side}"] = ta
            elif fz < 0.22:
                w[f"RIG_Shin_{side}"] = 1.0
            elif fz < 0.28:
                tk = _smoothstep(0.22, 0.28, fz)
                w[f"RIG_Shin_{side}"] = 1.0 - tk
                w[f"RIG_Thigh_{side}"] = tk
            else:
                thp = _smoothstep(0.28, 0.35, fz)
                w[f"RIG_Thigh_{side}"] = 1.0 - thp
                w["RIG_Pelvis"] = thp
        elif fz <= 0.80 and ax > 0.29 * height:
            # Massive outer cybork klaw arms!
            if y < -0.18 * height or fz < 0.48:
                w[f"RIG_Hand_{side}"] = 1.0
            elif fz < 0.62:
                tf = _smoothstep(0.48, 0.62, fz)
                w[f"RIG_Hand_{side}"] = 1.0 - tf
                w[f"RIG_Forearm_{side}"] = tf
            else:
                tu = _smoothstep(0.62, 0.78, fz)
                w[f"RIG_UpperArm_{side}"] = 1.0 - tu * 0.40
                w["RIG_Chest"] = tu * 0.40
        elif fz >= 0.78 and ax < 0.22 * height and y < 0.18 * height:
            th = _smoothstep(0.76, 0.86, fz)
            w["RIG_Head"] = th
            w["RIG_Chest"] = 1.0 - th
        elif fz < 0.42:
            tp = _smoothstep(0.34, 0.42, fz)
            w["RIG_Pelvis"] = 1.0 - tp
            w["RIG_Spine"] = tp
        elif fz < 0.54:
            tc = _smoothstep(0.42, 0.54, fz)
            w["RIG_Spine"] = 1.0 - tc
            w["RIG_Chest"] = tc
        else:
            w["RIG_Chest"] = 1.0

    else:  # rifle_torso: rigid upper torso + arms + weapon (ZERO stretched rifles!)
        # Front-hanging weapon ALWAYS rides rigidly with RIG_Chest
        is_front_gun = (fz >= 0.30 and y < -0.10 * height)
        if is_front_gun:
            w["RIG_Chest"] = 1.0
        elif fz >= 0.76 and ax < 0.14 * height and y < 0.14 * height:
            th = _smoothstep(0.75, 0.84, fz)
            w["RIG_Head"] = th
            w["RIG_Chest"] = 1.0 - th
        elif fz < 0.43:
            if fz < 0.08:
                w[f"RIG_Foot_{side}"] = 1.0
            elif fz < 0.14:
                ta = _smoothstep(0.08, 0.14, fz)
                w[f"RIG_Foot_{side}"] = 1.0 - ta
                w[f"RIG_Shin_{side}"] = ta
            elif fz < 0.24:
                w[f"RIG_Shin_{side}"] = 1.0
            elif fz < 0.30:
                tk = _smoothstep(0.24, 0.30, fz)
                w[f"RIG_Shin_{side}"] = 1.0 - tk
                w[f"RIG_Thigh_{side}"] = tk
            elif fz < 0.38:
                w[f"RIG_Thigh_{side}"] = 1.0
            else:
                thp = _smoothstep(0.37, 0.44, fz)
                w[f"RIG_Thigh_{side}"] = 1.0 - thp
                w["RIG_Pelvis"] = thp
        elif fz < 0.50:
            tsp = _smoothstep(0.43, 0.50, fz)
            w["RIG_Pelvis"] = 1.0 - tsp
            w["RIG_Spine"] = tsp
        elif fz < 0.58:
            tch = _smoothstep(0.50, 0.58, fz)
            w["RIG_Spine"] = 1.0 - tch
            w["RIG_Chest"] = tch
        else:
            w["RIG_Chest"] = 1.0

    return w


def _assign_weights(obj, arm_obj, mode: str, height: float):
    bone_names = [b.name for b in arm_obj.data.bones]
    b2i = {bn: i for i, bn in enumerate(bone_names)}
    vgs = {bn: obj.vertex_groups.new(name=bn) for bn in bone_names}
    sc = height / 2.30
    verts = obj.data.vertices
    n_verts = len(verts)

    # Spatial-cluster weight sharing so UV-seam / split-normal twin vertices
    # get bit-for-bit identical bone weights and NEVER split apart during animation!
    kd = KDTree(n_verts)
    for v in verts:
        kd.insert(v.co, v.index)
    kd.balance()

    v_to_c = np.full(n_verts, -1, dtype=np.int32)
    clusters = []
    c_centers = []
    for i in range(n_verts):
        if v_to_c[i] != -1:
            continue
        cid = len(clusters)
        hits = kd.find_range(verts[i].co, 0.0035)
        cluster = [idx for _, idx, _ in hits if v_to_c[idx] == -1]
        if not cluster:
            cluster = [i]
        mx = my = mz = 0.0
        for idx in cluster:
            v_to_c[idx] = cid
            co = verts[idx].co
            mx += co.x
            my += co.y
            mz += co.z
        inv = 1.0 / len(cluster)
        clusters.append(cluster)
        c_centers.append((mx * inv, my * inv, mz * inv))

    n_c = len(clusters)
    W = np.zeros((n_c, len(bone_names)), dtype=np.float32)
    for cid, (mx, my, mz) in enumerate(c_centers):
        nw = _normalize_weights(_eval_weights(mx, my, mz, mode, height, sc))
        for bn, wt in nw.items():
            W[cid, b2i[bn]] = wt

    # 14-pass vectorized Graph-Laplacian weight smoothing over connected cluster edges
    e_idx = np.empty(len(obj.data.edges) * 2, dtype=np.int32)
    obj.data.edges.foreach_get("vertices", e_idx)
    e_idx = e_idx.reshape((-1, 2))
    ca = v_to_c[e_idx[:, 0]]
    cb = v_to_c[e_idx[:, 1]]
    keep = ca != cb
    u = np.minimum(ca[keep], cb[keep])
    v = np.maximum(ca[keep], cb[keep])
    if len(u) > 0:
        pairs = np.unique(np.stack([u, v], axis=1), axis=0)
        src_c = np.concatenate([pairs[:, 0], pairs[:, 1]])
        dst_c = np.concatenate([pairs[:, 1], pairs[:, 0]])
        deg = np.bincount(src_c, minlength=n_c).astype(np.float32)[:, None]
        has_nb = deg > 0
        for _ in range(14):
            acc = np.zeros_like(W)
            np.add.at(acc, src_c, W[dst_c])
            mean_nb = np.divide(acc, np.maximum(deg, 1.0))
            W = np.where(has_nb, 0.5 * W + 0.5 * mean_nb, W)

    # Write top-4 normalized bone influences per cluster
    for cid, cluster in enumerate(clusters):
        row = W[cid]
        top4 = np.argsort(row)[-4:]
        items = [(bone_names[bi], float(row[bi])) for bi in top4 if row[bi] > 1e-4]
        tot = sum(wt for _, wt in items)
        if tot > 1e-6:
            for bn, wt in items:
                vgs[bn].add(cluster, wt / tot, "REPLACE")


def _author_custom_anims(arm_obj, mode: str, height: float):
    pbs = arm_obj.pose.bones
    rxyz = lambda d: Euler([math.radians(a) for a in d], "XYZ").to_matrix()
    sc = height / 2.30

    def apply_pose(cfg):
        for pb in pbs:
            pb.rotation_mode = "XYZ"
            pb.location = Vector((0, 0, 0))
            pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        bmm._set_world_pose_loc(pbs["RIG_Pelvis"], Vector(cfg.get("pelvis_loc", (0, 0, 0))) * sc)
        bmm._set_world_pose_rot(pbs["RIG_Pelvis"], rxyz(cfg.get("pelvis_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Spine"], rxyz(cfg.get("spine_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Chest"], rxyz(cfg.get("chest_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Head"], rxyz(cfg.get("head_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Tabard"], rxyz(cfg.get("tabard_rot", (0, 0, 0))))
        for ch in ("R", "L"):
            bmm._set_world_pose_rot(pbs[f"RIG_Thigh_{ch}"], rxyz(cfg.get(f"thigh_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Shin_{ch}"], rxyz(cfg.get(f"shin_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Foot_{ch}"], rxyz(cfg.get(f"foot_{ch}", (0, 0, 0))))
            if mode != "rifle_torso":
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

    swing = 16 if mode == "ork_klaws" else 20
    shoot_ua = (-28, 0, 0) if mode == "dual_melee" else (-22, 0, 0)

    make_clip("Idle", {
        1:  {"pelvis_loc": (0, 0, 0.00), "chest_rot": (2, 0, 0), "head_rot": (-2, 0, 0)},
        24: {"pelvis_loc": (0, 0, -0.028), "chest_rot": (4, 0, -2), "head_rot": (-3, 0, 2), "tabard_rot": (4, 0, 0)},
        48: {"pelvis_loc": (0, 0, 0.00), "chest_rot": (2, 0, 0), "head_rot": (-2, 0, 0)},
    })
    make_clip("Walk", {
        1:  {"pelvis_loc": (0, 0, -0.040), "pelvis_rot": (3, 0, 4), "chest_rot": (4, 0, -3), "head_rot": (-4, 0, 3),
             "thigh_R": (16, 0, 0), "shin_R": (-8, 0, 0), "foot_R": (-6, 0, 0), "thigh_L": (-14, 0, 0), "shin_L": (-16, 0, 0), "foot_L": (8, 0, 0),
             "ua_R": (-swing, 0, 0), "ua_L": (swing, 0, 0), "tabard_rot": (12, 0, 0)},
        9:  {"pelvis_loc": (0, 0, -0.010), "pelvis_rot": (2, 0, 0), "chest_rot": (3, 0, 0), "thigh_R": (0, 0, 0), "shin_R": (-4, 0, 0),
             "thigh_L": (6, 0, 0), "shin_L": (-24, 0, 0), "foot_L": (10, 0, 0), "tabard_rot": (7, 0, 0)},
        17: {"pelvis_loc": (0, 0, -0.040), "pelvis_rot": (3, 0, -4), "chest_rot": (4, 0, 3), "head_rot": (-4, 0, -3),
             "thigh_R": (-14, 0, 0), "shin_R": (-16, 0, 0), "foot_R": (8, 0, 0), "thigh_L": (16, 0, 0), "shin_L": (-8, 0, 0), "foot_L": (-6, 0, 0),
             "ua_R": (swing, 0, 0), "ua_L": (-swing, 0, 0), "tabard_rot": (12, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.010), "pelvis_rot": (2, 0, 0), "chest_rot": (3, 0, 0), "thigh_R": (6, 0, 0), "shin_R": (-24, 0, 0), "foot_R": (10, 0, 0), "tabard_rot": (7, 0, 0)},
        33: {"pelvis_loc": (0, 0, -0.040), "pelvis_rot": (3, 0, 4), "chest_rot": (4, 0, -3), "head_rot": (-4, 0, 3),
             "thigh_R": (16, 0, 0), "shin_R": (-8, 0, 0), "foot_R": (-6, 0, 0), "thigh_L": (-14, 0, 0), "shin_L": (-16, 0, 0), "foot_L": (8, 0, 0),
             "ua_R": (-swing, 0, 0), "ua_L": (swing, 0, 0), "tabard_rot": (12, 0, 0)},
    })
    make_clip("Run", {
        1:  {"pelvis_loc": (0, 0, -0.080), "pelvis_rot": (8, 0, 6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, -6), "head_rot": (-12, 0, 6),
             "thigh_R": (24, 0, 0), "shin_R": (-14, 0, 0), "thigh_L": (-22, 0, 0), "shin_L": (-28, 0, 0),
             "ua_R": (-swing - 6, 0, 0), "ua_L": (swing + 6, 0, 0), "tabard_rot": (22, 0, 0)},
        13: {"pelvis_loc": (0, 0, -0.080), "pelvis_rot": (8, 0, -6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, 6), "head_rot": (-12, 0, -6),
             "thigh_R": (-22, 0, 0), "shin_R": (-28, 0, 0), "thigh_L": (24, 0, 0), "shin_L": (-14, 0, 0),
             "ua_R": (swing + 6, 0, 0), "ua_L": (-swing - 6, 0, 0), "tabard_rot": (22, 0, 0)},
        25: {"pelvis_loc": (0, 0, -0.080), "pelvis_rot": (8, 0, 6), "spine_rot": (5, 0, 0), "chest_rot": (6, 0, -6), "head_rot": (-12, 0, 6),
             "thigh_R": (24, 0, 0), "shin_R": (-14, 0, 0), "thigh_L": (-22, 0, 0), "shin_L": (-28, 0, 0),
             "ua_R": (-swing - 6, 0, 0), "ua_L": (swing + 6, 0, 0), "tabard_rot": (22, 0, 0)},
    })
    make_clip("Aim", {
        1:  {"pelvis_loc": (0, 0, -0.05), "pelvis_rot": (4, 0, -6), "spine_rot": (3, 0, -4), "chest_rot": (2, 0, -8), "head_rot": (-4, 0, 14),
             "ua_L": (-22, 0, 0), "ua_R": (-16, 0, 0)},
        24: {"pelvis_loc": (0, 0, -0.06), "pelvis_rot": (4, 0, -6), "spine_rot": (3, 0, -4), "chest_rot": (2.5, 0, -8), "head_rot": (-4, 0, 14),
             "ua_L": (-24, 0, 0), "ua_R": (-16, 0, 0)},
    })
    make_clip("Shoot", {
        1:  {"pelvis_loc": (0, 0, -0.05), "pelvis_rot": (4, 0, -6), "chest_rot": (2, 0, -8), "head_rot": (-4, 0, 14), "ua_L": shoot_ua, "ua_R": (-14, 0, 0)},
        5:  {"pelvis_loc": (0, 0.04, -0.06), "spine_rot": (-6, 0, -4), "chest_rot": (-11, 0, -8), "head_rot": (8, 0, 14),
             "ua_L": (shoot_ua[0] - 12, 0, 0), "ua_R": (-24, 0, 0), "tabard_rot": (-10, 0, 0)},
        18: {"pelvis_loc": (0, 0, -0.05), "pelvis_rot": (4, 0, -6), "chest_rot": (2, 0, -8), "head_rot": (-4, 0, 14), "ua_L": shoot_ua, "ua_R": (-14, 0, 0)},
    })
    make_clip("Melee", {
        1:  {"pelvis_loc": (0, 0, -0.03), "chest_rot": (4, 0, 0)},
        7:  {"pelvis_loc": (0, 0.04, -0.07), "pelvis_rot": (6, 0, -18), "chest_rot": (6, 0, -24), "head_rot": (-6, 0, 26),
             "ua_R": (-56, -12, 10), "ua_L": (-24, 10, 0)},
        12: {"pelvis_loc": (0, -0.14, -0.10), "pelvis_rot": (16, 0, 10), "spine_rot": (10, 0, 8), "chest_rot": (14, 0, 14), "head_rot": (-18, 0, -16),
             "ua_R": (32, 10, -12), "ua_L": (24, -10, 8), "thigh_R": (22, 0, 0), "shin_R": (-20, 0, 0), "thigh_L": (-18, 0, 0), "tabard_rot": (22, 0, 0)},
        22: {"pelvis_loc": (0, 0, -0.03), "chest_rot": (4, 0, 0)},
    })
    make_clip("Cast", {
        1:  {"pelvis_loc": (0, 0, 0.0), "chest_rot": (2, 0, 0)},
        10: {"pelvis_loc": (0, 0, 0.03), "spine_rot": (-6, 0, 0), "chest_rot": (-9, 0, -8), "head_rot": (-10, 0, 8),
             "ua_R": (-42, 0, 8), "ua_L": (-48, 0, -10), "tabard_rot": (-10, 0, 0)},
        22: {"pelvis_loc": (0, 0, 0.0), "chest_rot": (2, 0, 0)},
    })
    make_clip("Hit", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        5:  {"pelvis_loc": (0, 0.08, -0.08), "pelvis_rot": (-10, 6, -10), "spine_rot": (-10, 4, 0), "chest_rot": (-14, 8, 10),
             "head_rot": (16, 0, -14), "ua_R": (18, 0, 0), "ua_L": (18, 0, 0), "tabard_rot": (-16, 0, 0)},
        20: {"pelvis_loc": (0, 0, 0.0)},
    })
    make_clip("Stun", {
        1:  {"pelvis_loc": (0, 0, -0.32), "pelvis_rot": (22, 0, 0), "spine_rot": (14, 0, 0), "chest_rot": (16, 0, -4),
             "head_rot": (22, 0, 0), "thigh_R": (58, 0, 0), "shin_R": (-66, 0, 0), "thigh_L": (-24, 0, 0), "shin_L": (-80, 0, 0), "tabard_rot": (20, 0, 0)},
        20: {"pelvis_loc": (0, 0, -0.35), "pelvis_rot": (25, 0, 0), "spine_rot": (16, 0, 0), "chest_rot": (20, 0, -2),
             "head_rot": (26, 0, 4), "thigh_R": (60, 0, 0), "shin_R": (-68, 0, 0), "thigh_L": (-24, 0, 0), "shin_L": (-80, 0, 0), "tabard_rot": (22, 0, 0)},
        40: {"pelvis_loc": (0, 0, -0.32), "pelvis_rot": (22, 0, 0), "spine_rot": (14, 0, 0), "chest_rot": (16, 0, -4),
             "head_rot": (22, 0, 0), "thigh_R": (58, 0, 0), "shin_R": (-66, 0, 0), "thigh_L": (-24, 0, 0), "shin_L": (-80, 0, 0), "tabard_rot": (20, 0, 0)},
    })
    make_clip("Execute", {
        1:  {"pelvis_loc": (0, 0, -0.04)},
        8:  {"pelvis_loc": (0, 0.05, 0.14), "pelvis_rot": (-10, 0, -14), "chest_rot": (-16, 0, -20), "ua_R": (-68, 0, 10), "ua_L": (-56, 0, -10)},
        16: {"pelvis_loc": (0, -0.16, -0.20), "pelvis_rot": (22, 0, 12), "spine_rot": (12, 0, 0), "chest_rot": (18, 0, 16),
             "ua_R": (38, 0, -10), "ua_L": (34, 0, 10), "thigh_R": (42, 0, 0), "shin_R": (-48, 0, 0), "thigh_L": (-24, 0, 0), "shin_L": (-42, 0, 0), "tabard_rot": (24, 0, 0)},
        28: {"pelvis_loc": (0, 0, -0.04)},
    })
    make_clip("Death", {
        1:  {"pelvis_loc": (0, 0, 0.0)},
        8:  {"pelvis_loc": (0, 0.06, -0.22), "pelvis_rot": (-18, 6, 0), "spine_rot": (-12, 0, 0), "chest_rot": (-16, 0, 0), "thigh_R": (26, 0, 0), "shin_R": (-50, 0, 0), "thigh_L": (18, 0, 0), "shin_L": (-44, 0, 0)},
        22: {"pelvis_loc": (0, 0.34, -0.88), "pelvis_rot": (-82, 0, 8), "head_rot": (10, 0, -18), "thigh_R": (10, 0, -8), "shin_R": (-14, 0, 0), "thigh_L": (6, 0, 10), "tabard_rot": (-12, 0, 0)},
        30: {"pelvis_loc": (0, 0.36, -0.90), "pelvis_rot": (-86, 0, 8), "head_rot": (12, 0, -20), "thigh_R": (8, 0, -8), "shin_R": (-12, 0, 0), "thigh_L": (4, 0, 10), "tabard_rot": (-10, 0, 0)},
    })
    bpy.context.scene.frame_set(1)


def build_unit_glb(spec: dict, tmp_dir: str, render_poses: bool = False):
    uid = spec["id"]
    src_glb = os.path.join(SRC_DIR, spec["src"])
    out_glb = os.path.join(OUT_DIR, f"{uid}.glb")
    height = float(spec["height"])
    mode = spec["mode"]
    tint_id = spec["tint"]
    target_tris = int(spec["tris"])
    sc = height / 2.30

    bmm.clear_scene()
    bmm.setup_cycles(samples=16, device_pref="CUDA")
    col = bmm.ensure_collection(f"RIG_{uid}_Col")

    bpy.ops.import_scene.gltf(filepath=src_glb)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    obj = meshes[0]
    obj.name = f"ARM_{uid}"
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Ground at Z=0, center X/Y, normalize to canonical height
    vs = [v.co for v in obj.data.vertices]
    min_x, max_x = min(v.x for v in vs), max(v.x for v in vs)
    min_y, max_y = min(v.y for v in vs), max(v.y for v in vs)
    min_z, max_z = min(v.z for v in vs), max(v.z for v in vs)
    scale = height / max(1e-4, max_z - min_z)
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    for v in obj.data.vertices:
        v.co.x = (v.co.x - cx) * scale
        v.co.y = (v.co.y - cy) * scale
        v.co.z = (v.co.z - min_z) * scale
    obj.data.update()

    # Selective PBR albedo tint (preserves normal/ORM/battle damage/gold trim)
    for mi, mat in enumerate(obj.data.materials):
        if mat is not None:
            mat.name = f"MAT_ARM_{uid}" if mi == 0 else f"MAT_ARM_{uid}_{mi}"
            _recolor_albedo(mat, tint_id, uid, tmp_dir)

    # Preserve 100% untouched raw triangle geometry and baked custom split normals
    is_valid = not obj.data.validate(verbose=False)
    obj.data.name = f"ARM_{uid}_Mesh"
    obj.data.update()
    total_tris = len(obj.data.polygons)
    print(f"    [MESH] verts={len(obj.data.vertices)} tris={total_tris} custom_normals={obj.data.has_custom_normals} valid={is_valid}")

    # Build 23-bone RIG_Marine_Master skeleton scaled to unit height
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

    pel_z = height * 0.44
    hip_x = height * (0.14 if mode == "ork_klaws" else 0.095)
    sh_x = height * (0.28 if mode == "ork_klaws" else 0.16)
    hip_R, hip_L = Vector((-hip_x, 0.0, pel_z - 0.02 * sc)), Vector((hip_x, 0.0, pel_z - 0.02 * sc))
    knee_R, knee_L = Vector((-hip_x * 1.15, -0.01, height * 0.25)), Vector((hip_x * 1.15, -0.01, height * 0.25))
    ankle_R, ankle_L = Vector((-hip_x * 1.25, 0.02, height * 0.06)), Vector((hip_x * 1.25, 0.02, height * 0.06))
    sh_R, sh_L = Vector((-sh_x, 0.02, height * 0.68)), Vector((sh_x, 0.02, height * 0.68))
    elbow_R, elbow_L = Vector((-sh_x * 1.38, 0.02, height * 0.51)), Vector((sh_x * 1.38, 0.02, height * 0.51))
    grip_R, grip_L = Vector((-sh_x * 1.44, -0.06 * sc, height * 0.38)), Vector((sh_x * 1.44, -0.06 * sc, height * 0.38))

    b_root = add_bone("RIG_Root", (0, 0, 0), (0, 0, 0.22 * sc))
    b_pelvis = add_bone("RIG_Pelvis", (0, 0, pel_z), (0, 0, height * 0.50), b_root)
    b_spine = add_bone("RIG_Spine", (0, 0.01, height * 0.50), (0, 0.02, height * 0.57), b_pelvis, True)
    b_chest = add_bone("RIG_Chest", (0, 0.02, height * 0.57), (0, 0.04, height * 0.75), b_spine, True)
    b_neck = add_bone("RIG_Neck", (0, 0.04, height * 0.75), (0, 0.03, height * 0.79), b_chest, True)
    add_bone("RIG_Head", (0, 0.03, height * 0.79), (0, 0.02, height * 0.92), b_neck, True)
    b_sh_R = add_bone("RIG_Shoulder_R", (-0.18 * sc, 0.02, height * 0.69), sh_R, b_chest)
    b_ua_R = add_bone("RIG_UpperArm_R", sh_R, elbow_R, b_sh_R, True)
    b_fa_R = add_bone("RIG_Forearm_R", elbow_R, grip_R, b_ua_R, True)
    b_ha_R = add_bone("RIG_Hand_R", grip_R, grip_R + Vector((0, -0.14 * sc, -0.06 * sc)), b_fa_R, True)
    add_bone("RIG_Weapon", grip_R, grip_R + Vector((0, -0.45 * sc, -0.18 * sc)), b_ha_R)
    b_sh_L = add_bone("RIG_Shoulder_L", (0.18 * sc, 0.02, height * 0.69), sh_L, b_chest)
    b_ua_L = add_bone("RIG_UpperArm_L", sh_L, elbow_L, b_sh_L, True)
    b_fa_L = add_bone("RIG_Forearm_L", elbow_L, grip_L, b_ua_L, True)
    b_ha_L = add_bone("RIG_Hand_L", grip_L, grip_L + Vector((0, -0.14 * sc, -0.06 * sc)), b_fa_L, True)
    add_bone("RIG_Weapon_L", grip_L, grip_L + Vector((0, -0.45 * sc, -0.18 * sc)), b_ha_L)
    b_th_R = add_bone("RIG_Thigh_R", hip_R, knee_R, b_pelvis)
    b_sn_R = add_bone("RIG_Shin_R", knee_R, ankle_R, b_th_R, True)
    add_bone("RIG_Foot_R", ankle_R, (ankle_R.x - 0.03 * sc, -0.24 * sc, 0.04 * sc), b_sn_R, True)
    b_th_L = add_bone("RIG_Thigh_L", hip_L, knee_L, b_pelvis)
    b_sn_L = add_bone("RIG_Shin_L", knee_L, ankle_L, b_th_L, True)
    add_bone("RIG_Foot_L", ankle_L, (ankle_L.x + 0.03 * sc, -0.24 * sc, 0.04 * sc), b_sn_L, True)
    add_bone("RIG_Tabard", (0, 0.25 * sc, height * 0.54), (0, 0.34 * sc, height * 0.18), b_pelvis)
    bpy.ops.object.mode_set(mode="OBJECT")

    obj.parent = arm_obj
    obj.modifiers.new("RIG_Armature", "ARMATURE").object = arm_obj
    _assign_weights(obj, arm_obj, mode, height)
    _author_custom_anims(arm_obj, mode, height)
    bmm._export_glb(arm_obj, [obj], out_glb, total_tris)

    # Render single Cycles hero 3/4 portrait for overview sheet
    scene = bpy.context.scene
    scene.render.engine, scene.render.resolution_x, scene.render.resolution_y = "CYCLES", 420, 420
    scene.render.image_settings.file_format, scene.cycles.samples = "PNG", 14
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.55
    tz = height * 0.48
    rad = height * (1.85 if mode == "ork_klaws" else 1.72)
    cam = bmm._ensure_studio_rig(tz, rad)
    ang = math.radians(-36.0)
    cam.location = Vector((math.sin(ang) * rad, -math.cos(ang) * rad, tz + height * 0.22))
    cam.rotation_euler = (Vector((0, 0, tz)) - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
    ov_fp = os.path.join(tmp_dir, f"ov_{uid}.png")
    scene.render.filepath = ov_fp
    bpy.ops.render.render(write_still=True)

    pose_fps = []
    if render_poses:
        saved_mute = {tr.name: tr.mute for tr in arm_obj.animation_data.nla_tracks}
        for tr in arm_obj.animation_data.nla_tracks:
            tr.mute = True
        for aname, fr in (("Idle", 1), ("Walk", 1), ("Shoot", 5), ("Melee", 12)):
            arm_obj.animation_data.action = bpy.data.actions.get(aname)
            scene.frame_set(fr)
            pfp = os.path.join(tmp_dir, f"ps_{uid}_{aname}.png")
            scene.render.filepath = pfp
            bpy.ops.render.render(write_still=True)
            pose_fps.append(pfp)
        arm_obj.animation_data.action = None
        for tr in arm_obj.animation_data.nla_tracks:
            tr.mute = saved_mute.get(tr.name, False)
        scene.frame_set(1)

    if uid == "azrael_varro":
        _render_azrael_closeup_sheet(arm_obj, tmp_dir, os.path.join(SHOW_DIR, "closeup_azrael_fixed.png"))

    return ov_fp, pose_fps, total_tris


def _render_azrael_closeup_sheet(arm_obj, tmp_dir: str, out_path: str):
    scene = bpy.context.scene
    scene.render.engine, scene.render.resolution_x, scene.render.resolution_y = "CYCLES", 512, 512
    scene.render.image_settings.file_format, scene.cycles.samples = "PNG", 18
    try:
        scene.view_settings.view_transform = "AgX"
    except Exception:
        scene.view_settings.view_transform = "Filmic"
    scene.view_settings.exposure = 0.60
    cam = bmm._ensure_studio_rig(1.38, 1.35)
    saved_mute = {tr.name: tr.mute for tr in arm_obj.animation_data.nla_tracks}
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = True

    shots = [
        ("chest",   None,    1,  Vector((-0.30, -1.35, 1.48)), Vector((0.06, 0.0, 1.34))),
        ("pauldron", None,   1,  Vector((0.82, -1.10, 1.52)),  Vector((0.35, 0.0, 1.32))),
        ("helmet",  None,    1,  Vector((-0.22, -1.25, 2.02)), Vector((0.0, 0.0, 1.92))),
        ("melee",   "Melee", 12, Vector((-0.55, -1.75, 1.55)), Vector((0.0, 0.0, 1.32))),
    ]
    quads = []
    for tag, aname, fr, cloc, ctgt in shots:
        if aname is not None:
            arm_obj.animation_data.action = bpy.data.actions.get(aname)
            scene.frame_set(fr)
        else:
            arm_obj.animation_data.action = bpy.data.actions.get("Idle")
            scene.frame_set(1)
        cam.location = cloc
        cam.rotation_euler = (ctgt - cloc).normalized().to_track_quat("-Z", "Y").to_euler()
        fp = os.path.join(tmp_dir, f"az_cu_{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((512, 512, 4)))
        bpy.data.images.remove(im)

    arm_obj.animation_data.action = None
    for tr in arm_obj.animation_data.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    scene.frame_set(1)
    bmm._stitch_grid(quads, 2, 2, 512, (0.85, 0.68, 0.28), out_path)
    print(f"[CLOSEUP] Saved: {out_path}")


def main():
    only_id = None
    if "--" in sys.argv:
        args = sys.argv[sys.argv.index("--") + 1:]
        if "--only" in args:
            oi = args.index("--only")
            if oi + 1 < len(args):
                only_id = args[oi + 1]

    tmp_dir = tempfile.mkdtemp(prefix="da_pack13_")
    pose_targets = {"azrael_varro", "iolan", "ork_warboss", "ork_boy"}
    ov_paths = []
    pose_quads = []

    specs = [s for s in UNIT_SPECS if only_id is None or s["id"] == only_id]
    if not specs:
        raise SystemExit(f"Unknown unit id for --only: {only_id}")

    for spec in specs:
        uid = spec["id"]
        print(f"\n>>> BUILDING {uid} (src={spec['src']}, tint={spec['tint']}, mode={spec['mode']}, h={spec['height']}m)")
        ov_fp, p_fps, tris = build_unit_glb(spec, tmp_dir, render_poses=(only_id is None and uid in pose_targets))
        ov_paths.append(ov_fp)
        if p_fps:
            pose_quads.extend(p_fps)
        print(f"    OK: {uid}.glb ({tris} tris)")

    if only_id is not None:
        return

    # Stitch 4x4 overview grid (pad last 3 slots with dark tile)
    sz = 420
    ov_quads = []
    for fp in ov_paths:
        im = bpy.data.images.load(fp)
        ov_quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((sz, sz, 4)))
        bpy.data.images.remove(im)
    blank = np.zeros((sz, sz, 4), dtype=np.float32)
    blank[:, :, :3] = (0.06, 0.07, 0.08)
    blank[:, :, 3] = 1.0
    while len(ov_quads) < 16:
        ov_quads.append(blank.copy())
    ov_out = os.path.join(SHOW_DIR, "upgraded_13_units_grid.png")
    bmm._stitch_grid(ov_quads, 4, 4, sz, (0.76, 0.60, 0.28), ov_out)
    print(f"\n[SHOWCASE] Saved: {ov_out}")

    ps_quads = []
    for fp in pose_quads:
        im = bpy.data.images.load(fp)
        ps_quads.append(np.array(im.pixels[:], dtype=np.float32).reshape((sz, sz, 4)))
        bpy.data.images.remove(im)
    ps_out = os.path.join(SHOW_DIR, "upgraded_anims_check.png")
    bmm._stitch_grid(ps_quads, 4, 4, sz, (0.28, 0.78, 0.92), ps_out)
    print(f"[SHOWCASE] Saved: {ps_out}")


if __name__ == "__main__":
    main()
