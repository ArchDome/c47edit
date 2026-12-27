"""Headless Blender: a turntable of a weapon - N frames of the model turning once about its vertical centre axis, for the
load screen's spinning object (c47menu loadscreen.rs; packed by tools/turntable_pack.py).

J:\\GameDev\\Blender\\blender.exe -b --factory-startup -P blender_turntable.py -- OUT_DIR MODEL.glb [MODEL2.glb ...]
    [--drop REGEX] [--dedupe] [--frames 48] [--size 256] [--tilt 12] [--key 3.5] [--fill 1.0] [--rim 2.0] [--ambient 0.35] [--mirror]
  --drop     delete objects whose node name matches (e.g. ^Silencer$: the Silverballer's silencer)
  --align    object / mesh-data name regex whose long axis becomes horizontal (e.g. ^Slide$: the slide = level)
  --tilt     camera elevation in degrees (0 = side-on)
  --dedupe   in every mesh, of two same-facing coplanar faces that overlap (planes within --dedupe-eps, default 0.05
             model units) the smaller is lifted --dedupe-lift (0.02) along its normal: the Slide's own duplicates (top of
             the slide) and the grip medallion's emblem z-fought at every angle (Q30, playtest 041 "shimmers and
             z-fighting"). Nothing is deleted. Shipped turntable: --dedupe
  --dist / --only   camera distance in model reaches (default 20; orthographic, so the picture is the same - only the
             depth values move: tests/test_turntable_zfight.py renders twice and counts the pixels that change = depth
             fights) / render only these frame numbers ("0,30,60")
  --mirror   mirror the model left-right first: the game's models (c47_to_glb) keep the engine's left-handed axes, so
             the owner's Silverballer.glb renders as its mirror image - "CUSTOM SLIDE" / "CALIBER .45" and the Hitman
             logo on the slide read backwards (playtest 030). Shipped turntable: --mirror.
  --key / --fill / --rim / --ambient   the lighting (sun strengths, world background) - simple, fixed in the world
             (the model turns, the lights don't)
Writes OUT_DIR/frame_000.png .. (RGBA, transparent background, square). The model is aligned like
blender_render_weapon.py (long axis horizontal, slide up) and centred on its bounding box; frame 0 = muzzle right.
"""
import bpy, sys, re, argparse, os, math
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("glb", nargs="+")
ap.add_argument("--drop", default=""); ap.add_argument("--frames", type=int, default=48); ap.add_argument("--size", type=int, default=256)
ap.add_argument("--align", default=""); ap.add_argument("--tilt", type=float, default=12.0)
ap.add_argument("--key", type=float, default=3.5); ap.add_argument("--fill", type=float, default=1.0)
ap.add_argument("--rim", type=float, default=2.0); ap.add_argument("--ambient", type=float, default=0.35)
ap.add_argument("--mirror", action="store_true")
ap.add_argument("--dist", type=float, default=20.0); ap.add_argument("--only", default="")
ap.add_argument("--dedupe", action="store_true"); ap.add_argument("--dedupe-eps", type=float, default=0.05); ap.add_argument("--dedupe-lift", type=float, default=0.02)
a = ap.parse_args(argv)
os.makedirs(a.out, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
for f in a.glb: bpy.ops.import_scene.gltf(filepath=f)
if a.drop:
    for o in list(bpy.context.scene.objects):
        if re.search(a.drop, o.name):
            for c in list(o.children_recursive) + [o]: bpy.data.objects.remove(c, do_unlink=True)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if a.dedupe:
    # Q30 (playtest 041: the load-screen Silverballer "appears to have shimmers and z-fighting"). "Silverballer Slide.glb"
    # has faces lying on other faces of the same mesh (the top of the slide; Silverballer.glb's grip medallion too); the depth
    # test picks a different one at every angle, so a sliver along the slide flickered frame to frame (found by rendering
    # the same frame at two camera distances: only those pixels change). Pairs of same-facing coplanar faces of one mesh
    # that overlap (one's centre inside the other, planes within --dedupe-eps world units) are found.
    import bmesh
    def inside(p, f):
        s = None; pts = [v.co for v in f.verts]
        for i in range(len(pts)):
            t = (pts[(i + 1) % len(pts)] - pts[i]).cross(p - pts[i]).dot(f.normal)
            if abs(t) < 1e-9: continue
            if s is None: s = t > 0
            elif (t > 0) != s: return False
        return True
    for o in meshes:
        bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
        w = bmesh.new(); w.from_mesh(o.data); w.transform(o.matrix_world); w.faces.ensure_lookup_table()   # judged in world units
        fs = [(f, f.calc_center_median(), f.calc_area(), {v.index for v in f.verts}) for f in w.faces]
        small = set()
        for i, (f, c, ar, vs) in enumerate(fs):
            for g, cg, ag, vg in fs[i + 1:]:
                if vs & vg or f.normal.dot(g.normal) < 0.99: continue     # same facing only (back-to-back = a thin plate's two sides)
                if abs((c - g.verts[0].co).dot(g.normal)) > a.dedupe_eps: continue
                if inside(c, g) or inside(cg, f): small.add(f.index if ar < ag else g.index)
        # the smaller face (a decal - the grip medallion's emblem - or a patch) is lifted off the bigger one along its
        # normal by --dedupe-lift world units: it wins at every angle; nothing is deleted (deleting opened holes)
        Mi = o.matrix_world.inverted_safe().to_3x3(); lift = {}
        for i in small:
            for v in w.faces[i].verts: lift[v.index] = w.faces[i].normal * a.dedupe_lift
        bm.verts.ensure_lookup_table()
        for vi, d in lift.items(): bm.verts[vi].co += Mi @ d
        bm.to_mesh(o.data); o.data.update()
        print("DEDUPE", o.name, ":", len(small), "of", len(fs), "faces lifted")
if a.mirror:                                         # x -> -x for the whole model (Blender renders negative scale with the faces right)
    flip = bpy.data.objects.new("mirror", None); bpy.context.scene.collection.objects.link(flip)
    for o in list(bpy.context.scene.objects):
        if o.parent is None and o is not flip: o.parent = flip
    flip.scale = (-1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

def world_verts(objs):
    out = []
    for o in objs:
        M = o.matrix_world
        out += [tuple(M @ v.co) for v in o.data.vertices]
    return np.array(out) if out else np.zeros((0, 3))

allv = world_verts(meshes)
al = [o for o in meshes if a.align and (re.search(a.align, o.name) or re.search(a.align, o.data.name) or (o.parent and re.search(a.align, o.parent.name)))]
av = world_verts(al) if al else allv
c = av.mean(0)
_, _, vt = np.linalg.svd(av - c, full_matrices=False)
X, Y = vt[0], vt[1]
if ((allv - c) @ Y).mean() > 0: Y = -Y              # grip down
low = allv[((allv - c) @ Y) < np.percentile((allv - c) @ Y, 30)]
if ((low - c) @ X).mean() > 0: X = -X               # muzzle right
Z = np.cross(X, Y)
R = Matrix(np.array([X, Y, Z]).tolist())
to_blender = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))  # aligned (x right, y up, z to camera) -> Blender (x, -y view, z up)
inner = bpy.data.objects.new("inner", None); bpy.context.scene.collection.objects.link(inner)
for o in list(bpy.context.scene.objects):                # every root (the mirror's empty too) turns with "inner"
    if o.parent is None and o is not inner: o.parent = inner
