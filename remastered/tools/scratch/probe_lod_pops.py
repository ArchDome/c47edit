"""Scratch (Q33 T1 + T3, tasks/notes/q33-lod-fade.md): counts what pops at a distance in the stock game. Measurement only, nothing is patched
but the camera (tools/c47_tex_spots.py Cam: our position / direction in the engine's own camera set call), so the path is the same in every run.

  python tools/scratch/probe_lod_pops.py [--level C2_2] [--far CM]        (--far: the camera's far plane; the mod sets 2.5 x the level's own)
T1: the camera flies straight at a standing character from 40 m to 5 m and back, 15 cm a frame, 1/30 s lockstep. Every skinned object's applied mesh
    (+0x1f2: 0 near, 1 far; +0x1ee = wanted) is read each frame; each change is listed with its camera distance and whether it was in the picture.
T3: a path with a +-30 degree sweep at three stops; see t3() for how a pop is counted (the plain frame difference counted parallax and walls).
Writes test-results/visrange/<level>_pops.json + the frames around each picture pop. Muted, hidden desktop: set C47_LOW_PRIO=1."""
import json, math, os, struct, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [TOOLS, os.path.join(TOOLS, "re"), os.path.join(TOOLS, "tests"), HERE]
import headless, c47_tex_spots as T
from probe_visrange_census import objects, LEVELS
OUT = os.path.join(TOOLS, "test-results", "visrange"); os.makedirs(OUT, exist_ok=True)
SWAP = 0x0fdb4080 - 0xfcc0000; SLOT = 0x22c      # the function that swaps the mesh and its place in the character class (the track-link object)
STEP = 15.0; BLOB = 40; JUMP = 16

def skinned(g):
    """[(name, track-link object)] of the characters that have a far mesh (+0xc2)."""
    base = g.p.modules()["hitmandlc.dlc"]; ch = g.characters()
    assert ch and all(g.p.u32(g.p.u32(o) + SLOT) == base + SWAP for o in ch), "the swap function is not in the character class"
    return [(g.p.cstr(g.p.u32(o + 0x34), 32), o) for o in ch if g.p.u32(o + 0xc2) and g.p.u32(o + 0x44)]

def pos_of(g, o): return np.array(g.char_pos(o), float)

def scenery(level):
    """[(name, min %, max %, world centre)] of the pieces with a visibility range (names from the census JSON, places from the level file)."""
    rows = {r["name"]: r for r in json.load(open(os.path.join(OUT, level + ".json")))["rows"]}; box = {}
    for _, _, q, above in T.faces(level, up=True):                      # the range sits on a group: everything below it
        for o in above:
            if o.name in rows: box.setdefault(id(o), (o.name, []))[1].append(q)
    return [(n, rows[n]["min_pct"], rows[n]["max_pct"], np.concatenate(q)) for n, q in box.values()]

class Run:
    def __init__(self, level, far):
        self.g = g = headless.Game(LEVELS[level], lock=True, timeout=300, cmds=["god 1", "invisible 1"]); g.advance(3); self.cam = T.Cam(g)
        self.obj = next(o for n, o in objects(g) if n == "MouseConCam"); own = struct.unpack("<d", g.p.read(self.obj + 0x186, 8))[0]
        if far: g.p.write(self.obj + 0x186, struct.pack("<d", far)); g.step(5)
        self.far = struct.unpack("<d", g.p.read(self.obj + 0x186, 8))[0]; self.sk = skinned(g); self.last = None
        print("%s: level far %.0f, used %.0f cm; %d characters with a far mesh" % (level, own, self.far, len(self.sk)), flush=True)
    def look(self, pos, at):
        self.cam.put(list(map(float, pos)), list(map(float, at))); self.g.step(1); self.pos = np.array(pos, float); self.rows = np.array(T.rows(pos, at, self.cam.sign))
    def seen(self, p):
        """distance and whether the point is inside the picture (walls are not looked at)."""
        v = np.array(p) - self.pos; f, u, r = self.rows @ v
        return float(np.linalg.norm(v)), bool(f > 1 and abs(r) < f and abs(u) < f * 0.8)
    def swaps(self):
        now = [struct.unpack("<i", self.g.p.read(o + 0x1f2, 4))[0] for _, o in self.sk]; out = []
        if self.last:
            for i, (a, b) in enumerate(zip(self.last, now)):
                if a != b: d, s = self.seen(pos_of(self.g, self.sk[i][1])); out.append(dict(who=i, to="far" if b else "near", dist_m=round(d / 100, 2), in_view=s))
        self.last = now; return out

