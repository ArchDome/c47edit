"""Top-down level map: geometry, walkable grid, patrol routes, guards' view cones, zones (tasks/notes/levelmap.md).

    python tools/levelmap.py C4_1 [C1_2 ...]            static map -> tools/test-results/levelmap/C4_1.png
    python tools/levelmap.py C4_1 --live 60              + a headless game: everyone's position / facing / view
                                                           cone after 60 s of game time, trails of the whole run
    python tools/levelmap.py C4_1 --live 60 --gif        + an animated GIF (one frame every --every s, default 2)
Options: --zip PATH (a level zip instead of the TEST install / clean install copy), --mpp M (metres per pixel, default
auto: the long side ~2600 px), --cut Y (ignore geometry above Y cm: roofs / upper decks; default from the zone file),
--crop x0,z0,x1,z1 (cm), --zone NAME (crop to a zone of the zone file), --hero x,z (put 47 there for --live),
--no-pf, --no-zones, --out DIR.

Static layers (no game): the level's meshes rasterised from above into a height map (highest surface below the cut),
drawn as hill shade + height tint; alpha-textured faces (leaves, foliage cards) as a green "foliage" tint; the
pathfinder's walkable cells (ZPathFinder2 rooms placed on their ground objects, see pf_cells); water (faces whose
texture name says water / river / sea); the characters' start positions; patrol routes (every script variable of a
character that refers to a ZConditionList / ZLIST of point objects, plus single GuardPoint-style posts); zones from
tools/levelmap_zones/<LEVEL>.json. Live layer: tools/re/headless.py positions of every scripted character and 47.

Map convention: +X to the right (east), +Z up (north), Y is height (cm). The game has no compass: "north" = +Z.
Library use (the jungle radio): load_zones(tag) and zone_at(zones, x, z) -> the named zone at a world position.
"""
import json, math, os, re, struct, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47lvl as L, c47spk as S, c47mesh as M

