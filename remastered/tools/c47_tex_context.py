r"""Context screenshots for the texture review: where in a level is this texture used?

  python tools/c47_tex_context.py [--limit N] [--ids t0001,t0002] [--no-hl] [--list]
For queued textures (review/queue.json, unanswered ones first, then queue order) it
  1. finds a level that uses the texture and the largest group of faces carrying it (level geometry from Pack.SPK, world transform = the
     object's matrix and position composed up the object tree; the face's texture id is mapped to the name through the pack's texture list),
  2. boots that level headless (hidden desktop, posted messages only; same harness as the tests), teleports 47 about 3.5 m from the spot,
     facing it, and saves review/<id>/context.png (the engine's own picture, original textures, third-person camera behind 47),
  (an empty picture = the spot lies outside the level's playable space: reported as not found)
  3. boots it once more with a solid magenta replacement for that texture only (c47gfx TextureReplace, throw-away folder) and saves context_hl.png.
review/<id>/context.json = {status: found | not found, level, pos, faces, why}; "not found" is shown on the tile. Resumable (skips ids with a
context.json). Runs in game slots like any test; the camera is the game's own, so a spot behind a wall may show the wall instead.
Hero placement: 47's object method 0x5a0 (matrix, position), the same call the tests use; 47 is made invulnerable and invisible (console `god 1`, `invisible 1`).
"""
import glob, json, math, os, shutil, struct, sys, time, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, os.path.join(HERE, "tests"))
import c47spk as S, c47mesh as M, c47_head_textures as HT
from PIL import Image
ROOT = r"J:\GameDev\C47"; REV = os.path.join(ROOT, "source-art", "textures", "review")
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")
DIRS = {"C0": "C0_Training", "C1": "C1_HongKong", "C2": "C2_RotterdamHarbor", "C3": "C3_BudapestHotel", "C4": "C4_ColombianRainForest", "C5": "C5_Sanitarium"}
CRLF = chr(13) + chr(10); LF = chr(10)
CRLF = chr(13) + chr(10); LF = chr(10)
STAND = 350.0                                   # cm from the spot

def jload(p, d):
    try: return json.load(open(p))
    except Exception: return d

def matrix(lv, p):
    """Object header -> 4x4 local matrix (row vectors), decoded like tools/rr_detonator_grip._matrix / c47_to_glb.obj_matrix."""
    pos = struct.unpack_from("<3f", lv.root.find("SOPP").maindata, p[4])
    mo = struct.unpack_from("<4i", lv.root.find("XTMP").maindata, p[3] * 16)
    mc = [v / 1073741824.0 for v in mo]
    r2 = np.array([mc[0], mc[1], math.sqrt(max(0.0, 1 - mc[0] ** 2 - mc[1] ** 2))]); r1 = np.array([mc[2], mc[3], math.sqrt(max(0.0, 1 - mc[2] ** 2 - mc[3] ** 2))])
    if mo[0] & 1: r2[2] = -r2[2]
    if mo[2] & 1: r1[2] = -r1[2]
    m = np.identity(4); m[0, :3] = np.cross(r1, r2); m[1, :3] = r1; m[2, :3] = r2; m[3, :3] = pos
    return m

def level_zip(level):
    if "Laptop" in level or "LapTop" in level or "Pre" in level.split("_")[-1:]: return None
    z = os.path.join(FRESH, DIRS.get(level[:2], ""), level + ".zip")
    return z if os.path.exists(z) else None

