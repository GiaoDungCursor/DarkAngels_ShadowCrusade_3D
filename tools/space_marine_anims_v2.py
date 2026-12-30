"""
Dark Angels: Shadow Crusade 3D - Calibrated 4-Profile Space Marine Animation Set V2.

Authored on the 25-bone RIG_Marine_Master skeleton (Blender Z-up, character faces -Y).
Supports 4 weapon-rig profiles (18 clips each, FPS=24):
    1. two_hand_rifle           (iolan, soren, heretic_astartes, chaos_havoc)
       - Locked 2H arm-to-chest grip (0.000m slip, 0 stretch); torso yaw/pitch aligns gun to -Y.
    2. pistol_right_blade_left  (rusk, marek)
       - Right-hand pistol aims downrange -Y; left-hand chainsword/narthecium cleaves & salutes.
    3. pistol_left_sword_right  (galen)
       - Left-hand bolt pistol aims downrange -Y; right-hand force sword cleaves & salutes.
    4. lord_fist_left_sword_right (fallen_lord)
       - Left-forearm wrist bolter aims downrange -Y; right-hand warpfire broadsword cleaves & salutes.

Uses NumPy Linear-Blend-Skinning RigProbe for exact 0.000m floor auto-grounding,
measured PCA rest weapon axes, periodic Catmull-Rom cyclic sampling (seam = 0.0000m),
ad.use_nla = False authoring guard (Blender 5.3), and strict biomechanical audit.
"""

import math
import bpy
import numpy as np
from mathutils import Euler, Vector

import blender_master_marine as bmm

FPS = 24
CYCLE_LOOPS = ("Idle", "Idle_Combat", "Walk", "Run", "Overwatch", "Stun")
GROUNDED_LOOPS = ("Idle", "Idle_Combat", "Walk", "Overwatch", "Stun")
AIM_CLIPS = ("Aim", "Overwatch", "Shoot")
DEATH_CLIPS = ("Death", "Death_Fall")

POSE_VEC_KEYS = (
    "pelvis_loc", "pelvis_rot", "spine_rot", "chest_rot", "neck_rot", "head_rot",
    "tabard_rot", "cape1", "cape2",
    "sh_R", "ua_R", "fa_R", "ha_R",
    "sh_L", "ua_L", "fa_L", "ha_L",
    "thigh_R", "shin_R", "foot_R",
    "thigh_L", "shin_L", "foot_L",
)


def _rxyz(d):
    return Euler([math.radians(a) for a in d], "XYZ").to_matrix()


def legs(R=(0.0, 0.0, 0.0), L=(0.0, 0.0, 0.0)):
    out = {}
    for ch, (t, k, toe) in (("R", R), ("L", L)):
        out[f"thigh_{ch}"] = (t, 0.0, 0.0)
        out[f"shin_{ch}"] = (k, 0.0, 0.0)
        out[f"foot_{ch}"] = (max(-26.0, min(26.0, -(t + k))) + toe, 0.0, 0.0)
    return out


def pose(legs_R=None, legs_L=None, target_z=0.0, **kw):
    cfg = dict(kw)
    cfg.update(legs(legs_R or (0.0, 0.0, 0.0), legs_L or (0.0, 0.0, 0.0)))
    cfg["target_z"] = target_z
    return cfg


