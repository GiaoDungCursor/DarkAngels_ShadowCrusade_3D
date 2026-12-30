"""
Renders crisp 512x512 Grimdark 3D bust portraits directly from the actual
shipped .glb models in assets/models/custom/ so every HUD / War Room /
Armory / Cutscene portrait matches the exact live 3D character model.

Also writes a 3x3 visual verification contact sheet.
"""

import math
import os
import sys
import bpy
import numpy as np
from mathutils import Vector

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(PROJECT_ROOT, "assets", "models", "custom")
OUT_DIR = os.path.join(PROJECT_ROOT, "assets", "images", "portraits")
SHEET_PATH = r"C:\Users\Admin\.gemini\antigravity\brain\f4f34b2f-8bc9-4728-a487-1e1dcefbf91f\qa_captures\portraits_v2_contact_sheet.png"

# (portrait_filename, glb_filename, yaw_deg, focus_z_frac, cam_dist_mult, lens_mm, key_col, rim_col, bg_col, exposure)
# yaw_deg: 0 = front (-Y), negative = camera shifted left of front (-X, -Y) showing front-3/4 right-side profile
PORTRAITS = [
    ("azrael_varro.png",   "azrael_varro.glb",  24.0, 0.72, 0.76, 62.0, (1.00, 0.90, 0.72), (0.35, 0.92, 0.72), (0.012, 0.016, 0.013), 0.78, 0.04),
    ("iolan.png",          "iolan.glb",         22.0, 0.89, 0.82, 60.0, (0.94, 0.96, 1.00), (0.18, 0.85, 1.00), (0.008, 0.016, 0.022), 0.82, 0.22),
    ("marek.png",          "marek.glb",        -20.0, 0.75, 0.74, 62.0, (1.00, 0.95, 0.86), (0.28, 0.96, 0.58), (0.010, 0.018, 0.014), 0.65, 0.04),
    ("rusk.png",           "rusk.glb",         -14.0, 0.85, 0.82, 60.0, (0.90, 0.94, 1.00), (0.96, 0.28, 0.36), (0.014, 0.010, 0.018), 1.02, 0.20),
    ("soren.png",          "soren.glb",        -22.0, 0.86, 0.78, 62.0, (1.00, 0.92, 0.78), (0.98, 0.68, 0.28), (0.013, 0.015, 0.012), 0.80, 0.04),
    ("galen.png",          "galen.glb",         34.0, 0.80, 0.78, 62.0, (0.88, 0.94, 1.00), (0.58, 0.42, 1.00), (0.010, 0.013, 0.026), 0.88, 0.04),
    ("boss_grimjaw.png",   "ork_warboss.glb",   14.0, 0.77, 0.78, 56.0, (1.00, 0.82, 0.60), (1.00, 0.32, 0.14), (0.026, 0.009, 0.006), 0.75, 0.04),
    ("boss_malakor.png",   "fallen_lord.glb",  -18.0, 0.71, 0.78, 60.0, (0.92, 0.88, 1.00), (0.92, 0.22, 0.84), (0.020, 0.007, 0.024), 0.92, 0.04),
    ("boss_patriarch.png", "broodlord.glb",    -14.0, 0.77, 0.88, 54.0, (0.84, 0.98, 0.86), (0.76, 0.28, 0.96), (0.008, 0.018, 0.014), 0.85, 0.04),
]


def setup_cycles(samples=40):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = False
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.refresh_devices()
        for dev_type in ("CUDA", "OPTIX"):
            matches = [d for d in prefs.devices if d.type == dev_type]
            if matches:
                prefs.compute_device_type = dev_type
                for d in prefs.devices:
                    d.use = (d.type == dev_type)
                scene.cycles.device = 'GPU'
                return
    except Exception:
        pass
    scene.cycles.device = 'CPU'


def get_mesh_aabb(objs):
    mins = Vector((1e9, 1e9, 1e9))
    maxs = Vector((-1e9, -1e9, -1e9))
    found = False
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        if o.type != 'MESH':
            continue
        found = True
        eo = o.evaluated_get(depsgraph)
        mw = eo.matrix_world
        for corner in eo.bound_box:
            wc = mw @ Vector(corner)
            mins.x = min(mins.x, wc.x)
            mins.y = min(mins.y, wc.y)
            mins.z = min(mins.z, wc.z)
            maxs.x = max(maxs.x, wc.x)
            maxs.y = max(maxs.y, wc.y)
            maxs.z = max(maxs.z, wc.z)
    if not found:
        return Vector((0, 0, 0)), Vector((1, 1, 2))
    return mins, maxs


def make_area_light(name, loc, target, energy, color, size):
    ld = bpy.data.lights.new(name, type='AREA')
    ld.energy = energy
    ld.color = color
    ld.size = size
    lo = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = Vector(loc)
    lo.rotation_euler = (Vector(target) - Vector(loc)).normalized().to_track_quat('-Z', 'Y').to_euler()
    return lo