def fly(target, direction, a=4000.0, b=500.0):
    d = np.arange(a, b - 1, -STEP); d = np.concatenate([d, d[::-1]]); eye = np.array(target) + [0, 60, 0]
    return [(eye + np.array([direction[0] * x, 40, direction[1] * x]), eye) for x in d]

def t1(run):
    g = run.g; p0 = [pos_of(g, o) for _, o in run.sk]; g.advance(4); p1 = [pos_of(g, o) for _, o in run.sk]
    still = [i for i in range(len(p0)) if np.linalg.norm(p0[i] - p1[i]) < 1 and np.linalg.norm(p1[i]) > 100]; hero = np.array(g.hero_pos())
    still = [i for i in still if np.linalg.norm(p1[i] - hero) > 200]; pick = []
    for i in still:                                               # three groups apart from each other, those with most company first
        pick.append((-sum(np.linalg.norm(p1[i] - p1[j]) < 1500 for j in range(len(p1))), i))
    use = []
    for _, i in sorted(pick):
        if all(np.linalg.norm(p1[i] - p1[j]) > 2500 for j in use) and len(use) < 3: use.append(i)
    res = []
    for i in use:
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            path = fly(p1[i], d); run.look(*path[0]); g.step(5); run.swaps(); ev = []
            for k, (pos, at) in enumerate(path):
                run.look(pos, at); ev += [dict(e, frame=k) for e in run.swaps()]
            res.append(dict(target=i, at=p1[i].round().tolist(), dir=d, swaps=ev, target_swaps=[e for e in ev if e["who"] == i]))
            print("T1 character %d at %s from %s: %d swaps, %d in view; its own: %s" % (i, p1[i].round().tolist(), d, len(ev), sum(e["in_view"] for e in ev),
                  [(e["to"], e["dist_m"]) for e in res[-1]["target_swaps"]]), flush=True)
    return res

def flips(res):
    """swap pairs of one character within 0.5 m of each other (flip-flop at the edge)."""
    n = 0
    for r in res:
        last = {}
        for e in r["swaps"]:
            if e["who"] in last and last[e["who"]]["to"] != e["to"] and abs(last[e["who"]]["dist_m"] - e["dist_m"]) < 0.5: n += 1
            last[e["who"]] = e
    return n

