"""
Dark Angels: Shadow Crusade 3D — Blender Sculpting, Rigging & PBR GLB Generator
Generates all 16 sculpted, vertex-AO shaded, Armature-rigged animated .glb miniatures
into assets/models/custom/<id>.glb for Godot 4.4.1 Forward+ Vulkan PBR.

Usage:
    blender --background --python tools/blender_generate_models.py
"""

import math
import os
import sys
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "custom")
TEX_DIR = os.path.join(PROJECT_ROOT, "assets", "textures")
CERAMITE_NORMAL_PATH = os.path.join(TEX_DIR, "ceramite_normal.png")
CERAMITE_ROUGH_PATH = os.path.join(TEX_DIR, "ceramite_rough.png")

os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Color & Blender 4.x/5.x Compatibility Helpers
# ---------------------------------------------------------------------------

def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def rgba(r, g, b, a=1.0):
    return (r, g, b, a)


def set_smooth(obj, smooth=True):
    mesh = obj.data
    if not isinstance(mesh, bpy.types.Mesh) or len(mesh.polygons) == 0:
        return
    mesh.polygons.foreach_set("use_smooth", [smooth] * len(mesh.polygons))
    mesh.update()


def set_bsdf_input(bsdf, names, value):
    for n in names:
        if n in bsdf.inputs:
            bsdf.inputs[n].default_value = value
            return bsdf.inputs[n]
    return None


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def ensure_collection(name="Unit"):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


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


def add_bevel_mod(obj, width=0.02, segments=2, angle_limit_deg=35.0):
    mod = obj.modifiers.new(name="Bevel", type='BEVEL')
    mod.width = width
    mod.segments = segments
    mod.limit_method = 'ANGLE'
    mod.angle_limit = math.radians(angle_limit_deg)
    mod.use_clamp_overlap = True
    return mod


def add_subsurf_mod(obj, levels=1):
    mod = obj.modifiers.new(name="Subsurf", type='SUBSURF')
    mod.levels = levels
    mod.render_levels = levels
    return mod


def add_solidify_mod(obj, thickness=0.03, offset=0.0):
    mod = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
    mod.thickness = thickness
    mod.offset = offset
    return mod