def render_one(out_name, glb_name, yaw_deg, focus_z_frac, dist_mult, lens_mm, key_col, rim_col, bg_col, exposure, elev_mult=0.04, size=512):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_cycles(samples=40)
    scene = bpy.context.scene
    scene.render.resolution_x = size
    scene.render.resolution_y = size
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        scene.view_settings.view_transform = 'Filmic'
    scene.view_settings.exposure = exposure

    glb_path = os.path.join(MODEL_DIR, glb_name)
    bpy.ops.import_scene.gltf(filepath=glb_path)

    # Set idle frame if available so weapons/heads are in natural heroic pose
    for obj in bpy.data.objects:
        if obj.type == 'ARMATURE' and obj.animation_data:
            idle_act = next((a for a in bpy.data.actions if "idle" in a.name.lower()), None)
            if idle_act is not None:
                obj.animation_data.action = idle_act
                scene.frame_set(1)
    bpy.context.view_layer.update()

    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    mins, maxs = get_mesh_aabb(meshes)
    h = max(0.5, maxs.z - mins.z)
    cx = (mins.x + maxs.x) * 0.5
    cy = (mins.y + maxs.y) * 0.5
    cz = mins.z + h * focus_z_frac
    print(f"[PORTRAIT] {out_name} <- {glb_name}: size=({maxs.x-mins.x:.2f}, {maxs.y-mins.y:.2f}, {h:.2f}) target=({cx:.2f}, {cy:.2f}, {cz:.2f})")

    # Atmospheric dark backdrop
    w = bpy.data.worlds.new("PortraitWorld")
    scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (bg_col[0], bg_col[1], bg_col[2], 1.0)
        bg.inputs["Strength"].default_value = 1.0

    target = Vector((cx, cy, cz))
    yaw = math.radians(yaw_deg)
    dist = h * dist_mult
    cam_pos = target + Vector((math.sin(yaw) * dist, -math.cos(yaw) * dist, h * elev_mult))

    cd = bpy.data.cameras.new("PortraitCam")
    cd.lens = lens_mm
    cd.clip_start = 0.05
    cd.clip_end = 100.0
    cam = bpy.data.objects.new("PortraitCam", cd)
    scene.collection.objects.link(cam)
    cam.location = cam_pos
    cam.rotation_euler = (target - cam_pos).normalized().to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam

    # Dramatic 3-point Grimdark portrait lighting
    make_area_light("Key", target + Vector((-dist * 1.1, -dist * 1.35, h * 0.55)), target, 95.0, key_col, h * 0.9)
    make_area_light("Fill", target + Vector((dist * 1.45, -dist * 0.95, h * 0.12)), target, 34.0, (0.72, 0.84, 1.0), h * 1.1)
    make_area_light("Rim", target + Vector((dist * 0.95, dist * 1.25, h * 0.48)), target, 140.0, rim_col, h * 0.75)
    # Soft top kicker so helmet crests & halos glint cleanly
    make_area_light("TopKicker", target + Vector((0.0, -dist * 0.35, h * 1.10)), target, 42.0, key_col, h * 0.65)

    out_path = os.path.join(OUT_DIR, out_name)
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    return out_path


def build_contact_sheet(paths, cell=360):
    os.makedirs(os.path.dirname(SHEET_PATH), exist_ok=True)
    tiles = []
    for p in paths:
        img = bpy.data.images.load(p)
        arr = np.array(img.pixels[:], dtype=np.float32).reshape((img.size[1], img.size[0], 4))
        bpy.data.images.remove(img)
        tiles.append(arr)
    # Flip vertically in 3x3 layout (row 0 = top row of Blender image array = last row in memory)
    h, w, _ = tiles[0].shape
    rows = []
    for r in (2, 1, 0):
        rows.append(np.concatenate(tiles[r * 3:(r + 1) * 3], axis=1))
    grid = np.concatenate(rows, axis=0)
    # Add thin gold dividers
    gold = np.array([0.76, 0.60, 0.28, 1.0], dtype=np.float32)
    for c in (1, 2):
        grid[:, c * w - 3:c * w + 3, :] = gold
    for r in (1, 2):
        grid[r * h - 3:r * h + 3, :, :] = gold
    out_img = bpy.data.images.new("PortraitSheet", width=w * 3, height=h * 3, alpha=False)
    out_img.pixels.foreach_set(grid.ravel())
    out_img.filepath_raw = SHEET_PATH
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[PORTRAIT SHEET] Saved {SHEET_PATH}")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    rendered = []
    for cfg in PORTRAITS:
        rendered.append(render_one(*cfg, size=512))
    build_contact_sheet(rendered)
    print("[PORTRAITS] ALL 9 COMPLETE.")


if __name__ == "__main__":
    main()