def _catmull_scalar(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _sample_cyclic_catmull(sorted_items, loop_len, fr):
    n = len(sorted_items)
    if n == 1:
        return dict(sorted_items[0][1])
    span = float(loop_len - 1)
    seg = 0
    t = 0.0
    for i in range(n):
        f_cur = sorted_items[i][0]
        f_nxt = sorted_items[(i + 1) % n][0] + (span if i + 1 == n else 0.0)
        fr_test = fr + (span if (fr < f_cur and i + 1 == n) else 0.0)
        if f_cur <= fr_test <= f_nxt + 1e-6:
            seg = i
            t = 0.0 if abs(f_nxt - f_cur) < 1e-6 else (fr_test - f_cur) / (f_nxt - f_cur)
            break
    p0 = sorted_items[(seg - 1) % n][1]
    p1 = sorted_items[seg][1]
    p2 = sorted_items[(seg + 1) % n][1]
    p3 = sorted_items[(seg + 2) % n][1]
    out = {}
    for k in POSE_VEC_KEYS:
        v0 = p0.get(k, (0.0, 0.0, 0.0))
        v1 = p1.get(k, (0.0, 0.0, 0.0))
        v2 = p2.get(k, (0.0, 0.0, 0.0))
        v3 = p3.get(k, (0.0, 0.0, 0.0))
        out[k] = tuple(_catmull_scalar(v0[c], v1[c], v2[c], v3[c], t) for c in range(3))
    tz0 = p0.get("target_z", 0.0)
    tz1 = p1.get("target_z", 0.0)
    tz2 = p2.get("target_z", 0.0)
    tz3 = p3.get("target_z", 0.0)
    if all(v is not None for v in (tz0, tz1, tz2, tz3)):
        out["target_z"] = _catmull_scalar(tz0, tz1, tz2, tz3, t)
    else:
        out["target_z"] = tz2 if t >= 0.5 else tz1
    return out


def _pca_axis_pair(coords: np.ndarray, prefer_axis: str = "neg_y"):
    """Return (breech_local_idx, muzzle_local_idx, unit_dir) along the weapon's major PCA axis."""
    c = coords.mean(axis=0)
    centered = coords - c
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    d = vt[0].astype(np.float32)
    if prefer_axis == "pos_z":
        if d[2] < 0.0:
            d = -d
    elif prefer_axis == "neg_y":
        if d[1] > 0.0:
            d = -d
    elif prefer_axis == "neg_y_or_pos_z":
        if d[2] < -0.25 or (abs(d[2]) <= 0.25 and d[1] > 0.0):
            d = -d
    proj = centered @ d
    i0 = int(np.argmin(proj))
    i1 = int(np.argmax(proj))
    if prefer_axis == "neg_y":
        # If weapon is almost upright (pistol held up at rest), ensure tip is the upper end (higher Z)
        if abs(d[2]) > 0.65 and coords[i1, 2] < coords[i0, 2]:
            i0, i1 = i1, i0
            d = -d
    return i0, i1, d


class RigProbe:
    """Fast NumPy Linear-Blend-Skinning evaluator with generalized PCA weapon probes."""

    def __init__(self, arm_obj, parts, ranged_obj_name=None, blade_obj_name=None,
                 ranged_prefer="neg_y", blade_prefer="pos_z"):
        self.arm_obj = arm_obj
        self.bone_names = [b.name for b in arm_obj.data.bones]
        self.b2i = {nm: i for i, nm in enumerate(self.bone_names)}
        self.n_bones = len(self.bone_names)
        self.rest_inv = [b.matrix_local.inverted() for b in arm_obj.data.bones]
        arm_inv = arm_obj.matrix_world.inverted()

        v_list = []
        bi_list = []
        bw_list = []
        self.ranged_obj_name = ranged_obj_name
        self.blade_obj_name = blade_obj_name
        self.ranged_breech_idx = None
        self.ranged_muzzle_idx = None
        self.ranged_rest_dir = None
        self.blade_hilt_idx = None
        self.blade_tip_idx = None
        self.blade_rest_dir = None
        offset = 0

        for obj in parts:
            if obj.type != "MESH" or len(obj.data.vertices) == 0:
                continue
            m = obj.data
            n_v = len(m.vertices)
            to_arm = arm_inv @ obj.matrix_world
            coords = np.empty((n_v, 3), dtype=np.float32)
            for i, v in enumerate(m.vertices):
                p = to_arm @ v.co
                coords[i, 0] = p.x
                coords[i, 1] = p.y
                coords[i, 2] = p.z

            vg_to_b = {vg.index: self.b2i[vg.name] for vg in obj.vertex_groups if vg.name in self.b2i}
            b_idx = np.zeros((n_v, 4), dtype=np.int32)
            b_wt = np.zeros((n_v, 4), dtype=np.float32)
            chest_i = self.b2i.get("RIG_Chest", 0)
            for i, v in enumerate(m.vertices):
                gs = [(vg_to_b[g.group], g.weight) for g in v.groups if g.group in vg_to_b and g.weight > 1e-6]
                if not gs:
                    b_idx[i, 0] = chest_i
                    b_wt[i, 0] = 1.0
                    continue
                gs.sort(key=lambda pair: pair[1], reverse=True)
                gs = gs[:4]
                tot = sum(w for _, w in gs)
                inv = 1.0 / max(tot, 1e-6)
                for k, (bi, wt) in enumerate(gs):
                    b_idx[i, k] = bi
                    b_wt[i, k] = wt * inv

            if ranged_obj_name and obj.name == ranged_obj_name and n_v >= 4:
                i0, i1, rd = _pca_axis_pair(coords, prefer_axis=ranged_prefer)
                self.ranged_breech_idx = offset + i0
                self.ranged_muzzle_idx = offset + i1
                self.ranged_rest_dir = rd
            if blade_obj_name and obj.name == blade_obj_name and n_v >= 4:
                i0, i1, bd = _pca_axis_pair(coords, prefer_axis=blade_prefer)
                self.blade_hilt_idx = offset + i0
                self.blade_tip_idx = offset + i1
                self.blade_rest_dir = bd

            v_list.append(coords)
            bi_list.append(b_idx)
            bw_list.append(b_wt)
            offset += n_v

        self.V_rest = np.concatenate(v_list, axis=0)
        self.V_hom = np.concatenate([self.V_rest, np.ones((self.V_rest.shape[0], 1), dtype=np.float32)], axis=1)
        self.B_idx = np.concatenate(bi_list, axis=0)
        self.B_wt = np.concatenate(bw_list, axis=0)

    def eval_verts(self):
        bpy.context.view_layer.update()
        pbs = self.arm_obj.pose.bones
        m_skin = np.empty((self.n_bones, 3, 4), dtype=np.float32)
        for i, bn in enumerate(self.bone_names):
            mat = pbs[bn].matrix @ self.rest_inv[i]
            m_skin[i, 0, :] = mat[0]
            m_skin[i, 1, :] = mat[1]
            m_skin[i, 2, :] = mat[2]
        out = np.zeros_like(self.V_rest)
        for k in range(4):
            wk = self.B_wt[:, k:k + 1]
            mk = m_skin[self.B_idx[:, k]]
            out += wk * np.einsum("nij,nj->ni", mk, self.V_hom)
        return out

    def metrics(self, verts=None):
        v = self.eval_verts() if verts is None else verts
        min_z = float(v[:, 2].min())
        max_z = float(v[:, 2].max())
        r_dir = None
        if self.ranged_breech_idx is not None and self.ranged_muzzle_idx is not None:
            d = v[self.ranged_muzzle_idx] - v[self.ranged_breech_idx]
            ln = float(np.linalg.norm(d))
            if ln > 1e-6:
                r_dir = d / ln
        b_dir = None
        b_tip_z = None
        if self.blade_hilt_idx is not None and self.blade_tip_idx is not None:
            d = v[self.blade_tip_idx] - v[self.blade_hilt_idx]
            b_tip_z = float(v[self.blade_tip_idx, 2])
            ln = float(np.linalg.norm(d))
            if ln > 1e-6:
                b_dir = d / ln
        return {
            "min_z": min_z,
            "max_z": max_z,
            "ranged_dir": r_dir,
            "blade_dir": b_dir,
            "blade_tip_z": b_tip_z,
        }


def _solve_aim_euler_deg(rest_dir: np.ndarray):
    """Compute exact (pitch_x_deg, yaw_z_deg) world rotation to align rest_dir -> (0, -1, 0)."""
    d = np.array(rest_dir, dtype=np.float64)
    n = np.linalg.norm(d)
    if n < 1e-6:
        return 0.0, 0.0
    d /= n
    # Rotate around X first (pitch_x) to flatten Z -> 0 while keeping Y negative
    horiz_y = -math.sqrt(max(1e-6, d[1] * d[1] + d[2] * d[2]))
    # Using XYZ: Rx(px) * (x, y, z) = (x, y*cos - z*sin, y*sin + z*cos)
    # Solve y*sin(px) + z*cos(px) = 0 with y*cos - z*sin < 0
    px = math.atan2(-d[2], d[1])
    y_after = d[1] * math.cos(px) - d[2] * math.sin(px)
    if y_after > 0.0:
        px += math.pi
        y_after = -y_after
    px_deg = (math.degrees(px) + 180.0) % 360.0 - 180.0
    yaw_cur = math.atan2(-d[0], -y_after)
    pz_deg = (math.degrees(yaw_cur) + 180.0) % 360.0 - 180.0
    # Notice Euler XYZ applies Rz(pz) @ Rx(px) when built as Euler((px, 0, pz), 'XYZ')!
    return px_deg, pz_deg


def _add_deg(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def author_anims(arm_obj, profile, parts, ranged_obj_name=None, blade_obj_name=None,
                 ranged_prefer="neg_y", blade_prefer="pos_z",
                 has_salute=True, weapon_is_shield_or_short=False, default_aim_yaw_deg=0.0):
    pbs = arm_obj.pose.bones
    bone_names = {pb.name for pb in pbs}
    probe = RigProbe(
        arm_obj, parts,
        ranged_obj_name=ranged_obj_name,
        blade_obj_name=blade_obj_name,
        ranged_prefer=ranged_prefer,
        blade_prefer=blade_prefer,
    )
    ad = arm_obj.animation_data_create()
    ad.use_nla = False

    # Clear existing actions if re-authoring in same scene
    for a in list(bpy.data.actions):
        if a.users == 0:
            bpy.data.actions.remove(a)

    # Measure rest ranged direction and compute exact aim angles to point straight downrange (-Y)
    aim_px, aim_pz = 0.0, float(default_aim_yaw_deg)
    if probe.ranged_rest_dir is not None:
        aim_px, aim_pz = _solve_aim_euler_deg(probe.ranged_rest_dir)
        print(
            f"[PROBE REST] profile={profile} ranged={ranged_obj_name} "
            f"dir=[{probe.ranged_rest_dir[0]:+.3f},{probe.ranged_rest_dir[1]:+.3f},{probe.ranged_rest_dir[2]:+.3f}] "
            f"-> solve_aim=(px={aim_px:+.1f}, pz={aim_pz:+.1f})"
        )
    if probe.blade_rest_dir is not None:
        print(
            f"[PROBE REST] blade={blade_obj_name} "
            f"dir=[{probe.blade_rest_dir[0]:+.3f},{probe.blade_rest_dir[1]:+.3f},{probe.blade_rest_dir[2]:+.3f}]"
        )

    def set_bones_only(cfg):
        for pb in pbs:
            pb.rotation_mode = "XYZ"
            pb.location = Vector((0, 0, 0))
            pb.rotation_euler = Euler((0, 0, 0), "XYZ")
        bmm._set_world_pose_loc(pbs["RIG_Pelvis"], Vector(cfg.get("pelvis_loc", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Pelvis"], _rxyz(cfg.get("pelvis_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Spine"], _rxyz(cfg.get("spine_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Chest"], _rxyz(cfg.get("chest_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Neck"], _rxyz(cfg.get("neck_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Head"], _rxyz(cfg.get("head_rot", (0, 0, 0))))
        bmm._set_world_pose_rot(pbs["RIG_Tabard"], _rxyz(cfg.get("tabard_rot", (0, 0, 0))))
        if "RIG_Cape_01" in bone_names:
            bmm._set_world_pose_rot(pbs["RIG_Cape_01"], _rxyz(cfg.get("cape1", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs["RIG_Cape_02"], _rxyz(cfg.get("cape2", (0, 0, 0))))
        for ch in ("R", "L"):
            bmm._set_world_pose_rot(pbs[f"RIG_Shoulder_{ch}"], _rxyz(cfg.get(f"sh_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Thigh_{ch}"], _rxyz(cfg.get(f"thigh_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Shin_{ch}"], _rxyz(cfg.get(f"shin_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Foot_{ch}"], _rxyz(cfg.get(f"foot_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_UpperArm_{ch}"], _rxyz(cfg.get(f"ua_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Forearm_{ch}"], _rxyz(cfg.get(f"fa_{ch}", (0, 0, 0))))
            bmm._set_world_pose_rot(pbs[f"RIG_Hand_{ch}"], _rxyz(cfg.get(f"ha_{ch}", (0, 0, 0))))

    def apply_pose(cfg):
        set_bones_only(cfg)
        target_z = cfg.get("target_z", 0.0)
        if target_z is not None:
            verts = probe.eval_verts()
            min_z = float(verts[:, 2].min())
            px, py, pz = cfg.get("pelvis_loc", (0.0, 0.0, 0.0))
            bmm._set_world_pose_loc(pbs["RIG_Pelvis"], Vector((px, py, pz + (float(target_z) - min_z))))
            bpy.context.view_layer.update()

    def make_clip(name, keys, loop_len=None):
        act = bpy.data.actions.new(name=name)
        arm_obj.animation_data_create()
        arm_obj.animation_data.action = act
        if loop_len:
            sorted_ctrl = sorted(keys.items())
            sample_frames = list(range(1, loop_len, 2))
            if sample_frames[-1] != loop_len:
                sample_frames.append(loop_len)
            first_pose_cache = None
            for f in sample_frames:
                if f == loop_len and first_pose_cache is not None:
                    for pb in pbs:
                        loc, rot = first_pose_cache[pb.name]
                        pb.location = loc.copy()
                        pb.rotation_euler = rot.copy()
                else:
                    cfg = _sample_cyclic_catmull(sorted_ctrl, loop_len, float(f))
                    apply_pose(cfg)
                    if f == 1:
                        first_pose_cache = {pb.name: (pb.location.copy(), pb.rotation_euler.copy()) for pb in pbs}
                for pb in pbs:
                    pb.keyframe_insert(data_path="location", frame=f)
                    pb.keyframe_insert(data_path="rotation_euler", frame=f)
            act.use_frame_range = True
            act.frame_start = 1
            act.frame_end = loop_len
            if hasattr(act, "use_cyclic"):
                act.use_cyclic = True
        else:
            sorted_items = sorted(keys.items())
            f_first = int(sorted_items[0][0])
            f_last = int(sorted_items[-1][0])
            sample_frames = sorted(set(range(f_first, f_last + 1, 2)) | {int(k) for k, _ in sorted_items})
            for f in sample_frames:
                cfg = None
                for kf, kcfg in sorted_items:
                    if int(kf) == f:
                        cfg = kcfg
                        break
                if cfg is None:
                    for idx in range(len(sorted_items) - 1):
                        f0_k, c0_k = sorted_items[idx]
                        f1_k, c1_k = sorted_items[idx + 1]
                        if f0_k <= f <= f1_k:
                            t = (float(f) - float(f0_k)) / max(1e-6, float(f1_k - f0_k))
                            cfg = _interp_pose(c0_k, c1_k, t)
                            break
                if cfg is None:
                    cfg = sorted_items[-1][1]
                apply_pose(cfg)
                for pb in pbs:
                    pb.keyframe_insert(data_path="location", frame=f)
                    pb.keyframe_insert(data_path="rotation_euler", frame=f)
            act.use_frame_range = True
            act.frame_start = f_first
            act.frame_end = f_last
        tr = arm_obj.animation_data.nla_tracks.new()
        tr.name, tr.mute = name, False
        tr.strips.new(name, 1, act).name = name
        arm_obj.animation_data.action = None

    def _interp_pose(a, b, t):
        s = 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, t)))
        out = {}
        for k in POSE_VEC_KEYS:
            va = a.get(k, (0.0, 0.0, 0.0))
            vb = b.get(k, (0.0, 0.0, 0.0))
            out[k] = tuple(va[i] * (1.0 - s) + vb[i] * s for i in range(3))
        ta = a.get("target_z", 0.0)
        tb = b.get("target_z", 0.0)
        if ta is not None and tb is not None:
            out["target_z"] = ta * (1.0 - s) + tb * s
        else:
            out["target_z"] = tb if s >= 0.5 else ta
        return out

    def tune_blade_flat(base_cfg, hand_key):
        cfg = dict(base_cfg)
        if probe.blade_hilt_idx is None:
            return cfg
        best_cfg = dict(cfg)
        set_bones_only(cfg)
        bd0 = probe.metrics()["blade_dir"]
        best_z = abs(float(bd0[2])) if bd0 is not None else 0.0
        for step in (30.0, 20.0, 12.0, 6.0):
            improved = True
            while improved and best_z > 0.12:
                improved = False
                hx, hy, hz = best_cfg.get(hand_key, (0.0, 0.0, 0.0))
                for dx, dy in ((step, 0.0), (-step, 0.0), (0.0, step), (0.0, -step)):
                    nx, ny = hx + dx, hy + dy
                    if abs(nx) > 110.0 or abs(ny) > 110.0:
                        continue
                    cand = dict(best_cfg)
                    cand[hand_key] = (nx, ny, hz)
                    set_bones_only(cand)
                    bd = probe.metrics()["blade_dir"]
                    if bd is not None:
                        az = abs(float(bd[2]))
                        if az < best_z - 0.005:
                            best_z = az
                            best_cfg = cand
                            improved = True
        return best_cfg

    # Helper to calibrate any candidate aim pose using exact world check on probe
    def verify_aim_override(base_cfg, bone_chain):
        cfg = dict(base_cfg)
        for _ in range(5):
            set_bones_only(cfg)
            m = probe.metrics()
            rd = m["ranged_dir"]
            if rd is None:
                break
            cur_yaw = math.degrees(math.atan2(-float(rd[0]), -float(rd[1])))
            cur_pitch = math.degrees(math.atan2(float(rd[2]), math.sqrt(max(1e-6, float(rd[0] ** 2 + rd[1] ** 2)))))
            if abs(cur_yaw) < 1.0 and abs(cur_pitch) < 1.0:
                break
            px, py, pz = cfg.get(bone_chain, (0.0, 0.0, 0.0))
            cfg[bone_chain] = (px + cur_pitch * 0.85, py, pz + cur_yaw * 0.85)
        return cfg

    # Helper to calibrate salute pose so blade points skyward (+Z > 0.90)
    def tune_salute_blade(base_cfg, hand_key):
        cfg = dict(base_cfg)
        if probe.blade_hilt_idx is None:
            return cfg
        for _ in range(3):
            set_bones_only(cfg)
            bd = probe.metrics()["blade_dir"]
            if bd is None or float(bd[2]) > 0.93:
                break
            # Target straight +Z: adjust pitch X (brings -Y to +Z via -X) and roll Y (brings +X to +Z via -Y)
            hx, hy, hz = cfg.get(hand_key, (0.0, 0.0, 0.0))
            err_y = -math.degrees(math.atan2(float(-bd[1]), max(0.15, float(bd[2]))))
            err_x = -math.degrees(math.atan2(float(bd[0]), max(0.15, float(bd[2]))))
            cfg[hand_key] = (hx + err_y * 0.85, hy + err_x * 0.85, hz)
        return cfg

    # =====================================================================
    # PROFILE 1: two_hand_rifle (iolan, soren, heretic_astartes, chaos_havoc)
    # =====================================================================
    if profile == "two_hand_rifle":
        # Distribute exact aim yaw across pelvis + spine + chest (locked 2H arms stay 0,0,0!)
        yaw_sign = 1.0 if aim_pz >= 0.0 else -1.0
        def combat_stance(**extra):
            base = dict(
                pelvis_rot=(2.0, 0.0, yaw_sign * 4.0),
                chest_rot=(2.5, 0.0, yaw_sign * 6.0),
                head_rot=(-2.5, 0.0, -yaw_sign * 10.0),
                tabard_rot=(4.0, 0.0, 0.0),
                cape1=(3.0, 0.0, 0.0),
                cape2=(5.0, 0.0, 0.0),
            )
            lr = extra.pop("legs_R", (-10.0, 18.0, 0.0))
            ll = extra.pop("legs_L", (8.0, 14.0, 0.0))
            tz = extra.pop("target_z", 0.0)
            base.update(extra)
            return pose(legs_R=lr, legs_L=ll, target_z=tz, **base)

        raw_aim = pose(
            legs_R=(-12.0, 20.0, 0.0), legs_L=(9.0, 15.0, 0.0),
            pelvis_rot=(1.0, 0.0, aim_pz * 0.22),
            spine_rot=(0.0, 0.0, aim_pz * 0.23),
            chest_rot=(aim_px, 0.0, aim_pz * 0.55),
            head_rot=(-aim_px * 0.75, 0.0, -aim_pz * 0.90),
            tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0),
            target_z=0.0,
        )
        cal_aim = verify_aim_override(raw_aim, "chest_rot")
        aim_cx, aim_cy, aim_cz = cal_aim["chest_rot"]

        def aim_stance(**extra):
            base = dict(cal_aim)
            base.update(extra)
            return base

        def _recoil_aim(dp_y, dc_x, dc_z=0.0):
            return aim_stance(
                pelvis_loc=(0.0, dp_y, 0.0),
                chest_rot=(aim_cx + dc_x, aim_cy, aim_cz + dc_z),
                head_rot=(-aim_cx * 0.65 - dc_x * 0.6, 0.0, -aim_pz * 0.90),
                tabard_rot=(-5.0, 0.0, 0.0),
                cape2=(9.0, 0.0, 0.0),
            )

        # Idle (48f loop)
        make_clip("Idle", {
            1:  pose(chest_rot=(1.0, 0.0, 0.0), head_rot=(-1.0, 0.0, 0.0), target_z=0.0),
            13: pose(pelvis_loc=(0.004, 0.0, 0.0), pelvis_rot=(0.0, 0.0, 1.5), chest_rot=(2.4, 0.0, -2.0), head_rot=(-1.8, 0.0, 3.0), target_z=0.0),
            25: pose(pelvis_loc=(0.0, 0.0, 0.0), chest_rot=(3.2, 0.0, -2.5), head_rot=(-2.5, 0.0, 4.0), target_z=0.0),
            37: pose(pelvis_loc=(-0.004, 0.0, 0.0), pelvis_rot=(0.0, 0.0, -1.5), chest_rot=(2.0, 0.0, -1.0), head_rot=(-1.5, 0.0, -3.0), target_z=0.0),
        }, loop_len=48)
        make_clip("Idle_Combat", {
            1:  combat_stance(),
            11: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(4.0, 0.0, yaw_sign * 7.5), head_rot=(-3.5, 0.0, -yaw_sign * 11.0)),
            21: combat_stance(chest_rot=(2.5, 0.0, yaw_sign * 6.0)),
            31: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(3.4, 0.0, yaw_sign * 5.0), head_rot=(-2.5, 0.0, -yaw_sign * 8.0)),
        }, loop_len=40)

        def walk_k(ph):
            if ph == 0:
                return pose(legs_R=(-22.0, 8.0, -6.0), legs_L=(18.0, 22.0, 12.0), pelvis_rot=(2.0, 0.0, 5.0),
                            spine_rot=(1.0, 0.0, 1.0), chest_rot=(3.0, 0.0, yaw_sign * 6.0 - 4.0), head_rot=(-3.0, 0.0, 2.0), target_z=0.0)
            if ph == 1:
                return pose(legs_R=(-3.0, 12.0, 0.0), legs_L=(-8.0, 42.0, 4.0), pelvis_rot=(1.0, 0.0, 1.0),
                            chest_rot=(2.0, 0.0, yaw_sign * 6.0), head_rot=(-2.0, 0.0, 0.0), target_z=0.0)
            if ph == 2:
                return pose(legs_R=(18.0, 22.0, 12.0), legs_L=(-22.0, 8.0, -6.0), pelvis_rot=(2.0, 0.0, -5.0),
                            spine_rot=(1.0, 0.0, -1.0), chest_rot=(3.0, 0.0, yaw_sign * 6.0 + 4.0), head_rot=(-3.0, 0.0, -2.0), target_z=0.0)
            return pose(legs_R=(-8.0, 42.0, 4.0), legs_L=(-3.0, 12.0, 0.0), pelvis_rot=(1.0, 0.0, -1.0),
                        chest_rot=(2.0, 0.0, yaw_sign * 6.0), head_rot=(-2.0, 0.0, 0.0), target_z=0.0)

        make_clip("Walk", {1: walk_k(0), 7: walk_k(1), 13: walk_k(2), 19: walk_k(3)}, loop_len=24)

        def run_k(ph):
            if ph == 0:
                return pose(legs_R=(-30.0, 14.0, -6.0), legs_L=(26.0, 28.0, 16.0), pelvis_rot=(6.0, 0.0, 7.0),
                            spine_rot=(4.0, 0.0, 0.0), chest_rot=(7.0, 0.0, yaw_sign * 8.0 - 6.0), head_rot=(-10.0, 0.0, 0.0), target_z=0.0)
            if ph == 1:
                return pose(legs_R=(-8.0, 26.0, 0.0), legs_L=(-22.0, 56.0, 6.0), pelvis_rot=(6.0, 0.0, 1.0),
                            spine_rot=(4.0, 0.0, 0.0), chest_rot=(7.0, 0.0, yaw_sign * 8.0), head_rot=(-10.0, 0.0, 0.0), target_z=0.025)
            if ph == 2:
                return pose(legs_R=(26.0, 28.0, 16.0), legs_L=(-30.0, 14.0, -6.0), pelvis_rot=(6.0, 0.0, -7.0),
                            spine_rot=(4.0, 0.0, 0.0), chest_rot=(7.0, 0.0, yaw_sign * 8.0 + 6.0), head_rot=(-10.0, 0.0, 0.0), target_z=0.0)
            return pose(legs_R=(-22.0, 56.0, 6.0), legs_L=(-8.0, 26.0, 0.0), pelvis_rot=(6.0, 0.0, -1.0),
                        spine_rot=(4.0, 0.0, 0.0), chest_rot=(7.0, 0.0, yaw_sign * 8.0), head_rot=(-10.0, 0.0, 0.0), target_z=0.025)

        make_clip("Run", {1: run_k(0), 5: run_k(1), 9: run_k(2), 13: run_k(3)}, loop_len=16)

        make_clip("Aim", {1: combat_stance(), 8: aim_stance(pelvis_loc=(0.0, 0.01, 0.0)), 14: aim_stance()})
        make_clip("Overwatch", {
            1:  aim_stance(),
            13: aim_stance(chest_rot=(aim_cx, aim_cy, aim_cz + 7.0), head_rot=(-aim_cx * 0.6, 0.0, 7.0)),
            25: aim_stance(),
            37: aim_stance(chest_rot=(aim_cx, aim_cy, aim_cz - 7.0), head_rot=(-aim_cx * 0.6, 0.0, -7.0)),
        }, loop_len=48)
        make_clip("Shoot", {
            1:  aim_stance(),
            3:  _recoil_aim(0.032, -5.0),
            4:  _recoil_aim(0.038, -6.5),
            9:  _recoil_aim(0.010, -1.8),
            18: aim_stance(),
        })
        make_clip("Reload", {
            1:  aim_stance(),
            8:  combat_stance(chest_rot=(8.0, -yaw_sign * 10.0, yaw_sign * 8.0), head_rot=(14.0, 0.0, -4.0)),
            18: combat_stance(chest_rot=(11.0, -yaw_sign * 12.0, yaw_sign * 6.0), head_rot=(15.0, 0.0, -4.0)),
            24: combat_stance(chest_rot=(6.0, -yaw_sign * 6.0, yaw_sign * 8.0), head_rot=(10.0, 0.0, 0.0)),
            36: aim_stance(),
        })
        # Rifle butt-stroke / barrel sweep melees
        make_clip("Melee", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(4.0, 0.0, -yaw_sign * 20.0),
                              chest_rot=(-4.0, 0.0, -yaw_sign * 28.0), head_rot=(2.0, 0.0, 0.0)),
            12: pose(legs_R=(-24.0, 30.0, -4.0), legs_L=(18.0, 22.0, 10.0), pelvis_loc=(0.0, -0.09, 0.0),
                     pelvis_rot=(12.0, 0.0, yaw_sign * 14.0), spine_rot=(6.0, 0.0, yaw_sign * 10.0),
                     chest_rot=(16.0, 0.0, aim_cz + yaw_sign * 12.0), head_rot=(-12.0, 0.0, 0.0), target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Melee_Alt", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_rot=(3.0, 0.0, yaw_sign * 18.0), chest_rot=(4.0, 0.0, aim_cz + yaw_sign * 18.0)),
            12: pose(legs_R=(-20.0, 26.0, -2.0), legs_L=(14.0, 20.0, 8.0), pelvis_loc=(0.0, -0.08, 0.0),
                     pelvis_rot=(10.0, 0.0, -yaw_sign * 16.0), chest_rot=(12.0, 0.0, -yaw_sign * 26.0),
                     head_rot=(-8.0, 0.0, 0.0), target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Execute", {
            1:  combat_stance(),
            8:  pose(legs_R=(6.0, 20.0, 8.0), legs_L=(10.0, 26.0, 10.0), pelvis_loc=(0.0, 0.04, 0.0),
                     pelvis_rot=(-6.0, 0.0, -yaw_sign * 14.0), chest_rot=(-14.0, 0.0, -yaw_sign * 22.0),
                     head_rot=(-6.0, 0.0, 0.0), target_z=0.075),
            15: pose(legs_R=(-32.0, 42.0, -4.0), legs_L=(22.0, 32.0, 10.0), pelvis_loc=(0.0, -0.14, 0.0),
                     pelvis_rot=(14.0, 0.0, yaw_sign * 12.0), spine_rot=(8.0, 0.0, yaw_sign * 6.0),
                     chest_rot=(20.0, 0.0, aim_cz + yaw_sign * 10.0), head_rot=(-12.0, 0.0, 0.0), target_z=0.0),
            28: combat_stance(),
        })
        make_clip("Cast", {
            1:  combat_stance(),
            10: combat_stance(chest_rot=(-9.0, 0.0, yaw_sign * 6.0), head_rot=(-14.0, 0.0, 0.0)),
            18: combat_stance(chest_rot=(-12.0, 0.0, yaw_sign * 6.0), head_rot=(-16.0, 0.0, 0.0)),
            24: combat_stance(),
        })
        make_clip("Victory", {
            1:  combat_stance(),
            12: combat_stance(chest_rot=(-8.0, 0.0, yaw_sign * 4.0), head_rot=(-12.0, 0.0, 0.0)),
            24: combat_stance(chest_rot=(-11.0, 0.0, yaw_sign * 4.0), head_rot=(-14.0, 0.0, 0.0)),
            34: combat_stance(chest_rot=(-8.0, 0.0, yaw_sign * 4.0), head_rot=(-12.0, 0.0, 0.0)),
            44: combat_stance(),
        })
        make_clip("Hit", {
            1:  combat_stance(),
            4:  combat_stance(pelvis_loc=(0.0, 0.07, 0.0), pelvis_rot=(-6.0, 3.0, -6.0),
                              chest_rot=(-11.0, 3.0, yaw_sign * 8.0), head_rot=(12.0, 0.0, -6.0)),
            9:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(-3.0, 1.5, -3.0),
                              chest_rot=(-5.0, 1.0, yaw_sign * 6.0), head_rot=(5.0, 0.0, -3.0)),
            16: combat_stance(),
        })

        def stun_k(ln):
            return pose(legs_R=(-36.0, 54.0, 4.0), legs_L=(12.0, 56.0, 10.0),
                        pelvis_rot=(14.0 + ln, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0),
                        chest_rot=(12.0 + ln, 0.0, -4.0), head_rot=(14.0 + ln, 0.0, 4.0), target_z=0.0)

        make_clip("Stun", {1: stun_k(0.0), 11: stun_k(1.8), 21: stun_k(3.0), 31: stun_k(1.2)}, loop_len=40)
        make_clip("Land", {
            1:  pose(legs_R=(-12.0, 22.0, 8.0), legs_L=(8.0, 22.0, 8.0), chest_rot=(4.0, 0.0, 0.0), target_z=0.09),
            5:  pose(legs_R=(-30.0, 52.0, -4.0), legs_L=(12.0, 54.0, 8.0), pelvis_rot=(14.0, 0.0, -4.0),
                     spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -6.0), head_rot=(-12.0, 0.0, 6.0), target_z=0.0),
            9:  pose(legs_R=(-22.0, 44.0, -2.0), legs_L=(10.0, 46.0, 6.0), pelvis_rot=(11.0, 0.0, -3.0),
                     spine_rot=(6.0, 0.0, 0.0), chest_rot=(12.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0), target_z=0.0),
            20: combat_stance(),
        })
        make_clip("Death", {
            1:  combat_stance(),
            6:  pose(legs_R=(-14.0, 26.0, 0.0), legs_L=(10.0, 26.0, 0.0), pelvis_loc=(0.0, 0.08, 0.0),
                     pelvis_rot=(-8.0, 14.0, -4.0), spine_rot=(-4.0, 0.0, 0.0), chest_rot=(-6.0, 0.0, 4.0),
                     head_rot=(-6.0, 0.0, -6.0), target_z=0.0),
            13: pose(legs_R=(-24.0, 48.0, 0.0), legs_L=(12.0, 50.0, 0.0), pelvis_loc=(-0.10, 0.14, 0.0),
                     pelvis_rot=(-10.0, 46.0, 4.0), spine_rot=(-2.0, 0.0, 0.0), chest_rot=(0.0, 0.0, 2.0),
                     head_rot=(-4.0, 0.0, -4.0), target_z=0.0),
            22: pose(legs_R=(10.0, 12.0, 0.0), legs_L=(6.0, 16.0, 0.0), pelvis_loc=(-0.22, 0.18, 0.0),
                     pelvis_rot=(-6.0, 86.0, 4.0), spine_rot=(2.0, 0.0, 0.0), chest_rot=(2.0, 0.0, 0.0),
                     head_rot=(6.0, 0.0, -6.0), target_z=0.0),
            36: pose(legs_R=(8.0, 12.0, 0.0), legs_L=(5.0, 16.0, 0.0), pelvis_loc=(-0.24, 0.20, 0.0),
                     pelvis_rot=(-6.0, 86.0, 4.0), spine_rot=(2.0, 0.0, 0.0), chest_rot=(2.0, 0.0, 0.0),
                     head_rot=(6.0, 0.0, -6.0), target_z=0.0),
        })
        make_clip("Death_Fall", {
            1:  combat_stance(),
            5:  pose(legs_R=(-24.0, 48.0, 4.0), legs_L=(10.0, 50.0, 6.0), pelvis_rot=(10.0, -14.0, 2.0),
                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(4.0, 0.0, 0.0), head_rot=(4.0, 0.0, 0.0), target_z=0.0),
            12: pose(legs_R=(-34.0, 54.0, 6.0), legs_L=(14.0, 56.0, 8.0), pelvis_loc=(0.10, -0.08, 0.0),
                     pelvis_rot=(14.0, -48.0, 2.0), spine_rot=(4.0, 0.0, 0.0), chest_rot=(4.0, 0.0, 0.0),
                     head_rot=(6.0, 0.0, 0.0), target_z=0.015),
            20: pose(legs_R=(-20.0, 40.0, 4.0), legs_L=(12.0, 40.0, 6.0), pelvis_loc=(0.20, -0.14, 0.0),
                     pelvis_rot=(12.0, -78.0, 3.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(0.0, 0.0, 0.0),
                     head_rot=(-4.0, 0.0, 4.0), target_z=0.015),
            26: pose(legs_R=(-8.0, 18.0, 0.0), legs_L=(14.0, 12.0, 0.0), pelvis_loc=(0.24, -0.18, 0.0),
                     pelvis_rot=(8.0, -86.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(0.0, 0.0, 0.0),
                     head_rot=(-6.0, 0.0, 6.0), target_z=0.0),
            34: pose(legs_R=(-8.0, 18.0, 0.0), legs_L=(14.0, 12.0, 0.0), pelvis_loc=(0.25, -0.18, 0.0),
                     pelvis_rot=(8.0, -86.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(0.0, 0.0, 0.0),
                     head_rot=(-6.0, 0.0, 6.0), target_z=0.0),
        })

    # =====================================================================
    # PROFILE 2: pistol_right_blade_left (rusk, marek)
    # =====================================================================
    elif profile == "pistol_right_blade_left":
        def combat_stance(**extra):
            base = dict(
                pelvis_rot=(2.0, 0.0, -4.0),
                spine_rot=(1.0, 0.0, -3.0),
                chest_rot=(2.0, 0.0, -4.0),
                head_rot=(-2.0, 0.0, 6.0),
                ua_R=(aim_px * 0.25, 0.0, aim_pz * 0.20),
                fa_R=(aim_px * 0.20, 0.0, aim_pz * 0.15),
                ha_R=(aim_px * 0.20, 0.0, aim_pz * 0.15),
                ua_L=(6.0, -10.0, 10.0),
                fa_L=(4.0, 0.0, 4.0),
                tabard_rot=(4.0, 0.0, 0.0),
                cape1=(3.0, 0.0, 0.0),
                cape2=(5.0, 0.0, 0.0),
            )
            lr = extra.pop("legs_R", (-10.0, 18.0, 0.0))
            ll = extra.pop("legs_L", (8.0, 14.0, 0.0))
            tz = extra.pop("target_z", 0.0)
            base.update(extra)
            return pose(legs_R=lr, legs_L=ll, target_z=tz, **base)

        raw_aim = pose(
            legs_R=(-12.0, 20.0, 0.0), legs_L=(9.0, 15.0, 0.0),
            pelvis_rot=(1.0, 0.0, -4.0), spine_rot=(1.0, 0.0, -4.0), chest_rot=(2.0, 0.0, -4.0),
            head_rot=(-2.0, 0.0, 8.0),
            ua_R=(aim_px * 0.35, 0.0, 0.0),
            fa_R=(aim_px * 0.30, 0.0, 0.0),
            ha_R=(aim_px * 0.35, 0.0, aim_pz),
            ua_L=(16.0, -14.0, 14.0), fa_L=(8.0, 0.0, 6.0),
            tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0),
            target_z=0.0,
        )
        cal_aim = verify_aim_override(raw_aim, "ha_R")
        ahx, ahy, ahz = cal_aim["ha_R"]

        def aim_stance(**extra):
            base = dict(cal_aim)
            base.update(extra)
            return base

        sal_raw = combat_stance(
            chest_rot=(-6.0, 0.0, 4.0), head_rot=(-10.0, 0.0, -4.0),
            sh_L=(-6.0, 4.0, 5.0), ua_L=(-18.0, 14.0, 8.0), fa_L=(-12.0, 8.0, 4.0), ha_L=(18.0, 6.0, 0.0),
            ua_R=(aim_px * 0.50, 0.0, -10.0), fa_R=(aim_px * 0.55, 0.0, -10.0), ha_R=(aim_px * 0.55, 0.0, -10.0),
            tabard_rot=(-6.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0),
        )
        cal_salute = tune_salute_blade(sal_raw, "ha_L") if (has_salute and not weapon_is_shield_or_short) else sal_raw

        make_clip("Idle", {
            1:  combat_stance(chest_rot=(1.0, 0.0, -2.0), head_rot=(-1.0, 0.0, 0.0)),
            13: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(2.4, 0.0, -4.0), head_rot=(-2.0, 0.0, 3.5)),
            25: combat_stance(chest_rot=(3.2, 0.0, -4.5), head_rot=(-2.5, 0.0, 4.0)),
            37: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(1.8, 0.0, -2.5), head_rot=(-1.5, 0.0, -3.0)),
        }, loop_len=48)
        make_clip("Idle_Combat", {
            1:  combat_stance(),
            11: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(4.0, 0.0, -8.0), head_rot=(-3.5, 0.0, 6.0)),
            21: combat_stance(),
            31: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(3.5, 0.0, -5.0), head_rot=(-2.5, 0.0, 3.0)),
        }, loop_len=40)

        def walk_k(ph):
            if ph == 0:
                return combat_stance(legs_R=(-22.0, 8.0, -6.0), legs_L=(18.0, 22.0, 12.0), pelvis_rot=(2.0, 0.0, 5.0),
                                     chest_rot=(3.0, 0.0, -6.0), ua_L=(10.0, -10.0, 10.0), tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0))
            if ph == 1:
                return combat_stance(legs_R=(-3.0, 12.0, 0.0), legs_L=(-8.0, 42.0, 4.0), pelvis_rot=(1.0, 0.0, 1.0),
                                     chest_rot=(2.0, 0.0, -2.0), tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0))
            if ph == 2:
                return combat_stance(legs_R=(18.0, 22.0, 12.0), legs_L=(-22.0, 8.0, -6.0), pelvis_rot=(2.0, 0.0, -5.0),
                                     chest_rot=(3.0, 0.0, 6.0), ua_L=(2.0, -10.0, 10.0), tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0))
            return combat_stance(legs_R=(-8.0, 42.0, 4.0), legs_L=(-3.0, 12.0, 0.0), pelvis_rot=(1.0, 0.0, -1.0),
                                 chest_rot=(2.0, 0.0, 2.0), tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0))

        make_clip("Walk", {1: walk_k(0), 7: walk_k(1), 13: walk_k(2), 19: walk_k(3)}, loop_len=24)

        def run_k(ph):
            if ph == 0:
                return combat_stance(legs_R=(-30.0, 14.0, -6.0), legs_L=(26.0, 28.0, 16.0), pelvis_rot=(6.0, 0.0, 7.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(6.0, 0.0, -8.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_L=(14.0, -12.0, 12.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0))
            if ph == 1:
                return combat_stance(legs_R=(-8.0, 26.0, 0.0), legs_L=(-22.0, 56.0, 6.0), pelvis_rot=(6.0, 0.0, 1.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(6.0, 0.0, 0.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_L=(8.0, -12.0, 12.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0), target_z=0.025)
            if ph == 2:
                return combat_stance(legs_R=(26.0, 28.0, 16.0), legs_L=(-30.0, 14.0, -6.0), pelvis_rot=(6.0, 0.0, -7.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(6.0, 0.0, 8.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_L=(2.0, -12.0, 12.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0))
            return combat_stance(legs_R=(-22.0, 56.0, 6.0), legs_L=(-8.0, 26.0, 0.0), pelvis_rot=(6.0, 0.0, -1.0),
                                 spine_rot=(4.0, 0.0, 0.0), chest_rot=(6.0, 0.0, 0.0), head_rot=(-10.0, 0.0, 0.0),
                                 ua_L=(8.0, -12.0, 12.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0), target_z=0.025)

        make_clip("Run", {1: run_k(0), 5: run_k(1), 9: run_k(2), 13: run_k(3)}, loop_len=16)
        make_clip("Aim", {1: combat_stance(), 8: aim_stance(pelvis_loc=(0.0, 0.01, 0.0)), 14: aim_stance()})
        make_clip("Overwatch", {
            1:  aim_stance(),
            13: aim_stance(chest_rot=(2.0, 0.0, -15.0), head_rot=(-2.0, 0.0, -5.0)),
            25: aim_stance(),
            37: aim_stance(chest_rot=(2.0, 0.0, -1.0), head_rot=(-2.0, 0.0, 9.0)),
        }, loop_len=48)
        make_clip("Shoot", {
            1:  aim_stance(),
            3:  aim_stance(pelvis_loc=(0.0, 0.030, 0.0), chest_rot=(-2.0, 0.0, -7.0), head_rot=(1.5, 0.0, 2.0),
                           ha_R=(ahx - 8.5, ahy, ahz), fa_R=(cal_aim["fa_R"][0] - 4.0, 0.0, cal_aim["fa_R"][2])),
            4:  aim_stance(pelvis_loc=(0.0, 0.036, 0.0), chest_rot=(-3.0, 0.0, -6.5), head_rot=(2.0, 0.0, 2.0),
                           ha_R=(ahx - 10.5, ahy, ahz), fa_R=(cal_aim["fa_R"][0] - 5.0, 0.0, cal_aim["fa_R"][2])),
            9:  aim_stance(pelvis_loc=(0.0, 0.010, 0.0), ha_R=(ahx - 2.0, ahy, ahz)),
            18: aim_stance(),
        })
        make_clip("Reload", {
            1:  aim_stance(),
            9:  combat_stance(chest_rot=(4.0, 0.0, -6.0), head_rot=(13.0, 0.0, 4.0),
                              ua_R=(aim_px * 0.25, -14.0, 10.0), fa_R=(aim_px * 0.25, -10.0, 12.0), ha_R=(aim_px * 0.25, 0.0, 12.0),
                              ua_L=(-8.0, -20.0, -14.0), fa_L=(-12.0, 0.0, -16.0)),
            19: combat_stance(chest_rot=(4.5, 0.0, -4.0), head_rot=(13.0, 0.0, 4.0),
                              ua_R=(aim_px * 0.25, -12.0, 8.0), fa_R=(aim_px * 0.25, -8.0, 10.0), ha_R=(aim_px * 0.25, 0.0, 10.0),
                              ua_L=(-4.0, -18.0, -10.0), fa_L=(-6.0, 0.0, -10.0)),
            36: aim_stance(),
        })
        # Left-hand blade/narthecium melees
        make_clip("Melee", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(3.0, 0.0, 14.0), spine_rot=(-1.0, 0.0, 6.0),
                              chest_rot=(-3.0, 0.0, 20.0), head_rot=(2.0, 0.0, -18.0),
                              sh_L=(-6.0, 0.0, 6.0), ua_L=(-22.0, -20.0, 18.0), fa_L=(-12.0, 0.0, 8.0), ha_L=(-6.0, -14.0, 0.0),
                              ua_R=(14.0, 8.0, -14.0), fa_R=(10.0, 0.0, -8.0)),
            12: pose(legs_R=(18.0, 22.0, 10.0), legs_L=(-24.0, 30.0, -4.0), pelvis_loc=(0.0, -0.09, 0.0),
                     pelvis_rot=(10.0, 0.0, -12.0), spine_rot=(5.0, 0.0, -6.0), chest_rot=(12.0, 0.0, -22.0), head_rot=(-10.0, 0.0, 20.0),
                     sh_L=(4.0, 0.0, -8.0), ua_L=(26.0, -14.0, -16.0), fa_L=(14.0, 0.0, -10.0), ha_L=(14.0, -10.0, -6.0),
                     ua_R=(14.0, 8.0, -14.0), fa_R=(10.0, 0.0, -8.0), tabard_rot=(18.0, 0.0, 0.0), cape2=(18.0, 0.0, 0.0), target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Melee_Alt", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_rot=(3.0, 0.0, -10.0), chest_rot=(4.0, 0.0, -18.0),
                              ua_L=(8.0, 14.0, -22.0), fa_L=(-8.0, 0.0, -16.0), ha_L=(10.0, 16.0, -10.0)),
            12: pose(legs_R=(14.0, 20.0, 8.0), legs_L=(-18.0, 26.0, -2.0), pelvis_loc=(0.0, -0.07, 0.0),
                     pelvis_rot=(8.0, 0.0, 14.0), chest_rot=(10.0, 0.0, 24.0), head_rot=(-8.0, 0.0, -20.0),
                     sh_L=(4.0, 0.0, 8.0), ua_L=(22.0, -22.0, 26.0), fa_L=(12.0, 0.0, 14.0), ha_L=(14.0, -18.0, 12.0),
                     target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Execute", {
            1:  combat_stance(),
            8:  pose(legs_R=(10.0, 26.0, 10.0), legs_L=(6.0, 20.0, 8.0), pelvis_loc=(0.0, 0.04, 0.0),
                     pelvis_rot=(-6.0, 0.0, 10.0), chest_rot=(-10.0, 0.0, 18.0), head_rot=(4.0, 0.0, -16.0),
                     sh_L=(-8.0, 0.0, 6.0), ua_L=(-28.0, -20.0, 16.0), fa_L=(-14.0, 0.0, 6.0), ha_L=(-8.0, -12.0, 0.0),
                     target_z=0.075),
            15: pose(legs_R=(22.0, 32.0, 10.0), legs_L=(-32.0, 42.0, -4.0), pelvis_loc=(0.0, -0.14, 0.0),
                     pelvis_rot=(14.0, 0.0, -12.0), spine_rot=(8.0, 0.0, -7.0), chest_rot=(16.0, 0.0, -20.0), head_rot=(-12.0, 0.0, 18.0),
                     sh_L=(6.0, 0.0, -8.0), ua_L=(30.0, -16.0, -12.0), fa_L=(16.0, 0.0, -8.0), ha_L=(16.0, -12.0, -4.0),
                     tabard_rot=(22.0, 0.0, 0.0), cape2=(20.0, 0.0, 0.0), target_z=0.0),
            28: combat_stance(),
        })
        make_clip("Cast", {1: combat_stance(), 12: cal_salute, 18: cal_salute, 24: combat_stance()})
        make_clip("Victory", {1: combat_stance(), 14: cal_salute, 28: cal_salute, 36: cal_salute, 44: combat_stance()})
        make_clip("Hit", {
            1:  combat_stance(),
            4:  combat_stance(pelvis_loc=(0.0, 0.07, 0.0), pelvis_rot=(-6.0, 3.0, -6.0),
                              chest_rot=(-10.0, 3.0, 6.0), head_rot=(10.0, 0.0, -8.0)),
            9:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(-3.0, 1.5, -3.0), chest_rot=(-4.0, 1.0, 2.0)),
            16: combat_stance(),
        })
        def stun_k(ln):
            return combat_stance(legs_R=(-42.0, 64.0, 4.0), legs_L=(14.0, 66.0, 12.0),
                                 pelvis_rot=(14.0 + ln, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0),
                                 chest_rot=(12.0 + ln, 0.0, -4.0), head_rot=(12.0 + ln, 0.0, 4.0),
                                 tabard_rot=(18.0, 0.0, 0.0), cape2=(10.0, 0.0, 0.0))
        make_clip("Stun", {1: stun_k(0.0), 11: stun_k(1.8), 21: stun_k(3.0), 31: stun_k(1.2)}, loop_len=40)
        make_clip("Land", {
            1:  combat_stance(legs_R=(-12.0, 22.0, 8.0), legs_L=(8.0, 22.0, 8.0), chest_rot=(4.0, 0.0, 0.0), target_z=0.09),
            5:  combat_stance(legs_R=(-34.0, 62.0, -4.0), legs_L=(14.0, 64.0, 8.0), pelvis_rot=(14.0, 0.0, -4.0),
                              spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -6.0), head_rot=(-12.0, 0.0, 6.0)),
            9:  combat_stance(legs_R=(-26.0, 50.0, -2.0), legs_L=(10.0, 52.0, 6.0), pelvis_rot=(11.0, 0.0, -3.0),
                              spine_rot=(6.0, 0.0, 0.0), chest_rot=(12.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0)),
            20: combat_stance(),
        })
        p2_death_end = tune_blade_flat(pose(
            legs_R=(8.0, 10.0, 0.0), legs_L=(5.0, 14.0, 0.0), pelvis_loc=(0.0, 0.33, 0.0),
            pelvis_rot=(-82.0, 0.0, 5.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(8.0, 0.0, 0.0),
            head_rot=(18.0, 0.0, -16.0),
            ua_L=(66.0, -18.0, 20.0), fa_L=(12.0, 0.0, 6.0), ha_L=(-86.0, 0.0, 0.0),
            ua_R=(62.0, 14.0, -16.0), fa_R=(12.0, 0.0, -6.0), ha_R=(18.0, 0.0, 0.0), target_z=0.0), "ha_L")
        make_clip("Death", {
            1:  combat_stance(),
            7:  pose(legs_R=(-14.0, 26.0, 0.0), legs_L=(10.0, 26.0, 0.0), pelvis_loc=(0.0, 0.08, 0.0),
                     pelvis_rot=(-10.0, 0.0, -4.0), spine_rot=(-8.0, 0.0, 0.0), chest_rot=(-14.0, 0.0, 6.0),
                     head_rot=(-14.0, 0.0, -10.0), ua_L=(28.0, -14.0, 14.0), ha_L=(-24.0, 0.0, 0.0),
                     ua_R=(28.0, 10.0, -12.0), ha_R=(10.0, 0.0, 0.0), target_z=0.0),
            16: pose(legs_R=(-12.0, 38.0, 0.0), legs_L=(8.0, 42.0, 0.0), pelvis_loc=(0.0, 0.22, 0.0),
                     pelvis_rot=(-52.0, 0.0, 2.0), spine_rot=(2.0, 0.0, 0.0), chest_rot=(4.0, 0.0, 0.0),
                     ua_L=(52.0, -18.0, 20.0), ha_L=(-60.0, 0.0, 0.0),
                     ua_R=(48.0, 12.0, -14.0), ha_R=(14.0, 0.0, 0.0), target_z=0.0),
            24: p2_death_end,
            36: p2_death_end,
        })
        p2_fall_end = tune_blade_flat(pose(
            legs_R=(-8.0, 20.0, 0.0), legs_L=(14.0, 10.0, 0.0), pelvis_loc=(0.0, -0.46, 0.0),
            pelvis_rot=(86.0, 0.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(-4.0, 0.0, 0.0),
            head_rot=(-16.0, 0.0, 14.0),
            ua_L=(-56.0, -26.0, 30.0), fa_L=(-16.0, -10.0, 12.0), ha_L=(-22.0, -18.0, 10.0),
            ua_R=(-64.0, 20.0, -28.0), fa_R=(-16.0, 10.0, -10.0), ha_R=(-14.0, 10.0, 0.0), target_z=0.0), "ha_L")
        make_clip("Death_Fall", {
            1:  combat_stance(),
            6:  pose(legs_R=(-30.0, 60.0, 6.0), legs_L=(12.0, 64.0, 10.0), pelvis_rot=(10.0, 0.0, 0.0),
                     chest_rot=(10.0, 0.0, -4.0), head_rot=(12.0, 0.0, 0.0), target_z=0.0),
            14: pose(legs_R=(-40.0, 64.0, 8.0), legs_L=(18.0, 66.0, 10.0), pelvis_loc=(0.0, -0.10, 0.0),
                     pelvis_rot=(18.0, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -4.0),
                     ua_L=(-24.0, -16.0, 20.0), ua_R=(-18.0, 16.0, -16.0), target_z=0.015),
            23: pose(legs_R=(-16.0, 36.0, 2.0), legs_L=(16.0, 30.0, 2.0), pelvis_loc=(0.0, -0.38, 0.0),
                     pelvis_rot=(68.0, 0.0, 3.0), spine_rot=(1.0, 0.0, 0.0), chest_rot=(-4.0, 0.0, 0.0),
                     head_rot=(-16.0, 0.0, 12.0),
                     ua_L=(-54.0, -24.0, 28.0), fa_L=(-14.0, -8.0, 10.0), ha_L=(-20.0, -16.0, 8.0),
                     ua_R=(-58.0, 18.0, -24.0), fa_R=(-14.0, 8.0, -8.0), ha_R=(-12.0, 8.0, 0.0), target_z=0.015),
            34: p2_fall_end,
        })

    # =====================================================================
    # PROFILE 3 & 4: pistol_left_sword_right (galen) & lord_fist_left_sword_right (fallen_lord)
    # =====================================================================
    else:
        is_lord = (profile == "lord_fist_left_sword_right")

        def combat_stance(**extra):
            if is_lord:
                base = dict(
                    pelvis_rot=(2.0, 0.0, 4.0), chest_rot=(3.0, 0.0, 6.0), head_rot=(-3.0, 0.0, -8.0),
                    ua_L=(-3.0, -2.0, 8.0), fa_L=(2.0, 0.0, 5.0),
                    ua_R=(6.0, 12.0, -12.0), fa_R=(4.0, 0.0, -6.0),
                    tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0),
                )
            else:
                # galen: bolt pistol starts upright in Left Hand, lower partway to combat alert
                base = dict(
                    pelvis_rot=(2.0, 0.0, 4.0), chest_rot=(3.0, 0.0, 6.0), head_rot=(-3.0, 0.0, -8.0),
                    ua_L=(aim_px * 0.25, 0.0, 0.0), fa_L=(aim_px * 0.20, 0.0, 0.0), ha_L=(aim_px * 0.20, 0.0, 0.0),
                    ua_R=(6.0, 12.0, -12.0), fa_R=(4.0, 0.0, -6.0),
                    tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0),
                )
            lr = extra.pop("legs_R", (-10.0, 18.0, 0.0))
            ll = extra.pop("legs_L", (8.0, 14.0, 0.0))
            tz = extra.pop("target_z", 0.0)
            base.update(extra)
            return pose(legs_R=lr, legs_L=ll, target_z=tz, **base)

        if is_lord:
            raw_aim = pose(
                legs_R=(-12.0, 20.0, 0.0), legs_L=(9.0, 15.0, 0.0),
                pelvis_rot=(2.0, 0.0, 6.0), spine_rot=(1.0, 0.0, 5.0), chest_rot=(2.0, 0.0, 8.0),
                head_rot=(-2.0, 0.0, -18.0),
                ua_L=(aim_px * 0.25, 0.0, 0.0), fa_L=(aim_px * 0.20, 0.0, 0.0), ha_L=(aim_px * 0.55, 0.0, aim_pz - 19.0),
                ua_R=(16.0, 14.0, -16.0), fa_R=(8.0, 0.0, -8.0),
                tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0), target_z=0.0,
            )
        else:
            raw_aim = pose(
                legs_R=(-12.0, 20.0, 0.0), legs_L=(9.0, 15.0, 0.0),
                pelvis_rot=(2.0, 0.0, 4.0), spine_rot=(1.0, 0.0, 2.0), chest_rot=(2.0, 0.0, 4.0),
                head_rot=(-2.0, 0.0, -6.0),
                ua_L=(aim_px * 0.35, 0.0, 0.0), fa_L=(aim_px * 0.30, 0.0, 0.0), ha_L=(aim_px * 0.35, 0.0, aim_pz - 10.0),
                ua_R=(16.0, 14.0, -16.0), fa_R=(8.0, 0.0, -8.0),
                tabard_rot=(4.0, 0.0, 0.0), cape1=(3.0, 0.0, 0.0), cape2=(5.0, 0.0, 0.0), target_z=0.0,
            )
        cal_aim = verify_aim_override(raw_aim, "ha_L")
        ahx, ahy, ahz = cal_aim["ha_L"]

        def aim_stance(**extra):
            base = dict(cal_aim)
            base.update(extra)
            return base

        sal_raw = combat_stance(
            chest_rot=(-7.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0),
            sh_R=(-7.0, -4.0, -5.0), ua_R=(-20.0, -16.0, -9.0), fa_R=(-12.0, -9.0, -4.0), ha_R=(28.0, -8.0, 0.0),
            ua_L=(16.0, -6.0, 14.0), fa_L=(12.0, 0.0, 8.0),
            tabard_rot=(-8.0, 0.0, 0.0), cape1=(-2.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0),
        )
        cal_salute = tune_salute_blade(sal_raw, "ha_R")

        make_clip("Idle", {
            1:  combat_stance(chest_rot=(1.0, 0.0, 0.0), head_rot=(-1.0, 0.0, 0.0)),
            13: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(2.2, 0.0, -1.5), head_rot=(-1.8, 0.0, 3.5)),
            25: combat_stance(chest_rot=(3.0, 0.0, -2.0), head_rot=(-2.5, 0.0, 4.0)),
            37: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(1.8, 0.0, -1.0), head_rot=(-1.5, 0.0, -3.5)),
        }, loop_len=48)
        make_clip("Idle_Combat", {
            1:  combat_stance(),
            11: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(4.2, 0.0, 7.0), head_rot=(-3.8, 0.0, -10.0), cape2=(7.0, 0.0, 0.0)),
            21: combat_stance(),
            31: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(3.6, 0.0, 5.0), head_rot=(-2.5, 0.0, -7.0), cape2=(6.0, 0.0, 0.0)),
        }, loop_len=40)

        def walk_k(ph):
            if ph == 0:
                return combat_stance(legs_R=(-22.0, 8.0, -6.0), legs_L=(18.0, 22.0, 12.0), pelvis_rot=(2.0, 0.0, 5.0),
                                     chest_rot=(3.0, 0.0, -6.0), ua_R=(4.0, 10.0, -10.0), tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0))
            if ph == 1:
                return combat_stance(legs_R=(-3.0, 12.0, 0.0), legs_L=(-8.0, 42.0, 4.0), pelvis_rot=(1.0, 0.0, 1.0),
                                     chest_rot=(2.0, 0.0, -1.0), tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0))
            if ph == 2:
                return combat_stance(legs_R=(18.0, 22.0, 12.0), legs_L=(-22.0, 8.0, -6.0), pelvis_rot=(2.0, 0.0, -5.0),
                                     chest_rot=(3.0, 0.0, 6.0), ua_R=(10.0, 10.0, -10.0), tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0))
            return combat_stance(legs_R=(-8.0, 42.0, 4.0), legs_L=(-3.0, 12.0, 0.0), pelvis_rot=(1.0, 0.0, -1.0),
                                 chest_rot=(2.0, 0.0, 1.0), tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0))

        make_clip("Walk", {1: walk_k(0), 7: walk_k(1), 13: walk_k(2), 19: walk_k(3)}, loop_len=24)

        def run_k(ph):
            if ph == 0:
                return combat_stance(legs_R=(-30.0, 14.0, -6.0), legs_L=(26.0, 28.0, 16.0), pelvis_rot=(6.0, 0.0, 7.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(5.0, 0.0, -8.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_R=(8.0, 14.0, -14.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0))
            if ph == 1:
                return combat_stance(legs_R=(-8.0, 26.0, 0.0), legs_L=(-22.0, 56.0, 6.0), pelvis_rot=(6.0, 0.0, 1.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(5.0, 0.0, 0.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_R=(10.0, 14.0, -14.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0), target_z=0.025)
            if ph == 2:
                return combat_stance(legs_R=(26.0, 28.0, 16.0), legs_L=(-30.0, 14.0, -6.0), pelvis_rot=(6.0, 0.0, -7.0),
                                     spine_rot=(4.0, 0.0, 0.0), chest_rot=(5.0, 0.0, 8.0), head_rot=(-10.0, 0.0, 0.0),
                                     ua_R=(14.0, 14.0, -14.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0))
            return combat_stance(legs_R=(-22.0, 56.0, 6.0), legs_L=(-8.0, 26.0, 0.0), pelvis_rot=(6.0, 0.0, -1.0),
                                 spine_rot=(4.0, 0.0, 0.0), chest_rot=(5.0, 0.0, 0.0), head_rot=(-10.0, 0.0, 0.0),
                                 ua_R=(10.0, 14.0, -14.0), tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0), target_z=0.025)

        make_clip("Run", {1: run_k(0), 5: run_k(1), 9: run_k(2), 13: run_k(3)}, loop_len=16)
        make_clip("Aim", {1: combat_stance(), 8: aim_stance(pelvis_loc=(0.0, 0.01, 0.0)), 14: aim_stance()})
        make_clip("Overwatch", {
            1:  aim_stance(),
            13: aim_stance(chest_rot=(2.0, 0.0, cal_aim["chest_rot"][2] + 7.0), head_rot=(-2.0, 0.0, cal_aim["head_rot"][2] - 6.0)),
            25: aim_stance(),
            37: aim_stance(chest_rot=(2.0, 0.0, cal_aim["chest_rot"][2] - 7.0), head_rot=(-2.0, 0.0, cal_aim["head_rot"][2] + 6.0)),
        }, loop_len=48)
        make_clip("Shoot", {
            1:  aim_stance(),
            3:  aim_stance(pelvis_loc=(0.0, 0.032, 0.0), chest_rot=(-2.0, 0.0, cal_aim["chest_rot"][2] - 1.5),
                           ha_L=(ahx - 8.5, ahy, ahz), fa_L=(cal_aim["fa_L"][0] - 4.0, 0.0, cal_aim["fa_L"][2]),
                           tabard_rot=(-6.0, 0.0, 0.0), cape2=(9.0, 0.0, 0.0)),
            4:  aim_stance(pelvis_loc=(0.0, 0.038, 0.0), chest_rot=(-3.0, 0.0, cal_aim["chest_rot"][2] - 2.0),
                           ha_L=(ahx - 10.5, ahy, ahz), fa_L=(cal_aim["fa_L"][0] - 5.0, 0.0, cal_aim["fa_L"][2]),
                           tabard_rot=(-7.0, 0.0, 0.0), cape2=(10.0, 0.0, 0.0)),
            9:  aim_stance(pelvis_loc=(0.0, 0.010, 0.0), ha_L=(ahx - 2.0, ahy, ahz)),
            18: aim_stance(),
        })
        make_clip("Reload", {
            1:  aim_stance(),
            9:  combat_stance(chest_rot=(4.0, 0.0, 8.0), head_rot=(12.0, 0.0, -6.0),
                              ua_L=(-6.0, 14.0, -6.0), fa_L=(-8.0, 10.0, -6.0),
                              ua_R=(-6.0, 20.0, 14.0), fa_R=(-14.0, 0.0, 18.0)),
            19: combat_stance(chest_rot=(4.5, 0.0, 5.0), head_rot=(13.0, 0.0, -5.0),
                              ua_L=(-6.0, 14.0, -6.0), fa_L=(-8.0, 10.0, -6.0),
                              ua_R=(-4.0, 18.0, 12.0), fa_R=(-8.0, 0.0, 12.0)),
            36: aim_stance(),
        })
        make_clip("Melee", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(3.0, 0.0, -14.0), spine_rot=(-1.0, 0.0, -6.0),
                              chest_rot=(-3.0, 0.0, -20.0), head_rot=(2.0, 0.0, 18.0),
                              sh_R=(-6.0, 0.0, -6.0), ua_R=(-22.0, 20.0, -18.0), fa_R=(-12.0, 0.0, -8.0), ha_R=(-6.0, 14.0, 0.0),
                              ua_L=(14.0, -8.0, 16.0), fa_L=(10.0, 0.0, 10.0)),
            12: pose(legs_R=(-24.0, 30.0, -4.0), legs_L=(18.0, 22.0, 10.0), pelvis_loc=(0.0, -0.09, 0.0),
                     pelvis_rot=(10.0, 0.0, 12.0), spine_rot=(5.0, 0.0, 6.0), chest_rot=(12.0, 0.0, 22.0), head_rot=(-10.0, 0.0, -20.0),
                     sh_R=(4.0, 0.0, 8.0), ua_R=(26.0, 14.0, 16.0), fa_R=(14.0, 0.0, 10.0), ha_R=(14.0, 10.0, 6.0),
                     ua_L=(14.0, -8.0, 16.0), fa_L=(10.0, 0.0, 10.0), tabard_rot=(18.0, 0.0, 0.0), cape2=(18.0, 0.0, 0.0), target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Melee_Alt", {
            1:  combat_stance(),
            7:  combat_stance(pelvis_rot=(3.0, 0.0, 10.0), chest_rot=(4.0, 0.0, 18.0),
                              ua_R=(8.0, -14.0, 24.0), fa_R=(-8.0, 0.0, 18.0), ha_R=(10.0, -18.0, 10.0)),
            12: pose(legs_R=(-18.0, 26.0, -2.0), legs_L=(14.0, 20.0, 8.0), pelvis_loc=(0.0, -0.07, 0.0),
                     pelvis_rot=(8.0, 0.0, -14.0), chest_rot=(10.0, 0.0, -24.0), head_rot=(-8.0, 0.0, 22.0),
                     sh_R=(4.0, 0.0, -8.0), ua_R=(22.0, 22.0, -26.0), fa_R=(12.0, 0.0, -14.0), ha_R=(14.0, 18.0, -12.0),
                     target_z=0.0),
            24: combat_stance(),
        })
        make_clip("Execute", {
            1:  combat_stance(),
            8:  pose(legs_R=(6.0, 20.0, 8.0), legs_L=(10.0, 26.0, 10.0), pelvis_loc=(0.0, 0.04, 0.0),
                     pelvis_rot=(-6.0, 0.0, -10.0), chest_rot=(-10.0, 0.0, -18.0), head_rot=(4.0, 0.0, 16.0),
                     sh_R=(-8.0, 0.0, -6.0), ua_R=(-28.0, 20.0, -16.0), fa_R=(-14.0, 0.0, -6.0), ha_R=(-8.0, 12.0, 0.0),
                     target_z=0.075),
            15: pose(legs_R=(-32.0, 42.0, -4.0), legs_L=(22.0, 32.0, 10.0), pelvis_loc=(0.0, -0.14, 0.0),
                     pelvis_rot=(14.0, 0.0, 12.0), spine_rot=(8.0, 0.0, 7.0), chest_rot=(16.0, 0.0, 20.0), head_rot=(-12.0, 0.0, -18.0),
                     sh_R=(6.0, 0.0, 8.0), ua_R=(30.0, 16.0, 12.0), fa_R=(16.0, 0.0, 8.0), ha_R=(16.0, 12.0, 4.0),
                     tabard_rot=(22.0, 0.0, 0.0), cape2=(20.0, 0.0, 0.0), target_z=0.0),
            28: combat_stance(),
        })
        make_clip("Cast", {1: combat_stance(), 12: cal_salute, 18: cal_salute, 24: combat_stance()})
        make_clip("Victory", {1: combat_stance(), 14: cal_salute, 28: cal_salute, 36: cal_salute, 44: combat_stance()})
        make_clip("Hit", {
            1:  combat_stance(),
            4:  combat_stance(pelvis_loc=(0.0, 0.07, 0.0), pelvis_rot=(-6.0, 3.0, -6.0),
                              chest_rot=(-10.0, 3.0, 8.0), head_rot=(10.0, 0.0, -10.0)),
            9:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(-3.0, 1.5, -3.0), chest_rot=(-4.0, 1.0, 4.0)),
            16: combat_stance(),
        })
        def stun_k(ln):
            return combat_stance(legs_R=(-42.0, 64.0, 4.0), legs_L=(14.0, 66.0, 12.0),
                                 pelvis_rot=(14.0 + ln, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0),
                                 chest_rot=(12.0 + ln, 0.0, -4.0), head_rot=(12.0 + ln, 0.0, 4.0),
                                 tabard_rot=(18.0, 0.0, 0.0), cape2=(10.0, 0.0, 0.0))
        make_clip("Stun", {1: stun_k(0.0), 11: stun_k(1.8), 21: stun_k(3.0), 31: stun_k(1.2)}, loop_len=40)
        make_clip("Land", {
            1:  combat_stance(legs_R=(-12.0, 22.0, 8.0), legs_L=(8.0, 22.0, 8.0), chest_rot=(4.0, 0.0, 0.0), target_z=0.09),
            5:  combat_stance(legs_R=(-34.0, 62.0, -4.0), legs_L=(14.0, 64.0, 8.0), pelvis_rot=(14.0, 0.0, -4.0),
                              spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -6.0), head_rot=(-12.0, 0.0, 6.0)),
            9:  combat_stance(legs_R=(-26.0, 50.0, -2.0), legs_L=(10.0, 52.0, 6.0), pelvis_rot=(11.0, 0.0, -3.0),
                              spine_rot=(6.0, 0.0, 0.0), chest_rot=(12.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0)),
            20: combat_stance(),
        })
        p3_death_end = tune_blade_flat(pose(
            legs_R=(8.0, 10.0, 0.0), legs_L=(5.0, 14.0, 0.0), pelvis_loc=(0.0, 0.33, 0.0),
            pelvis_rot=(-82.0, 0.0, 5.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(8.0, 0.0, 0.0),
            head_rot=(18.0, 0.0, -16.0),
            ua_L=(86.0, 18.0, 22.0), fa_L=(14.0, 0.0, 8.0), ha_L=(12.0, 0.0, 4.0),
            ua_R=(65.0, 18.0, -18.0), fa_R=(12.0, 0.0, -6.0), ha_R=(-88.0, 0.0, 0.0), target_z=0.0), "ha_R")
        make_clip("Death", {
            1:  combat_stance(),
            6:  pose(legs_R=(-14.0, 26.0, 0.0), legs_L=(10.0, 26.0, 0.0), pelvis_loc=(0.0, 0.08, 0.0),
                     pelvis_rot=(-10.0, 0.0, -4.0), spine_rot=(-8.0, 0.0, 0.0), chest_rot=(-14.0, 0.0, 6.0),
                     head_rot=(-14.0, 0.0, -10.0), ua_R=(12.0, 14.0, -14.0), ua_L=(18.0, 6.0, 14.0), target_z=0.0),
            16: pose(legs_R=(-10.0, 34.0, 0.0), legs_L=(8.0, 38.0, 0.0), pelvis_loc=(0.0, 0.22, 0.0),
                     pelvis_rot=(-54.0, 0.0, 3.0), spine_rot=(2.0, 0.0, 0.0), chest_rot=(2.0, 0.0, 0.0),
                     ua_R=(38.0, 14.0, -16.0), fa_R=(8.0, 0.0, -4.0), ha_R=(-48.0, 0.0, 0.0),
                     ua_L=(60.0, 14.0, 18.0), fa_L=(10.0, 0.0, 6.0), ha_L=(8.0, 0.0, 2.0), target_z=0.0),
            24: p3_death_end,
            36: p3_death_end,
        })
        p3_fall_end = tune_blade_flat(pose(
            legs_R=(-8.0, 20.0, 0.0), legs_L=(14.0, 10.0, 0.0), pelvis_loc=(0.0, -0.46, 0.0),
            pelvis_rot=(78.0, 0.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(-8.0, 0.0, 0.0),
            head_rot=(-20.0, 0.0, 16.0),
            ua_L=(-66.0, -20.0, 30.0), fa_L=(-16.0, -10.0, 12.0), ha_L=(-12.0, -10.0, 0.0),
            ua_R=(-52.0, 26.0, -30.0), fa_R=(-18.0, 10.0, -12.0), ha_R=(-24.0, 18.0, -10.0), target_z=0.0), "ha_R")
        make_clip("Death_Fall", {
            1:  combat_stance(),
            6:  pose(legs_R=(-30.0, 60.0, 6.0), legs_L=(12.0, 64.0, 10.0), pelvis_rot=(10.0, 0.0, 0.0),
                     chest_rot=(10.0, 0.0, -4.0), head_rot=(12.0, 0.0, 0.0), target_z=0.0),
            14: pose(legs_R=(-40.0, 64.0, 8.0), legs_L=(18.0, 66.0, 10.0), pelvis_loc=(0.0, -0.10, 0.0),
                     pelvis_rot=(18.0, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -4.0),
                     ua_R=(8.0, 18.0, -16.0), ua_L=(-12.0, -8.0, 18.0), target_z=0.015),
            22: pose(legs_R=(-18.0, 40.0, 2.0), legs_L=(16.0, 34.0, 2.0), pelvis_loc=(0.0, -0.36, 0.0),
                     pelvis_rot=(66.0, 0.0, 3.0), spine_rot=(1.0, 0.0, 0.0), chest_rot=(-4.0, 0.0, 0.0),
                     head_rot=(-14.0, 0.0, 12.0),
                     ua_L=(-56.0, -18.0, 28.0), fa_L=(-14.0, -8.0, 10.0), ha_L=(-10.0, -8.0, 0.0),
                     ua_R=(-40.0, 24.0, -28.0), fa_R=(-15.0, 8.0, -10.0), ha_R=(-20.0, 16.0, -8.0), target_z=0.015),
            34: p3_fall_end,
        })

    ad.use_nla = True
    bpy.context.scene.frame_set(1)
    names = sorted(a.name for a in bpy.data.actions)
    print(f"[ANIMATIONS V2] Authored {len(names)} clips ({profile}, {len(arm_obj.data.bones)} RIG_ bones)")
    return names


def audit_authored_clips(arm_obj, parts, profile, ranged_obj_name=None, blade_obj_name=None,
                         ranged_prefer="neg_y", blade_prefer="pos_z", check_salute=True):
    probe = RigProbe(
        arm_obj, parts,
        ranged_obj_name=ranged_obj_name,
        blade_obj_name=blade_obj_name,
        ranged_prefer=ranged_prefer,
        blade_prefer=blade_prefer,
    )
    ad = arm_obj.animation_data
    saved_mute = {tr.name: tr.mute for tr in ad.nla_tracks}
    for tr in ad.nla_tracks:
        tr.mute = True

    errors = []
    for act in sorted(bpy.data.actions, key=lambda a: a.name):
        ad.action = act
        if hasattr(ad, "action_slot") and getattr(act, "slots", None):
            try:
                ad.action_slot = act.slots[0]
            except Exception:
                pass
        f0, f1 = act.frame_range
        frames = sorted({int(round(f0 + (f1 - f0) * i / 8.0)) for i in range(9)})
        min_zs = []
        max_zs = []
        v_first = None
        v_last = None
        aim_dir = None
        end_blade_z = 0.0
        for fr in frames:
            if bpy.context.scene.frame_current == fr:
                bpy.context.scene.frame_set(fr - 1 if fr > 0 else 1)
            bpy.context.scene.frame_set(fr)
            v = probe.eval_verts()
            m = probe.metrics(v)
            min_zs.append(m["min_z"])
            max_zs.append(m["max_z"])
            if fr == int(round(f0)):
                v_first = v
                if act.name in ("Overwatch", "Shoot"):
                    aim_dir = m["ranged_dir"]
            if fr == int(round(f1)):
                v_last = v
                if act.name == "Aim":
                    aim_dir = m["ranged_dir"]
                end_blade_z = m["blade_tip_z"] if m["blade_tip_z"] is not None else 0.0

        lo, hi = min(min_zs), max(min_zs)
        final_top = max_zs[-1]
        seam_err = float(np.linalg.norm(v_last - v_first, axis=1).max()) if (act.name in CYCLE_LOOPS and v_first is not None and v_last is not None) else 0.0
        rstr = f" | aim=[{aim_dir[0]:+.2f},{aim_dir[1]:+.2f},{aim_dir[2]:+.2f}]" if aim_dir is not None else ""
        sstr = f" | seam={seam_err:.4f}m" if act.name in CYCLE_LOOPS else ""
        wstr = f" | bl_z={end_blade_z:.2f}m" if (act.name in DEATH_CLIPS and blade_obj_name) else ""
        print(f"[AUDIT] {act.name:12s} f{int(f0):2d}-{int(f1):2d} min_z=[{lo:+.3f},{hi:+.3f}] end_max_z={final_top:.2f}m{rstr}{wstr}{sstr}")

        if lo < -0.025:
            errors.append(f"{act.name}: underground min_z={lo:+.3f}m")
        if act.name in GROUNDED_LOOPS and (lo < -0.020 or hi > 0.028):
            errors.append(f"{act.name}: grounded loop min_z=[{lo:+.3f},{hi:+.3f}]")
        if act.name in DEATH_CLIPS:
            max_lim = 1.48 if profile == "lord_fist_left_sword_right" else 1.38
            if final_top >= max_lim:
                errors.append(f"{act.name}: final max_z={final_top:.2f}m >= {max_lim:.2f}m")
            if blade_obj_name and end_blade_z >= 1.15:
                errors.append(f"{act.name}: blade tip upright {end_blade_z:.2f}m")
        if aim_dir is not None and (aim_dir[1] >= -0.92 or abs(aim_dir[2]) >= 0.18):
            errors.append(f"{act.name}: ranged aim misaligned [{aim_dir[0]:+.2f},{aim_dir[1]:+.2f},{aim_dir[2]:+.2f}]")
        if check_salute and blade_obj_name and act.name in ("Cast", "Victory"):
            peak_fr = 15 if act.name == "Cast" else 28
            bpy.context.scene.frame_set(peak_fr)
            bd = probe.metrics()["blade_dir"]
            if bd is None or float(bd[2]) <= 0.85:
                errors.append(f"{act.name}: blade salute not skyward (z={0.0 if bd is None else float(bd[2]):.2f})")
            else:
                print(f"  [SALUTE OK] {act.name} f{peak_fr} blade_dir=[{bd[0]:+.2f},{bd[1]:+.2f},{bd[2]:+.2f}]")
        if act.name in CYCLE_LOOPS and seam_err >= 0.005:
            errors.append(f"{act.name}: cyclic seam delta={seam_err:.4f}m")

    ad.action = None
    for tr in ad.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    bpy.context.scene.frame_set(1)

    if errors:
        raise RuntimeError(f"ANIM AUDIT FAILED ({profile}):\n  - " + "\n  - ".join(errors))
    print(f"[ANIM AUDIT PASSED] All {len(bpy.data.actions)} clips passed ({profile}).")
