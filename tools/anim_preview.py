"""
Quick Workbench filmstrip preview of every action inside a rigged GLB (animation QA).

Usage:
    blender --background --python tools/anim_preview.py -- <glb> <out_dir> [tag]
Produces <out_dir>/anim_<tag>_<n>.png sheets (8 clips x 6 frames each, 3/4 front view).
"""

import math
import os
import shutil
import sys
import tempfile
import numpy as np
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
GLB = os.path.abspath(argv[0])
OUT = os.path.abspath(argv[1])
TAG = argv[2] if len(argv) > 2 else "preview"
FRAMES = 6
CELL_W, CELL_H = 360, 460
ROWS_PER_SHEET = 4
os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
scene = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
ad = arm.animation_data_create()
for tr in list(ad.nla_tracks):
    tr.mute = True

scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x, scene.render.resolution_y = CELL_W * 2, CELL_H * 2
scene.render.resolution_percentage = 50
scene.render.image_settings.file_format = "PNG"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "SINGLE"
sh.single_color = (0.78, 0.76, 0.70)
sh.show_cavity = True
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.09, 0.10, 0.12, 1.0)

bpy.ops.mesh.primitive_plane_add(size=6.0, location=(0, 0.1, -0.02))
floor = bpy.context.active_object
fm = bpy.data.materials.new("FloorMat")
fm.diffuse_color = (0.22, 0.23, 0.26, 1.0)
floor.data.materials.append(fm)

cd = bpy.data.cameras.new("PreviewCam")
cd.lens = 55
cam = bpy.data.objects.new("PreviewCam", cd)
scene.collection.objects.link(cam)
scene.camera = cam
ang = math.radians(-38.0)
radius, tz = 4.7, 1.0
cam.location = Vector((math.sin(ang) * radius, -math.cos(ang) * radius, tz + 0.55))
cam.rotation_euler = (Vector((0, 0.1, tz)) - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()

actions = sorted(bpy.data.actions, key=lambda a: a.name)
tmp = tempfile.mkdtemp(prefix="da_anim_prev_")
sheet = None
row = 0
sheet_idx = 0
for ai, act in enumerate(actions):
    ad.action = act
    if hasattr(ad, "action_slot") and getattr(act, "slots", None):
        try:
            ad.action_slot = act.slots[0]
        except Exception:
            pass
    f0, f1 = act.frame_range
    if row == 0:
        sheet = np.zeros((CELL_H * ROWS_PER_SHEET, CELL_W * FRAMES, 4), dtype=np.float32)
        sheet[:, :, 3] = 1.0
        sheet[:, :, :3] = 0.07
    print(f"[PREVIEW] {act.name} frames {f0}-{f1}")
    for fi in range(FRAMES):
        fr = f0 + (f1 - f0) * fi / (FRAMES - 1)
        scene.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr))
        bpy.context.view_layer.update()
        fp = os.path.join(tmp, "f.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(fp)
        w, h = im.size
        px = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))
        bpy.data.images.remove(im)
        if (w, h) != (CELL_W, CELL_H):
            ys = np.linspace(0, h - 1, CELL_H).astype(int)
            xs = np.linspace(0, w - 1, CELL_W).astype(int)
            px = px[ys][:, xs]
        # Blender image rows are bottom-up; sheet rows are laid out bottom-up too (row 0 = top clip)
        r_top = ROWS_PER_SHEET - 1 - row
        sheet[r_top * CELL_H:(r_top + 1) * CELL_H, fi * CELL_W:(fi + 1) * CELL_W] = px
    row += 1
    if row == ROWS_PER_SHEET or ai == len(actions) - 1:
        out_img = bpy.data.images.new(f"S{sheet_idx}", width=CELL_W * FRAMES, height=CELL_H * ROWS_PER_SHEET, alpha=False)
        out_img.pixels.foreach_set(sheet.ravel())
        p = os.path.join(OUT, f"anim_{TAG}_{sheet_idx}.png")
        out_img.filepath_raw = p
        out_img.file_format = "PNG"
        out_img.save()
        bpy.data.images.remove(out_img)
        print(f"[PREVIEW] saved {p}")
        sheet_idx += 1
        row = 0
shutil.rmtree(tmp, ignore_errors=True)
