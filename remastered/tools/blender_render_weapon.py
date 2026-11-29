"""Headless Blender: render a weapon .glb side-on (muzzle right, grip down) with transparent background.

J:\\GameDev\\Blender\\blender.exe -b --factory-startup -P blender_render_weapon.py -- MODEL.glb OUT.png
    [--exclude REGEX] [--align REGEX] [--width 2048] [--flip-side]
  --exclude  delete faces whose material name matches (e.g. Beretta92_03 = silencer)
  --align    mesh-data name regex whose long axis becomes horizontal (e.g. the slide, 1460.023)
"""
import bpy, bmesh, sys, re, argparse
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("glb"); ap.add_argument("out")
ap.add_argument("--exclude", default=""); ap.add_argument("--align", default="")
ap.add_argument("--width", type=int, default=2048); ap.add_argument("--flip-side", action="store_true")
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a.glb)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]

# drop excluded material faces
if a.exclude:
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data)
        kill = [f for f in bm.faces if f.material_index < len(o.material_slots)
                and o.material_slots[f.material_index].material
                and re.search(a.exclude, o.material_slots[f.material_index].material.name, re.I)]
        if kill:
            bmesh.ops.delete(bm, geom=kill, context="FACES"); bm.to_mesh(o.data)
        bm.free()

def world_verts(objs):
    out = []
    for o in objs:
        M = o.matrix_world
        out += [tuple(M @ v.co) for v in o.data.vertices]
    return np.array(out) if out else np.zeros((0, 3))

allv = world_verts(meshes)
alignobjs = [o for o in meshes if a.align and (re.search(a.align, o.data.name) or re.search(a.align, o.name))]
av = world_verts(alignobjs) if alignobjs else allv
c = av.mean(0)
_, _, vt = np.linalg.svd(av - c, full_matrices=False)
X, Y = vt[0], vt[1]                                  # long axis, second axis
# up: slide sits above the rest of the gun
if ((allv - c) @ Y).mean() > 0: Y = -Y              # bulk of gun (grip) goes down
# muzzle right: the grip (lowest third) is at the rear
low = allv[((allv - c) @ Y) < np.percentile((allv - c) @ Y, 30)]
if ((low - c) @ X).mean() > 0: X = -X
Z = np.cross(X, Y)
if a.flip_side:
    X = -X; Z = -Z
R = Matrix(np.array([X, Y, Z]).tolist())             # rows: world -> aligned (x right, y up, z towards camera)
root = bpy.data.objects.new("root", None); bpy.context.scene.collection.objects.link(root)
for o in meshes:
    if o.parent is None:
        o.parent = root
# aligned frame -> Blender view: screen x = X, screen up = Blender Z, camera looks along +Y from -Y
to_blender = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
root.matrix_world = (to_blender @ R).to_4x4() @ Matrix.Translation(Vector(-c))
bpy.context.view_layer.update()

pts = world_verts(meshes)
mn, mx = pts.min(0), pts.max(0); ctr = (mn + mx) / 2
w, h = mx[0] - mn[0], mx[2] - mn[2]
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = max(w, h) * 1.04
cam.location = (ctr[0], mn[1] - 10 * max(w, h), ctr[2]); cam.rotation_euler = (np.pi / 2, 0, 0)
cam.data.clip_end = 100 * max(w, h)

def sun(rot, energy):
    l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    l.data.energy = energy; l.rotation_euler = rot; bpy.context.scene.collection.objects.link(l)
sun((np.radians(55), 0, np.radians(-25)), 3.5)     # key: from top-front
sun((np.radians(110), 0, np.radians(30)), 1.0)     # fill from below-front
sun((np.radians(-60), 0, np.radians(180)), 2.0)    # rim from behind/top

world = bpy.data.worlds.new("w"); bpy.context.scene.world = world
world.use_nodes = True; world.node_tree.nodes["Background"].inputs[1].default_value = 0.35

s = bpy.context.scene
s.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
s.render.film_transparent = True
s.render.resolution_x = a.width; s.render.resolution_y = max(16, int(a.width * h / w * 1.04 / 1.04))
s.render.resolution_y = int(a.width * (h * 1.04) / (max(w, h) * 1.04)) if w >= h else a.width
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
s.view_settings.view_transform = "Standard"
s.render.filepath = a.out
bpy.ops.render.render(write_still=True)
print("RENDERED", a.out, s.render.resolution_x, s.render.resolution_y)