def locate(level, tex_name):
    """-> dict(pos, normal, faces, area) of the biggest group of faces using the texture in one mesh object, or None."""
    zp = level_zip(level)
    if not zp: return None
    lv = S.Level(zp); tex = HT.pack_textures(zp)
    ids = set()
    for tid, d in tex.items():
        e = d.index(b"\0", 20); n = d[20:e].decode("latin-1")
        if n.lower() == tex_name.lower(): ids.add(tid)
    if not ids: return None
    parent = {}
    for o in lv.objects:
        for sc in o.chunk.subchunks: parent[id(sc)] = o
    best = None
    for o in lv.objects:
        try:
            if not M.has_mesh(lv, o): continue
            m = M.mesh_raw(lv, o)
        except Exception: continue
        if not m["ftx"]: continue
        V = np.frombuffer(m["verts"], np.float32).reshape(-1, 3)
        faces = [list(x // 2 for x in struct.unpack_from("<3H", m["tris"], i * 6)) for i in range(m["p"][12])] + \
                [list(x // 2 for x in struct.unpack_from("<4H", m["quads"], i * 8)) for i in range(m["p"][11])]
        recs = [struct.unpack_from("<6H", m["ftx"], i * 12) for i in range(len(m["ftx"]) // 12)]
        if len(recs) != len(faces): continue
        sel = [f for f, r in zip(faces, recs) if (r[0] & 0x30) and r[2] in ids]
        if not sel: continue
        chain = []; c = o
        while c is not None: chain.append(matrix(lv, lv.header(c.hoff))); c = parent.get(id(c.chunk))
        def world(v):
            v = np.append(v, 1.0)
            for mm in chain: v = v @ mm
            return v[:3]
        cs = []; ns = []; areas = []
        for f in sel:
            P = [world(V[i]) for i in f[:4] if i < len(V)]
            if len(P) < 3: continue
            n = np.cross(P[1] - P[0], P[2] - P[0]); a = np.linalg.norm(n) * (1 if len(P) == 3 else 1.0)
            if a < 1e-3: continue
            cs.append(np.mean(P, 0)); ns.append(n / a); areas.append(a)
        if not areas: continue
        tot = float(sum(areas)); ci = int(np.argmax(areas))
        w = np.array(areas) / tot; centre = (np.array(cs) * w[:, None]).sum(0)
        if best is None or tot > best["area"]:
            best = dict(pos=[round(float(x), 1) for x in centre], normal=[round(float(x), 3) for x in ns[ci]], faces=len(areas), area=round(tot, 1), object=o.name)
    return best

def hero_place(g, pos, fwd):
    """47 at pos facing fwd (x, z); matrix row 0 = -forward as in test_knife_damage.place."""
    h = g.hero(); a, b = fwd
    m = [-a, 0, -b, 0, 1, 0, -b, 0, a]
    bm = g.remote.alloc(struct.pack("<9f", *m) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)

def stands(info):
    """Candidate (position, facing) pairs for 47, best guess first. The face normal's sign is unreliable (winding unknown) and the floor height
    below a high surface is unknown, so several placements are tried (the first that gives a non-empty picture wins)."""
    c = np.array(info["pos"]); n = np.array(info["normal"])
    horiz = np.array([n[0], 0, n[2]]); hl = np.linalg.norm(horiz)
    out = []
    dirs = [horiz / hl, -horiz / hl] if hl >= 0.5 else []
    dirs += [np.array(d, float) for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))]
    for dy in (6, 90, 180, 270):                    # 47's y is ~6 below the floor he stands on (spawn y -6.4 on a floor at 0.1)
        for d in dirs:
            for dist in (STAND, STAND * 0.6):
                p = c + d * dist; p[1] = c[1] - dy; f = -d
                out.append(([float(x) for x in p], (float(f[0]), float(f[2]))))
    return out

def shoot(level, info, out, magenta=None, only=None, edit=None, stock=False):
    """-> index of the stand that worked. only: use exactly that stand (the magenta run)."""
    import headless
    from gfx_common import GFX, start_early, SCRIPTS
    ini = os.path.join(SCRIPTS, "c47gfx.ini"); bak = ini + ".ctx_bak"; shutil.copy2(ini, bak)
    base = open(os.path.join(HERE, "presets", "graphics.ini"), newline="").read().replace(CRLF, LF)
    if edit: base = edit(base)                       # probes (c47_alphafringe_probe.py): any ini text
    elif magenta: base = base.replace("TextureFolder=textures", "TextureFolder=" + magenta)
    else: base = base.replace("TextureReplace=1", "TextureReplace=0")
    with open(ini, "w", newline="") as f: f.write(base.replace(LF, CRLF))
    try:
        zl = "%s/%s.zip" % (DIRS[level[:2]], level)
        g = start_early(zl, GFX, stock, lock=True, cmds=["god 1", "invisible 1"], timeout=240, res="1280x720")
        try:
            g.step(30); cand = stands(info); idxs = [only] if only is not None else range(min(len(cand), 24))
            for k in idxs:
                pos, fwd = cand[k]
                for _ in range(2): hero_place(g, pos, fwd); g.advance(0.6)
                a = g.sysinterface() + 0xa75; old = g.p.read(a, 4); g.p.write(a, bytes(4)); g.step(2)
                try: g.shot(out)
                finally: g.p.write(a, old)
                top = np.asarray(Image.open(out).convert("L").crop((0, 0, 1280, 480)), np.float32)
                if top.std() >= 12 or only is not None: return k
            raise RuntimeError("the spot is outside the walkable area (empty picture from %d stands)" % len(idxs))
        finally: g.close()
    finally:
        shutil.copy2(bak, ini); os.remove(bak)

def run(a):
    def opt(k, d): return a[a.index(k) + 1] if k in a else d
    q = jload(os.path.join(REV, "queue.json"), []); labels = jload(os.path.join(ROOT, "source-art", "textures", "labels.json"), {})
    man = json.load(open(os.path.join(ROOT, "source-art", "textures", "original_all", "manifest.json")))
    if "--ids" in a: q = [e for e in q if e["id"] in opt("--ids", "").split(",")]
    q = [e for e in q if e["name"] not in labels] + [e for e in q if e["name"] in labels]           # unanswered first
    q = [e for e in q if not os.path.exists(os.path.join(REV, e["id"], "context.json"))][:int(opt("--limit", 10 ** 9))]
    print("%d textures need a context shot" % len(q), flush=True)
    if "--list" in a: return
    for e in q:
        d = os.path.join(REV, e["id"]); info = None; lvname = None
        for lv in man[e["name"]]["levels"]:
            try: info = locate(lv, e["name"])
            except Exception as ex: print("  locate", e["name"], lv, ex); info = None
            if info: lvname = lv; break
        meta = dict(level=lvname, name=e["name"])
        if not info:
            meta.update(status="not found", why="no level geometry uses it (UI / laptop / sprite / character texture?)")
            json.dump(meta, open(os.path.join(d, "context.json"), "w")); print(e["id"], e["name"], "not found", flush=True); continue
        try:
            k = shoot(lvname, info, os.path.join(d, "context.png")); info["stand"] = k
            if "--no-hl" not in a:
                mg = os.path.join(REV, "_magenta"); shutil.rmtree(mg, ignore_errors=True); os.makedirs(mg)
                o = Image.open(os.path.join(ROOT, "source-art", "textures", "original_all", e["name"] + ".png")).convert("RGBA")
                Image.merge("RGBA", (*Image.new("RGB", o.size, (255, 0, 255)).split(), o.split()[3])).save(os.path.join(mg, e["name"] + ".png"))
                shoot(lvname, info, os.path.join(d, "context_hl.png"), magenta=mg, only=k); shutil.rmtree(mg, ignore_errors=True)
            meta.update(status="found", **info)
        except Exception as ex:
            meta.update(status="not found", why="screenshot failed: %r" % ex, **info)
        json.dump(meta, open(os.path.join(d, "context.json"), "w")); print(e["id"], e["name"], meta["status"], lvname, info["pos"], flush=True)

if __name__ == "__main__":
    a = sys.argv[1:]; ok = {"--limit", "--ids", "--no-hl", "--list"}
    if any(x.startswith("-") and x not in ok for x in a): print(__doc__); sys.exit(2)      # unknown flags never start a run
    run(a)