def _main_checkout():
    """The main checkout (holds the clean install and the shared TEST install); a worktree may only have junctions."""
    import subprocess
    try:
        common = subprocess.run(["git", "-C", C47, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, timeout=10).stdout.strip()
        if common: return os.path.dirname(os.path.normpath(common))
    except (OSError, subprocess.SubprocessError):
        pass
    return C47
MAIN = _main_checkout()
FRESH = os.path.join(MAIN, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(HERE, "test-results", "levelmap")
ZONES_DIR = os.path.join(HERE, "levelmap_zones")
CHAPTERS = {"C0": "C0_Training", "C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel",
            "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}

# Sight per script (relaxed range m, alert range m, horizontal FOV deg). From the scan in
# tasks/notes/detection-tuning.md section 3: Guard.sdl 30 / 50, the engine's default cone 140 x 90 deg.
SIGHT_DEFAULT = (30, 50, 140)
SIGHT = [(r"sniper", (45, 45, 140)), (r"GuardDog|HarbourDog", (30, 50, 270)), (r"^Enemy|Boris|C4_1_Columbian", (30, 35, 140)),
         (r"^C4_2_", (25, 35, 140)), (r"Ivan", (5, 50, 140)), (r"C1_1_BlueLotusMember", (20, 20, 140)),
         (r"Pedestrian|Civilian|Guest|Waiter|Tribe|Indian|Chief|Brother|Driver|Negotiator", (0, 0, 140))]


def font(size, bold=False):
    for n in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans.ttf"):
        try: return ImageFont.truetype(n, size)
        except OSError: pass
    return ImageFont.load_default(size)


# ------------------------------------------------------------------ level data
def level_zip(tag, explicit=None):
    if explicit: return explicit
    ch = CHAPTERS[tag[:2]]
    for base in (os.environ.get("C47_GAME"), os.path.join(C47, "build", "Hitman Codename 47 TEST"),
                 os.path.join(MAIN, "build", "Hitman Codename 47 TEST"), FRESH):
        if base and os.path.isfile(os.path.join(base, ch, tag + ".zip")): return os.path.join(base, ch, tag + ".zip")
    raise FileNotFoundError(tag)


class Level:
    """Objects with world matrices (row vectors: world = local @ M, translation in row 3; cm, Y up)."""
    def __init__(self, zpath):
        self.zpath = zpath
        self.lv = lv = L.open_level(zpath)
        self.byid = lv.byid
        byc = {id(o.chunk): o for o in lv.objects}
        self.parent = {}
        def walk(ch, pid):
            for sc in ch.subchunks:
                o = byc[id(sc)]; self.parent[o.id] = pid; walk(sc, o.id)
        for t in ("PLCP", "TORP"):
            c = lv.root.find(t)
            if c is not None: walk(c, 0)
        self.world = {}
        for o in lv.objects:                              # depth-first order: parents first
            r = L.get_rot(lv, o); p = L.get_pos(lv, o)
            loc = np.array([r[0] + [0.0], r[1] + [0.0], r[2] + [0.0], list(p) + [1.0]])
            pw = self.world.get(self.parent.get(o.id))
            self.world[o.id] = loc if pw is None else loc @ pw
        self.full = {o.id: "/".join(o.path + [o.name]) for o in lv.objects}

    def pos(self, oid): return tuple(self.world[oid][3][:3])

    def yaw(self, oid):
        """Facing in degrees on the map: 0 = +Z (north), 90 = +X (east). An object's forward axis is its z row."""
        f = self.world[oid][2]
        return math.degrees(math.atan2(f[0], f[2]))

    def is_clip(self, oid): return self.byid[oid].path[:1] == ["<clip>"]

    def texture_names(self):
        """texture id -> name (Pack.PAL / PackRepeat.PAL headers: id u32, h u16, w u16, mips, flags, random, name)."""
        out = {}
        try:
            packs = L.packs(self.lv)
        except Exception:
            return out
        for k, ch in packs.items():
            if k not in ("PAL", "DXT"): continue
            for sc in getattr(ch, "subchunks", []) or []:
                d = sc.maindata
                if len(d) < 20: continue
                tid = struct.unpack_from("<I", d, 0)[0]
                e = d.find(b"\0", 20)
                if e > 20: out.setdefault(tid, d[20:e].decode("latin-1", "replace"))
        return out


def _skip_mesh(lev, o):
    if lev.is_clip(o.id): return True
    p = o.path
    if p and p[0] == "Characters": return True
    if o.classname.startswith("ZItem") or o.classname in ("ZTRACKLNKOBJ", "ZT1OBJ", "ZIKLNKOBJ"): return True
    if SKIP_NAMES.search(lev.full[o.id]): return True
    return False


# sky domes, cloud layers, the distant backdrop, invisible collision boxes (ColiBox: some sit at y = -10 km)
SKIP_NAMES = re.compile(r"BackDrop|(^|/)Sky|Cloud|Coli_?Box|SuperfarLOD", re.I)


# leaves, fronds, grass: foliage even where the face has no alpha flag
PLANT_TEX = re.compile(r"Leaf|Leaves|Bush|Fern|Plant|Grass|Palm|Frond|Branch|Vine|Hedge", re.I)


def triangles(lev):
    """All scene triangles in world space: (tri (N,3,3) float32, alpha (N,) bool, water (N,) bool)."""
    lv = lev.lv
    texn = lev.texture_names()
    water_ids = {t for t, n in texn.items() if re.search(r"water", n, re.I) and not re.search(r"barrel|^Pis", n, re.I)}
    tris, alph, texs, objs = [], [], [], []
    cache = {}
    for o in lv.objects:
        if not M.has_mesh(lv, o) or _skip_mesh(lev, o): continue
        p = lv.header(o.hoff)
        if not p[10] or not (p[11] or p[12]): continue
        k = (p[6], p[7], p[8], p[9], p[10], p[11], p[12])
        if k not in cache:
            m = M.mesh_raw(lv, o)
            v = np.frombuffer(m["verts"], dtype="<f4").reshape(-1, 3).astype(np.float64)
            t = np.frombuffer(m["tris"], dtype="<u2").reshape(-1, 3).astype(np.int64) // 2
            q = np.frombuffer(m["quads"], dtype="<u2").reshape(-1, 4).astype(np.int64) // 2
            faces = [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]
            fl = np.array([f[0] for f in faces] + [0] * (len(t) + len(q) - len(faces)), dtype=np.int64)[:len(t) + len(q)]
            tx = np.array([f[2] if f[0] & 0x30 else -1 for f in faces] + [-1] * (len(t) + len(q) - len(faces)),
                          dtype=np.int64)[:len(t) + len(q)]
            idx = np.concatenate([t, q[:, [0, 1, 2]], q[:, [0, 2, 3]]]) if len(q) else t
            fa = np.concatenate([fl[:len(t)], fl[len(t):], fl[len(t):]]) if len(q) else fl[:len(t)]
            ft = np.concatenate([tx[:len(t)], tx[len(t):], tx[len(t):]]) if len(q) else tx[:len(t)]
            idx = np.clip(idx, 0, len(v) - 1)
            cache[k] = (v, idx, (fa & 0x200) != 0, ft)
        v, idx, a, ft = cache[k]
        if not len(idx): continue
        wv = np.c_[v, np.ones(len(v))] @ lev.world[o.id]
        tris.append(wv[:, :3][idx].astype(np.float32)); alph.append(a); texs.append(ft); objs.append(np.full(len(idx), o.id))
    if not tris: return np.zeros((0, 3, 3), np.float32), np.zeros(0, bool), np.zeros(0, bool)
    tex = np.concatenate(texs); alpha = np.concatenate(alph)
    water = np.isin(tex, list(water_ids)) if water_ids else np.zeros(len(tex), bool)
    plant_ids = [t for t, n in texn.items() if PLANT_TEX.search(n)]
    alpha |= np.isin(tex, plant_ids)
    lev.tri_tex = tex; lev.tri_obj = np.concatenate(objs); lev.texn = texn
    # untextured faces are the invisible helpers in every level checked (C4_1 PathFinder_Pos / PlantBox / trunk
    # collision, C2_2 NoWalkBox / Patrol* markers, C1_2 InsideBound / positions): leave them out of the picture
    lev.tri_helper = tex < 0
    return np.concatenate(tris), alpha, water


def pf_cells(lev):
    """Walkable cells of the pathfinder: (N,3) world positions + the cell size (cm). A room's leaf centre is in grid
    units (c47edit PathfinderInfo: centerX, centerZ, centerY; resolution x, y, z) from the room's min corner, in the
    space of the ground object the room instance is named after ("<zip path>\\<object name>")."""
    import c47pf
    for o in lev.lv.objects:
        if o.classname == "ZPathFinder2":
            rooms, inst = c47pf.parse_full(o.dbl.entries[14][2]); break
    else:
        return np.zeros((0, 3)), 80.0
    bypath = {}
    for oid, f in lev.full.items(): bypath.setdefault(f, oid)
    out = []; res = 80.0
    for name, ri in inst:
        key = name.replace("\\", "/")
        oid = bypath.get(key)
        if oid is None:
            hits = [i for f, i in bypath.items() if f.endswith("/" + key) or f.endswith(key)]
            if len(hits) != 1: continue
            oid = hits[0]
        rm = rooms[ri]
        if not rm["leaves"]: continue
        lf = np.array(rm["leaves"], dtype=np.float64)          # centerX, centerZ, centerY
        mn = np.array(rm["min"]); rs = np.array(rm["res"]); res = float(rs[0])
        loc = np.c_[mn[0] + lf[:, 0] * rs[0], mn[1] + lf[:, 2] * rs[1], mn[2] + lf[:, 1] * rs[2], np.ones(len(lf))]
        out.append((loc @ lev.world[oid])[:, :3])
    return (np.concatenate(out) if out else np.zeros((0, 3))), res


def _sight(script):
    for rx, v in SIGHT:
        if re.search(rx, script, re.I): return v
    return SIGHT_DEFAULT


def _script(o):
    try:
        d, names = L.script_vars(o)
    except Exception:
        return None, [], None
    return str(d.entries[0][2]).replace("\\", "/").split("/")[-1], names, d


def _ref_var(lev, d, names, var):
    if var not in names or 2 + names.index(var) >= len(d.entries): return None
    e = d.entries[2 + names.index(var)]
    return e[2] if e[0] == S.T_REF and e[2] in lev.byid else None


def characters(lev):
    """Scripted characters (track-link objects outside <clip>): name, script, pos, yaw, sight, refs."""
    out = []
    for o in lev.lv.objects:
        if o.classname not in ("ZTRACKLNKOBJ",) or lev.is_clip(o.id): continue
        scr, names, d = _script(o)
        if not scr: continue
        pos, yaw, placed = lev.pos(o.id), lev.yaw(o.id), "level"
        if abs(pos[0]) < 1000 and abs(pos[2]) < 1000:
            # parked at the origin (C2_2): the script puts him on his GuardPoint at start
            gp = _ref_var(lev, d, names, "GuardPoint")
            if gp: pos, yaw, placed = lev.pos(gp), lev.yaw(gp), "GuardPoint"
            else: placed = "parked"         # spawned / moved in later by a script (C2_2 harbour soldiers)
        out.append({"id": o.id, "path": lev.full[o.id], "script": scr, "pos": pos, "yaw": yaw, "placed": placed,
                    "sight": _sight(scr), "group": o.path[-2] if len(o.path) > 1 else "",
                    "name": o.path[-1] if o.path else o.name})
    counts = {}
    for c in out: counts[c["name"]] = counts.get(c["name"], 0) + 1
    for c in out:
        if counts[c["name"]] > 1 and c["group"]: c["name"] = c["group"] + "/" + c["name"]
        c["hostile"] = c["sight"][0] > 0
    return out


ROUTE_SKIP = re.compile(r"Area|PiggyBack|Gate|Guards$|Help|Safe|Escape", re.I)


def routes(lev, chars):
    """Patrol routes: a character's script variable that refers to a ZConditionList / ZLIST whose entries are point
    objects (C4_1 WayPoints, C2_2 GuardPointList, C1_2 Pedestrian PathList2). Characters sharing one list share one
    route. Posts: a GuardPoint-style single point (drawn as a square)."""
    byid = lev.byid
    lists = {}; posts = []
    for c in chars:
        o = byid[c["id"]]
        scr, names, d = _script(o)
        for i, n in enumerate(names):
            if 2 + i >= len(d.entries): break
            e = d.entries[2 + i]
            if e[0] != S.T_REF or not e[2] or e[2] not in byid: continue
            t = byid[e[2]]
            if t.classname in ("ZConditionList", "ZLIST") and not ROUTE_SKIP.search(n) and not ROUTE_SKIP.search(t.name):
                ids = None
                for x in t.dbl.entries:
                    if x[0] == S.T_REFTAB: ids = x[2]; break
                pts = [i2 for i2 in (ids or []) if i2 in byid and byid[i2].classname in ("ZSTDOBJ", "ZGROUP")]
                if len(pts) < 2: continue
                r = lists.setdefault(t.id, {"list": lev.full[t.id], "var": n, "ids": pts,
                                            "points": [lev.pos(i2) for i2 in pts], "who": [], "script": scr})
                r["who"].append(c["name"])
            elif t.classname == "ZSTDOBJ" and re.search(r"GuardPoint|Pos$|Point$", n) and n != "rEscapePos":
                posts.append({"who": c["name"], "var": n, "pos": lev.pos(t.id), "yaw": lev.yaw(t.id)})
    # group size: a leader's "Follower" ref chain (C4_1 patrol officer -> soldier -> soldier ...)
    byref = {c["id"]: c for c in chars}
    def follower(cid):
        scr, names, d = _script(byid[cid])
        if "Follower" in names and 2 + names.index("Follower") < len(d.entries):
            f = d.entries[2 + names.index("Follower")][2]
            return f if f in byref else None
        return None
    out = []
    for lid, r in lists.items():
        tail = r["list"].split("/")
        r["name"] = tail[-2] if tail[-1].lower().startswith(("waypoint", "poslist")) and len(tail) > 1 else tail[-1]
        group = []
        for c in chars:
            if c["name"] in r["who"]:
                cid = c["id"]; seen = set()
                while cid and cid not in seen:
                    seen.add(cid); group.append(byref[cid]["name"]); cid = follower(cid)
        r["group"] = list(dict.fromkeys(group))
        r["guard"] = not re.search(r"Pedestrian|Civilian|Guest", r["script"], re.I)
        out.append(r)
    out.sort(key=lambda r: (not r["guard"], r["name"]))
    return out, posts


# ------------------------------------------------------------------ zones (shared with the jungle radio)
def load_zones(tag):
    p = os.path.join(ZONES_DIR, tag + ".json")
    if not os.path.isfile(p): return None
    with open(p, encoding="utf-8") as f: return json.load(f)


def _inside(poly, x, z):
    n = len(poly); ins = False
    for i in range(n):
        x1, z1 = poly[i]; x2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z) and x < x1 + (z - z1) * (x2 - x1) / (z2 - z1): ins = not ins
    return ins


def zone_at(zones, x, z):
    """The named zone (dict with "id", "name", ...) containing world (x, z) cm, else the nearest zone centre within
    the grid, else None. Zones are polygons in cm, listed in the zone file; the first match wins."""
    if not zones: return None
    for zn in zones.get("zones", []):
        if _inside(zn["poly"], x, z): return zn
    return None


def grid_cell(zones, x, z):
    """Grid reference like "C4" (column letter west->east, row number north->south) or None outside the grid."""
    g = (zones or {}).get("grid")
    if not g: return None
    x0, z1 = g["origin"]; cm = g["cell_m"] * 100.0
    ci = int((x - x0) // cm); ri = int((z1 - z) // cm)
    if not (0 <= ci < g["cols"] and 0 <= ri < g["rows"]): return None
    return "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[ci] + str(ri + 1)


# ------------------------------------------------------------------ rendering
class View:
    def __init__(self, x0, z0, x1, z1, mpp):
        self.x0, self.z0, self.x1, self.z1, self.cpp = x0, z0, x1, z1, mpp * 100.0
        self.w = int(math.ceil((x1 - x0) / self.cpp)); self.h = int(math.ceil((z1 - z0) / self.cpp))
    def px(self, x, z): return ((x - self.x0) / self.cpp, (self.z1 - z) / self.cpp)
    def pxa(self, xz):
        xz = np.asarray(xz, dtype=np.float64)
        return np.c_[(xz[:, 0] - self.x0) / self.cpp, (self.z1 - xz[:, 1]) / self.cpp]


def _in_view(view, t):
    xmin = t[:, :, 0].min(1); xmax = t[:, :, 0].max(1); zmin = t[:, :, 2].min(1); zmax = t[:, :, 2].max(1)
    return (xmax >= view.x0) & (xmin <= view.x1) & (zmax >= view.z0) & (zmin <= view.z1)


def _pts(view, t):
    return np.stack([(t[:, :, 0] - view.x0) / view.cpp, (view.z1 - t[:, :, 2]) / view.cpp], axis=2)


def ground_map(view, tris, floor=None, cut=None):
    """The walking surface seen from below the canopy: at each pixel the LOWEST solid surface between floor and cut
    (cm; NaN = nothing). Painter's order: highest triangles first, so lower ones overwrite them. Triangles are ranked
    by their mean height (a long sloped ground face would otherwise rank by its low corner)."""
    t = tris[_in_view(view, tris)]
    ym = t[:, :, 1].mean(1)
    keep = np.ones(len(t), bool)
    if cut is not None: keep &= ym <= cut
    if floor is not None: keep &= ym >= floor
    t = t[keep]; ym = ym[keep]
    img = Image.new("F", (view.w, view.h), -1e9); d = ImageDraw.Draw(img)
    pts = _pts(view, t)
    for i in np.argsort(-ym):
        p = pts[i]
        d.polygon([(p[0, 0], p[0, 1]), (p[1, 0], p[1, 1]), (p[2, 0], p[2, 1])], fill=float(ym[i]))
    h = np.array(img, dtype=np.float32)
    h[h < -1e8] = np.nan
    return h


def _sample(G, view, xz):
    px = view.pxa(xz).astype(int)
    px[:, 0] = np.clip(px[:, 0], 0, view.w - 1); px[:, 1] = np.clip(px[:, 1], 0, view.h - 1)
    return G[px[:, 1], px[:, 0]]


def band_mask(view, tris, G, lo, hi, steep_only, no_flat=False):
    """Pixels covered by triangles that reach into the band [ground + lo, ground + hi] at their own position (the
    ground taken under the triangle's centre). steep_only: only faces steeper than ~55 deg (walls, trunks, cliffs,
    building sides) - flat faces in the band are floors / ramps."""
    t = tris[_in_view(view, tris)]
    if not len(t): return np.zeros(G.shape, bool)
    c = t.mean(1)
    g = _sample(G, view, c[:, [0, 2]])
    g = np.where(np.isnan(g), c[:, 1] - lo - 1, g)
    ymin = t[:, :, 1].min(1); ymax = t[:, :, 1].max(1)
    keep = (ymin < g + hi) & (ymax > g + lo)
    if steep_only:
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ny = np.abs(n[:, 1]) / np.maximum(1e-6, np.linalg.norm(n, axis=1))
        keep &= ny < 0.57
    if no_flat:                                     # flat cards on the ground (leaf litter decals) are no cover
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        ny = np.abs(n[:, 1]) / np.maximum(1e-6, np.linalg.norm(n, axis=1))
        keep &= (ny < 0.9) | (ymax - ymin > 40)
    t = t[keep]
    img = Image.new("L", (view.w, view.h), 0); d = ImageDraw.Draw(img)
    for p in _pts(view, t):
        d.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=255, outline=255)
    return np.array(img) > 0


def mask(view, tris):
    t = tris[_in_view(view, tris)]
    img = Image.new("L", (view.w, view.h), 0); d = ImageDraw.Draw(img)
    for p in _pts(view, t):
        d.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=255)
    return np.array(img) > 0


def walk_mask(view, cells, cell_cm, shape):
    """Pixels within ~1 cell of a pathfinder cell centre."""
    m = np.zeros(shape, bool)
    if not len(cells): return m
    px = view.pxa(cells[:, [0, 2]]).astype(int)
    ok = (px[:, 0] >= 0) & (px[:, 0] < view.w) & (px[:, 1] >= 0) & (px[:, 1] < view.h)
    m[px[ok, 1], px[ok, 0]] = True
    r = max(1, int(round(cell_cm * 0.9 / view.cpp)))
    img = Image.fromarray(m.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(2 * r + 1))
    return np.array(img) > 0


def base_image(view, G, walls, cover, water, walk):
    """Ground relief (hill shade + height tint), bushes green, water blue, walls dark, off-grid ground dimmed."""
    nan = np.isnan(G)
    lo, hi = np.nanpercentile(G, 2), np.nanpercentile(G, 98)
    Gf = np.where(nan, lo, G)
    gy, gx = np.gradient(Gf / view.cpp)
    slope = np.hypot(gx, gy)
    shade = np.clip(0.85 + (-gx * 0.5 + gy * 0.5) / np.sqrt(1 + slope ** 2) * 0.5, 0.35, 1.15)   # light from NW
    tnorm = np.clip((Gf - lo) / max(1.0, hi - lo), 0, 1)
    c_lo = np.array([214, 200, 165.0]); c_hi = np.array([150, 140, 118.0])
    rgb = c_lo[None, None] * (1 - tnorm[..., None]) + c_hi[None, None] * tnorm[..., None]
    rgb *= shade[..., None]
    if cover is not None:
        rgb[cover] = rgb[cover] * 0.45 + np.array([46, 120, 46.0]) * 0.55
    rgb[nan] = (28, 30, 34)
    if water is not None:
        rgb[water] = np.where(nan[water][:, None], np.array([50, 100, 170.0]), rgb[water] * 0.25 + np.array([60, 125, 200.0]) * 0.75)
    if walls is not None:
        rgb[walls] = (52, 48, 44)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


PALETTE = [(230, 40, 40), (40, 120, 255), (250, 160, 0), (190, 60, 220), (0, 190, 170), (255, 90, 170),
           (130, 200, 30), (150, 100, 50), (255, 220, 0), (0, 150, 255), (220, 100, 60), (90, 90, 230)]


def draw_text(d, xy, text, f, fill=(255, 255, 255), outline=(0, 0, 0), anchor="la"):
    d.text(xy, text, font=f, fill=fill, anchor=anchor, stroke_width=2, stroke_fill=outline)


def los_mask(view, walls, gx, gz, gy, rng_cm, fov, yaw, ground=None):
    """View cone polygon (pixel coords) clipped by the wall mask: a ray stops at the first wall pixel (steep faces at
    eye height: walls, trunks, cliffs, building sides) or where the map has no ground. Bushes do not block it (the
    engine's line-of-sight test was not checked against foliage)."""
    px0, py0 = view.px(gx, gz)
    n = max(12, int(fov / 3))
    pts = [(px0, py0)]
    rpx = rng_cm / view.cpp
    for k in range(n + 1):
        a = math.radians(yaw - fov / 2 + fov * k / n)
        dx, dy = math.sin(a), -math.cos(a)
        r_end = rpx
        if walls is not None:
            r = 2.0
            while r < rpx:
                x = int(px0 + dx * r); y = int(py0 + dy * r)
                if not (0 <= x < view.w and 0 <= y < view.h): r_end = r; break
                if walls[y, x] or (ground is not None and ground[y, x] != ground[y, x]): r_end = r; break
                r += 0.7
        pts.append((px0 + dx * r_end, py0 + dy * r_end))
    return pts


def draw_cone(d, view, walls, c, pos, yaw, colour, alpha=60, alert=False):
    rng = c["sight"][1 if alert else 0] * 100.0
    if rng <= 0: return
    poly = los_mask(view, walls, pos[0], pos[2], pos[1], rng, c["sight"][2], yaw)
    d.polygon(poly, fill=colour + (alpha,), outline=colour + (150,))


def draw_char(d, view, pos, yaw, colour, r=5, outline=(0, 0, 0)):
    x, y = view.px(pos[0], pos[2])
    d.ellipse([x - r, y - r, x + r, y + r], fill=colour, outline=outline, width=1)
    if yaw is not None:
        a = math.radians(yaw)
        d.line([x, y, x + math.sin(a) * r * 2.2, y - math.cos(a) * r * 2.2], fill=outline, width=2)


def furniture(img, view, tag, mpp, legend):
    """Scale bar, north arrow, coordinate ticks, title, legend."""
    d = ImageDraw.Draw(img, "RGBA")
    f = font(14); fb = font(20, True)
    W, Hh = img.size
    # coordinate ticks every 50 / 100 m
    step = 5000 if (view.x1 - view.x0) < 40000 else 10000
    for x in range(int(math.ceil(view.x0 / step) * step), int(view.x1), step):
        px, _ = view.px(x, 0)
        d.line([px, 0, px, Hh], fill=(255, 255, 255, 28))
        draw_text(d, (px + 2, 2), "x%d" % (x // 100), f, fill=(230, 230, 230))
    for z in range(int(math.ceil(view.z0 / step) * step), int(view.z1), step):
        _, py = view.px(0, z)
        d.line([0, py, W, py], fill=(255, 255, 255, 28))
        draw_text(d, (2, py + 2), "z%d" % (z // 100), f, fill=(230, 230, 230))
    # scale bar
    bar_m = [b for b in (5, 10, 20, 50, 100, 200) if b / mpp <= W / 4][-1]
    bl = bar_m / mpp
    x0, y0 = 20, Hh - 30
    d.rectangle([x0 - 6, y0 - 26, x0 + bl + 50, y0 + 14], fill=(0, 0, 0, 150))
    d.rectangle([x0, y0, x0 + bl / 2, y0 + 8], fill=(255, 255, 255)); d.rectangle([x0 + bl / 2, y0, x0 + bl, y0 + 8], fill=(60, 60, 60), outline=(255, 255, 255))
    draw_text(d, (x0, y0 - 22), "0", f); draw_text(d, (x0 + bl, y0 - 22), "%d m" % bar_m, f, anchor="ma")
    # north arrow
    nx, ny = W - 40, 70
    d.polygon([(nx, ny - 34), (nx - 12, ny), (nx, ny - 8), (nx + 12, ny)], fill=(255, 255, 255), outline=(0, 0, 0))
    draw_text(d, (nx, ny + 4), "N (+Z)", f, anchor="ma")
    draw_text(d, (W // 2, 8), tag, fb, anchor="ma")
    # legend
    if legend:
        lh = 18 * len(legend) + 10
        lx, ly = W - 370, Hh - lh - 10
        d.rectangle([lx, ly, W - 10, Hh - 10], fill=(0, 0, 0, 170))
        for i, (col, text, kind) in enumerate(legend):
            yy = ly + 6 + 18 * i
            if kind == "line": d.line([lx + 8, yy + 8, lx + 30, yy + 8], fill=col, width=3)
            elif kind == "dot": d.ellipse([lx + 13, yy + 3, lx + 25, yy + 15], fill=col, outline=(0, 0, 0))
            else: d.rectangle([lx + 8, yy + 3, lx + 30, yy + 15], fill=col)
            draw_text(d, (lx + 38, yy + 1), text[:48], f)


def draw_zones(img, view, zones):
    if not zones: return
    d = ImageDraw.Draw(img, "RGBA")
    g = zones.get("grid")
    if g:
        x0, z1 = g["origin"]; cm = g["cell_m"] * 100.0
        fs = font(13)
        for i in range(g["cols"] + 1):
            p0 = view.px(x0 + i * cm, z1); p1 = view.px(x0 + i * cm, z1 - g["rows"] * cm)
            d.line([p0, p1], fill=(255, 255, 255, 70), width=1)
        for j in range(g["rows"] + 1):
            p0 = view.px(x0, z1 - j * cm); p1 = view.px(x0 + g["cols"] * cm, z1 - j * cm)
            d.line([p0, p1], fill=(255, 255, 255, 70), width=1)
        for i in range(g["cols"]):
            for j in range(g["rows"]):
                px, py = view.px(x0 + i * cm, z1 - j * cm)
                draw_text(d, (px + 3, py + 2), "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i] + str(j + 1), fs, fill=(255, 255, 255, 200))
    fz = font(22, True); fs = font(14)
    for zn in zones.get("zones", []):
        poly = [view.px(x, z) for x, z in zn["poly"]]
        d.polygon(poly, outline=(255, 255, 160, 230), width=3)
        cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
        if "label_at" in zn: cx, cy = view.px(*zn["label_at"])
        draw_text(d, (cx, cy), "%s %s" % ("Zone", zn["id"]), fz, fill=(255, 255, 160), anchor="mm")
        draw_text(d, (cx, cy + 20), zn.get("name", ""), fs, fill=(255, 255, 200), anchor="mm")


def compute_bounds(lev, tris, cells, chars, rts, margin=4000):
    pts = [c["pos"] for c in chars if c.get("placed") != "parked"] + [p for r in rts for p in r["points"]]
    if len(cells):
        lo = np.percentile(cells, 0.2, axis=0); hi = np.percentile(cells, 99.8, axis=0)
        k = cells[(cells[:, 0] >= lo[0]) & (cells[:, 0] <= hi[0]) & (cells[:, 2] >= lo[2]) & (cells[:, 2] <= hi[2])]
        pts += list(map(tuple, k[::7]))
    if not pts:
        c = tris.reshape(-1, 3)
        return tuple(np.percentile(c[:, 0], [2, 98])) + tuple(np.percentile(c[:, 2], [2, 98]))
    a = np.array(pts)
    return (a[:, 0].min() - margin, a[:, 2].min() - margin, a[:, 0].max() + margin, a[:, 2].max() + margin)


class Map:
    """Everything static about a level's map, cached in OUT/<tag>.npz (keyed on the zip's size + mtime)."""
    def __init__(self, tag, zpath=None, mpp=None, cut=None, floor=None, crop=None, zone=None, use_pf=True, use_zones=True,
                 view=None):
        self.tag = tag; self.view_name = view
        zcfg0 = load_zones(tag) or {}
        if view:                                    # a named view of the zone file: its crop / floor / cut / mpp
            vw = [x for x in zcfg0.get("views", []) if x["name"] == view][0]
            crop = crop or vw.get("crop"); floor = vw.get("floor") if floor is None else floor
            cut = vw.get("cut") if cut is None else cut; mpp = mpp or vw.get("mpp")
        self.zpath = level_zip(tag, zpath)
        t0 = time.time()
        self.lev = Level(self.zpath)
        self.zones = load_zones(tag) if use_zones else None
        zcfg = load_zones(tag) or {}
        self.cut = cut if cut is not None else (None if view else zcfg.get("cut_y"))
        self.floor = floor if floor is not None else (None if view else zcfg.get("floor_y"))
        self.chars = characters(self.lev)
        # 47 = the level's ZT1OBJ (the scripts' LevelControl: C1_2 Characters/Hero, C4_1 Characters/Jungle)
        h = [o for o in self.lev.lv.objects if o.classname == "ZT1OBJ" and not self.lev.is_clip(o.id)]
        self.hero_start = (self.lev.pos(h[0].id), self.lev.yaw(h[0].id)) if h else None
        self.routes, self.posts = routes(self.lev, self.chars)
        self.cells, self.cell_cm = pf_cells(self.lev) if use_pf else (np.zeros((0, 3)), 80.0)
        tris, alpha, water = triangles(self.lev)
        if crop: b = crop
        elif zone and self.zones:
            zn = [z for z in self.zones["zones"] if str(z["id"]) == str(zone) or z.get("name") == zone][0]
            a = np.array(zn["poly"]); b = (a[:, 0].min() - 1500, a[:, 1].min() - 1500, a[:, 0].max() + 1500, a[:, 1].max() + 1500)
        elif zcfg.get("bounds"): b = zcfg["bounds"]
        else: b = compute_bounds(self.lev, tris, self.cells, self.chars, self.routes)
        if mpp is None: mpp = max(0.1, max(b[2] - b[0], b[3] - b[1]) / 100.0 / 2600)
        self.mpp = mpp
        self.view = View(b[0], b[1], b[2], b[3], mpp)
        os.makedirs(OUT, exist_ok=True)
        st = os.stat(self.zpath)
        key = "v4|%s|%d|%d|%s|%s|%s|%s|%d" % (os.path.basename(self.zpath), st.st_size, int(st.st_mtime), self.cut, self.floor,
                                             b, mpp, len(tris))
        cache = os.path.join(OUT, "%s%s_cache.npz" % (tag, "_" + view if view else ""))
        if os.path.isfile(cache):
            z = np.load(cache, allow_pickle=False)
            if str(z["key"]) == key:
                self.G, self.walls, self.cover, self.water = z["G"], z["walls"], z["cover"], z["water"]
                self.ntris = len(tris); self.secs = time.time() - t0
                return
        self.ntris = len(tris)
        vis = ~self.lev.tri_helper
        alpha = alpha & vis; water = water & vis
        solid = ~alpha & vis
        cutk = np.ones(len(tris), bool)
        if self.cut is not None: cutk &= tris[:, :, 1].mean(1) <= self.cut
        if self.floor is not None: cutk &= tris[:, :, 1].mean(1) >= self.floor - 300
        self.G = ground_map(self.view, tris[solid & ~water], self.floor, self.cut)
        # walls: steep solid faces crossing 0.5-1.8 m above the local ground (eye height of a standing guard)
        self.walls = band_mask(self.view, tris[solid & ~water & cutk], self.G, 50, 180, True)
        # bush cover: leaves / foliage cards that reach into 0.2-2.0 m above the ground (canopy is ignored)
        self.cover = band_mask(self.view, tris[alpha & cutk], self.G, 20, 200, False, no_flat=True) if alpha.any() else np.zeros(self.G.shape, bool)
        self.water = mask(self.view, tris[water & cutk]) if water.any() else np.zeros(self.G.shape, bool)
        np.savez_compressed(cache, key=np.array(key), G=self.G, walls=self.walls, cover=self.cover, water=self.water)
        self.secs = time.time() - t0

    def blockers(self):
        """The wall mask without specks (fence posts, poles, thin railings seen from above): connected pieces
        smaller than 0.25 m2 do not stop a view ray. Tree trunks and walls stay."""
        if getattr(self, "_blk", None) is None:
            from scipy import ndimage
            lab, n = ndimage.label(self.walls)
            if n:
                area = ndimage.sum(self.walls, lab, index=np.arange(1, n + 1))
                small = np.r_[False, area < max(2.0, 0.25 / self.mpp ** 2)]
                self._blk = self.walls & ~small[lab]
            else:
                self._blk = self.walls
        return self._blk

    def render(self, live=None, trails=None, t_label=None, routes_on=True, cones_on=True):
        """Layers bottom to top: ground / bushes / water / walls, pathfinder dots, zones, view cones (union, so many
        eyes on one spot do not turn it opaque; each cone keeps a thin outline), trails, routes, posts, characters,
        labels."""
        v = self.view
        img = base_image(v, self.G, self.walls, self.cover, self.water, None).convert("RGBA")
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov, "RGBA")
        if len(self.cells):                         # pathfinder leaf centres: where the engine can route a walk
            pc = v.pxa(self.cells[:, [0, 2]])
            ok = (pc[:, 0] >= 0) & (pc[:, 0] < v.w) & (pc[:, 1] >= 0) & (pc[:, 1] < v.h)
            for x, y in pc[ok]:
                d.point((x, y), fill=(255, 255, 255, 110))
        fb = font(15, True)
        draw_zones(ov, v, self.zones)
        img = Image.alpha_composite(img, ov)
        # who is where (static start positions, or a live sample); in a floor / cut view only that height band
        def on_floor(y):
            return (self.floor is None or y >= self.floor - 150) and (self.cut is None or y <= self.cut)
        def in_view(p):
            return v.x0 <= p[0] <= v.x1 and v.z0 <= p[2] <= v.z1
        byname = {c["name"]: c for c in self.chars}
        if live is None:
            people = [dict(c, live_pos=c["pos"], live_yaw=c["yaw"]) for c in self.chars
                      if c["placed"] != "parked" and on_floor(c["pos"][1])]
        else:
            people = []
            for lc in live["chars"]:
                c = byname.get(lc["name"], {"name": lc["name"], "sight": SIGHT_DEFAULT, "hostile": True})
                if on_floor(lc["pos"][1]):
                    people.append(dict(c, live_pos=lc["pos"], live_yaw=lc["yaw"], dead=lc.get("dead")))
        if cones_on:
            cm = Image.new("L", img.size, 0); cd = ImageDraw.Draw(cm)
            lines = Image.new("RGBA", img.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(lines, "RGBA")
            for c in people:
                if not c["hostile"] or c.get("dead") or c["live_yaw"] is None: continue
                rng = c["sight"][0] * 100.0
                if rng <= 0: continue
                poly = los_mask(v, self.blockers(), c["live_pos"][0], c["live_pos"][2], c["live_pos"][1], rng, c["sight"][2], c["live_yaw"], self.G)
                cd.polygon(poly, fill=255); ld.line(poly + [poly[0]], fill=(200, 30, 20, 150), width=1)
            red = Image.new("RGBA", img.size, (255, 70, 50, 0)); red.putalpha(cm.point(lambda a: a * 80 // 255))
            img = Image.alpha_composite(img, red); img = Image.alpha_composite(img, lines)
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov, "RGBA")
        labels = []; legend = []
        if trails:
            for name, tr in trails.items():
                hero = name == "47"
                seg = []
                for p in list(tr) + [None]:                 # a jump of > 15 m between samples = a teleport: new line
                    if p is None or (seg and math.hypot(p[0] - seg[-1][0], p[2] - seg[-1][2]) > 1500):
                        if len(seg) > 1:
                            d.line([v.px(q[0], q[2]) for q in seg], fill=((255, 255, 255, 230) if hero else (255, 225, 110, 210)),
                                   width=3 if hero else 2)
                        seg = []
                    if p is not None: seg.append(p)
        guard_routes = [r for r in self.routes if r["guard"]]
        if routes_on:
            for i, r in enumerate(self.routes):
                col = PALETTE[i % len(PALETTE)] if r["guard"] else (200, 200, 200)
                if not any(on_floor(p[1]) and in_view(p) for p in r["points"]): continue
                pts = [v.px(p[0], p[2]) for p in r["points"]]
                w = 4 if r["guard"] else 2
                d.line(pts + [pts[0]], fill=(0, 0, 0, 160), width=w + 2, joint="curve")
                d.line(pts + [pts[0]], fill=col + (235,), width=w, joint="curve")
                for p in pts:
                    d.ellipse([p[0] - 3, p[1] - 3, p[0] + 3, p[1] + 3], fill=col + (255,), outline=(0, 0, 0, 255))
                for k in range(len(pts)):                   # direction arrows on the longer legs
                    a, b = pts[k], pts[(k + 1) % len(pts)]
                    if math.hypot(b[0] - a[0], b[1] - a[1]) > 40:
                        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; ang = math.atan2(b[1] - a[1], b[0] - a[0])
                        tri = [(mx + 9 * math.cos(ang), my + 9 * math.sin(ang)),
                               (mx + 7 * math.cos(ang + 2.5), my + 7 * math.sin(ang + 2.5)),
                               (mx + 7 * math.cos(ang - 2.5), my + 7 * math.sin(ang - 2.5))]
                        d.polygon(tri, fill=col + (255,), outline=(0, 0, 0, 255))
                n = len(r["group"])
                labels.append(((pts[0][0] + 6, pts[0][1] - 18), "%s (%d %s)" % (r["name"], n, "guard" if n == 1 else "guards"), col))
                legend.append((col, "%s: %d points, %d %s" % (r["name"], len(r["points"]), n,
                                                              "walker" if n == 1 else "walkers"), "line"))
            for p in self.posts:
                if not on_floor(p["pos"][1]): continue
                x, y = v.px(p["pos"][0], p["pos"][2])
                d.rectangle([x - 3, y - 3, x + 3, y + 3], outline=(255, 255, 0, 220), width=2)
        for c in people:
            if c.get("dead"):
                x, y = v.px(c["live_pos"][0], c["live_pos"][2])
                d.line([x - 4, y - 4, x + 4, y + 4], fill=(0, 0, 0, 255), width=3)
                d.line([x - 4, y + 4, x + 4, y - 4], fill=(0, 0, 0, 255), width=3); continue
            draw_char(d, v, c["live_pos"], c["live_yaw"], (255, 60, 60) if c["hostile"] else (90, 200, 255), r=4)
        if live is None and self.hero_start:
            hp, hy = self.hero_start
            draw_char(d, v, hp, None, (255, 255, 255), r=7)
            x, y = v.px(hp[0], hp[2]); labels.append(((x + 9, y - 9), "47 start", (255, 255, 255)))
        if live and live.get("hero"):
            hp = live["hero"]
            draw_char(d, v, hp["pos"], hp["yaw"], (255, 255, 255), r=7)
            x, y = v.px(hp["pos"][0], hp["pos"][2]); labels.append(((x + 9, y - 9), "47", (255, 255, 255)))
        for xy, text, col in labels:
            draw_text(d, xy, text, fb, fill=col)
        img = Image.alpha_composite(img, ov).convert("RGB")
        legend = [((255, 60, 60), "guard (red cone: relaxed sight, clipped by walls)", "dot"),
                  ((90, 200, 255), "civilian / friendly", "dot"),
                  ((255, 255, 0), "yellow square: a guard's post (GuardPoint)", "box"),
                  ((235, 235, 235), "white dots: pathfinder cells (walkable)", "box"),
                  ((60, 125, 55), "bushes 0.2-2 m high (cover)", "box"),
                  ((90, 140, 200), "water", "box"),
                  ((52, 48, 44), "wall / trunk / cliff at eye height", "box"),
                  ((28, 30, 34), "nothing (outside the level / cut away)", "box")] + legend[:14]
        title = "%s%s  %d guard routes  %d characters  1 px = %.2f m%s" % (self.tag, (" [%s]" % self.view_name) if self.view_name else "", len(guard_routes), len(self.chars), self.mpp,
                                                                       ("  t = %s" % t_label) if t_label else "")
        furniture(img, v, title, self.mpp, legend)
        return img


def save_static(tag, args):
    """The level's PNG; with no crop / zone / cut / floor on the command line, also one PNG per view of the zone file
    (<tag>_<view>.png, e.g. C2_2's ship decks). Returns the default Map and its PNG path."""
    out = []
    plain = not any(args.get(k) is not None for k in ("crop", "zone", "cut", "floor"))
    views = [None] + ([v["name"] for v in (load_zones(tag) or {}).get("views", [])] if plain else [])
    for vw in views:
        m = Map(tag, view=vw, **args)
        img = m.render()
        os.makedirs(OUT, exist_ok=True)
        p = os.path.join(OUT, tag + ("_" + vw if vw else "") + ".png"); img.save(p)
        print("%s%s: %s  %dx%d px, %d triangles, %d walkable cells, %d characters, %d routes (%d guard), %d posts, %.1f s"
              % (tag, " [%s]" % vw if vw else "", p, img.size[0], img.size[1], m.ntris, len(m.cells), len(m.chars),
                 len(m.routes), sum(r["guard"] for r in m.routes), len(m.posts), m.secs))
        out.append((m, p))
    return out[0]


# ------------------------------------------------------------------ live (headless game)
def live_run(m, secs, every, gif, hero_at=None, check_yaw=True):
    """Run the level headless (lockstep, muted, god mode, 47 invisible so the guards keep their routines) for secs of
    game time; sample every character's position and facing every `every` s; write <tag>_live.png, <tag>_live.json
    (+ <tag>_live.gif). The game install is tools/re/headless.py's GAME (env C47_GAME, else this checkout's
    build/Hitman Codename 47 TEST, else the main checkout's)."""
    sys.path.insert(0, os.path.join(HERE, "re"))
    own = os.path.join(C47, "build", "Hitman Codename 47 TEST")
    if not os.environ.get("C47_GAME") and not os.path.isfile(os.path.join(own, CHAPTERS[m.tag[:2]], m.tag + ".zip")):
        os.environ["C47_GAME"] = os.path.join(MAIN, "build", "Hitman Codename 47 TEST")
    import headless
    for lk in (os.path.join(HERE, "test-results", "ship.lock"), os.path.join(MAIN, "tools", "test-results", "ship.lock")):
        if os.path.exists(lk): raise SystemExit("a ship is running (%s): try later" % lk)
    path, rel = headless.private_level(CHAPTERS[m.tag[:2]])
    import shutil; shutil.copy2(m.zpath, path)
    frames = []; trails = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=max(180, int(secs * 3)))
        try:
            g.advance(3.0); g._hero = 0
            if hero_at:
                h = g.hero(); mtx = g.p.read(h + 0x8c4, 36); y = g.hero_pos()[1]
                g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(mtx + bytes(16)),
                              g.remote.alloc(struct.pack("<3f", hero_at[0], y, hero_at[1]) + bytes(4))), this=h)
            hero = g.hero()
            tlos = [t for t in g.characters() if t != hero]
            names = _live_names(g, tlos, m)
            bufm = g.remote.alloc(bytes(64)); bufp = g.remote.alloc(bytes(16))
            t_end = g.time() + secs; t_next = g.time()
            while True:
                now = g.time()
                if now >= t_next:
                    snap = {"t": round(now, 2), "chars": [], "hero": None}
                    for t in tlos:
                        try:
                            p = g.char_pos(t)
                            yw = _live_yaw(g, t, bufm, bufp)
                            dead = g.p.read(t + 0x76e, 1) != b"\0"
                        except OSError:
                            continue
                        if abs(p[0]) < 100 and abs(p[2]) < 100: continue      # parked at the origin (cutscene, not spawned)
                        snap["chars"].append({"name": names[t], "pos": p, "yaw": yw, "dead": dead})
                        trails.setdefault(names[t], []).append(p)
                    hp = g.hero_pos()
                    if not (abs(hp[0]) < 100 and abs(hp[2]) < 100):          # C4_1: 47 sits at 0,0,0 for the intro
                        snap["hero"] = {"pos": hp, "yaw": g.hero_yaw()}
                        trails.setdefault("47", []).append(hp)
                    frames.append(snap); t_next = now + every
                if now >= t_end: break
                g.advance(min(every, 1.0))
        finally:
            g.close()
    finally:
        try: os.remove(path)
        except OSError: pass
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, m.tag + "_live.json"), "w") as f: json.dump(frames, f)
    if check_yaw: _yaw_check(frames)
    last = frames[-1]
    img = m.render(live=last, trails=trails, t_label="%.0f s" % last["t"])
    p = os.path.join(OUT, m.tag + "_live.png"); img.save(p); print("live:", p, "%d samples, %d characters" % (len(frames), len(last["chars"])))
    if gif:
        ims = []
        for i, fr in enumerate(frames):
            tr = {k: v[:i + 1] for k, v in trails.items()}
            im = m.render(live=fr, trails=tr, t_label="%.0f s" % fr["t"])
            s = 1400.0 / max(im.size)
            if s < 1: im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
            ims.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
        gp = os.path.join(OUT, m.tag + "_live.gif")
        ims[0].save(gp, save_all=True, append_images=ims[1:], duration=300, loop=0)
        print("gif:", gp, len(ims), "frames")
    return frames


def _live_names(g, tlos, m):
    """Level name for each track-link object: the engine's name string ([[tlo+0x44]+0x34], the character group's name,
    not unique: "ColumbianSoldier_01" exists 20 times) narrowed to the static character with that name nearest to
    where he is now (3 s in: patrols have moved a few m at most); else the nearest static character within 6 m."""
    out = {}; used = set()
    for t in tlos:
        try:
            p = g.char_pos(t)
            en = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 64) or ""
        except OSError:
            out[t] = "?%x" % t; continue
        d2 = lambda c: (c["pos"][0] - p[0]) ** 2 + (c["pos"][2] - p[2]) ** 2
        cand = [c for c in m.chars if c["name"].split("/")[-1] == en and c["name"] not in used] or \
               [c for c in m.chars if c["name"] not in used and d2(c) < 600 ** 2]
        best = min(cand, key=d2) if cand else None
        out[t] = best["name"] if best else (en or "?%x" % t)
        if best: used.add(best["name"])
    return out


def _live_yaw(g, t, bufm, bufp):
    """Facing of a living character: its own matrix from vfunc 0x190(&matrix 3x3, &pos) (the pair the scripts'
    SetAbsolutePosition reads, as c47menu saves.rs does; the track-link's +0x8c4 is garbage on the living). Row 0
    points backwards along the facing, as on 47 (coin.rs). Map degrees: 0 = +Z, 90 = +X."""
    g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (bufm, bufp), this=t)
    r = struct.unpack("<9f", g.p.read(bufm, 36))
    if not all(x == x for x in r[:3]) or abs(r[0]) + abs(r[2]) < 0.5: return None
    return math.degrees(math.atan2(-r[0], -r[2]))


def _yaw_check(frames):
    """Compare the read facing with the walking direction of moving characters (prints the median difference)."""
    diffs = []
    for a, b in zip(frames, frames[1:]):
        pa = {c["name"]: c for c in a["chars"]}
        for c in b["chars"]:
            o = pa.get(c["name"])
            if not o or c["yaw"] is None: continue
            dx, dz = c["pos"][0] - o["pos"][0], c["pos"][2] - o["pos"][2]
            if math.hypot(dx, dz) < 150: continue
            mv = math.degrees(math.atan2(dx, dz))
            diffs.append(abs((c["yaw"] - mv + 180) % 360 - 180))
    if diffs:
        print("yaw check: %d moving samples, facing vs walking direction median %.0f deg (0 = right, 180 = reversed)"
              % (len(diffs), sorted(diffs)[len(diffs) // 2]))


def main(argv):
    tags = [a for a in argv if re.match(r"^C\d_\d$", a)]
    def opt(name, conv=str, default=None):
        if name in argv:
            i = argv.index(name); return conv(argv[i + 1])
        return default
    flt4 = lambda s: tuple(float(x) for x in s.split(","))
    args = dict(zpath=opt("--zip"), mpp=opt("--mpp", float), cut=opt("--cut", float), floor=opt("--floor", float), crop=opt("--crop", flt4),
                zone=opt("--zone"), use_pf="--no-pf" not in argv, use_zones="--no-zones" not in argv)
    global OUT
    OUT = opt("--out", str, OUT)
    if not tags:
        print(__doc__); return 2
    live = opt("--live", float)
    for tag in tags:
        m, p = save_static(tag, args)
        if live:
            live_run(m, live, opt("--every", float, 2.0), "--gif" in argv, opt("--hero", lambda s: tuple(float(x) for x in s.split(","))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
