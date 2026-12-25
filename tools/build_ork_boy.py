"""
Ork Boy (Choppa + Slugga) — Portrait-faithful Blender 5.3 + Cycles RTX PBR build
Matches assets/sprites/units/ork_boy.png: muscular olive-green Ork with crossed leather
chest straps, studded leather bracers, iron-plated boots, snarling red-eyed face & tusks,
spiked rusted iron pauldrons, jagged notched Choppa cleaver (arm_R) & drum-mag Slugga (arm_L).

Usage:
    blender --background --python tools/build_ork_boy.py
"""

import math
import os
import sys
import bmesh
from mathutils import Vector

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import blender_warhammer_lib as wl

OUT_GLB = os.path.join(PROJECT_ROOT, "assets", "models", "custom", "ork_boy.glb")
QA_DIR = r"C:\Users\Admin\.gemini\antigravity-cli\brain\90440371-bba1-487b-a83c-8b028a14e066\scratch\qa_captures"
OUT_TURNTABLE = os.path.join(QA_DIR, "preview_ork_boy_turntable.png")


def _make_ork_fist(name, origin, x_axis, y_axis, z_axis, rot_deg, skin_mat, bone, col, parts,
                   side=-1.0, scale=1.0):
    """Sculpted clenched bare green Ork fist centered squarely on a weapon grip axis."""
    orig = Vector(origin)

    def wpt(lx, ly, lz):
        return tuple(orig + x_axis * (lx * scale) + y_axis * (ly * scale) + z_axis * (lz * scale))

    wl.make_bevel_box(f"{name}_palm", (0.145 * scale, 0.132 * scale, 0.125 * scale),
                      loc=wpt(0.0, 0.020, 0.0), rot_deg=rot_deg,
                      mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.024 * scale)
    for i, fz in enumerate((-0.044, -0.015, 0.015, 0.044)):
        wl.make_bevel_box(f"{name}_fg{i}", (0.105 * scale, 0.048 * scale, 0.028 * scale),
                          loc=wpt(0.0, -0.038, fz), rot_deg=rot_deg,
                          mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.008 * scale)
        wl.make_sphere(f"{name}_kn{i}", 0.022 * scale, loc=wpt(0.046, -0.044, fz),
                       mat=skin_mat, bone=bone, col=col, parts=parts, segs=8, rings=6)
    wl.make_bevel_box(f"{name}_thumb", (0.048 * scale, 0.056 * scale, 0.088 * scale),
                      loc=wpt(-side * 0.068, -0.028, 0.028), rot_deg=rot_deg,
                      mat=skin_mat, bone=bone, col=col, parts=parts, bevel_w=0.010 * scale)