inner.matrix_world = (to_blender @ R).to_4x4() @ Matrix.Translation(Vector(-c))
bpy.context.view_layer.update()
pts = world_verts(meshes); mn, mx = pts.min(0), pts.max(0); ctr = (mn + mx) / 2
inner.matrix_world = Matrix.Translation(Vector(-ctr)) @ inner.matrix_world      # bounding-box centre at the origin
turn = bpy.data.objects.new("turn", None); bpy.context.scene.collection.objects.link(turn)
inner.parent = turn
bpy.context.view_layer.update()
pts = world_verts(meshes); mn, mx = pts.min(0), pts.max(0)
reach = float(np.sqrt((pts[:, 0] ** 2 + pts[:, 1] ** 2).max()))   # the widest it gets while turning
height = float(max(abs(mn[2]), abs(mx[2])))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
bpy.context.scene.collection.objects.link(cam); bpy.context.scene.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2 * max(reach, height + reach * math.sin(math.radians(a.tilt))) * 1.04
t = math.radians(a.tilt); dist = a.dist * reach
cam.location = (0, -dist * math.cos(t), dist * math.sin(t)); cam.rotation_euler = (math.pi / 2 - t, 0, 0)
cam.data.clip_end = 100 * reach

def sun(rot, energy):
    l = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    l.data.energy = energy; l.rotation_euler = rot; bpy.context.scene.collection.objects.link(l)
sun((math.radians(55), 0, math.radians(-25)), a.key)
sun((math.radians(110), 0, math.radians(30)), a.fill)
sun((math.radians(-60), 0, math.radians(180)), a.rim)
world = bpy.data.worlds.new("w"); bpy.context.scene.world = world
world.use_nodes = True; world.node_tree.nodes["Background"].inputs[1].default_value = a.ambient

s = bpy.context.scene
s.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"
s.render.film_transparent = True
s.render.resolution_x = s.render.resolution_y = a.size
s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
s.view_settings.view_transform = "Standard"
for i in ([int(x) for x in a.only.split(",")] if a.only else range(a.frames)):
    turn.rotation_euler = (0, 0, 2 * math.pi * i / a.frames)
    s.render.filepath = os.path.join(a.out, "frame_%03d.png" % i)
    bpy.ops.render.render(write_still=True)
print("TURNTABLE", a.out, a.frames, a.size)