def compute_box_uvs(mesh, scale=1.2):
    """Triplanar box UV projection directly in bmesh (zero Edit-mode operator dependency)."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            co = loop.vert.co
            if az >= ax and az >= ay:
                u, v = co.x * scale, co.y * scale
            elif ax >= ay and ax >= az:
                u, v = co.y * scale, co.z * scale
            else:
                u, v = co.x * scale, co.z * scale
            loop[uv_layer].uv = (u, v)
    bm.to_mesh(mesh)
    bm.free()


def load_image_cached(path, non_color=True):
    if not os.path.exists(path):
        return None
    name = os.path.basename(path)
    if name in bpy.data.images:
        img = bpy.data.images[name]
    else:
        img = bpy.data.images.load(path)
    try:
        img.colorspace_settings.name = 'Non-Color' if non_color else 'sRGB'
    except Exception:
        pass
    return img


def make_material(name, base_color, metallic=0.10, roughness=0.68, emission=None,
                  emission_strength=0.0, coat=0.0, coat_rough=0.38, use_ceramite_tex=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (420, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (100, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Store intended albedo on mat custom property so vertex AO baker reads exact color!
    mat["albedo_r"] = float(base_color[0])
    mat["albedo_g"] = float(base_color[1])
    mat["albedo_b"] = float(base_color[2])
    mat["is_emissive"] = 1 if (emission is not None and emission_strength > 0.05) else 0

    # Vertex color attribute "Col" drives Base Color directly so glTF exports COLOR_0 cleanly!
    vc_node = nt.nodes.new("ShaderNodeVertexColor")
    vc_node.location = (-220, 120)
    vc_node.layer_name = "Col"
    nt.links.new(vc_node.outputs["Color"], bsdf.inputs["Base Color"])

    set_bsdf_input(bsdf, ["Metallic"], float(metallic))
    set_bsdf_input(bsdf, ["Roughness"], float(roughness))
    set_bsdf_input(bsdf, ["Specular IOR Level", "Specular"], 0.36 if metallic < 0.25 else 0.55)
    if coat > 0.01:
        set_bsdf_input(bsdf, ["Coat Weight", "Clearcoat"], float(coat))
        set_bsdf_input(bsdf, ["Coat Roughness", "Clearcoat Roughness"], float(coat_rough))

    if emission is not None and emission_strength > 0.01:
        set_bsdf_input(bsdf, ["Emission Color", "Emission"], (emission[0], emission[1], emission[2], 1.0))
        set_bsdf_input(bsdf, ["Emission Strength"], float(emission_strength))

    if use_ceramite_tex:
        n_img = load_image_cached(CERAMITE_NORMAL_PATH, non_color=True)
        if n_img is not None:
            tex_n = nt.nodes.new("ShaderNodeTexImage")
            tex_n.image = n_img
            tex_n.location = (-460, -180)
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.location = (-180, -180)
            nmap.inputs["Strength"].default_value = 0.72
            nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def bake_vertex_ao_and_paint(objs, total_height=2.0):
    """
    Bakes tabletop wash shading (crevice concavity AO + subtle height gradient + rim top highlights)
    directly into active BYTE_COLOR CORNER Color Attribute 'Col' multiplied with each material's albedo.
    Guarantees authentic matte grimdark shading in Godot glTF import with zero black seams!
    """
    for obj in objs:
        mesh = obj.data
        if not isinstance(mesh, bpy.types.Mesh) or len(mesh.polygons) == 0:
            continue
        compute_box_uvs(mesh, scale=1.35)

        mat = obj.data.materials[0] if obj.data.materials else None
        if mat is not None and "albedo_r" in mat:
            ar, ag, ab = float(mat["albedo_r"]), float(mat["albedo_g"]), float(mat["albedo_b"])
            is_emissive = int(mat.get("is_emissive", 0)) == 1
        else:
            ar, ag, ab, is_emissive = 0.5, 0.5, 0.5, False

        # Compute per-vertex geometric concavity AO + world height gradient
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bm.verts.ensure_lookup_table()
        bm.normal_update()

        mw = obj.matrix_world
        mw3 = mw.to_3x3().normalized()
        v_ao = {}
        for v in bm.verts:
            if is_emissive:
                v_ao[v.index] = 1.0
                continue
            wp = mw @ v.co
            wn = (mw3 @ v.normal).normalized()
            # Height grounding wash (darker boots/hems, slightly brighter shoulders/helm)
            h_norm = max(0.0, min(1.0, wp.z / max(0.2, total_height)))
            h_shade = 0.72 + 0.34 * h_norm
            # Upward zenithal highlight (miniature painting zenithal priming!)
            zen = 0.86 + 0.22 * max(-0.5, wn.z)
            # Local concavity proxy from neighbor dot products
            if v.link_edges:
                conc = 0.0
                for e in v.link_edges:
                    ov = e.other_vert(v)
                    diff = (ov.co - v.co)
                    if diff.length > 1e-5:
                        conc += diff.normalized().dot(v.normal)
                conc /= len(v.link_edges)
                # Positive conc means neighbors lie "in front" of normal -> recessed crease!
                crevice = max(0.46, min(1.12, 1.0 - conc * 0.55))
            else:
                crevice = 1.0
            ao = max(0.40, min(1.14, h_shade * zen * crevice))
            v_ao[v.index] = ao

        bm.free()

        # Create/replace active Color Attribute "Col"
        while len(mesh.color_attributes) > 0:
            mesh.color_attributes.remove(mesh.color_attributes[0])
        col_attr = mesh.color_attributes.new(name="Col", type='BYTE_COLOR', domain='CORNER')
        mesh.color_attributes.active_color = col_attr
        mesh.color_attributes.render_color_index = 0

        for poly in mesh.polygons:
            for li in poly.loop_indices:
                vi = mesh.loops[li].vertex_index
                ao = v_ao.get(vi, 1.0)
                col_attr.data[li].color = (
                    max(0.0, min(1.0, srgb_to_linear(max(0.0, min(1.0, ar))) * ao)),
                    max(0.0, min(1.0, srgb_to_linear(max(0.0, min(1.0, ag))) * ao)),
                    max(0.0, min(1.0, srgb_to_linear(max(0.0, min(1.0, ab))) * ao)),
                    1.0
                )
        mesh.update()


# ---------------------------------------------------------------------------
# Sculpted Geometry Builders (all local Z-up, facing -Y!)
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
        add_solidify_mod(obj, thickness=solidify, offset=0.0)
    if bevel_w > 0.0:
        add_bevel_mod(obj, width=bevel_w, segments=bevel_segs)
    if subsurf > 0:
        add_subsurf_mod(obj, levels=subsurf)
    set_smooth(obj, smooth)
    obj["bone"] = bone
    parts.append(obj)
    return obj


def make_loft(name, rings, segs=12, loc=(0, 0, 0), rot_deg=(0, 0, 0), mat=None, bone="torso",
              col=None, parts=None, cap_bot=True, cap_top=True, subsurf=1, bevel_w=0.0, smooth=True):
    """Rings: list of dicts {z, rx, ry, ox=0, oy=0, pinch_y=1.0}. Facing -Y!"""
    bm = bmesh.new()
    ring_verts = []
    for rd in rings:
        z = float(rd["z"])
        rx = max(0.004, float(rd["rx"]))
        ry = max(0.004, float(rd.get("ry", rx)))
        ox = float(rd.get("ox", 0.0))
        oy = float(rd.get("oy", 0.0))
        pts = []
        for s in range(segs):
            ang = (float(s) / segs) * math.tau
            x = ox + math.cos(ang) * rx
            y = oy + math.sin(ang) * ry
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
                         smooth=smooth, bevel_w=bevel_w, subsurf=subsurf)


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
             mat=None, bone="torso", col=None, parts=None, bevel_w=0.012, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs,
        radius1=r_bot, radius2=r_top, depth=height
    )
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=smooth, bevel_w=bevel_w, bevel_segs=1)


def make_sphere(name, radius, loc=(0, 0, 0), rot_deg=(0, 0, 0), scale=(1, 1, 1),
                mat=None, bone="torso", col=None, parts=None, segs=12, rings=8):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=True, scale=scale)


def make_pauldron(name, radius, arc_rad, width, loc, rot_deg, mat, trim_mat, bone,
                  col, parts, trim_thick=0.032, spikes=False, spike_mat=None):
    """Sculpted SOLID CLOSED domed Warhammer shoulder pauldron (zero see-through tunnel holes!)."""
    bm = bmesh.new()
    u_segs = 10
    v_segs = 6
    grid = []
    # Spherical-dome patch: rounded smoothly down at BOTH front (-Y) and rear (+Y) lips!
    for v in range(v_segs + 1):
        fv = v / v_segs
        phi = (fv - 0.5) * math.radians(150.0) # Dome close front & back!
        cos_p = math.cos(phi)
        y = math.sin(phi) * (width * 0.56)
        row = []
        for u in range(u_segs + 1):
            fu = u / u_segs
            ang = (fu - 0.5) * arc_rad
            # Slight downward flare along outer lower rim
            r_eff = radius * (0.45 + 0.55 * max(0.0, cos_p))
            x = math.sin(ang) * r_eff
            z = math.cos(ang) * r_eff
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for v in range(v_segs):
        for u in range(u_segs):
            bm.faces.new((grid[v][u], grid[v + 1][u], grid[v + 1][u + 1], grid[v][u + 1]))

    finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts, smooth=True, solidify=0.055, subsurf=1)

    # Thick solid brass trim rim wrapping along outer lower hemisphere edge
    if trim_mat is not None:
        bm_t = bmesh.new()
        r_in = radius * 0.90
        r_out = radius + trim_thick * 0.95
        ring_in, ring_out = [], []
        rim_segs = 14
        for s in range(rim_segs):
            a = (s / rim_segs) * math.tau
            # Elliptical horizontal rim hugging bottom lip of domed pauldron
            sx = math.sin(a) * r_out
            sy = math.cos(a) * (width * 0.54)
            ring_out.append(bm_t.verts.new((sx, sy, -radius * 0.14)))
            ring_in.append(bm_t.verts.new((sx * 0.84, sy * 0.84, -radius * 0.14)))
        for s in range(rim_segs):
            sn = (s + 1) % rim_segs
            bm_t.faces.new((ring_in[s], ring_out[s], ring_out[sn], ring_in[sn]))
        finalize_part(bm_t, f"{name}_rim", loc, rot_deg, trim_mat, bone, col, parts,
                      smooth=True, solidify=0.055)

    # Solid inner cap sphere so shoulder joint has ZERO visible dark gap from any 360° angle
    make_sphere(f"{name}_core", radius * 0.80, loc=loc, scale=(1.0, 0.92, 0.92),
                mat=mat, bone=bone, col=col, parts=parts, segs=10, rings=7)

    if spikes and spike_mat is not None:
        for sy in (-0.09, 0.0, 0.09):
            make_cyl(f"{name}_spike_{sy:.2f}", 0.032, 0.005, 0.19, 6,
                     loc=(loc[0], loc[1] + sy, loc[2] + radius + 0.06),
                     rot_deg=(rot_deg[0] + sy * 45.0, rot_deg[1], rot_deg[2]),
                     mat=spike_mat, bone=bone, col=col, parts=parts, bevel_w=0.0)


def make_hood_shell(name, radius, loc, mat, bone, col, parts, trim_mat=None):
    """Closed-back (+Y), open-front (-Y) cowl hood / Terminator gorget collar framing the face."""
    bm = bmesh.new()
    u_segs = 10
    v_segs = 6
    grid = []
    # Sweep around back (+Y) and sides (+X/-X), open only in front (-Y)!
    for v in range(v_segs + 1):
        fv = v / v_segs
        elev = -0.18 + fv * 1.15 # bottom collar -> crown
        z = math.sin(elev * math.pi * 0.52) * radius * 0.92
        r_ring = math.cos(elev * math.pi * 0.42) * radius
        row = []
        for u in range(u_segs + 1):
            fu = u / u_segs
            # Angle from -120° (front-left) around 0° (+Y back) to +120° (front-right)
            ang = (fu - 0.5) * math.radians(245.0)
            x = math.sin(ang) * r_ring
            y = math.cos(ang) * r_ring
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for v in range(v_segs):
        for u in range(u_segs):
            bm.faces.new((grid[v][u], grid[v][u + 1], grid[v + 1][u + 1], grid[v + 1][u]))
    finalize_part(bm, name, loc, (0, 0, 0), mat, bone, col, parts,
                  smooth=True, solidify=0.042, subsurf=1)
    if trim_mat is not None:
        make_loft(f"{name}_collar", [
            {"z": -0.02, "rx": radius * 1.02, "ry": radius * 0.96},
            {"z": 0.06, "rx": radius * 0.98, "ry": radius * 0.92},
        ], segs=12, loc=loc, mat=trim_mat, bone=bone, col=col, parts=parts, subsurf=0)


def make_cape(name, top_w, bot_w, height, flare_back, loc, rot_deg, mat, bone, col, parts, folds=5):
    """Multi-fold pleated draped cloth cape / tabard with real solidify thickness (facing -Y -> back is +Y)."""
    bm = bmesh.new()
    nx = folds * 2 + 1
    nz = 7
    grid = []
    for iz in range(nz + 1):
        fz = iz / nz
        w = top_w + (bot_w - top_w) * (fz ** 0.85)
        y_base = flare_back * (fz ** 1.35)
        z = -height * fz
        row = []
        for ix in range(nx + 1):
            fx = (ix / nx) - 0.5
            x = fx * w
            pleat = math.sin(fx * math.tau * folds) * 0.045 * (0.3 + 0.7 * fz)
            # Subtle tattered hem dip
            z_hem = z - (0.04 * abs(math.sin(fx * math.pi * folds)) if iz == nz else 0.0)
            row.append(bm.verts.new((x, y_base + pleat, z_hem)))
        grid.append(row)
    for iz in range(nz):
        for ix in range(nx):
            bm.faces.new((grid[iz][ix], grid[iz][ix + 1], grid[iz + 1][ix + 1], grid[iz + 1][ix]))
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=True, solidify=0.030, subsurf=1)


def make_blade(name, length, width, thick, curve, loc, rot_deg, mat, bone, col, parts, jagged=False):
    """Double-edged beveled blade extending along +Z with crisp central fuller ridge."""
    bm = bmesh.new()
    segs = 7
    rings = []
    for i in range(segs + 1):
        t = i / segs
        z = t * length
        # Taper cleanly to sharp tip near end
        w = width * (1.0 - 0.82 * (t ** 2.4))
        if jagged and 0 < i < segs and i % 2 == 1:
            w *= 1.24
        y_off = curve * (t ** 1.8)
        th = thick * (1.0 - 0.55 * t)
        v0 = bm.verts.new((-w * 0.5, y_off, z))
        v1 = bm.verts.new((0.0, y_off + th * 0.5, z))
        v2 = bm.verts.new((w * 0.5, y_off, z))
        v3 = bm.verts.new((0.0, y_off - th * 0.5, z))
        rings.append((v0, v1, v2, v3))
    for i in range(segs):
        c, n = rings[i], rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm.faces.new((c[k], c[kn], n[kn], n[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    return finalize_part(bm, name, loc, rot_deg, mat, bone, col, parts,
                         smooth=False, bevel_w=0.008, bevel_segs=1)


def make_wing_crest(name, side, loc, mat, bone, col, parts, scale=1.0):
    """Layered 4-feather swept Dark Angels heraldic wing (NOT a flat triangle or bunny ear)."""
    for i in range(4):
        fl = (0.34 - i * 0.055) * scale
        fw = (0.095 - i * 0.012) * scale
        bm = bmesh.new()
        pts = [
            bm.verts.new((0.0, 0.0, 0.0)),
            bm.verts.new((side * fl * 0.55, 0.05 * scale, fw * 0.55)),
            bm.verts.new((side * fl, 0.14 * scale, fw * 0.12)),
            bm.verts.new((side * fl * 0.65, 0.10 * scale, -fw * 0.45)),
        ]
        bm.faces.new(pts)
        finalize_part(
            bm, f"{name}_{side}_{i}",
            loc=(loc[0] + side * 0.04 * scale, loc[1] + i * 0.025 * scale, loc[2] - i * 0.045 * scale),
            rot_deg=(6.0 + i * 5.0, -side * (16.0 - i * 6.0), side * (22.0 + i * 8.0)),
            mat=mat, bone=bone, col=col, parts=parts, smooth=True, solidify=0.024
        )


def make_skull(name, loc, scale, bone_mat, bone, col, parts, eye_mat=None):
    make_sphere(f"{name}_cran", 0.085 * scale, loc=loc, scale=(0.95, 1.05, 1.05),
                mat=bone_mat, bone=bone, col=col, parts=parts, segs=10, rings=7)
    make_bevel_box(f"{name}_jaw", (0.10 * scale, 0.09 * scale, 0.075 * scale),
                   loc=(loc[0], loc[1] - 0.045 * scale, loc[2] - 0.055 * scale),
                   mat=bone_mat, bone=bone, col=col, parts=parts, bevel_w=0.012 * scale)
    if eye_mat is not None:
        for sx in (-0.032, 0.032):
            make_sphere(f"{name}_eye_{sx:.2f}", 0.018 * scale,
                        loc=(loc[0] + sx * scale, loc[1] - 0.078 * scale, loc[2] + 0.005 * scale),
                        mat=eye_mat, bone=bone, col=col, parts=parts, segs=6, rings=5)


def make_helmet_sm(loc, mat, dark_mat, metal_mat, eye_mat, bone, col, parts,
                   has_hood=False, hood_mat=None, is_term=False):
    """Sculpted Space Marine Mark X / Terminator helmet facing -Y."""
    hx, hy, hz = loc
    # Neck collar seal
    make_cyl("sm_neck", 0.115, 0.105, 0.10, 10, loc=(hx, hy, hz - 0.02),
             mat=dark_mat, bone=bone, col=col, parts=parts, bevel_w=0.01)
    # Main cranium shell
    make_loft("sm_helm", [
        {"z": 0.00, "rx": 0.125, "ry": 0.145},
        {"z": 0.11, "rx": 0.138, "ry": 0.155, "oy": -0.012},
        {"z": 0.22, "rx": 0.124, "ry": 0.140},
        {"z": 0.29, "rx": 0.070, "ry": 0.088},
    ], segs=12, loc=(hx, hy, hz + 0.01), mat=mat, bone=bone, col=col, parts=parts, subsurf=1)
    # Angled brow ridge
    make_bevel_box("sm_brow", (0.21, 0.08, 0.042), loc=(hx, hy - 0.125, hz + 0.185),
                   rot_deg=(12, 0, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.012)
    # Armored snout & vox grill respirator
    make_bevel_box("sm_snout", (0.145, 0.11, 0.115), loc=(hx, hy - 0.125, hz + 0.078),
                   rot_deg=(14, 0, 0), mat=mat, bone=bone, col=col, parts=parts, bevel_w=0.018, taper_top=(0.82, 0.85))
    make_cyl("sm_vox", 0.048, 0.042, 0.055, 8, loc=(hx, hy - 0.18, hz + 0.068),
             rot_deg=(90, 0, 0), mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    # Ear pods
    for sx in (-0.135, 0.135):
        make_cyl(f"sm_ear_{sx:.2f}", 0.042, 0.036, 0.04, 8, loc=(hx + sx, hy, hz + 0.12),
                 rot_deg=(0, 90, 0), mat=metal_mat, bone=bone, col=col, parts=parts, bevel_w=0.006)
    # Recessed angry visor eye lenses
    for sx in (-0.052, 0.052):
        make_bevel_box(f"sm_eye_{sx:.2f}", (0.056, 0.036, 0.024),
                       loc=(hx + sx, hy - 0.148, hz + 0.148),
                       rot_deg=(0, 12 if sx > 0 else -12, -16 if sx > 0 else 16),
                       mat=eye_mat, bone=bone, col=col, parts=parts, bevel_w=0.004)
    # Iconic Dark Angels closed-back draped cloth cowl hood
    if has_hood and hood_mat is not None:
        make_hood_shell("sm_hood", 0.185, loc=(hx, hy + 0.01, hz + 0.135),
                        mat=hood_mat, bone=bone, col=col, parts=parts)


# ---------------------------------------------------------------------------
# Unit Builders
# ---------------------------------------------------------------------------

def build_space_marine(unit_id, is_chaos=False):
    col = ensure_collection(unit_id)
    parts = []

    primary = (0.08, 0.24, 0.14)
    secondary = (0.06, 0.17, 0.10)
    cloth_col = (0.09, 0.20, 0.12)
    trim_col = (0.72, 0.56, 0.22)
    glow_col = (0.20, 0.86, 0.98)
    eye_col = (0.96, 0.22, 0.16)
    is_term = False
    has_hood = True
    has_cape = False
    scale_mult = 1.0

    if unit_id == "azrael_varro":
        primary = (0.64, 0.58, 0.45)
        secondary = (0.48, 0.43, 0.34)
        cloth_col = (0.08, 0.22, 0.13)
        trim_col = (0.74, 0.56, 0.22)
        glow_col = (0.98, 0.76, 0.26)
        is_term, has_cape, scale_mult = True, True, 1.09
    elif unit_id == "iolan":
        primary = (0.08, 0.23, 0.14)
        secondary = (0.06, 0.16, 0.10)
        glow_col = (0.18, 0.84, 0.98)
        eye_col = (0.22, 0.88, 1.0)
    elif unit_id == "marek":
        primary = (0.66, 0.62, 0.54)
        secondary = (0.46, 0.43, 0.38)
        cloth_col = (0.09, 0.22, 0.13)
        trim_col = (0.66, 0.54, 0.26)
        glow_col = (0.20, 0.88, 0.46)
        eye_col = (0.20, 0.88, 0.46)
    elif unit_id == "rusk":
        primary = (0.09, 0.10, 0.13)
        secondary = (0.06, 0.06, 0.08)
        cloth_col = (0.12, 0.09, 0.11)
        trim_col = (0.60, 0.20, 0.18)
        glow_col = (0.64, 0.36, 0.96)
        has_cape = True
    elif unit_id == "soren":
        primary = (0.09, 0.24, 0.14)
        secondary = (0.06, 0.17, 0.10)
        trim_col = (0.72, 0.55, 0.22)
        glow_col = (0.96, 0.62, 0.20)
        has_hood, scale_mult = False, 1.05
    elif unit_id == "galen":
        primary = (0.11, 0.21, 0.40)
        secondary = (0.08, 0.15, 0.30)
        cloth_col = (0.56, 0.50, 0.39)
        trim_col = (0.72, 0.58, 0.26)
        glow_col = (0.28, 0.82, 0.98)
        eye_col = (0.36, 0.88, 1.0)
        has_cape = True
    elif unit_id == "heretic_astartes":
        primary = (0.34, 0.08, 0.09)
        secondary = (0.20, 0.05, 0.06)
        cloth_col = (0.13, 0.10, 0.10)
        trim_col = (0.62, 0.44, 0.20)
        glow_col = (0.94, 0.30, 0.12)
        eye_col = (0.96, 0.24, 0.12)
    elif unit_id == "chaos_havoc":
        primary = (0.26, 0.07, 0.13)
        secondary = (0.14, 0.05, 0.08)
        trim_col = (0.64, 0.48, 0.20)
        glow_col = (0.92, 0.24, 0.72)
        eye_col = (0.96, 0.22, 0.18)
        has_hood, scale_mult = False, 1.06
    elif unit_id == "fallen_lord":
        primary = (0.08, 0.08, 0.11)
        secondary = (0.05, 0.05, 0.08)
        cloth_col = (0.38, 0.06, 0.09)
        trim_col = (0.64, 0.48, 0.20)
        glow_col = (0.90, 0.18, 0.84)
        eye_col = (0.96, 0.18, 0.20)
        is_term, has_cape, scale_mult = True, True, 1.30

    armor = make_material(f"{unit_id}_armor", primary, metallic=0.10, roughness=0.68, use_ceramite_tex=True)
    armor_dark = make_material(f"{unit_id}_dark", secondary, metallic=0.14, roughness=0.72, use_ceramite_tex=True)
    metal = make_material(f"{unit_id}_metal", (0.20, 0.21, 0.23), metallic=0.70, roughness=0.46)
    trim = make_material(f"{unit_id}_trim", trim_col, metallic=0.62, roughness=0.42)
    cloth = make_material(f"{unit_id}_cloth", cloth_col, metallic=0.0, roughness=0.94)
    bone_mat = make_material(f"{unit_id}_bone", (0.66, 0.59, 0.46), metallic=0.02, roughness=0.82)
    glow = make_material(f"{unit_id}_glow", glow_col, metallic=0.05, roughness=0.30,
                         emission=glow_col, emission_strength=1.75)
    eye = make_material(f"{unit_id}_eye", eye_col, metallic=0.05, roughness=0.28,
                        emission=eye_col, emission_strength=1.95)

    # Legs (heavy flared Astartes greaves + armored knee blocks + wide sabatons)
    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        lx = side * 0.22
        make_loft(f"thigh_{bn}", [
            {"z": 0.48, "rx": 0.125, "ry": 0.130},
            {"z": 0.86, "rx": 0.145, "ry": 0.148},
        ], segs=10, loc=(lx, 0.0, 0.0), mat=armor_dark, bone=bn, col=col, parts=parts, subsurf=1)
        make_loft(f"greave_{bn}", [
            {"z": 0.11, "rx": 0.165, "ry": 0.175},
            {"z": 0.28, "rx": 0.148, "ry": 0.158},
            {"z": 0.52, "rx": 0.135, "ry": 0.142},
        ], segs=12, loc=(lx, 0.0, 0.0), mat=armor, bone=bn, col=col, parts=parts, subsurf=1)
        make_bevel_box(f"knee_{bn}", (0.175, 0.095, 0.165), loc=(lx, -0.145, 0.50),
                       mat=trim if unit_id in ("azrael_varro", "fallen_lord") else armor, bone=bn, col=col, parts=parts, bevel_w=0.028)
        make_bevel_box(f"boot_{bn}", (0.28, 0.42, 0.135), loc=(lx, -0.065, 0.068),
                       mat=armor, bone=bn, col=col, parts=parts, bevel_w=0.030, taper_top=(0.86, 0.88))

    # Pelvis belt, pouches, buckle, skull charm & loin tabard
    make_bevel_box("pelvis_belt", (0.58, 0.38, 0.165), loc=(0, 0, 0.88),
                   mat=armor_dark, bone="pelvis", col=col, parts=parts, bevel_w=0.028)
    make_bevel_box("belt_buckle", (0.16, 0.09, 0.14), loc=(0, -0.20, 0.88),
                   mat=trim, bone="pelvis", col=col, parts=parts, bevel_w=0.018)
    for px in (-0.25, 0.25):
        make_bevel_box(f"pouch_{px:.2f}", (0.13, 0.11, 0.15), loc=(px, -0.17, 0.86),
                       mat=metal, bone="pelvis", col=col, parts=parts, bevel_w=0.018)
    if has_hood or is_term or unit_id in ("galen", "marek"):
        make_cape("tabard_front", 0.27, 0.36, 0.62, -0.05,
                  loc=(0, -0.20, 0.85), rot_deg=(0, 0, 0), mat=cloth, bone="pelvis", col=col, parts=parts, folds=3)

    # Broad sculpted Space Marine Torso Cuirass
    chest_rx = 0.37 if is_term else 0.32
    chest_ry = 0.27 if is_term else 0.24
    make_loft("chest_cuirass", [
        {"z": 0.94, "rx": 0.22, "ry": 0.18},
        {"z": 1.15, "rx": chest_rx * 0.92, "ry": chest_ry * 0.92, "oy": -0.02},
        {"z": 1.38, "rx": chest_rx, "ry": chest_ry, "oy": -0.03},
        {"z": 1.50, "rx": chest_rx * 0.80, "ry": chest_ry * 0.78},
    ], segs=12, mat=armor, bone="torso", col=col, parts=parts, subsurf=1)
    # Flush contoured chest breastplate + beveled Aquila / Chaos emblem
    make_bevel_box("chest_plate", (chest_rx * 1.44, 0.10, 0.25), loc=(0, -chest_ry + 0.055, 1.30),
                   rot_deg=(6, 0, 0), mat=armor, bone="torso", col=col, parts=parts, bevel_w=0.032)
    make_wing_crest("aquila", -1, (0.02, -chest_ry - 0.015, 1.32), trim, "torso", col, parts, scale=0.52)
    make_wing_crest("aquila", 1, (-0.02, -chest_ry - 0.015, 1.32), trim, "torso", col, parts, scale=0.52)
    make_skull("chest_skull", (0, -chest_ry - 0.025, 1.30), 0.68, glow if is_chaos else trim, "torso", col, parts)

    # Raised Terminator / Gravis armored hood carapace (closed-back collar!)
    if is_term or unit_id in ("soren", "galen", "chaos_havoc"):
        make_hood_shell("hood_gorget", 0.255 if is_term else 0.215,
                        loc=(0, 0.03, 1.50), mat=armor, bone="torso", col=col, parts=parts, trim_mat=trim)

    # Detailed Vented Power Pack on back (+Y!)
    pack_y = chest_ry + 0.14
    make_bevel_box("power_pack", (0.44, 0.24, 0.44), loc=(0, pack_y, 1.28),
                   mat=armor_dark, bone="torso", col=col, parts=parts, bevel_w=0.030)
    make_bevel_box("pack_core", (0.22, 0.12, 0.28), loc=(0, pack_y + 0.12, 1.26),
                   mat=metal, bone="torso", col=col, parts=parts, bevel_w=0.018)
    for sx in (-0.22, 0.22):
        make_cyl(f"vent_arm_{sx:.2f}", 0.075, 0.088, 0.26, 10,
                 loc=(sx, pack_y + 0.02, 1.44), rot_deg=(0, 18 if sx > 0 else -18, 0),
                 mat=metal, bone="torso", col=col, parts=parts)
        make_sphere(f"vent_noz_{sx:.2f}", 0.072, loc=(sx * 1.16, pack_y + 0.02, 1.56),
                    mat=glow if (is_chaos and unit_id != "heretic_astartes") else trim, bone="torso", col=col, parts=parts, segs=10, rings=6)

    # Flowing pleated cape
    if has_cape:
        make_cape("cape_back", 0.56, 0.94, 1.28, 0.38,
                  loc=(0, chest_ry + 0.02, 1.44), rot_deg=(0, 0, 0), mat=cloth, bone="cape", col=col, parts=parts, folds=5)

    # Sculpted Helmet + optional Dark Angels hood / winged crest / Chaos horns
    make_helmet_sm((0, -0.02, 1.50), armor, armor_dark, metal, eye, "head", col, parts,
                   has_hood=has_hood, hood_mat=cloth, is_term=is_term)
    if unit_id in ("azrael_varro", "fallen_lord"):
        make_wing_crest("helm_wing", -1, (-0.11, 0.04, 1.72), trim, "head", col, parts, scale=0.92 if is_term else 0.78)
        make_wing_crest("helm_wing", 1, (0.11, 0.04, 1.72), trim, "head", col, parts, scale=0.92 if is_term else 0.78)
    if is_chaos:
        for sx in (-1.0, 1.0):
            make_loft(f"chaos_horn_{sx:.0f}", [
                {"z": 0.00, "rx": 0.046, "ry": 0.046},
                {"z": 0.14, "rx": 0.032, "ry": 0.032, "ox": sx * 0.08, "oy": -0.04},
                {"z": 0.28, "rx": 0.009, "ry": 0.009, "ox": sx * 0.14, "oy": -0.13},
            ], segs=8, loc=(sx * 0.12, 0.0, 1.70), mat=bone_mat, bone="head", col=col, parts=parts, subsurf=1)

    # Arms + Snugly Seated Solid Domed Warhammer Pauldrons (locally pivoted at shoulder & elbow!)
    p_rad = 0.24 if is_term else 0.21
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        ax = side * (chest_rx + 0.06)
        make_pauldron(f"pauldron_{bn}", p_rad, math.radians(170), 0.36 if is_term else 0.32,
                      loc=(ax, 0.0, 1.38), rot_deg=(0, side * 18, 0),
                      mat=armor, trim_mat=trim, bone=bn, col=col, parts=parts,
                      spikes=is_chaos, spike_mat=metal)
        # Upper arm hangs from shoulder (z=1.36 down to elbow z=1.08)
        make_loft(f"uarm_{bn}", [
            {"z": -0.28, "rx": 0.105, "ry": 0.108},
            {"z": 0.00, "rx": 0.125, "ry": 0.125},
        ], segs=10, loc=(ax + side * 0.02, 0.0, 1.36), mat=armor_dark, bone=bn, col=col, parts=parts, subsurf=1)
        # Solid elbow joint sphere connecting upper arm & forearm seamlessly
        make_sphere(f"elbow_{bn}", 0.112, loc=(ax + side * 0.02, 0.0, 1.08),
                    mat=metal, bone=bn, col=col, parts=parts, segs=8, rings=6)
        # Forearm pivots cleanly around the elbow at (ax, 0.0, 1.08) bent forward (-Y)!
        make_loft(f"gaunt_{bn}", [
            {"z": -0.32, "rx": 0.115, "ry": 0.118},
            {"z": 0.00, "rx": 0.102, "ry": 0.105},
        ], segs=10, loc=(ax + side * 0.02, 0.0, 1.08), rot_deg=(-58, 0, 0),
            mat=armor, bone=bn, col=col, parts=parts, subsurf=1)
        # Armored fist/gauntlet cuff at wrist end of bent forearm
        make_sphere(f"hand_{bn}", 0.095, loc=(ax + side * 0.02, -0.27, 0.91),
                    mat=metal, bone=bn, col=col, parts=parts, segs=8, rings=6)

    # Bespoke Hero & Chaos Weapons (facing -Y -> forward is -Y!)
    if unit_id in ("azrael_varro", "fallen_lord"):
        # Blazing Heavenfall / Daemon Greatsword held forward-up heroically (Right hand: -X)
        make_cyl("sword_grip", 0.034, 0.038, 0.28, 8, loc=(-0.48, -0.27, 0.90), rot_deg=(48, 0, -6), mat=trim, bone="arm_R", col=col, parts=parts)
        make_bevel_box("sword_guard", (0.34, 0.08, 0.075), loc=(-0.48, -0.36, 0.99), rot_deg=(48, 0, -6), mat=trim, bone="arm_R", col=col, parts=parts, bevel_w=0.015)
        make_blade("power_blade", 1.44 if unit_id == "fallen_lord" else 1.26, 0.17, 0.055, 0.02,
                   loc=(-0.48, -0.38, 1.01), rot_deg=(48, 0, -6), mat=glow, bone="arm_R", col=col, parts=parts)
        # Left wrist Storm Bolter (+X)
        make_bevel_box("storm_bolter", (0.18, 0.56, 0.16), loc=(0.48, -0.42, 0.98), mat=metal, bone="arm_L", col=col, parts=parts, bevel_w=0.022)
        for bx in (-0.042, 0.042):
            make_cyl(f"sb_barrel_{bx:.2f}", 0.028, 0.028, 0.24, 8, loc=(0.48 + bx, -0.78, 0.99), rot_deg=(90, 0, 0), mat=trim, bone="arm_L", col=col, parts=parts, bevel_w=0.004)
    elif unit_id in ("iolan", "heretic_astartes"):
        # Ribbed Plasma Incinerator / Chaos Bolter
        make_bevel_box("plasma_body", (0.17, 0.88, 0.21), loc=(-0.22, -0.48, 1.00), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.022)
        make_bevel_box("plasma_coil", (0.19, 0.42, 0.095), loc=(-0.22, -0.54, 1.11), mat=glow, bone="arm_R", col=col, parts=parts, bevel_w=0.016)
        make_cyl("plasma_muzzle", 0.050, 0.046, 0.26, 10, loc=(-0.22, -1.00, 1.02), rot_deg=(90, 0, 0), mat=metal, bone="arm_R", col=col, parts=parts)
        if unit_id == "heretic_astartes":
            make_blade("bayonet", 0.36, 0.075, 0.03, 0.0, loc=(-0.22, -0.96, 0.88), rot_deg=(-90, 0, 0), mat=trim, bone="arm_R", col=col, parts=parts)
    elif unit_id == "marek":
        # Apothecary Narthecium medical gauntlet + glowing emerald vial + servo-arm + Bolt Pistol
        make_bevel_box("narth_gaunt", (0.16, 0.42, 0.16), loc=(-0.44, -0.38, 0.98), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.020)
        make_cyl("narth_vial", 0.046, 0.046, 0.24, 10, loc=(-0.44, -0.42, 1.10), rot_deg=(90, 0, 0), mat=glow, bone="arm_R", col=col, parts=parts)
        make_cyl("servo_arm", 0.032, 0.036, 0.48, 8, loc=(-0.30, 0.14, 1.66), rot_deg=(-18, -12, 0), mat=metal, bone="torso", col=col, parts=parts)
        make_sphere("servo_lamp", 0.078, loc=(-0.34, 0.02, 1.88), mat=glow, bone="torso", col=col, parts=parts, segs=10, rings=6)
        make_bevel_box("bolt_pistol", (0.12, 0.38, 0.14), loc=(0.42, -0.36, 0.96), mat=metal, bone="arm_L", col=col, parts=parts, bevel_w=0.018)
    elif unit_id == "rusk":
        # Dual crackling Ravenwing triple-blade Lightning Claws
        for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
            for ox in (-0.055, 0.0, 0.055):
                make_blade(f"claw_{bn}_{ox:.2f}", 0.56, 0.048, 0.026, 0.06,
                           loc=(side * 0.44 + ox, -0.42, 0.94), rot_deg=(-72, 0, 0), mat=glow, bone=bn, col=col, parts=parts)
    elif unit_id == "soren":
        # Twin-Barrel Heavy Bolter + Brass Ammo Drum
        make_bevel_box("hb_body", (0.24, 0.96, 0.25), loc=(-0.22, -0.50, 1.00), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.026)
        for bz in (-0.05, 0.05):
            make_cyl(f"hb_bar_{bz:.2f}", 0.042, 0.042, 0.36, 10, loc=(-0.22, -1.04, 1.00 + bz), rot_deg=(90, 0, 0), mat=trim, bone="arm_R", col=col, parts=parts)
        make_cyl("hb_drum", 0.11, 0.11, 0.22, 10, loc=(-0.38, -0.42, 0.94), rot_deg=(0, 90, 0), mat=trim, bone="arm_R", col=col, parts=parts)
    elif unit_id == "galen":
        # Ornate Runic Winged Force Staff
        make_cyl("staff_shaft", 0.034, 0.038, 1.96, 10, loc=(-0.44, -0.32, 1.24), rot_deg=(12, 8, 0), mat=metal, bone="arm_R", col=col, parts=parts)
        make_wing_crest("staff_wing", -1, (-0.42, -0.50, 2.02), trim, "arm_R", col, parts, scale=0.64)
        make_wing_crest("staff_wing", 1, (-0.46, -0.50, 2.02), trim, "arm_R", col, parts, scale=0.64)
        make_sphere("staff_orb", 0.125, loc=(-0.44, -0.52, 2.22), mat=glow, bone="arm_R", col=col, parts=parts, segs=12, rings=8)
    elif unit_id == "chaos_havoc":
        # Massive Corrupted Warp Lascannon
        make_bevel_box("lc_body", (0.24, 1.06, 0.25), loc=(-0.22, -0.54, 1.00), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.025)
        make_cyl("lc_tube", 0.068, 0.056, 0.64, 10, loc=(-0.22, -1.10, 1.02), rot_deg=(90, 0, 0), mat=glow, bone="arm_R", col=col, parts=parts)
        make_cyl("lc_ring", 0.084, 0.084, 0.14, 10, loc=(-0.22, -1.32, 1.02), rot_deg=(90, 0, 0), mat=trim, bone="arm_R", col=col, parts=parts)

    # Apply uniform heroic scale across parts
    if abs(scale_mult - 1.0) > 0.001:
        for obj in parts:
            obj.location = obj.location * scale_mult
            obj.scale = obj.scale * scale_mult

    return parts, col, 2.15 * scale_mult, 0.90 * scale_mult


def build_ork(unit_id):
    col = ensure_collection(unit_id)
    parts = []
    is_boss = (unit_id == "ork_warboss")
    scale_mult = 1.0
    skin_col = (0.22, 0.34, 0.14)
    armor_col = (0.20, 0.19, 0.18)
    pants_col = (0.16, 0.12, 0.09)
    accent_col = (0.58, 0.44, 0.18)
    glow_col = (0.90, 0.32, 0.12)

    if unit_id == "ork_loota":
        scale_mult = 1.06
        armor_col = (0.16, 0.25, 0.38)
        accent_col = (0.68, 0.54, 0.22)
        glow_col = (0.20, 0.78, 0.90)
    elif unit_id == "ork_nob":
        scale_mult = 1.15
        skin_col = (0.19, 0.31, 0.12)
        armor_col = (0.18, 0.19, 0.20)
        accent_col = (0.68, 0.50, 0.18)
    elif unit_id == "ork_warboss":
        scale_mult = 1.44
        skin_col = (0.17, 0.28, 0.11)
        armor_col = (0.38, 0.09, 0.08)
        accent_col = (0.46, 0.42, 0.36)
        glow_col = (0.94, 0.34, 0.12)

    skin = make_material(f"{unit_id}_skin", skin_col, metallic=0.0, roughness=0.88)
    pants = make_material(f"{unit_id}_pants", pants_col, metallic=0.0, roughness=0.92)
    armor = make_material(f"{unit_id}_armor", armor_col, metallic=0.25, roughness=0.72, use_ceramite_tex=True)
    metal = make_material(f"{unit_id}_metal", (0.22, 0.21, 0.20), metallic=0.68, roughness=0.52)
    accent = make_material(f"{unit_id}_accent", accent_col, metallic=0.58, roughness=0.46)
    bone_mat = make_material(f"{unit_id}_bone", (0.66, 0.59, 0.44), metallic=0.0, roughness=0.84)
    glow = make_material(f"{unit_id}_glow", glow_col, metallic=0.05, roughness=0.35, emission=glow_col, emission_strength=1.55)
    eye = make_material(f"{unit_id}_eye", (0.96, 0.20, 0.12), metallic=0.05, roughness=0.30, emission=(0.96, 0.20, 0.12), emission_strength=1.9)

    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        lx = side * 0.23
        make_loft(f"ork_leg_{bn}", [
            {"z": 0.12, "rx": 0.135, "ry": 0.165},
            {"z": 0.46, "rx": 0.160, "ry": 0.160},
            {"z": 0.80, "rx": 0.168, "ry": 0.168},
        ], segs=10, loc=(lx, 0, 0), mat=armor if is_boss else pants, bone=bn, col=col, parts=parts, subsurf=1)
        make_bevel_box(f"ork_knee_{bn}", (0.19, 0.09, 0.16), loc=(lx, -0.15, 0.44), mat=metal, bone=bn, col=col, parts=parts, bevel_w=0.02)
        make_bevel_box(f"ork_boot_{bn}", (0.28, 0.40, 0.16), loc=(lx, -0.06, 0.08), mat=metal, bone=bn, col=col, parts=parts, bevel_w=0.03)

    # Belt + trophy skull buckle
    make_bevel_box("ork_belt", (0.58, 0.40, 0.17), loc=(0, 0, 0.80), mat=metal, bone="pelvis", col=col, parts=parts, bevel_w=0.028)
    make_skull("ork_buckle", (0, -0.23, 0.80), 0.95, bone_mat, "pelvis", col, parts)

    # Hunched brutal chest
    make_loft("ork_chest", [
        {"z": 0.84, "rx": 0.26, "ry": 0.21},
        {"z": 1.10, "rx": 0.37, "ry": 0.27, "oy": -0.05},
        {"z": 1.36, "rx": 0.44, "ry": 0.31, "oy": -0.10},
        {"z": 1.48, "rx": 0.30, "ry": 0.24, "oy": -0.12},
    ], segs=12, mat=armor, bone="torso", col=col, parts=parts, subsurf=1)

    if is_boss or unit_id == "ork_nob":
        for sx in (-0.28, 0.28):
            make_cyl(f"bosspole_{sx:.2f}", 0.038, 0.026, 0.80 if is_boss else 0.52, 6,
                     loc=(sx, 0.18, 1.56), rot_deg=(12, sx * 22, 0), mat=metal, bone="torso", col=col, parts=parts)
            make_skull(f"trophy_{sx:.2f}", (sx * 1.14, 0.25, 1.92 if is_boss else 1.76), 1.18, bone_mat, "torso", col, parts)
        if is_boss:
            make_bevel_box("rack_bar", (0.72, 0.09, 0.09), loc=(0, 0.22, 1.80), mat=metal, bone="torso", col=col, parts=parts, bevel_w=0.014)
            make_skull("trophy_mid", (0, 0.22, 1.94), 1.38, bone_mat, "torso", col, parts)

    # Brutal hunched Ork head + iron gob + curved tusks + optional horned helm
    make_sphere("ork_head", 0.20, loc=(0, -0.22, 1.46), scale=(1.08, 1.12, 0.92), mat=skin, bone="head", col=col, parts=parts)
    make_bevel_box("ork_gob", (0.29, 0.22, 0.12), loc=(0, -0.30, 1.36), mat=metal, bone="head", col=col, parts=parts, bevel_w=0.020)
    for sx in (-0.095, 0.095):
        make_cyl(f"ork_tusk_{sx:.2f}", 0.028, 0.006, 0.14, 6, loc=(sx, -0.40, 1.42), rot_deg=(24, 0, sx * 85), mat=bone_mat, bone="head", col=col, parts=parts, bevel_w=0.0)
        make_bevel_box(f"ork_eye_{sx:.2f}", (0.056, 0.04, 0.030), loc=(sx * 0.72, -0.40, 1.51),
                       mat=eye if unit_id != "ork_loota" else accent, bone="head", col=col, parts=parts, bevel_w=0.005)
    if is_boss or unit_id == "ork_nob":
        make_cyl("ork_helm", 0.22, 0.18, 0.16, 8, loc=(0, -0.20, 1.58), mat=armor, bone="head", col=col, parts=parts)
        for sx in (-1.0, 1.0):
            make_cyl(f"ork_horn_{sx:.0f}", 0.046, 0.010, 0.28, 6, loc=(sx * 0.21, -0.20, 1.66), rot_deg=(-12, sx * 48, 0), mat=bone_mat, bone="head", col=col, parts=parts, bevel_w=0.0)

    # Muscular arms + solid spiked scrap pauldrons (locally pivoted at shoulder & elbow!)
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        ax = side * 0.45
        make_pauldron(f"ork_p_{bn}", 0.23, math.radians(170), 0.35, loc=(ax, -0.06, 1.32), rot_deg=(0, side * 20, 0),
                      mat=armor, trim_mat=metal, bone=bn, col=col, parts=parts, spikes=True, spike_mat=metal)
        # Upper arm from shoulder down to elbow
        make_loft(f"ork_uarm_{bn}", [
            {"z": -0.26, "rx": 0.130, "ry": 0.132},
            {"z": 0.00, "rx": 0.138, "ry": 0.138},
        ], segs=10, loc=(ax + side * 0.02, -0.06, 1.28), mat=skin, bone=bn, col=col, parts=parts, subsurf=1)
        # Elbow cap + thick forearm bent forward toward weapons (-Y)
        make_sphere(f"ork_elbow_{bn}", 0.125, loc=(ax + side * 0.02, -0.06, 1.02),
                    mat=metal if is_boss else skin, bone=bn, col=col, parts=parts, segs=8, rings=6)
        make_loft(f"ork_farm_{bn}", [
            {"z": -0.28, "rx": 0.135, "ry": 0.138},
            {"z": 0.00, "rx": 0.125, "ry": 0.125},
        ], segs=10, loc=(ax + side * 0.02, -0.06, 1.02), rot_deg=(-62, 0, 0), mat=skin, bone=bn, col=col, parts=parts, subsurf=1)
        make_sphere(f"ork_fist_{bn}", 0.115, loc=(ax + side * 0.02, -0.31, 0.89),
                    mat=skin, bone=bn, col=col, parts=parts, segs=8, rings=6)

    if unit_id == "ork_boy":
        make_blade("choppa", 0.94, 0.23, 0.055, 0.08, loc=(-0.50, -0.34, 0.86), rot_deg=(-48, 0, -8),
                   mat=metal, bone="arm_R", col=col, parts=parts, jagged=True)
        make_bevel_box("slugga", (0.14, 0.44, 0.16), loc=(0.48, -0.38, 0.84), mat=metal, bone="arm_L", col=col, parts=parts, bevel_w=0.022)
    elif unit_id == "ork_loota":
        make_bevel_box("deffgun", (0.24, 1.00, 0.26), loc=(-0.24, -0.56, 0.94), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.028)
        make_cyl("deff_barrel", 0.082, 0.082, 0.36, 10, loc=(-0.24, -1.14, 0.94), rot_deg=(90, 0, 0), mat=glow, bone="arm_R", col=col, parts=parts)
        make_bevel_box("loota_pack", (0.48, 0.26, 0.46), loc=(0, 0.32, 1.18), mat=armor, bone="torso", col=col, parts=parts, bevel_w=0.026)
    else:
        make_bevel_box("rotary_body", (0.24, 0.90, 0.24), loc=(-0.48, -0.56, 0.92), mat=accent if is_boss else metal, bone="arm_R", col=col, parts=parts, bevel_w=0.026)
        bcnt = 4 if is_boss else 2
        for bi in range(bcnt):
            ang = bi * (math.tau / bcnt)
            make_cyl(f"rot_bar_{bi}", 0.036, 0.036, 0.46, 8,
                     loc=(-0.48 + math.cos(ang) * 0.055, -1.12, 0.92 + math.sin(ang) * 0.055),
                     rot_deg=(90, 0, 0), mat=metal, bone="arm_R", col=col, parts=parts)
        # Weathered riveted steel Power Klaw (+X left arm)
        make_bevel_box("klaw_fist", (0.30, 0.40, 0.30), loc=(0.48, -0.34, 0.88), mat=armor, bone="arm_L", col=col, parts=parts, bevel_w=0.028)
        for pz in (-0.10, 0.10):
            make_blade(f"klaw_prong_{pz:.2f}", 0.48, 0.10, 0.055, 0.04,
                       loc=(0.48, -0.52, 0.88 + pz), rot_deg=(-84 if pz < 0 else -96, 0, 0),
                       mat=metal, bone="arm_L", col=col, parts=parts)
        if is_boss:
            make_bevel_box("klaw_core", (0.12, 0.18, 0.10), loc=(0.48, -0.50, 0.88), mat=glow, bone="arm_L", col=col, parts=parts, bevel_w=0.012)

    if abs(scale_mult - 1.0) > 0.001:
        for obj in parts:
            obj.location = obj.location * scale_mult
            obj.scale = obj.scale * scale_mult

    return parts, col, 1.92 * scale_mult, 0.80 * scale_mult


def build_cultist():
    col = ensure_collection("cultist")
    parts = []
    robe = make_material("cult_robe", (0.36, 0.11, 0.16), metallic=0.0, roughness=0.94)
    mask = make_material("cult_mask", (0.72, 0.68, 0.56), metallic=0.02, roughness=0.72)
    metal = make_material("cult_metal", (0.24, 0.24, 0.26), metallic=0.72, roughness=0.46)
    eye = make_material("cult_eye", (0.38, 0.96, 0.42), emission=(0.38, 0.96, 0.42), emission_strength=1.8)

    make_loft("cult_skirt", [
        {"z": 0.02, "rx": 0.36, "ry": 0.32},
        {"z": 0.44, "rx": 0.25, "ry": 0.23},
        {"z": 0.86, "rx": 0.19, "ry": 0.17},
    ], segs=12, mat=robe, bone="pelvis", col=col, parts=parts, subsurf=1)
    make_loft("cult_torso", [
        {"z": 0.82, "rx": 0.19, "ry": 0.15},
        {"z": 1.28, "rx": 0.25, "ry": 0.19},
    ], segs=10, mat=robe, bone="torso", col=col, parts=parts, subsurf=1)
    make_sphere("cult_head", 0.145, loc=(0, -0.06, 1.44), mat=mask, bone="head", col=col, parts=parts)
    make_hood_shell("cult_hood", 0.185, loc=(0, 0.01, 1.44), mat=robe, bone="head", col=col, parts=parts)
    for sx in (-0.05, 0.05):
        make_sphere(f"cult_eye_{sx:.2f}", 0.028, loc=(sx, -0.195, 1.46), mat=eye, bone="head", col=col, parts=parts, segs=6, rings=5)
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        make_cyl(f"cult_arm_{bn}", 0.072, 0.062, 0.44, 8, loc=(side * 0.27, -0.10, 1.04), rot_deg=(28, 0, 0), mat=robe, bone=bn, col=col, parts=parts)
    make_bevel_box("autogun", (0.085, 0.80, 0.11), loc=(-0.18, -0.46, 0.94), mat=metal, bone="arm_R", col=col, parts=parts, bevel_w=0.014)
    return parts, col, 1.72, 0.78


def build_tyranid(is_boss=False):
    uid = "broodlord" if is_boss else "genestealer"
    col = ensure_collection(uid)
    parts = []
    scale_mult = 1.44 if is_boss else 1.0
    chitin = make_material(f"{uid}_chitin", (0.18, 0.08, 0.28) if is_boss else (0.14, 0.11, 0.26),
                           metallic=0.05, roughness=0.46, coat=0.35, coat_rough=0.36)
    flesh = make_material(f"{uid}_flesh", (0.29, 0.18, 0.36) if is_boss else (0.23, 0.19, 0.34),
                          metallic=0.0, roughness=0.80)
    claw = make_material(f"{uid}_claw", (0.56, 0.13, 0.17), metallic=0.05, roughness=0.48, coat=0.25)
    glow_col = (0.26, 0.86, 0.42) if is_boss else (0.84, 0.24, 0.56)
    glow = make_material(f"{uid}_glow", glow_col, emission=glow_col, emission_strength=1.45)

    for side, bn in ((-1.0, "leg_R"), (1.0, "leg_L")):
        lx = side * 0.22
        make_cyl(f"nid_thigh_{bn}", 0.085, 0.115, 0.46, 8, loc=(lx, -0.06, 0.62), rot_deg=(28, 0, 0), mat=flesh, bone=bn, col=col, parts=parts)
        make_cyl(f"nid_shin_{bn}", 0.062, 0.082, 0.48, 8, loc=(lx, 0.04, 0.28), rot_deg=(-24, 0, 0), mat=chitin, bone=bn, col=col, parts=parts)
        make_blade(f"nid_foot_{bn}", 0.34, 0.12, 0.06, 0.05, loc=(lx, -0.02, 0.04), rot_deg=(-90, 0, 0), mat=claw, bone=bn, col=col, parts=parts)

    # Segmented curved alien tail (+Y)
    make_loft("nid_tail", [
        {"z": 0.00, "rx": 0.16, "ry": 0.14},
        {"z": 0.28, "rx": 0.11, "ry": 0.10, "oy": 0.26},
        {"z": 0.56, "rx": 0.06, "ry": 0.06, "oy": 0.54},
        {"z": 0.80, "rx": 0.02, "ry": 0.02, "oy": 0.72},
    ], segs=8, loc=(0, 0.16, 0.76), rot_deg=(68, 0, 0), mat=chitin, bone="pelvis", col=col, parts=parts, subsurf=1)

    # Ribbed predatory torso
    make_loft("nid_torso", [
        {"z": 0.84, "rx": 0.18, "ry": 0.16},
        {"z": 1.12, "rx": 0.29, "ry": 0.24, "oy": -0.06},
        {"z": 1.40, "rx": 0.35, "ry": 0.28, "oy": -0.14},
    ], segs=10, mat=flesh, bone="torso", col=col, parts=parts, subsurf=1)
    for i in range(3):
        make_pauldron(f"nid_cara_{i}", 0.24, math.radians(200), 0.24,
                      loc=(0, 0.04 - i * 0.05, 1.06 + i * 0.16), rot_deg=(42, 0, 0),
                      mat=chitin, trim_mat=None, bone="torso", col=col, parts=parts)
        if is_boss:
            make_cyl(f"nid_spine_{i}", 0.05, 0.010, 0.36, 6,
                     loc=(0, 0.20 - i * 0.06, 1.14 + i * 0.18), rot_deg=(38, 0, 0),
                     mat=claw, bone="torso", col=col, parts=parts, bevel_w=0.0)

    # Elongated domed Tyranid cranium + bioluminescent Broodlord crest
    make_loft("nid_skull", [
        {"z": 0.00, "rx": 0.14, "ry": 0.16},
        {"z": 0.14, "rx": 0.18, "ry": 0.27, "oy": -0.04},
        {"z": 0.26, "rx": 0.14, "ry": 0.36, "oy": 0.10},
    ], segs=12, loc=(0, -0.26, 1.44), rot_deg=(16, 0, 0), mat=chitin, bone="head", col=col, parts=parts, subsurf=1)
    if is_boss:
        make_sphere("brood_crest", 0.17, loc=(0, -0.20, 1.66), scale=(0.82, 1.32, 0.62), mat=glow, bone="head", col=col, parts=parts, segs=10, rings=7)
    for sx in (-0.11, 0.11):
        make_sphere(f"nid_eye_{sx:.2f}", 0.036, loc=(sx, -0.44, 1.54), mat=glow, bone="head", col=col, parts=parts, segs=6, rings=5)

    # 4 Jointed Scything Talon & Rending Claw Arms!
    talon_len = 0.78 if is_boss else 0.62
    for side, bn in ((-1.0, "arm_R"), (1.0, "arm_L")):
        # Upper scything talon
        make_cyl(f"nid_uarm_{bn}", 0.056, 0.076, 0.40, 8, loc=(side * 0.40, -0.26, 1.38), rot_deg=(62, side * 16, side * 24), mat=flesh, bone=bn, col=col, parts=parts)
        make_blade(f"nid_talon_{bn}", talon_len, 0.11, 0.045, 0.24, loc=(side * 0.50, -0.48, 1.46), rot_deg=(-114, side * 12, 0), mat=claw, bone=bn, col=col, parts=parts)
        # Lower rending claws
        make_cyl(f"nid_larm_{bn}", 0.048, 0.064, 0.34, 8, loc=(side * 0.30, -0.26, 1.08), rot_deg=(56, side * 8, 0), mat=flesh, bone="torso", col=col, parts=parts)
        make_blade(f"nid_rclaw_{bn}", talon_len * 0.76, 0.09, 0.038, 0.18, loc=(side * 0.32, -0.48, 0.98), rot_deg=(-88, 0, 0), mat=claw, bone="torso", col=col, parts=parts)

    if abs(scale_mult - 1.0) > 0.001:
        for obj in parts:
            obj.location = obj.location * scale_mult
            obj.scale = obj.scale * scale_mult

    return parts, col, 1.88 * scale_mult, 0.80 * scale_mult


# ---------------------------------------------------------------------------
# Armature Rigging & 6 Skeletal NLA Animations
# ---------------------------------------------------------------------------

def create_rig_and_bind(unit_id, parts, col, pelvis_z):
    arm_data = bpy.data.armatures.new(f"{unit_id}_Armature")
    arm_obj = bpy.data.objects.new(f"{unit_id}_Rig", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    def add_bone(name, head, tail, parent=None):
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent is not None:
            b.parent = parent
        return b

    b_root = add_bone("root", (0, 0, 0), (0, 0, 0.25))
    b_pelvis = add_bone("pelvis", (0, 0, pelvis_z), (0, 0, pelvis_z + 0.18), b_root)
    b_torso = add_bone("torso", (0, 0, pelvis_z + 0.18), (0, 0, pelvis_z + 0.56), b_pelvis)
    add_bone("head", (0, 0, pelvis_z + 0.56), (0, 0, pelvis_z + 0.84), b_torso)
    add_bone("arm_R", (-0.36, 0, pelvis_z + 0.44), (-0.42, 0, pelvis_z + 0.10), b_torso)
    add_bone("arm_L", (0.36, 0, pelvis_z + 0.44), (0.42, 0, pelvis_z + 0.10), b_torso)
    add_bone("cape", (0, 0.24, pelvis_z + 0.50), (0, 0.36, pelvis_z - 0.10), b_torso)
    add_bone("leg_R", (-0.22, 0, pelvis_z), (-0.22, 0, 0.08), b_pelvis)
    add_bone("leg_L", (0.22, 0, pelvis_z), (0.22, 0, 0.08), b_pelvis)

    bpy.ops.object.mode_set(mode='OBJECT')

    # Apply modifiers & bind each rigid mesh part to its exact bone at weight 1.0
    for obj in parts:
        apply_all_modifiers(obj)
        bone_name = str(obj.get("bone", "torso"))
        vg = obj.vertex_groups.new(name=bone_name)
        if len(obj.data.vertices) > 0:
            vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
        obj.parent = arm_obj
        mod = obj.modifiers.new(name="Armature", type='ARMATURE')
        mod.object = arm_obj

    return arm_obj


def add_nla_action(arm_obj, action_name, keyframes, fps=24):
    """
    keyframes: dict of frame -> dict of bone_name -> (loc_tuple_or_None, rot_euler_deg_tuple_or_None)
    """
    act = bpy.data.actions.new(name=action_name)
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = act

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)

    for frame, bone_map in sorted(keyframes.items()):
        for pb in arm_obj.pose.bones:
            loc, rot_deg = bone_map.get(pb.name, (None, None))
            if loc is not None:
                pb.location = Vector(loc)
            else:
                pb.location = Vector((0, 0, 0))
            if rot_deg is not None:
                pb.rotation_euler = Euler([math.radians(a) for a in rot_deg], 'XYZ')
            else:
                pb.rotation_euler = Euler((0, 0, 0), 'XYZ')
            pb.keyframe_insert(data_path="location", frame=frame)
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = action_name
    strip = track.strips.new(action_name, int(min(keyframes.keys())), act)
    strip.name = action_name
    arm_obj.animation_data.action = None


def author_animations(arm_obj):
    # 1. Idle (looping subtle heroic breathing)
    add_nla_action(arm_obj, "idle", {
        1: {},
        25: {
            "pelvis": ((0, 0, 0.025), None),
            "torso": (None, (2.2, 0, 0)),
            "head": (None, (-1.8, 4.0, 0)),
            "arm_R": (None, (-3.0, 0, 2.0)),
            "arm_L": (None, (2.5, 0, -2.0)),
            "cape": (None, (5.0, 0, 0)),
        },
        49: {},
    })
    # 2. Walk (heavy armored march)
    add_nla_action(arm_obj, "walk", {
        1: {
            "pelvis": ((0, 0, 0.04), None),
            "leg_L": (None, (28, 0, 0)),
            "leg_R": (None, (-28, 0, 0)),
            "arm_R": (None, (22, 0, 0)),
            "arm_L": (None, (-22, 0, 0)),
            "torso": (None, (6, 5, 0)),
            "cape": (None, (18, 0, 0)),
        },
        13: {
            "pelvis": ((0, 0, 0.04), None),
            "leg_L": (None, (-28, 0, 0)),
            "leg_R": (None, (28, 0, 0)),
            "arm_R": (None, (-22, 0, 0)),
            "arm_L": (None, (22, 0, 0)),
            "torso": (None, (6, -5, 0)),
            "cape": (None, (22, 0, 0)),
        },
        25: {
            "pelvis": ((0, 0, 0.04), None),
            "leg_L": (None, (28, 0, 0)),
            "leg_R": (None, (-28, 0, 0)),
            "arm_R": (None, (22, 0, 0)),
            "arm_L": (None, (-22, 0, 0)),
            "torso": (None, (6, 5, 0)),
            "cape": (None, (18, 0, 0)),
        },
    })
    # 3. Attack (recoil / forward swing)
    add_nla_action(arm_obj, "attack", {
        1: {},
        7: {
            "torso": (None, (-8, -14, 0)),
            "arm_R": (None, (-42, 0, 10)),
            "arm_L": (None, (-18, 0, 0)),
        },
        12: {
            "pelvis": ((0, -0.10, 0), None),
            "torso": (None, (12, 16, 0)),
            "arm_R": (None, (28, 0, -6)),
        },
        19: {},
    })
    # 4. Stun (iconic Chaos Gate kneeling slumped pose!)
    add_nla_action(arm_obj, "stun", {
        1: {
            "pelvis": ((0, 0, -0.26), None),
            "torso": (None, (28, -4, 0)),
            "head": (None, (22, 6, 0)),
            "arm_R": (None, (18, 0, 14)),
            "arm_L": (None, (20, 0, -14)),
            "leg_R": (None, (-24, 0, 0)),
            "leg_L": (None, (30, 0, 0)),
        },
        17: {
            "pelvis": ((0, 0, -0.29), None),
            "torso": (None, (31, 4, 0)),
            "head": (None, (26, -6, 0)),
            "arm_R": (None, (22, 0, 18)),
            "arm_L": (None, (22, 0, -18)),
            "leg_R": (None, (-24, 0, 0)),
            "leg_L": (None, (30, 0, 0)),
        },
        33: {
            "pelvis": ((0, 0, -0.26), None),
            "torso": (None, (28, -4, 0)),
            "head": (None, (22, 6, 0)),
            "arm_R": (None, (18, 0, 14)),
            "arm_L": (None, (20, 0, -14)),
            "leg_R": (None, (-24, 0, 0)),
            "leg_L": (None, (30, 0, 0)),
        },
    })
    # 5. Execute (heroic overhead cleave leap)
    add_nla_action(arm_obj, "execute", {
        1: {},
        8: {
            "pelvis": ((0, 0.08, 0.22), None),
            "torso": (None, (-16, -22, 0)),
            "arm_R": (None, (-118, 0, 12)),
            "cape": (None, (28, 0, 0)),
        },
        14: {
            "pelvis": ((0, -0.22, -0.04), None),
            "torso": (None, (24, 18, 0)),
            "arm_R": (None, (42, 0, -8)),
            "cape": (None, (36, 0, 0)),
        },
        25: {},
    })
    # 6. Death (collapse backward)
    add_nla_action(arm_obj, "death", {
        1: {},
        10: {
            "pelvis": ((0, 0.14, -0.10), (-26, 0, 0)),
            "torso": (None, (-18, 10, 0)),
            "arm_R": (None, (-40, 0, 32)),
            "arm_L": (None, (-40, 0, -32)),
        },
        28: {
            "pelvis": ((0, 0.65, -0.58), (-88, 0, 6)),
            "torso": (None, (-6, 8, 0)),
            "arm_R": (None, (-24, 0, 48)),
            "arm_L": (None, (-18, 0, -52)),
        },
    })


def export_glb(out_path):
    rna_keys = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
    desired = {
        "filepath": out_path,
        "export_format": "GLB",
        "use_selection": False,
        "export_yup": True,
        "export_apply": False,
        "export_texcoords": True,
        "export_normals": True,
        "export_tangents": False,
        "export_materials": "EXPORT",
        "export_vertex_color": "MATERIAL",
        "export_all_vertex_colors": True,
        "export_animations": True,
        "export_nla_strips": True,
        "export_nla_strips_merged_animation_name": "",
        "export_optimize_animation_size": False,
        "export_skins": True,
        "export_influence_nb": 4,
    }
    filtered = {k: v for k, v in desired.items() if k in rna_keys}
    bpy.ops.export_scene.gltf(**filtered)


# ---------------------------------------------------------------------------
# Main Batch Generation (All 16 Units)
# ---------------------------------------------------------------------------

UNIT_LIST = [
    ("azrael_varro", "sm_hero"),
    ("iolan", "sm_hero"),
    ("marek", "sm_hero"),
    ("rusk", "sm_hero"),
    ("soren", "sm_hero"),
    ("galen", "sm_hero"),
    ("heretic_astartes", "sm_chaos"),
    ("chaos_havoc", "sm_chaos"),
    ("fallen_lord", "sm_chaos"),
    ("ork_boy", "ork"),
    ("ork_loota", "ork"),
    ("ork_nob", "ork"),
    ("ork_warboss", "ork"),
    ("cultist", "cultist"),
    ("genestealer", "tyranid"),
    ("broodlord", "tyranid_boss"),
]


def main():
    print(f"[BLENDER PIPELINE] Blender {bpy.app.version_string} -> {OUT_DIR}")
    bpy.context.scene.render.fps = 24
    for unit_id, kind in UNIT_LIST:
        clear_scene()
        bpy.context.scene.render.fps = 24
        if kind == "sm_hero":
            parts, col, total_h, pelvis_z = build_space_marine(unit_id, is_chaos=False)
        elif kind == "sm_chaos":
            parts, col, total_h, pelvis_z = build_space_marine(unit_id, is_chaos=True)
        elif kind == "ork":
            parts, col, total_h, pelvis_z = build_ork(unit_id)
        elif kind == "cultist":
            parts, col, total_h, pelvis_z = build_cultist()
        elif kind == "tyranid":
            parts, col, total_h, pelvis_z = build_tyranid(is_boss=False)
        else:
            parts, col, total_h, pelvis_z = build_tyranid(is_boss=True)

        # Apply modifiers before baking AO so crevices & beveled edges get rich wash shading!
        for obj in parts:
            apply_all_modifiers(obj)
        bake_vertex_ao_and_paint(parts, total_height=total_h)

        arm_obj = create_rig_and_bind(unit_id, parts, col, pelvis_z)
        author_animations(arm_obj)

        out_path = os.path.join(OUT_DIR, f"{unit_id}.glb")
        export_glb(out_path)
        size_kb = os.path.getsize(out_path) / 1024.0 if os.path.exists(out_path) else 0.0
        print(f"  [EXPORTED] {unit_id}.glb ({size_kb:.1f} KB, {len(parts)} parts)")

    print("[BLENDER PIPELINE] ALL 16 MODELS COMPLETE.")


if __name__ == "__main__":
    main()