def _make_choppa_in_hand(hand_loc, blade_dir, edge_hint, skin_mat, iron_mat, blade_mat,
                         leather_mat, steel_mat, bone, col, parts):
    """Coaxial jagged notched rusted iron Ork Choppa cleaver gripped in a bare green fist."""
    orig = Vector(hand_loc)
    z_axis = Vector(blade_dir).normalized()
    eh = Vector(edge_hint).normalized()
    x_axis = (eh - z_axis * eh.dot(z_axis)).normalized()
    y_axis = z_axis.cross(x_axis).normalized()
    rot_deg = wl.make_basis_rot_deg(x_axis, y_axis, z_axis)

    def wpt(lx, ly, lz):
        return tuple(orig + x_axis * lx + y_axis * ly + z_axis * lz)

    _make_ork_fist("choppa_fist", hand_loc, x_axis, y_axis, z_axis, rot_deg, skin_mat, bone, col, parts,
                   side=-1.0, scale=1.08)

    # Coaxial leather-wrapped grip, wrap ribs & chunky iron pommel
    grip_len = 0.34
    wl.make_cyl("choppa_grip", 0.036, 0.039, grip_len, 10, loc=wpt(0.0, 0.0, 0.0),
                rot_deg=rot_deg, mat=leather_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    for rz in (-0.11, -0.06, 0.06, 0.11):
        wl.make_cyl(f"choppa_wrap_{rz:.2f}", 0.043, 0.043, 0.024, 10, loc=wpt(0.0, 0.0, rz),
                    rot_deg=rot_deg, mat=leather_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)
    wl.make_bevel_box("choppa_pommel", (0.112, 0.092, 0.072), loc=wpt(0.0, 0.0, -0.195),
                      rot_deg=rot_deg, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.012)
    wl.make_cyl("choppa_pom_spike", 0.028, 0.006, 0.065, 6, loc=wpt(0.0, 0.0, -0.25),
                rot_deg=wl.make_basis_rot_deg(x_axis, -y_axis, -z_axis),
                mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)

    # Heavy riveted iron crossguard + cheek strap climbing up blade root
    guard_z = 0.185
    wl.make_bevel_box("choppa_guard", (0.295, 0.096, 0.068), loc=wpt(0.028, 0.0, guard_z),
                      rot_deg=rot_deg, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.012)
    wl.make_bevel_box("choppa_collar", (0.112, 0.078, 0.24), loc=wpt(-0.048, 0.0, guard_z + 0.11),
                      rot_deg=rot_deg, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.010)
    for ri, rz in enumerate((0.23, 0.30, 0.37)):
        wl.make_cyl(f"choppa_riv_{ri}", 0.016, 0.016, 0.090, 8, loc=wpt(-0.052, 0.0, rz),
                    rot_deg=wl.make_basis_rot_deg(x_axis, z_axis, -y_axis),
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)

    # Heavy notched jagged butcher-cleaver blade (5-point wedge cross-sections along local +Z)
    # Stations: (lz, spine_x, edge_x, spine_th)
    stations = [
        (0.00, -0.098, 0.088, 0.056),
        (0.14, -0.100, 0.114, 0.054),
        (0.20, -0.100, 0.122, 0.052),
        (0.24, -0.100, 0.054, 0.050),  # Notch 1
        (0.29, -0.100, 0.132, 0.050),
        (0.41, -0.102, 0.148, 0.048),
        (0.45, -0.102, 0.074, 0.046),  # Notch 2
        (0.50, -0.102, 0.162, 0.046),
        (0.61, -0.100, 0.158, 0.042),
        (0.65, -0.098, 0.094, 0.040),  # Notch 3
        (0.70, -0.095, 0.142, 0.036),
        (0.79, -0.076, 0.100, 0.028),  # Clip-point taper
        (0.88, -0.036, 0.034, 0.014),  # Wicked cleaver tip
    ]
    bm = bmesh.new()
    rings = []
    for lz, sp_x, ed_x, th in stations:
        mid_x = sp_x + (ed_x - sp_x) * 0.62
        mid_th = th * 0.72
        rings.append([
            bm.verts.new((sp_x, -th * 0.5, lz)),
            bm.verts.new((mid_x, -mid_th * 0.5, lz)),
            bm.verts.new((ed_x, 0.0, lz)),
            bm.verts.new((mid_x, mid_th * 0.5, lz)),
            bm.verts.new((sp_x, th * 0.5, lz)),
        ])
    for i in range(len(rings) - 1):
        c, n = rings[i], rings[i + 1]
        for k in range(5):
            kn = (k + 1) % 5
            bm.faces.new((c[k], c[kn], n[kn], n[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    wl.finalize_part(bm, "choppa_blade", loc=wpt(0.0, 0.0, guard_z + 0.018),
                     rot_deg=rot_deg, mat=blade_mat, bone=bone, col=col, parts=parts,
                     smooth=False, bevel_w=0.005, bevel_segs=1)


def _make_slugga_in_hand(hand_loc, skin_mat, iron_mat, steel_mat, brass_mat, leather_mat, bone, col, parts):
    """Chunky Ork drum-magazine Slugga pistol pointing strictly forward (0, -1, 0)."""
    orig_h = Vector(hand_loc)
    gun_origin = (orig_h.x, orig_h.y - 0.05, orig_h.z + 0.07)
    _, x_ax, fwd, z_ax, box_rot, cyl_rot, pt = wl.make_weapon_frame(
        origin=gun_origin, forward_dir=(0.0, -1.0, 0.0), up_hint=(0.0, 0.0, 1.0)
    )
    side_rot = wl.make_basis_rot_deg(-fwd, z_ax, x_ax)  # local +Z -> x_ax (drum mag axis!)

    # Bare green Ork fist gripping pistol handle centered squarely at hand_loc!
    _make_ork_fist("slugga_fist", hand_loc, x_ax, -fwd, z_ax, box_rot, skin_mat, bone, col, parts,
                   side=1.0, scale=1.02)

    # Pistol grip connecting hand squarely into receiver belly
    wl.make_bevel_box("slugga_grip", (0.068, 0.112, 0.165), loc=pt(-0.048, -0.045, 0.0),
                      rot_deg=(box_rot[0] + 18.0, box_rot[1], box_rot[2]),
                      mat=leather_mat, bone=bone, col=col, parts=parts, bevel_w=0.012)
    # Chunky rusted iron receiver body + rear cap + side cheek plate + iron sight rail
    wl.make_bevel_box("slugga_recv", (0.122, 0.365, 0.168), loc=pt(0.06, 0.048, 0.0),
                      rot_deg=box_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.016)
    wl.make_bevel_box("slugga_cheek", (0.140, 0.255, 0.118), loc=pt(0.05, 0.045, 0.0),
                      rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.010)
    wl.make_bevel_box("slugga_rail", (0.060, 0.315, 0.036), loc=pt(0.06, 0.142, 0.0),
                      rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    wl.make_bevel_box("slugga_rear_sight", (0.072, 0.036, 0.056), loc=pt(-0.085, 0.162, 0.0),
                      rot_deg=box_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    wl.make_cyl("slugga_bolt", 0.022, 0.022, 0.075, 8, loc=pt(0.02, 0.075, 0.088),
                rot_deg=side_rot, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)

    # Rivets along receiver cheeks
    for rf in (-0.06, 0.06, 0.18):
        for sx in (-0.072, 0.072):
            wl.make_sphere(f"slugga_riv_{rf:.2f}_{sx:.2f}", 0.014, loc=pt(rf, 0.095, sx),
                           mat=brass_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)

    # Perforated heavy front shroud + ribbed vents + front sight blade
    wl.make_bevel_box("slugga_shroud", (0.114, 0.235, 0.132), loc=pt(0.32, 0.038, 0.0),
                      rot_deg=box_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.014)
    wl.make_bevel_box("slugga_front_sight", (0.024, 0.044, 0.068), loc=pt(0.415, 0.120, 0.0),
                      rot_deg=box_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    for vf in (0.255, 0.315, 0.375):
        for sx in (-0.058, 0.058):
            wl.make_cyl(f"slugga_vent_{vf:.2f}_{sx:.2f}", 0.018, 0.018, 0.022, 8, loc=pt(vf, 0.058, sx),
                        rot_deg=side_rot, mat=leather_mat, bone=bone, col=col, parts=parts, bevel_w=0.002)

    # Heavy coaxial muzzle barrel + hollow bore recess + lower recoil tube
    wl.make_cyl("slugga_barrel", 0.044, 0.042, 0.155, 12, loc=pt(0.468, 0.040, 0.0),
                rot_deg=cyl_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.005)
    wl.make_cyl("slugga_muzzle_ring", 0.050, 0.046, 0.038, 12, loc=pt(0.528, 0.040, 0.0),
                rot_deg=cyl_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    wl.make_cyl("slugga_bore", 0.026, 0.026, 0.018, 10, loc=pt(0.548, 0.040, 0.0),
                rot_deg=cyl_rot, mat=leather_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)
    wl.make_cyl("slugga_recoil", 0.024, 0.022, 0.24, 10, loc=pt(0.39, -0.036, 0.0),
                rot_deg=cyl_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.003)

    # Chunky side-faced drum magazine joined cleanly into receiver via magwell neck!
    wl.make_bevel_box("slugga_magneck", (0.095, 0.125, 0.115), loc=pt(0.185, -0.038, 0.012),
                      rot_deg=box_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.010)
    wl.make_cyl("slugga_drum", 0.106, 0.106, 0.102, 16, loc=pt(0.19, -0.102, 0.018),
                rot_deg=side_rot, mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.008)
    wl.make_cyl("slugga_drum_rim", 0.094, 0.094, 0.116, 16, loc=pt(0.19, -0.102, 0.018),
                rot_deg=side_rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    wl.make_cyl("slugga_drum_boss", 0.038, 0.034, 0.132, 10, loc=pt(0.19, -0.102, 0.018),
                rot_deg=side_rot, mat=brass_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)


def _add_bracer(name, p_start, p_end, r_start, r_end, leather_mat, iron_mat, steel_mat, bone, col, parts, side=-1.0):
    """Studded leather forearm bracer with iron rim strap & outer spikes."""
    p0, p1 = Vector(p_start), Vector(p_end)
    wl.make_organic_limb(f"{name}_wrap", [tuple(p0), tuple(p1)], [r_start, r_end],
                         leather_mat, bone, col, parts, segs=10, subsurf=1)
    mid = p0.lerp(p1, 0.55)
    tang = (p1 - p0).normalized()
    q = tang.to_track_quat('Z', 'Y')
    rot = tuple(math.degrees(a) for a in q.to_euler('XYZ'))
    wl.make_cyl(f"{name}_band", (r_start + r_end) * 0.52, (r_start + r_end) * 0.52, 0.045, 10,
                loc=tuple(mid), rot_deg=rot, mat=iron_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    out_dir = Vector((side, -0.25, 0.25)).normalized()
    for t in (0.28, 0.55, 0.80):
        pos = p0.lerp(p1, t) + out_dir * ((r_start + r_end) * 0.50)
        sq = out_dir.to_track_quat('Z', 'Y')
        wl.make_cyl(f"{name}_sp_{t:.2f}", 0.022, 0.005, 0.068, 6, loc=tuple(pos),
                    rot_deg=tuple(math.degrees(a) for a in sq.to_euler('XYZ')),
                    mat=steel_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def build_ork_boy():
    wl.clear_scene()
    wl.setup_cycles(samples=24, device_pref="CUDA")
    col = wl.ensure_collection("ork_boy")
    parts = []
    hooks = wl.MaterialHooks()

    # TRUE LINEAR RGB grimdark palette matching ork_boy.png
    ork_skin = wl.make_procedural_flesh(
        hooks, "boy_skin",
        base_col=(0.085, 0.165, 0.042, 1.0),
        crease_col=(0.018, 0.042, 0.010, 1.0),
        rough_base=0.68
    )
    rusted_iron = wl.make_procedural_ceramite(
        hooks, "boy_rusted_iron",
        base_col=(0.080, 0.070, 0.062, 1.0),
        grime_col=(0.145, 0.044, 0.015, 1.0),
        wear_col=(0.245, 0.235, 0.220, 1.0),
        rough_base=0.58, metallic=0.58, chip_scale=20.0
    )
    choppa_blade = wl.make_procedural_ceramite(
        hooks, "boy_choppa_blade",
        base_col=(0.140, 0.128, 0.118, 1.0),
        grime_col=(0.155, 0.042, 0.014, 1.0),
        wear_col=(0.320, 0.310, 0.295, 1.0),
        rough_base=0.46, metallic=0.76, chip_scale=24.0
    )
    dark_steel = wl.make_procedural_steel(
        hooks, "boy_steel",
        base_col=(0.110, 0.105, 0.100, 1.0),
        dark_col=(0.025, 0.022, 0.020, 1.0),
        rough_base=0.46
    )
    aged_brass = wl.make_procedural_gold(
        hooks, "boy_brass",
        base_col=(0.34, 0.21, 0.056, 1.0),
        tarnish_col=(0.075, 0.042, 0.012, 1.0),
        rough_base=0.44
    )
    leather = wl.make_procedural_leather(
        hooks, "boy_leather",
        base_col=(0.115, 0.052, 0.022, 1.0),
        dark_col=(0.028, 0.012, 0.005, 1.0)
    )
    ivory = wl.make_procedural_ceramite(
        hooks, "boy_ivory",
        base_col=(0.30, 0.23, 0.13, 1.0),
        grime_col=(0.075, 0.048, 0.024, 1.0),
        wear_col=(0.38, 0.30, 0.19, 1.0),
        rough_base=0.64, metallic=0.0, chip_scale=18.0
    )
    eye_red = wl.make_procedural_emissive(
        hooks, "boy_eye_red",
        core_col=(0.88, 0.06, 0.02, 1.0),
        vein_col=(1.0, 0.30, 0.06, 1.0),
        strength=2.2
    )

    j = wl.make_ork_base_body(
        "boy", ork_skin, rusted_iron, None, dark_steel, leather, ivory, eye_red,
        col, parts, scale_m=1.0, armored_legs=False, iron_helm=False,
        bosspole=False, ammo_pack=False, chest_straps=True, brass_mat=aged_brass
    )

    # Extra portrait details from ork_boy.png: strap buckles, ear hoops, belt pouches & boot cuffs
    wl.make_bevel_box("boy_strap_buckle", (0.125, 0.048, 0.110), loc=(0.0, -0.355, 1.20),
                      rot_deg=(0, 42, 0), mat=aged_brass, bone="torso", col=col, parts=parts, bevel_w=0.008)
    for sx in (-1.0, 1.0):
        wl.make_bevel_box(f"boy_hpouch_{sx:.0f}", (0.145, 0.125, 0.155),
                          loc=(sx * 0.31, -0.10, 0.84), rot_deg=(8, -sx * 18, 0),
                          mat=leather, bone="pelvis", col=col, parts=parts, bevel_w=0.016)
        # Iron shin cuff straps over boots matching ork_boy.png
        wl.make_cyl(f"boy_bootcuff_{sx:.0f}", 0.175, 0.168, 0.085, 12,
                    loc=(sx * j["hip_x"] * 1.10, -0.02, 0.22),
                    mat=rusted_iron, bone="leg_R" if sx < 0 else "leg_L", col=col, parts=parts, bevel_w=0.008)
    # Twin iron hoop earrings on left ear (+X)
    for ez in (1.51, 1.47):
        wl.make_cyl(f"boy_earring_{ez:.2f}", 0.032, 0.032, 0.014, 10,
                    loc=(0.245, -0.20, ez), rot_deg=(90, 0, 12),
                    mat=dark_steel, bone="head", col=col, parts=parts, bevel_w=0.003)

    # Right arm (arm_R): muscular green limb ending at hand_r = (-0.64, -0.32, 0.96) + Jagged Choppa
    hand_r = (-0.64, -0.32, 0.96)
    wl.make_organic_limb("boy_arm_R", [
        j["sh_R"],
        (-0.67, -0.08, 1.20),
        (-0.72, -0.09, 1.00),
        (-0.67, -0.22, 0.965),
        hand_r,
    ], [0.155, 0.168, 0.132, 0.120, 0.092], ork_skin, "arm_R", col, parts, segs=12)
    _add_bracer("boy_bracer_R", (-0.70, -0.14, 0.99), (-0.65, -0.29, 0.965), 0.136, 0.114,
                leather, rusted_iron, dark_steel, "arm_R", col, parts, side=-1.0)
    _make_choppa_in_hand(
        hand_r, blade_dir=(-0.24, -0.44, 0.87), edge_hint=(-0.82, -0.36, -0.24),
        skin_mat=ork_skin, iron_mat=rusted_iron, blade_mat=choppa_blade,
        leather_mat=leather, steel_mat=dark_steel, bone="arm_R", col=col, parts=parts
    )

    # Left arm (arm_L): muscular green limb ending at hand_l = (0.58, -0.36, 0.96) + Drum-Mag Slugga
    hand_l = (0.58, -0.36, 0.96)
    wl.make_organic_limb("boy_arm_L", [
        j["sh_L"],
        (0.66, -0.08, 1.20),
        (0.70, -0.10, 1.00),
        (0.63, -0.24, 0.965),
        hand_l,
    ], [0.155, 0.168, 0.132, 0.118, 0.090], ork_skin, "arm_L", col, parts, segs=12)
    _add_bracer("boy_bracer_L", (0.67, -0.15, 0.99), (0.60, -0.31, 0.965), 0.136, 0.112,
                leather, rusted_iron, dark_steel, "arm_L", col, parts, side=1.0)
    _make_slugga_in_hand(
        hand_l, skin_mat=ork_skin, iron_mat=rusted_iron, steel_mat=dark_steel,
        brass_mat=aged_brass, leather_mat=leather, bone="arm_L", col=col, parts=parts
    )

    wl.join_rig_bake_and_export(
        "ork_boy", parts, col, hooks,
        pelvis_z=j["pelvis_z"], out_glb_path=OUT_GLB, bake_res=1536,
        anim_profile="choppa_and_slugga",
        sh_x=j["sh_x"], sh_z=j["sh_z"], hip_x=j["hip_x"]
    )
    wl.render_turntable_sheet(OUT_TURNTABLE, target_z=1.00, radius=3.85, size=640, samples=24)
    print("[ORK_BOY] BUILD COMPLETE.")


if __name__ == "__main__":
    build_ork_boy()