def path3(start, end, at):
    """start -> end looking at `at`, with a +-30 degree sweep at the start, the middle and the end; tags 'walk' / 'turn'."""
    start, end, at = (np.array(x, float) for x in (start, end, at)); n = int(np.linalg.norm(end - start) / STEP); out = []
    def sweep(p):
        v = at - p
        for k in list(range(0, 31)) + list(range(29, -31, -1)) + list(range(-29, 1)):
            c, s = math.cos(math.radians(k)), math.sin(math.radians(k)); out.append(("turn", p, p + [v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c]))
    for i in range(n + 1):
        p = start + (end - start) * i / n
        if i in (0, n // 2, n): sweep(p)
        out.append(("walk", p, at))
    return out

def count_pops(masks, tags, blob=BLOB):
    """frames where a blob of LOD difference comes or goes that has none near it in the frame before / after. "Near" allows for the picture's own movement:
    6 px a frame while walking, 16 px on a turn (1 degree = 6 px in the middle, 11 px at the sides); on a turn the outer 16 px are not counted."""
    from scipy import ndimage as nd
    out = []
    for k in range(1, len(masks)):
        n = 16 if tags[k] == "turn" else 6; a, b = masks[k - 1], masks[k]
        if not (a.any() or b.any()): continue
        m = b & ~nd.maximum_filter(a, 2 * n + 1) | a & ~nd.maximum_filter(b, 2 * n + 1)
        if tags[k] == "turn": m[:, :16] = m[:, -16:] = False
        lab, c = nd.label(m, np.ones((3, 3))); big = sorted((int(s) for s in (nd.sum(m, lab, range(1, c + 1)) if c else []) if s >= blob), reverse=True)
        if big: out.append(dict(frame=k, tag=str(tags[k]), blobs=big))
    return out

def t3(run, name, path, pieces):
    """each frame is drawn twice with the game's time stopped: LevelOfDetail 1 (stock) and 2 (always the near mesh, no range). What differs is what the
    level of detail does to that frame; a pop is a compact blob (BLOB pixels or more) of it that comes or goes within one frame."""
    from scipy import ndimage as nd
    g = run.g; lod = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"]) + 0x55; assert g.p.u32(lod) == 1, "LevelOfDetail is not 1"
    def grab():
        im = np.zeros((480, 640, 3), np.int16); a = np.asarray(g.shot(blank_ok=True).convert("RGB")); im[:a.shape[0], :a.shape[1]] = a; return im   # shot() cuts black borders off
    keep = []; ev = []; state = None; diff = []; noise = 0; run.look(*path[0][1:]); g.step(5); run.swaps(); ims = []
    for k, (tag, pos, at) in enumerate(path):
        run.look(pos, at); e = [dict(kind="character", **x) for x in run.swaps()]
        now = []
        for n, lo, hi, q in pieces:
            d = (q - run.pos) @ run.rows[0]; now.append(bool(d.max() >= run.far * lo / 100 and d.min() <= run.far * hi / 100 and d.max() > 0))
        if state: e += [dict(kind="scenery", who=pieces[i][0], to="in" if y else "out", in_view=run.seen(pieces[i][3].mean(0))[1]) for i, (x, y) in enumerate(zip(state, now)) if x != y]
        state = now; ev.append(e); keep = [g.p.read(o + 0x1ee, 8) for _, o in run.sk]
        A = grab()
        g.p.write(lod, struct.pack("<I", 2)); g.shot(blank_ok=True); B = grab(); B2 = grab(); g.p.write(lod, struct.pack("<I", 1)); g.shot(blank_ok=True)
        for (_, o), v in zip(run.sk, keep):                              # the 20 / 21 m band remembers its side: put it back
            if g.p.read(o + 0x1ee, 4) != v[:4]: g.p.write(o + 0x1ee, v[:4])
        g.shot(blank_ok=True); A2 = grab(); run.last = [struct.unpack("<ii", v)[1] for v in keep]
        off = lambda x, y: np.abs(x - y).max(2)
        flick = (off(A, A2) > JUMP) | (off(B, B2) > JUMP); noise = max(noise, int(flick.sum()))   # lamps and the like flicker with the clock stopped too
        D = np.minimum(np.minimum(off(A, B), off(A, B2)), np.minimum(off(A2, B), off(A2, B2))); D[nd.binary_dilation(flick, iterations=3)] = 0
        diff.append(D.astype(np.uint8)); ims.append(A.astype(np.uint8))
    np.savez_compressed(os.path.join(OUT, "_diff_%s_far%.0f.npz" % (name, run.far)), diff=np.array(diff), tag=np.array([p[0] for p in path]))
    masks = [d > JUMP for d in diff]; area = [int(m.sum()) for m in masks]; pops = count_pops(masks, [p[0] for p in path])
    for p in pops: p["near"] = sorted({x["kind"] for j in (p["frame"] - 1, p["frame"], p["frame"] + 1) if j < len(ev) for x in ev[j] if x["in_view"]})
    for p in sorted(pops, key=lambda p: -p["blobs"][0])[:8]:
        k = p["frame"]; Image.fromarray(np.hstack([ims[k - 1], ims[k], np.repeat(diff[k][..., None], 3, 2)])).save(os.path.join(OUT, "pop_%s_far%.0f_%03d.png" % (name, run.far, k)))
    cnt = lambda kind, tag: sum(x["in_view"] and x["kind"] == kind for e, p in zip(ev, path) for x in e if p[0] == tag)
    r = dict(path=name, frames=len(path), noise=noise, frames_changed=sum(x >= BLOB for x in area), largest_change_px=max(area), pops={t: sum(p["tag"] == t for p in pops) for t in ("walk", "turn")},
             pop_list=pops, character_swaps_in_view={t: cnt("character", t) for t in ("walk", "turn")}, scenery_switches_in_view={t: cnt("scenery", t) for t in ("walk", "turn")},
             area=area, events=[(k, e) for k, e in enumerate(ev) if e])
    print("T3 %s: %d frames, flicker left out up to %d px, LOD changes the picture in %d (most %d px); pops %s, sizes %s; character swaps in view %s, scenery in / out in view %s" %
          (name, len(path), noise, r["frames_changed"], max(area), r["pops"], [p["blobs"][0] for p in pops], r["character_swaps_in_view"], r["scenery_switches_in_view"]), flush=True)
    return r

def main():
    a = sys.argv[1:]; level = a[a.index("--level") + 1] if "--level" in a else "C2_2"; far = float(a[a.index("--far") + 1]) if "--far" in a else 0
    pieces = scenery(level); print("%d ranged pieces placed" % len(pieces)); run = Run(level, far)
    try:
        res = t1(run); out = dict(level=level, far=run.far, t1=res, flip_flops=flips(res), t3=[])
        good = max(res, key=lambda r: (len(r["target_swaps"]) == 2, sum(e["in_view"] for e in r["swaps"])))
        at = np.array(good["at"]) + [0, 60, 0]; d = np.array([good["dir"][0], 0, good["dir"][1]], float)
        paths = [("guards", path3(at + d * 4000 + [0, 400, 0], at + d * 1000 + [0, 400, 0], at))]
        b = [q for n, _, _, q in pieces if n.startswith("Bridge_loda00")]
        if b:
            c = np.concatenate(b).mean(0); hero = np.array(run.g.hero_pos()); v = hero - c; v[1] = 0; v /= np.linalg.norm(v); print("bridge at", c.round().tolist(), "47 at", hero.round().tolist())
            paths.append(("ship", path3(c + v * run.far * 0.9, c + v * max(run.far * 0.2, 1700), c)))
        for n, p in paths:
            for k in (1, 2): out["t3"].append(t3(run, n + str(k), p, pieces))
        json.dump(out, open(os.path.join(OUT, "%s_pops_far%.0f.json" % (level, run.far)), "w"), indent=1)
        n = sum(len(r["swaps"]) for r in res); print("T1 total: %d flights, %d swaps, %d in view, flip-flops %d" % (len(res), n, sum(e["in_view"] for r in res for e in r["swaps"]), out["flip_flops"]))
        x = [e["dist_m"] for r in res for e in r["swaps"]]; print("  at the 20 / 21 m line: %d; late, one frame after the character came into the picture: %d" % (sum(19 < q < 22 for q in x), sum(not 19 < q < 22 for q in x)))
        for w in ("far", "near"):
            x = [e["dist_m"] for r in res for e in r["swaps"] if e["to"] == w]; print("  to the %s mesh: %d, distance %.1f-%.1f m" % (w, len(x), min(x), max(x)) if x else "  to the %s mesh: 0" % w)
    finally: run.g.close()

if __name__ == "__main__": main()
