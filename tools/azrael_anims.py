"""
Dark Angels: Shadow Crusade 3D - Azrael Varro Animation Set V2 (Calibrated).

Authored on the RIG_Marine_Master skeleton (see build_master_space_marine.py).
Pose values are degrees about WORLD axes (Blender Z-up, character faces -Y):
    X rot : +X on a limb bone swings its tip toward +Y (backwards) / lowers a forward pointing tip
            +X on spine/chest/head leans FORWARD (nod), -X leans back
    Z rot : +Z yaws the character toward its LEFT (+X side)
Legs use legs(R=(thigh, knee, toe), L=(...)): thigh<0 swings forward, knee>0 flexes, toe>0 points toes down.

Rest weapon axes measured from primaris_captain.obj:
    WPN_Bolter (left hand)     : [-0.564, -0.822, +0.076] (34.5 deg inward across chest toward -X, +4.4 deg up)
    WPN_PowerSword (right hand): [+0.541, +0.186, +0.821] (33 deg inward toward +X)

Features:
    - Fast NumPy Linear-Blend-Skinning RigProbe for exact 0.000m auto-grounding on every keyframe
    - Strict periodic cyclic keyframing (no negative keyframes, exact frame[loop_len] == frame[1])
    - Automated biomechanical audit (grounding, death floor posture, rifle aim alignment, loop seam)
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
    """Thigh/knee/toe -> bone rotations with the foot kept flat (toe adds extra pitch)."""
    out = {}
    for ch, (t, k, toe) in (("R", R), ("L", L)):
        out[f"thigh_{ch}"] = (t, 0.0, 0.0)
        out[f"shin_{ch}"] = (k, 0.0, 0.0)
        out[f"foot_{ch}"] = (max(-26.0, min(26.0, -(t + k))) + toe, 0.0, 0.0)
    return out


def pose(legs_R=None, legs_L=None, target_z=0.0, **kw):
    """Build a pose dict. When target_z is numeric, RigProbe grounds min_z exactly to target_z."""
    cfg = dict(kw)
    lr = legs_R or (0.0, 0.0, 0.0)
    ll = legs_L or (0.0, 0.0, 0.0)
    cfg.update(legs(lr, ll))
    cfg["target_z"] = target_z
    return cfg


def _interp_pose(a, b, t):
    """Smooth cosine-interpolated blend between two pose dicts."""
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
    """Evaluate periodic Catmull-Rom interpolation across control poses in [1 .. loop_len)."""
    n = len(sorted_items)
    if n == 1:
        return dict(sorted_items[0][1])
    span = float(loop_len - 1)
    # Locate segment idx where f_i <= fr < f_{i+1}
    seg = 0
    for i in range(n):
        f_cur = sorted_items[i][0]
        f_nxt = sorted_items[(i + 1) % n][0] + (span if i + 1 == n else 0.0)
        fr_test = fr + (span if (fr < f_cur and i + 1 == n) else 0.0)
        if f_cur <= fr_test <= f_nxt + 1e-6:
            seg = i
            t = 0.0 if abs(f_nxt - f_cur) < 1e-6 else (fr_test - f_cur) / (f_nxt - f_cur)
            break
    else:
        t = 0.0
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


class RigProbe:
    """Fast NumPy Linear-Blend-Skinning evaluator for exact grounding & biomechanical audits."""

    def __init__(self, arm_obj, parts):
        self.arm_obj = arm_obj
        self.bone_names = [b.name for b in arm_obj.data.bones]
        self.b2i = {nm: i for i, nm in enumerate(self.bone_names)}
        self.n_bones = len(self.bone_names)
        self.rest_inv = [b.matrix_local.inverted() for b in arm_obj.data.bones]
        arm_inv = arm_obj.matrix_world.inverted()

        v_list = []
        bi_list = []
        bw_list = []
        self.sword_hilt_idx = None
        self.sword_tip_idx = None
        self.bolter_stock_idx = None
        self.bolter_muzzle_idx = None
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

            vg_to_b = {}
            for vg in obj.vertex_groups:
                if vg.name in self.b2i:
                    vg_to_b[vg.index] = self.b2i[vg.name]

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

            if obj.name == "WPN_PowerSword":
                self.sword_hilt_idx = offset + int(np.argmin(coords[:, 2]))
                self.sword_tip_idx = offset + int(np.argmax(coords[:, 2]))
            elif obj.name == "WPN_Bolter":
                self.bolter_stock_idx = offset + int(np.argmax(coords[:, 1]))
                self.bolter_muzzle_idx = offset + int(np.argmin(coords[:, 1]))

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
        b_dir = None
        if self.bolter_stock_idx is not None and self.bolter_muzzle_idx is not None:
            d = v[self.bolter_muzzle_idx] - v[self.bolter_stock_idx]
            ln = float(np.linalg.norm(d))
            if ln > 1e-6:
                b_dir = d / ln
        s_dir = None
        s_tip_z = None
        if self.sword_hilt_idx is not None and self.sword_tip_idx is not None:
            d = v[self.sword_tip_idx] - v[self.sword_hilt_idx]
            s_tip_z = float(v[self.sword_tip_idx, 2])
            ln = float(np.linalg.norm(d))
            if ln > 1e-6:
                s_dir = d / ln
        return {
            "min_z": min_z,
            "max_z": max_z,
            "bolter_dir": b_dir,
            "sword_dir": s_dir,
            "sword_tip_z": s_tip_z,
        }


def author_anims(arm_obj, profile="rifle_left_sword_right", parts=None):
    pbs = arm_obj.pose.bones
    bone_names = {pb.name for pb in pbs}
    probe = RigProbe(arm_obj, parts) if parts else None
    ad = arm_obj.animation_data_create()
    ad.use_nla = False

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
        if probe is not None and target_z is not None:
            verts = probe.eval_verts()
            min_z = float(verts[:, 2].min())
            px, py, pz = cfg.get("pelvis_loc", (0.0, 0.0, 0.0))
            bmm._set_world_pose_loc(pbs["RIG_Pelvis"], Vector((px, py, pz + (float(target_z) - min_z))))
            bpy.context.view_layer.update()

    def make_clip(name, keys, loop_len=None):
        """Strictly keyframe within [1 .. loop_len]; cyclic clips sample periodic Catmull-Rom every 2 frames."""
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
                    # Exact seam equality with frame 1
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
            for f, cfg in sorted_items:
                apply_pose(cfg)
                for pb in pbs:
                    pb.keyframe_insert(data_path="location", frame=f)
                    pb.keyframe_insert(data_path="rotation_euler", frame=f)
            act.use_frame_range = True
            act.frame_start = sorted_items[0][0]
            act.frame_end = sorted_items[-1][0]

        tr = arm_obj.animation_data.nla_tracks.new()
        tr.name, tr.mute = name, False
        tr.strips.new(name, 1, act).name = name
        arm_obj.animation_data.action = None

    # ------------------------------------------------------------------ shared calibrated stances
    # Combat stance: bladed slightly left (+Z) so Bolter turns partway downrange & sword stays clear
    def combat_stance(**extra):
        base = dict(
            pelvis_rot=(2.0, 0.0, 4.0),
            chest_rot=(3.0, 0.0, 6.0),
            head_rot=(-3.0, 0.0, -9.0),
            ua_L=(-3.0, -2.0, 10.0),
            fa_L=(3.0, 0.0, 6.0),
            ua_R=(6.0, 12.0, -12.0),
            fa_R=(4.0, 0.0, -6.0),
            tabard_rot=(4.0, 0.0, 0.0),
            cape1=(3.0, 0.0, 0.0),
            cape2=(5.0, 0.0, 0.0),
        )
        base.update(extra)
        return pose(legs_R=(-10.0, 18.0, 0.0), legs_L=(8.0, 14.0, 0.0), target_z=0.0, **base)

    # Aim stance: cumulative +Z yaw ~ +40 deg brings rest Bolter [-0.564, -0.822, +0.076] straight downrange -Y
    # and level (abs(z) < 0.10), while sword clears right-rear away from muzzle blast.
    def aim_stance(**extra):
        base = dict(
            pelvis_rot=(2.0, 0.0, 8.0),
            spine_rot=(1.0, 0.0, 5.0),
            chest_rot=(2.0, 0.0, 13.0),
            head_rot=(-2.0, 0.0, -22.0),
            ua_L=(-4.0, -3.0, 8.0),
            fa_L=(2.0, 0.0, 4.0),
            ha_L=(0.0, 0.0, 2.0),
            ua_R=(16.0, 14.0, -16.0),
            fa_R=(8.0, 0.0, -8.0),
            tabard_rot=(4.0, 0.0, 0.0),
            cape1=(3.0, 0.0, 0.0),
            cape2=(5.0, 0.0, 0.0),
        )
        base.update(extra)
        return pose(legs_R=(-12.0, 20.0, 0.0), legs_L=(9.0, 15.0, 0.0), target_z=0.0, **base)

    # ------------------------------------------------------------------ Idle (1..48, 2.0 s loop)
    make_clip("Idle", {
        1:  pose(chest_rot=(1.0, 0.0, 0.0), head_rot=(-1.0, 0.0, 0.0), ua_R=(1.0, 2.0, -2.0), cape1=(1.5, 0.0, 0.0), cape2=(2.5, 0.0, 0.0), target_z=0.0),
        13: pose(pelvis_loc=(0.004, 0.0, 0.0), pelvis_rot=(0.0, 0.0, 1.0), chest_rot=(2.2, 0.0, -1.5), head_rot=(-1.8, 0.0, 3.5),
                 ua_R=(2.0, 3.0, -2.0), ua_L=(0.0, 0.0, 1.0), tabard_rot=(2.0, 0.0, 0.0), cape1=(2.5, 0.0, 0.0), cape2=(4.5, 0.0, 0.0), target_z=0.0),
        25: pose(pelvis_loc=(0.0, 0.0, 0.0), pelvis_rot=(0.0, 0.0, 0.0), chest_rot=(3.0, 0.0, -2.0), head_rot=(-2.5, 0.0, 4.0),
                 ua_R=(2.5, 3.0, -1.0), ua_L=(-1.0, 0.0, 1.0), tabard_rot=(3.5, 0.0, 0.0), cape1=(3.5, 0.0, 0.0), cape2=(6.0, 0.0, 0.0), target_z=0.0),
        37: pose(pelvis_loc=(-0.004, 0.0, 0.0), pelvis_rot=(0.0, 0.0, -1.0), chest_rot=(1.8, 0.0, -1.0), head_rot=(-1.5, 0.0, -3.5),
                 ua_R=(1.5, 2.0, -2.0), ua_L=(0.0, 0.0, 0.0), tabard_rot=(2.0, 0.0, 0.0), cape1=(2.0, 0.0, 0.0), cape2=(3.5, 0.0, 0.0), target_z=0.0),
    }, loop_len=48)

    # ------------------------------------------------------------------ Idle_Combat (1..40, 1.67 s loop)
    make_clip("Idle_Combat", {
        1:  combat_stance(pelvis_loc=(0.0, 0.0, 0.0)),
        11: combat_stance(pelvis_loc=(0.004, 0.0, 0.0), chest_rot=(4.2, 0.0, 7.0), head_rot=(-3.8, 0.0, -11.0), cape2=(7.0, 0.0, 0.0)),
        21: combat_stance(pelvis_loc=(0.0, 0.0, 0.0), chest_rot=(3.0, 0.0, 6.0), head_rot=(-3.0, 0.0, -8.0)),
        31: combat_stance(pelvis_loc=(-0.004, 0.0, 0.0), chest_rot=(3.6, 0.0, 5.0), head_rot=(-2.5, 0.0, -7.0), cape2=(6.0, 0.0, 0.0)),
    }, loop_len=40)

    # ------------------------------------------------------------------ Walk (1..24, 1.0 s loop)
    def walk_key(phase):
        if phase == 0:  # R contact
            return pose(legs_R=(-22.0, 8.0, -6.0), legs_L=(18.0, 22.0, 12.0), pelvis_rot=(2.0, 0.0, 5.0),
                        spine_rot=(1.0, 0.0, -2.0), chest_rot=(3.0, 0.0, -6.0), head_rot=(-3.0, 0.0, 3.0),
                        ua_R=(4.0, 10.0, -10.0), fa_R=(3.0, 0.0, -5.0), ua_L=(4.0, -2.0, 9.0), fa_L=(3.0, 0.0, 5.0),
                        tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0), target_z=0.0)
        if phase == 1:  # R passing
            return pose(legs_R=(-3.0, 12.0, 0.0), legs_L=(-8.0, 42.0, 4.0), pelvis_rot=(1.0, 0.0, 1.0),
                        chest_rot=(2.0, 0.0, -1.0), head_rot=(-2.0, 0.0, 0.0),
                        ua_R=(6.0, 10.0, -10.0), fa_R=(3.0, 0.0, -5.0), ua_L=(0.0, -2.0, 9.0), fa_L=(2.0, 0.0, 5.0),
                        tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0), target_z=0.0)
        if phase == 2:  # L contact
            return pose(legs_R=(18.0, 22.0, 12.0), legs_L=(-22.0, 8.0, -6.0), pelvis_rot=(2.0, 0.0, -5.0),
                        spine_rot=(1.0, 0.0, 2.0), chest_rot=(3.0, 0.0, 6.0), head_rot=(-3.0, 0.0, -3.0),
                        ua_R=(10.0, 10.0, -10.0), fa_R=(4.0, 0.0, -5.0), ua_L=(-4.0, -2.0, 9.0), fa_L=(2.0, 0.0, 5.0),
                        tabard_rot=(10.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(11.0, 0.0, 0.0), target_z=0.0)
        return pose(legs_R=(-8.0, 42.0, 4.0), legs_L=(-3.0, 12.0, 0.0), pelvis_rot=(1.0, 0.0, -1.0),
                    chest_rot=(2.0, 0.0, 1.0), head_rot=(-2.0, 0.0, 0.0),
                    ua_R=(6.0, 10.0, -10.0), fa_R=(3.0, 0.0, -5.0), ua_L=(0.0, -2.0, 9.0), fa_L=(2.0, 0.0, 5.0),
                    tabard_rot=(5.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0), target_z=0.0)

    make_clip("Walk", {1: walk_key(0), 7: walk_key(1), 13: walk_key(2), 19: walk_key(3)}, loop_len=24)

    # ------------------------------------------------------------------ Run (1..16, 0.67 s loop)
    def run_key(phase):
        lean = dict(spine_rot=(4.0, 0.0, 0.0), chest_rot=(5.0, 0.0, 0.0), head_rot=(-10.0, 0.0, 0.0))
        cloth = dict(tabard_rot=(22.0, 0.0, 0.0), cape1=(12.0, 0.0, 0.0), cape2=(22.0, 0.0, 0.0))
        if phase == 0:
            return pose(legs_R=(-30.0, 14.0, -6.0), legs_L=(26.0, 28.0, 16.0), pelvis_rot=(6.0, 0.0, 7.0),
                        ua_R=(8.0, 14.0, -14.0), fa_R=(4.0, 0.0, -6.0), ua_L=(6.0, -3.0, 10.0), fa_L=(4.0, 0.0, 6.0),
                        target_z=0.0, **dict(lean, **dict(cloth, chest_rot=(5.0, 0.0, -8.0))))
        if phase == 1:
            return pose(legs_R=(-8.0, 26.0, 0.0), legs_L=(-22.0, 56.0, 6.0), pelvis_rot=(6.0, 0.0, 1.0),
                        ua_R=(10.0, 14.0, -14.0), fa_R=(5.0, 0.0, -6.0), ua_L=(-2.0, -3.0, 10.0), fa_L=(2.0, 0.0, 6.0),
                        target_z=0.025, **dict(lean, **cloth))
        if phase == 2:
            return pose(legs_R=(26.0, 28.0, 16.0), legs_L=(-30.0, 14.0, -6.0), pelvis_rot=(6.0, 0.0, -7.0),
                        ua_R=(14.0, 14.0, -14.0), fa_R=(6.0, 0.0, -6.0), ua_L=(-6.0, -3.0, 10.0), fa_L=(2.0, 0.0, 6.0),
                        target_z=0.0, **dict(lean, **dict(cloth, chest_rot=(5.0, 0.0, 8.0))))
        return pose(legs_R=(-22.0, 56.0, 6.0), legs_L=(-8.0, 26.0, 0.0), pelvis_rot=(6.0, 0.0, -1.0),
                    ua_R=(10.0, 14.0, -14.0), fa_R=(5.0, 0.0, -6.0), ua_L=(-2.0, -3.0, 10.0), fa_L=(2.0, 0.0, 6.0),
                    target_z=0.025, **dict(lean, **cloth))

    make_clip("Run", {1: run_key(0), 5: run_key(1), 9: run_key(2), 13: run_key(3)}, loop_len=16)

    # ------------------------------------------------------------------ Aim (1..14, raise & hold)
    make_clip("Aim", {
        1:  combat_stance(),
        8:  aim_stance(pelvis_loc=(0.0, 0.01, 0.0)),
        14: aim_stance(),
    })

    # ------------------------------------------------------------------ Overwatch (1..48, 2.0 s loop)
    make_clip("Overwatch", {
        1:  aim_stance(),
        13: aim_stance(chest_rot=(2.0, 0.0, 20.0), head_rot=(-2.0, 0.0, -28.0), ua_L=(-4.0, -3.0, 10.0)),
        25: aim_stance(chest_rot=(2.0, 0.0, 13.0), head_rot=(-2.0, 0.0, -22.0), cape2=(6.0, 0.0, 0.0)),
        37: aim_stance(chest_rot=(2.0, 0.0, 6.0), head_rot=(-2.0, 0.0, -14.0), ua_L=(-4.0, -3.0, 10.0)),
    }, loop_len=48)

    # ------------------------------------------------------------------ Shoot (1..18, recoil @ f3-f4)
    make_clip("Shoot", {
        1:  aim_stance(),
        3:  aim_stance(pelvis_loc=(0.0, 0.032, 0.0), chest_rot=(-2.0, 0.0, 11.5), head_rot=(1.5, 0.0, -20.5),
                       ua_L=(-9.5, -4.0, 8.0), fa_L=(-1.0, 0.0, 4.0), ha_L=(-2.0, 0.0, 2.0),
                       tabard_rot=(-6.0, 0.0, 0.0), cape2=(9.0, 0.0, 0.0)),
        4:  aim_stance(pelvis_loc=(0.0, 0.038, 0.0), chest_rot=(-3.0, 0.0, 11.0), head_rot=(2.0, 0.0, -20.0),
                       ua_L=(-11.0, -4.0, 8.0), fa_L=(-2.0, 0.0, 4.0), ha_L=(-3.0, 0.0, 2.0),
                       tabard_rot=(-7.0, 0.0, 0.0), cape2=(10.0, 0.0, 0.0)),
        9:  aim_stance(pelvis_loc=(0.0, 0.010, 0.0), ua_L=(-5.5, -3.0, 8.0), fa_L=(1.0, 0.0, 4.0), ha_L=(0.0, 0.0, 2.0)),
        18: aim_stance(),
    })

    # ------------------------------------------------------------------ Reload (1..36, cant rifle + rack bolt)
    make_clip("Reload", {
        1:  aim_stance(),
        8:  combat_stance(chest_rot=(4.0, 0.0, 8.0), head_rot=(12.0, 0.0, -6.0),
                          ua_L=(-8.0, 18.0, -6.0), fa_L=(-10.0, 14.0, -6.0), ha_L=(-4.0, 10.0, -4.0),
                          ua_R=(-6.0, 22.0, 14.0), fa_R=(-14.0, 0.0, 18.0), ha_R=(-6.0, 10.0, 6.0)),
        16: combat_stance(chest_rot=(4.5, 0.0, 5.0), head_rot=(13.0, 0.0, -5.0),
                          ua_L=(-8.0, 18.0, -6.0), fa_L=(-10.0, 14.0, -6.0), ha_L=(-4.0, 10.0, -4.0),
                          ua_R=(-4.0, 22.0, 12.0), fa_R=(-8.0, 0.0, 12.0), ha_R=(-4.0, 10.0, 4.0)),
        20: combat_stance(chest_rot=(4.0, 0.0, 4.0), head_rot=(12.0, 0.0, -4.0),
                          ua_L=(-8.0, 18.0, -6.0), fa_L=(-10.0, 14.0, -6.0), ha_L=(-4.0, 10.0, -4.0),
                          ua_R=(2.0, 20.0, 10.0), fa_R=(-4.0, 0.0, 8.0), ha_R=(0.0, 8.0, 2.0)),
        28: aim_stance(ua_L=(-5.0, 0.0, 4.0)),
        36: aim_stance(),
    })

    # ------------------------------------------------------------------ Melee (1..24, diagonal high-to-low cleave)
    make_clip("Melee", {
        1:  combat_stance(),
        7:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(3.0, 0.0, -14.0), spine_rot=(-1.0, 0.0, -6.0),
                          chest_rot=(-3.0, 0.0, -20.0), head_rot=(2.0, 0.0, 18.0),
                          sh_R=(-6.0, 0.0, -6.0), ua_R=(-22.0, 20.0, -18.0), fa_R=(-12.0, 0.0, -8.0), ha_R=(-6.0, 14.0, 0.0),
                          ua_L=(14.0, -8.0, 18.0), fa_L=(10.0, 0.0, 10.0), cape2=(-6.0, 0.0, 0.0)),
        11: pose(legs_R=(-24.0, 30.0, -4.0), legs_L=(18.0, 22.0, 10.0), pelvis_loc=(0.0, -0.09, 0.0),
                 pelvis_rot=(10.0, 0.0, 12.0), spine_rot=(5.0, 0.0, 6.0), chest_rot=(12.0, 0.0, 22.0), head_rot=(-10.0, 0.0, -20.0),
                 sh_R=(4.0, 0.0, 8.0), ua_R=(26.0, 14.0, 16.0), fa_R=(14.0, 0.0, 10.0), ha_R=(14.0, 10.0, 6.0),
                 ua_L=(14.0, -8.0, 18.0), fa_L=(10.0, 0.0, 10.0), tabard_rot=(18.0, 0.0, 0.0), cape2=(18.0, 0.0, 0.0), target_z=0.0),
        14: pose(legs_R=(-26.0, 32.0, -4.0), legs_L=(18.0, 24.0, 10.0), pelvis_loc=(0.0, -0.11, 0.0),
                 pelvis_rot=(11.0, 0.0, 14.0), spine_rot=(6.0, 0.0, 7.0), chest_rot=(13.0, 0.0, 24.0), head_rot=(-11.0, 0.0, -22.0),
                 sh_R=(4.0, 0.0, 8.0), ua_R=(28.0, 14.0, 18.0), fa_R=(15.0, 0.0, 10.0), ha_R=(15.0, 10.0, 6.0),
                 ua_L=(14.0, -8.0, 18.0), fa_L=(10.0, 0.0, 10.0), tabard_rot=(20.0, 0.0, 0.0), cape2=(14.0, 0.0, 0.0), target_z=0.0),
        24: combat_stance(),
    })

    # ------------------------------------------------------------------ Melee_Alt (1..24, horizontal backhand sweep)
    make_clip("Melee_Alt", {
        1:  combat_stance(),
        7:  combat_stance(pelvis_loc=(0.0, 0.02, 0.0), pelvis_rot=(3.0, 0.0, 10.0), spine_rot=(2.0, 0.0, 6.0),
                          chest_rot=(4.0, 0.0, 18.0), head_rot=(-2.0, 0.0, -16.0),
                          ua_R=(8.0, -14.0, 24.0), fa_R=(-8.0, 0.0, 18.0), ha_R=(10.0, -18.0, 10.0),
                          ua_L=(20.0, -10.0, 22.0), fa_L=(14.0, 0.0, 12.0)),
        11: pose(legs_R=(-18.0, 26.0, -2.0), legs_L=(14.0, 20.0, 8.0), pelvis_loc=(0.0, -0.07, 0.0),
                 pelvis_rot=(8.0, 0.0, -14.0), spine_rot=(4.0, 0.0, -8.0), chest_rot=(10.0, 0.0, -24.0), head_rot=(-8.0, 0.0, 22.0),
                 sh_R=(4.0, 0.0, -8.0), ua_R=(20.0, 22.0, -26.0), fa_R=(12.0, 0.0, -14.0), ha_R=(14.0, 18.0, -12.0),
                 ua_L=(18.0, -8.0, 20.0), fa_L=(12.0, 0.0, 10.0), cape2=(15.0, 0.0, 0.0), target_z=0.0),
        14: pose(legs_R=(-20.0, 28.0, -2.0), legs_L=(14.0, 22.0, 8.0), pelvis_loc=(0.0, -0.08, 0.0),
                 pelvis_rot=(8.0, 0.0, -16.0), spine_rot=(4.0, 0.0, -9.0), chest_rot=(11.0, 0.0, -26.0), head_rot=(-9.0, 0.0, 24.0),
                 sh_R=(4.0, 0.0, -8.0), ua_R=(22.0, 22.0, -28.0), fa_R=(13.0, 0.0, -15.0), ha_R=(15.0, 18.0, -12.0),
                 ua_L=(18.0, -8.0, 20.0), fa_L=(12.0, 0.0, 10.0), cape2=(12.0, 0.0, 0.0), target_z=0.0),
        24: combat_stance(),
    })

    # ------------------------------------------------------------------ Execute (1..28, leap + overhead cleave)
    make_clip("Execute", {
        1:  combat_stance(),
        8:  pose(legs_R=(6.0, 20.0, 8.0), legs_L=(10.0, 26.0, 10.0), pelvis_loc=(0.0, 0.04, 0.0),
                 pelvis_rot=(-6.0, 0.0, -10.0), chest_rot=(-10.0, 0.0, -18.0), head_rot=(4.0, 0.0, 16.0),
                 sh_R=(-8.0, 0.0, -6.0), ua_R=(-28.0, 20.0, -16.0), fa_R=(-14.0, 0.0, -6.0), ha_R=(-8.0, 12.0, 0.0),
                 ua_L=(16.0, -8.0, 18.0), fa_L=(10.0, 0.0, 8.0), tabard_rot=(-10.0, 0.0, 0.0), cape2=(-8.0, 0.0, 0.0),
                 target_z=0.075),
        14: pose(legs_R=(-32.0, 42.0, -4.0), legs_L=(22.0, 32.0, 10.0), pelvis_loc=(0.0, -0.14, 0.0),
                 pelvis_rot=(14.0, 0.0, 12.0), spine_rot=(8.0, 0.0, 7.0), chest_rot=(16.0, 0.0, 20.0), head_rot=(-12.0, 0.0, -18.0),
                 sh_R=(6.0, 0.0, 8.0), ua_R=(30.0, 16.0, 12.0), fa_R=(16.0, 0.0, 8.0), ha_R=(16.0, 12.0, 4.0),
                 ua_L=(14.0, -8.0, 18.0), fa_L=(10.0, 0.0, 8.0), tabard_rot=(22.0, 0.0, 0.0), cape2=(20.0, 0.0, 0.0),
                 target_z=0.0),
        18: pose(legs_R=(-34.0, 44.0, -4.0), legs_L=(22.0, 34.0, 10.0), pelvis_loc=(0.0, -0.16, 0.0),
                 pelvis_rot=(15.0, 0.0, 13.0), spine_rot=(8.0, 0.0, 7.0), chest_rot=(17.0, 0.0, 21.0), head_rot=(-13.0, 0.0, -19.0),
                 sh_R=(6.0, 0.0, 8.0), ua_R=(32.0, 16.0, 14.0), fa_R=(16.0, 0.0, 8.0), ha_R=(16.0, 12.0, 4.0),
                 ua_L=(14.0, -8.0, 18.0), fa_L=(10.0, 0.0, 8.0), tabard_rot=(24.0, 0.0, 0.0), cape2=(16.0, 0.0, 0.0),
                 target_z=0.0),
        28: combat_stance(),
    })

    # ------------------------------------------------------------------ Cast (1..24, Lion's Litany skyward salute)
    make_clip("Cast", {
        1:  combat_stance(),
        10: combat_stance(chest_rot=(-6.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0),
                          sh_R=(-7.0, -4.0, -5.0), ua_R=(-20.0, -16.0, -9.0), fa_R=(-12.0, -9.0, -4.0), ha_R=(46.0, -10.0, 0.0),
                          ua_L=(16.0, -6.0, 16.0), fa_L=(12.0, 0.0, 8.0), tabard_rot=(-8.0, 0.0, 0.0), cape1=(-2.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0)),
        16: combat_stance(chest_rot=(-8.0, 0.0, -4.0), head_rot=(-12.0, 0.0, 4.0),
                          sh_R=(-8.0, -4.0, -6.0), ua_R=(-22.0, -18.0, -10.0), fa_R=(-14.0, -10.0, -4.0), ha_R=(52.0, -10.0, 0.0),
                          ua_L=(16.0, -6.0, 16.0), fa_L=(12.0, 0.0, 8.0), tabard_rot=(-10.0, 0.0, 0.0), cape2=(-12.0, 0.0, 0.0)),
        24: combat_stance(),
    })

    # ------------------------------------------------------------------ Victory (1..44, heroic skyward sword salute)
    make_clip("Victory", {
        1:  combat_stance(),
        12: combat_stance(chest_rot=(-5.0, 0.0, -3.0), head_rot=(-10.0, 0.0, 2.0),
                          sh_R=(-7.0, -4.0, -5.0), ua_R=(-20.0, -16.0, -9.0), fa_R=(-12.0, -9.0, -4.0), ha_R=(46.0, -10.0, 0.0),
                          ua_L=(16.0, -6.0, 16.0), fa_L=(12.0, 0.0, 8.0), tabard_rot=(-5.0, 0.0, 0.0), cape2=(-6.0, 0.0, 0.0)),
        24: combat_stance(chest_rot=(-7.0, 0.0, -4.0), head_rot=(-12.0, 0.0, 3.0),
                          sh_R=(-8.0, -4.0, -6.0), ua_R=(-23.0, -18.0, -10.0), fa_R=(-14.0, -10.0, -4.0), ha_R=(52.0, -10.0, 0.0),
                          ua_L=(16.0, -6.0, 16.0), fa_L=(12.0, 0.0, 8.0), tabard_rot=(-7.0, 0.0, 0.0), cape2=(-8.0, 0.0, 0.0)),
        34: combat_stance(chest_rot=(-5.0, 0.0, -3.0), head_rot=(-10.0, 0.0, 2.0),
                          sh_R=(-7.0, -4.0, -5.0), ua_R=(-20.0, -16.0, -9.0), fa_R=(-12.0, -9.0, -4.0), ha_R=(46.0, -10.0, 0.0),
                          ua_L=(16.0, -6.0, 16.0), fa_L=(12.0, 0.0, 8.0)),
        44: combat_stance(),
    })

    # ------------------------------------------------------------------ Hit (1..16, braced flinch)
    make_clip("Hit", {
        1:  combat_stance(),
        4:  combat_stance(pelvis_loc=(0.0, 0.07, 0.0), pelvis_rot=(-6.0, 3.0, -6.0), spine_rot=(-4.0, 0.0, 0.0),
                          chest_rot=(-10.0, 3.0, 8.0), head_rot=(10.0, 0.0, -10.0),
                          ua_R=(14.0, 8.0, -8.0), ua_L=(10.0, 0.0, 8.0), tabard_rot=(-12.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0)),
        9:  combat_stance(pelvis_loc=(0.0, 0.03, 0.0), pelvis_rot=(-3.0, 1.5, -3.0), chest_rot=(-4.0, 1.0, 4.0), head_rot=(4.0, 0.0, -5.0)),
        16: combat_stance(),
    })

    # ------------------------------------------------------------------ Stun (1..40, 1.67 s loop, grounded kneel)
    def stun_key(lean):
        return pose(
            legs_R=(-48.0, 86.0, 4.0),
            legs_L=(18.0, 88.0, 16.0),
            pelvis_rot=(14.0 + lean, 0.0, 0.0),
            spine_rot=(8.0, 0.0, 0.0),
            chest_rot=(12.0 + lean, 0.0, -4.0),
            head_rot=(12.0 + lean, 0.0, 4.0),
            ua_R=(14.0, 14.0, -12.0),
            fa_R=(6.0, 0.0, -6.0),
            ua_L=(8.0, 0.0, 10.0),
            fa_L=(4.0, 0.0, 6.0),
            tabard_rot=(18.0, 0.0, 0.0),
            cape2=(10.0, 0.0, 0.0),
            target_z=0.0,
        )

    make_clip("Stun", {1: stun_key(0.0), 11: stun_key(1.8), 21: stun_key(3.0), 31: stun_key(1.2)}, loop_len=40)

    # ------------------------------------------------------------------ Land (1..20, drop pod touchdown)
    make_clip("Land", {
        1:  pose(legs_R=(-12.0, 22.0, 8.0), legs_L=(8.0, 22.0, 8.0),
                 chest_rot=(4.0, 0.0, 0.0), ua_R=(12.0, 16.0, -16.0), ua_L=(10.0, -6.0, 16.0),
                 cape1=(8.0, 0.0, 0.0), cape2=(14.0, 0.0, 0.0), target_z=0.09),
        5:  pose(legs_R=(-38.0, 70.0, -4.0), legs_L=(16.0, 72.0, 10.0), pelvis_rot=(14.0, 0.0, -4.0),
                 spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -6.0), head_rot=(-12.0, 0.0, 6.0),
                 ua_R=(12.0, 14.0, -14.0), fa_R=(6.0, 0.0, -6.0), ua_L=(8.0, -4.0, 12.0), fa_L=(4.0, 0.0, 6.0),
                 tabard_rot=(-10.0, 0.0, 0.0), cape1=(-6.0, 0.0, 0.0), cape2=(-14.0, 0.0, 0.0), target_z=0.0),
        9:  pose(legs_R=(-30.0, 58.0, -2.0), legs_L=(12.0, 60.0, 8.0), pelvis_rot=(11.0, 0.0, -3.0),
                 spine_rot=(6.0, 0.0, 0.0), chest_rot=(12.0, 0.0, -4.0), head_rot=(-10.0, 0.0, 4.0),
                 ua_R=(10.0, 12.0, -12.0), ua_L=(6.0, -3.0, 10.0), tabard_rot=(2.0, 0.0, 0.0), cape2=(4.0, 0.0, 0.0), target_z=0.0),
        20: combat_stance(),
    })

    # ------------------------------------------------------------------ Death (1..36, supine fall, weapons flat on floor)
    make_clip("Death", {
        1:  combat_stance(),
        6:  pose(legs_R=(-14.0, 26.0, 0.0), legs_L=(10.0, 26.0, 0.0), pelvis_loc=(0.0, 0.08, 0.0),
                 pelvis_rot=(-10.0, 0.0, -4.0), spine_rot=(-8.0, 0.0, 0.0), chest_rot=(-14.0, 0.0, 6.0),
                 head_rot=(-14.0, 0.0, -10.0), ua_R=(12.0, 14.0, -14.0), ua_L=(18.0, 6.0, 14.0),
                 tabard_rot=(-10.0, 0.0, 0.0), target_z=0.0),
        13: pose(legs_R=(-26.0, 56.0, 0.0), legs_L=(12.0, 62.0, 0.0), pelvis_loc=(0.0, 0.16, 0.0),
                 pelvis_rot=(-32.0, 0.0, 0.0), spine_rot=(-4.0, 0.0, 0.0), chest_rot=(-8.0, 0.0, 0.0),
                 head_rot=(-4.0, 0.0, -12.0), ua_R=(12.0, 20.0, -18.0), ua_L=(38.0, 12.0, 20.0),
                 tabard_rot=(-8.0, 0.0, 0.0), target_z=0.0),
        17: pose(legs_R=(-8.0, 32.0, 0.0), legs_L=(8.0, 36.0, 0.0), pelvis_loc=(0.0, 0.24, 0.0),
                 pelvis_rot=(-56.0, 0.0, 3.0), spine_rot=(2.0, 0.0, 0.0), chest_rot=(2.0, 0.0, 0.0),
                 head_rot=(10.0, 0.0, -14.0),
                 ua_R=(38.0, 14.0, -16.0), fa_R=(8.0, 0.0, -4.0), ha_R=(-45.0, 0.0, 0.0),
                 ua_L=(60.0, 14.0, 18.0), fa_L=(10.0, 0.0, 6.0), ha_L=(6.0, 0.0, 2.0),
                 tabard_rot=(-6.0, 0.0, 0.0), cape1=(-6.0, 0.0, 0.0), cape2=(-8.0, 0.0, 0.0), target_z=0.0),
        22: pose(legs_R=(10.0, 10.0, 0.0), legs_L=(6.0, 12.0, 0.0), pelvis_loc=(0.0, 0.30, 0.0),
                 pelvis_rot=(-78.0, 0.0, 5.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(8.0, 0.0, 0.0),
                 head_rot=(18.0, 0.0, -14.0),
                 ua_L=(84.0, 18.0, 22.0), fa_L=(14.0, 0.0, 8.0), ha_L=(8.0, 0.0, 4.0),
                 ua_R=(62.0, 18.0, -18.0), fa_R=(12.0, 0.0, -6.0), ha_R=(-82.0, 0.0, 0.0),
                 tabard_rot=(-6.0, 0.0, 0.0), cape1=(-8.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0), target_z=0.0),
        29: pose(legs_R=(8.0, 10.0, 0.0), legs_L=(5.0, 14.0, 0.0), pelvis_loc=(0.0, 0.32, 0.0),
                 pelvis_rot=(-81.0, 0.0, 5.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(8.0, 0.0, 0.0),
                 head_rot=(18.0, 0.0, -16.0),
                 ua_L=(86.0, 18.0, 22.0), fa_L=(14.0, 0.0, 8.0), ha_L=(8.0, 0.0, 4.0),
                 ua_R=(64.0, 18.0, -18.0), fa_R=(12.0, 0.0, -6.0), ha_R=(-85.0, 0.0, 0.0),
                 tabard_rot=(-5.0, 0.0, 0.0), cape1=(-8.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0), target_z=0.0),
        36: pose(legs_R=(8.0, 10.0, 0.0), legs_L=(5.0, 14.0, 0.0), pelvis_loc=(0.0, 0.33, 0.0),
                 pelvis_rot=(-82.0, 0.0, 5.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(8.0, 0.0, 0.0),
                 head_rot=(18.0, 0.0, -16.0),
                 ua_L=(86.0, 18.0, 22.0), fa_L=(14.0, 0.0, 8.0), ha_L=(8.0, 0.0, 4.0),
                 ua_R=(65.0, 18.0, -18.0), fa_R=(12.0, 0.0, -6.0), ha_R=(-85.0, 0.0, 0.0),
                 tabard_rot=(-5.0, 0.0, 0.0), cape1=(-8.0, 0.0, 0.0), cape2=(-10.0, 0.0, 0.0), target_z=0.0),
    })

    # ------------------------------------------------------------------ Death_Fall (1..34, knees-to-prone collapse)
    make_clip("Death_Fall", {
        1:  combat_stance(),
        4:  pose(legs_R=(-22.0, 50.0, 4.0), legs_L=(10.0, 52.0, 6.0), pelvis_loc=(0.0, -0.01, 0.0),
                 pelvis_rot=(6.0, 0.0, 2.0), spine_rot=(3.0, 0.0, 0.0), chest_rot=(6.0, 0.0, 1.0),
                 head_rot=(6.0, 0.0, -4.0), ua_R=(9.0, 13.0, -12.0), ua_L=(4.0, -1.0, 10.0), target_z=0.0),
        7:  pose(legs_R=(-34.0, 82.0, 8.0), legs_L=(12.0, 88.0, 12.0), pelvis_loc=(0.0, -0.02, 0.0),
                 pelvis_rot=(10.0, 0.0, 0.0), spine_rot=(6.0, 0.0, 0.0), chest_rot=(10.0, 0.0, -4.0),
                 head_rot=(14.0, 0.0, 0.0), ua_R=(12.0, 14.0, -12.0), ua_L=(10.0, 0.0, 10.0), target_z=0.0),
        14: pose(legs_R=(-48.0, 104.0, 10.0), legs_L=(22.0, 110.0, 14.0), pelvis_loc=(0.0, -0.10, 0.0),
                 pelvis_rot=(18.0, 0.0, 0.0), spine_rot=(8.0, 0.0, 0.0), chest_rot=(16.0, 0.0, -4.0),
                 head_rot=(16.0, 0.0, 0.0), ua_R=(8.0, 18.0, -16.0), ua_L=(-12.0, -8.0, 18.0),
                 tabard_rot=(18.0, 0.0, 0.0), target_z=0.015),
        19: pose(legs_R=(-28.0, 62.0, 4.0), legs_L=(18.0, 60.0, 6.0), pelvis_loc=(0.0, -0.26, 0.0),
                 pelvis_rot=(50.0, 0.0, 2.0), spine_rot=(4.0, 0.0, 0.0), chest_rot=(2.0, 0.0, 0.0),
                 head_rot=(-6.0, 0.0, 8.0),
                 ua_L=(-42.0, -14.0, 24.0), fa_L=(-10.0, -6.0, 8.0),
                 ua_R=(-26.0, 22.0, -24.0), fa_R=(-10.0, 6.0, -8.0), ha_R=(-12.0, 12.0, -6.0),
                 tabard_rot=(8.0, 0.0, 0.0), cape1=(4.0, 0.0, 0.0), cape2=(8.0, 0.0, 0.0), target_z=0.015),
        22: pose(legs_R=(-18.0, 40.0, 2.0), legs_L=(16.0, 34.0, 2.0), pelvis_loc=(0.0, -0.36, 0.0),
                 pelvis_rot=(66.0, 0.0, 3.0), spine_rot=(1.0, 0.0, 0.0), chest_rot=(-4.0, 0.0, 0.0),
                 head_rot=(-14.0, 0.0, 12.0),
                 ua_L=(-56.0, -18.0, 28.0), fa_L=(-14.0, -8.0, 10.0), ha_L=(-8.0, -8.0, 0.0),
                 ua_R=(-40.0, 24.0, -28.0), fa_R=(-15.0, 8.0, -10.0), ha_R=(-18.0, 16.0, -8.0),
                 tabard_rot=(-2.0, 0.0, 0.0), cape1=(6.0, 0.0, 0.0), cape2=(10.0, 0.0, 0.0), target_z=0.015),
        25: pose(legs_R=(-10.0, 22.0, 0.0), legs_L=(16.0, 12.0, 0.0), pelvis_loc=(0.0, -0.44, 0.0),
                 pelvis_rot=(76.0, 0.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(-8.0, 0.0, 0.0),
                 head_rot=(-20.0, 0.0, 16.0),
                 ua_L=(-64.0, -20.0, 30.0), fa_L=(-16.0, -10.0, 12.0), ha_L=(-10.0, -10.0, 0.0),
                 ua_R=(-50.0, 26.0, -30.0), fa_R=(-18.0, 10.0, -12.0), ha_R=(-22.0, 18.0, -10.0),
                 tabard_rot=(-6.0, 0.0, 0.0), cape1=(8.0, 0.0, 0.0), cape2=(12.0, 0.0, 0.0), target_z=0.0),
        34: pose(legs_R=(-8.0, 20.0, 0.0), legs_L=(14.0, 10.0, 0.0), pelvis_loc=(0.0, -0.46, 0.0),
                 pelvis_rot=(78.0, 0.0, 4.0), spine_rot=(0.0, 0.0, 0.0), chest_rot=(-8.0, 0.0, 0.0),
                 head_rot=(-20.0, 0.0, 16.0),
                 ua_L=(-66.0, -20.0, 30.0), fa_L=(-16.0, -10.0, 12.0), ha_L=(-10.0, -10.0, 0.0),
                 ua_R=(-52.0, 26.0, -30.0), fa_R=(-18.0, 10.0, -12.0), ha_R=(-22.0, 18.0, -10.0),
                 tabard_rot=(-5.0, 0.0, 0.0), cape1=(8.0, 0.0, 0.0), cape2=(12.0, 0.0, 0.0), target_z=0.0),
    })

    ad.use_nla = True
    bpy.context.scene.frame_set(1)
    names = sorted(a.name for a in bpy.data.actions)
    print(f"[ANIMATIONS V2] Authored {len(names)} clips ({profile}, {len(arm_obj.data.bones)} RIG_ bones): {names}")
    return names


def audit_authored_clips(arm_obj, parts):
    """Strict biomechanical audit on all authored clips (grounding, death pose, aim axis, loop seams)."""
    probe = RigProbe(arm_obj, parts)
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
        aim_dir_f1 = None
        end_sword_z = 0.0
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
                aim_dir_f1 = m["bolter_dir"]
            if fr == int(round(f1)):
                v_last = v
                end_sword_z = m["sword_tip_z"] if m["sword_tip_z"] is not None else 0.0

        lo = min(min_zs)
        hi = max(min_zs)
        final_top = max_zs[-1]
        seam_err = 0.0
        if act.name in CYCLE_LOOPS and v_first is not None and v_last is not None:
            seam_err = float(np.linalg.norm(v_last - v_first, axis=1).max())

        aim_chk = None
        if act.name in AIM_CLIPS and aim_dir_f1 is not None:
            if act.name == "Aim":
                bpy.context.scene.frame_set(int(round(f1)))
                aim_chk = probe.metrics()["bolter_dir"]
            else:
                aim_chk = aim_dir_f1

        bstr = ""
        if aim_chk is not None:
            bstr = f" | bolter=[{aim_chk[0]:+.2f},{aim_chk[1]:+.2f},{aim_chk[2]:+.2f}]"
        sstr = f" | seam={seam_err:.4f}m" if act.name in CYCLE_LOOPS else ""
        wstr = f" | sw_tip_z={end_sword_z:.2f}m" if act.name in DEATH_CLIPS else ""
        print(f"[ANIM AUDIT] {act.name:12s} f{int(f0):2d}-{int(f1):2d} ({(f1 - f0) / FPS:.2f}s) min_z=[{lo:+.3f},{hi:+.3f}] end_max_z={final_top:.2f}m{bstr}{wstr}{sstr}")

        if lo < -0.025:
            errors.append(f"{act.name}: underground min_z={lo:+.3f}m (< -0.025m)")
        if act.name in GROUNDED_LOOPS and (lo < -0.020 or hi > 0.028):
            errors.append(f"{act.name}: grounded loop min_z=[{lo:+.3f},{hi:+.3f}] outside [-0.020,+0.028]")
        if act.name in DEATH_CLIPS and (final_top >= 1.32 or end_sword_z >= 1.10):
            errors.append(f"{act.name}: final max_z={final_top:.2f}m sw_tip_z={end_sword_z:.2f}m")
        if aim_chk is not None:
            if aim_chk[1] >= -0.92 or abs(aim_chk[2]) >= 0.18:
                errors.append(f"{act.name}: bolter misaligned [{aim_chk[0]:+.2f},{aim_chk[1]:+.2f},{aim_chk[2]:+.2f}]")
        if act.name in ("Cast", "Victory"):
            peak_fr = 16 if act.name == "Cast" else 24
            bpy.context.scene.frame_set(peak_fr)
            sd_peak = probe.metrics()["sword_dir"]
            if sd_peak is None or sd_peak[2] <= 0.85:
                errors.append(f"{act.name}: peak sword salute not skyward (sw_dir_z={0.0 if sd_peak is None else sd_peak[2]:.2f})")
            else:
                print(f"  [SALUTE OK] {act.name} f{peak_fr} sword_dir=[{sd_peak[0]:+.2f},{sd_peak[1]:+.2f},{sd_peak[2]:+.2f}]")
        if act.name in CYCLE_LOOPS and seam_err >= 0.005:
            errors.append(f"{act.name}: cyclic seam delta={seam_err:.4f}m (>= 0.005m)")

    ad.action = None
    for tr in ad.nla_tracks:
        tr.mute = saved_mute.get(tr.name, False)
    bpy.context.scene.frame_set(1)

    if errors:
        raise RuntimeError("ANIM AUDIT FAILED:\n  - " + "\n  - ".join(errors))
    print(f"[ANIM AUDIT PASSED] All {len(bpy.data.actions)} clips passed grounding, posture, aim, and loop-seam checks.")
