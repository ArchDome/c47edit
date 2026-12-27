"""Automated headless test: C1_4's way in through Lei Ling's gate and over the fire ladder (switch lei_gate, tools/rr_lei_gate.py;
owner 2026-12-25). Plan and numbers: tasks/notes/lei-gate/.

data   (no game) the clean level with the edit, saved and read again: every new object once, a second apply adds nothing; nothing else
       moved (so Agent Smith's roadblock in the west is as it was); from the start 47 can walk to the gate, with the gate open through
       the yard, from the ladder's top over the stairs to the roof ladder and back, and nowhere out of the level (re/walkgrid.py); both
       wings are doors like the yard's own; the ends of both ladders' guides are 1.1 m above the floors, as at every ladder 47 can climb; people's path grid is joined at the gate
       and the old roadblock; no mesh's light-map coordinates run over another's data; Lei's run past the roadblock has 50 cm or more on both sides; the scripts take the edits after all others.
way    47 walks with the real keys from the street through the gate (action key), over the yard, up the ladder, over the stairs, down to
       the roof - and all the way back, the gate opened from inside. Never in the ROOT room (= nothing drawn), no empty picture.
sneak  the same way in with the sneak key while the yard guard walks his round and can see 47 (his own clothes): 47 starts 7 s after
       the guard leaves the gate and is on the ladder and over the stairs before anybody reacts.
lei    the gate was opened by 47, then her goodbye sequence: she gets away east past the roadblock and is gone.
grid   47 is put on every 2 m of the new ground: 8 pictures all round (an empty one = not drawn) and 1 m walked in 4 directions where
       the way is free by the level's data (less than 40 cm = he sticks). Flagged pictures stay in test-results/lei_gate/.
`--stock` = the clean level (expected FAIL).   usage: python test_lei_gate.py [data way sneak lei grid] [--stock] [--shots]"""
import math, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE): sys.path.insert(0, p)
import numpy as np
import c47spk as S, rr_lei_gate as G

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
SHOTS = "--shots" in sys.argv
PARTS = ("data", "way", "sneak", "lei", "save", "grid")
WANT = [a for a in sys.argv[1:] if a in PARTS] or list(PARTS)
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
OUT = os.path.join(TOOLS, "test-results", "lei_gate")
WINGS = tuple(G.WINGS)

# x, z on the ground
START = (2750.0, -1000.0)
STREET = [(2750, -100), (5000, -100), (5700, 60), (5790, 1140)]        # up to the gate, 1.1 m in front of it
YARD = [(5700, 1500), (5350, 2300), (4680, 3510), (4680, 4200), (4330, 4250)]        # behind his back, to the ladder's foot
FOOT, TOP = (4300.0, 4250.0), (4150.0, 4250.0)                         # by the ladder's guide: 4253 / 4190
STAIRS = [(4090, 4250), (3230, 4250), (3205, 4250)]                    # over the roof to the top of the roof ladder
ROOFTOP = (3060.0, 4250.0)
GOODBYE = (5848.0, 1365.0)

# ---------------------------------------------------------------- data
def world(lev, o):
    import c47mesh as M
    v = np.frombuffer(M.mesh_raw(lev.lv, o)["verts"], "<f4").reshape(-1, 3); return (np.c_[v, np.ones(len(v))] @ lev.world[o.id])[:, :3]

def walks(path):
    """What 47 can reach, worked out from the solid faces."""
    import walkgrid as W
    res = {}; g = W.Grid(path, (1900, -180, -1250), (7700, 260, 6050), 20)
    a = np.array([g.spot(c) for c in g.flood([(2750, -20, -150)])])
    res["47 can walk from the start to the gate"] = bool((np.hypot(a[:, 0] - 5790, a[:, 2] - 1140) < 60).any())
    res["the closed gate holds him"] = not (a[:, 2] > 1300).any()
    g = W.Grid(path, (1900, -180, -1250), (7700, 260, 6050), 20, WINGS); b = np.array([g.spot(c) for c in g.flood([(2750, -20, -150)])])
    res["through the open gate he gets to the ladder"] = bool((np.hypot(b[:, 0] - FOOT[0], b[:, 2] - FOOT[1]) < 40).any())
    res["nowhere out of the level in the east"] = b[:, 0].max() < 6330
    g = W.Grid(path, (1150, 640, 3400), (4300, 1560, 5150), 20)
    c = np.array([g.spot(k) for k in g.flood([(TOP[0], 705, TOP[1])])] or [(9e9, 0, 0)]); d = np.array([g.spot(k) for k in g.flood([(3160, 1235, 4250)])] or [(-9e9, 0, 0)])
    res["from the ladder's top to the roof ladder"] = c[:, 0].min() < 3165
    res["and back from there"] = d[:, 0].max() > 4100
    return res

def lei_clear(new):
    """The nearest solid thing (knee to head) to her line past the roadblock; the invisible walls do not hold the game's people."""
    import walkgrid as W
    tri, ids = W.solid(new, WINGS); m = (tri[:, :, 1].max(1) > 25) & (tri[:, :, 1].min(1) < 165) & np.array([new.lv.byid[i].path[-1] != G.WALL[0] for i in ids])
    t = tri[m][:, :, [0, 2]]; best = 1e9; line = [np.array(p) for p in G.LEI_RUN]
    for a, b in zip(line, line[1:]):
        for f in np.linspace(0, 1, 40):
            p = a + f * (b - a)
            for k in range(3):
                u, v = t[:, k], t[:, (k + 1) % 3]; d = v - u; s = np.clip(((p - u) * d).sum(1) / np.maximum((d * d).sum(1), 1e-6), 0, 1)[:, None]
                best = min(best, float(np.hypot(*(u + s * d - p).T).min()))
    return best

def scripts():
    """All of C1_4's edits to the two scripts one after the other, as build_mod.py does it."""
    import rr_kitchen_doors as K, rr_skip_cutscene as C
    z = zipfile.ZipFile(FRESH); cur = {}; read = lambda m: cur.get(m) or z.read(m)
    for f in (K.patch, C.patch_lei, G.patch): cur.update(f(read))
    a, b = cur[G.MEMBER].decode("latin-1"), cur[G.GUARD].decode("latin-1")
    return a.count("if ( RRHitmanUp() )") == 1 and "&& RRHitmanUp" not in a and a.count("System.GetTime() < fRRStart") == 1 and a.count("RunToAbsolute") == len(G.LEI_RUN) and b.count("Sleep(") == len(G.STOPS)

def data():
    import levelmap, c47mesh as M, c47pf_edit as P
    os.makedirs(OUT, exist_ok=True); t = os.path.join(OUT, "data_%d.zip" % os.getpid()); lv = S.Level(FRESH)
    if not STOCK: G.apply(lv, "C1_4")
    again = G.apply(lv, "C1_4") if not STOCK else "stock"; lv.dirty.add(lv.objects[0]); lv.save(t); res = {}
    try:
        old, new = levelmap.Level(FRESH), levelmap.Level(t); objs = [o for o in new.lv.objects if o.path[:1] != ["<clip>"]]; names = [o.name for o in objs]
        mine = [G.SLIT[0], "RR_LeiGate_LadderFoot"] + list(G.BOXES)
        res["every new object is there once"] = all(names.count(n) == 1 for n in mine); res["a second apply adds nothing"] = again is None
        over = M.uv2_overruns(new.lv); print("  meshes whose light-map coordinates run over: %d %s" % (len(over), over[:2]))
        res["every mesh has room for its light-map coordinates"] = not over
        key = lambda o: (tuple(o.path), o.name, o.classname); was, now = {}, {}
        for lev, d in ((old, was), (new, now)):
            for o in lev.lv.objects:
                if o.path[:1] != ["<clip>"]: d.setdefault(key(o), []).append(lev.world[o.id][3][:3])
        moved = {k[1] for k in was if len(was[k]) != len(now.get(k, ())) or np.abs(np.array(was[k]) - np.array(now[k])).max() > 0.5}
        allowed = set(G.SIGNS) | set(G.MOVED) | {G.WALL[1]}; under = {k[1] for k in was if set(k[0]) & set(G.SIGNS)}
        print("  moved: %s" % sorted(moved - under)); res["nothing moved but the eastern roadblock"] = moved - under <= allowed and (STOCK or allowed <= moved)
        west = [k for k in was if k[1] == "Coli_Box_01"]; res["Agent Smith's roadblock in the west stands as it did"] = len(west) == 1 and np.allclose(was[west[0]], now[west[0]])
        w = [o for o in objs if o.name in WINGS]; donor = [o for o in objs if o.name == G.DOOR][0]
        dp = lambda o: [e[2] for e in o.dbl.entries[o._names().index("<end ZSTDOBJ>") + 1:]]   # angle, steps, shuts itself, NotifyGate, ..., sounds (6, 7), ..., locked (10) ...
        same = lambda o: len(dp(o)) == 17 and all(repr(a) == repr(b) for i, (a, b) in enumerate(zip(dp(o), dp(donor))) if i not in (0, 3, 6, 7)) and not dp(o)[10]
        res["both wings are doors, opened with the action key"] = len(w) == 2 and all(o.get("Routs") == donor.get("Routs") and same(o) for o in w)
        ends = {}; b = new.lv.root.find("REVP").maindata
        for room in (G.YARD, G.ROOF):
            g = [o for o in objs if o.name == G.GUIDE and room in o.path][0]; h = new.lv.header(g.hoff)
            ends[room] = [struct.unpack_from("<3f", b, h[6] * 4 + 12 * i)[1] + new.world[g.id][3][1] for i in (0, h[10] - 3)]
        print("  the ladders' guides end at y %s" % ends); res["both ladders can be taken hold of, at the foot and at the top"] = all(abs(y - f - 110) < 10 for y, f in zip(ends[G.YARD] + ends[G.ROOF], (0, 705, 700, 1235)))
        _, pg = P.grid(new.lv); raw = [o for o in old.lv.objects if o.classname == "ZPathFinder2"][0].dbl.entries[14][2]
        res["path grid: read and written back unchanged"] = P.pack(P.parse(raw)) == bytes(raw)
        def part(room, x, z):
            r = P.room(pg, room); hit = [r["leaves"][l][5] for l, c in P.cells(r).items() for q in [P.world(r, c)] if q[0] <= x <= q[1] and q[2] <= z <= q[3]]; return set(hit)
        res["path grid: joined at the gate"] = bool(part(G.YARD, 5790, 1200) & part(G.YARD, 5790, 1500)); res["path grid: joined at the old roadblock"] = bool(part(G.STREET, 3100, -150) & part(G.STREET, 3600, -150))
        c = lei_clear(new); print("  Lei's line: nearest thing %.0f cm" % c); res["Lei gets past the roadblock (50 cm or more either side)"] = c >= 50 and not STOCK
        res.update(walks(t))
    finally: os.remove(t)
    res["the scripts take the edits"] = scripts()
    return res

# ---------------------------------------------------------------- in the game
def build(p, start=None):
    """The built level; the switch applied here if the build has it off; --stock: the clean one."""
    import headless, testcopy, rr_kitchen_doors as K
    src = FRESH if STOCK else os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"); lv = S.Level(src); z = zipfile.ZipFile(src); cur = {}
    if not STOCK and G.apply(lv, "C1_4"): cur = G.patch(z.read)
    if start:                                                # Lei goes straight to a sequence (test only)
        t = (cur.get(G.MEMBER) or z.read(G.MEMBER)).decode("latin-1"); nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
        old = '\t\tip.uprintf( "LEI: WaitForCustomers called by StartingPoint" );\n\t\tSwitchState( WaitForCustomers );\n'; assert t.count(old) == 1
        cur[G.MEMBER] = t.replace(old, '\t\tSleep(40.0);\n\t\tSystem.print("RRLG start");\n\t\tSwitchState( %s );\n' % start).replace("\n", nl).encode("latin-1")
    lv.dirty.add(lv.objects[0]); tmp = p + ".lv.zip"; lv.save(tmp)
    if cur: testcopy.make(tmp, p, drop=("",), scripts=cur); os.remove(tmp)
    else: os.replace(tmp, p)

class Rig:
    def __init__(self, seen=False, start=None, res="800x600", film=False):
        """film: with our plugin (the mod's view, 2.5 x as far; without it far houses are flat grey) and without the debug texts."""
        import headless
        self.path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, start), key=("lei_gate", STOCK, start, open(G.__file__, encoding="utf-8").read()),
                                               depends=[FRESH, os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), G.__file__])
        self.g = g = headless.Game(rel.replace("\\", "/"), cmds=[] if seen else ["god 1", "invisible 1"], lock=True, timeout=240, res=res, plugins=[os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")] if film else [], own_profile=film)
        self.sign = -1; self.rooms = set(); self.empty = []; self.quick = 200; self.n = 0; self.held = set(); self.last = None; g.capture_log(); g.advance(3)
        if film: g.p.write(g.sysinterface() + 0xa75, bytes(4))           # capture_log turns it on; off = no debug texts, but no log either
    def close(self):
        self.g.close()
        try: os.remove(self.path)
        except OSError: pass
    def pos(self): return np.array(self.g.hero_pos(), float)
    def room(self):
        p = self.g.p; return p.cstr(p.u32(p.u32(p.u32(self.g.hero() + 0x44) + 0x44) + 0x34), 48)
    def step(self, n=1):
        self.g.step(n); r = self.room()
        if r != self.last: print("    room %s at %s" % (r, self.pos().round().astype(int).tolist()), flush=True); self.last = r
        self.rooms.add(r); return self.pos()
    def off(self, q):
        p = self.pos(); return (math.degrees(math.atan2(q[1] - p[2], q[0] - p[0])) - self.g.hero_yaw() - 180 + 180) % 360 - 180
    def turn_to(self, q, tol=3.0):
        for _ in range(16):
            e = self.off(q)
            if abs(e) < tol: return
            px = int(np.clip(self.sign * e / 0.0325, -1200, 1200)) or 1; self.g.turn(px, steps=max(1, abs(px) // self.quick)); self.step(4)
            if abs(self.off(q)) > abs(e) + 1: self.sign = -self.sign
    def dist(self, q): p = self.pos(); return math.hypot(q[0] - p[0], q[1] - p[2])
    def walk(self, q, near=30.0, secs=60.0, mod=None, stop=True):
        """Forward (with the sneak key held if mod), steered with the mouse, until he is there. False: something holds him."""
        g = self.g; full = max(1.0, self.dist(q)); a = self.pos(); self.turn_to(q); t0 = g.time(); last = self.pos(); still = 0
        if mod: g.key_down(mod)
        g.key_down("forward"); ok = False; i = 0
        while g.time() - t0 < secs:
            p = self.step(3); i += 1; d = self.dist(q)
            if d < near or (p[0] - a[0]) * (q[0] - a[0]) + (p[2] - a[2]) * (q[1] - a[2]) > full * full: ok = d < 110; break       # past it, beside it
            still = still + 1 if np.linalg.norm(p - last) < 1.0 else 0; last = p
            if still > 12: break
            if i % 5 == 4 and abs(self.off(q)) > 4 and d > 60: self.turn_to(q)
        g.key_up("forward")
        if mod: g.key_up(mod)
        self.step(2 if not stop else 8); print("    %s (%d, %d) at %s, t %.1f" % ("at" if ok else "STUCK on the way to", *q, self.pos().round().astype(int).tolist(), g.time()), flush=True); return ok
    def shot(self, name):
        os.makedirs(OUT, exist_ok=True); f = os.path.join(OUT, name + ".png"); im = np.asarray(self.g.shot(f, blank_ok=True).convert("L"), float); h = im.shape[0]
        mid = im[h // 6: h * 5 // 6]; flat = np.bincount(mid.astype(np.uint8).ravel(), minlength=256).max() / mid.size; bad = mid.std() < 8 or flat > 0.6
        if bad: self.empty.append(name)
        elif not SHOTS: os.remove(f)
        return bad
    def wings(self):
        """{wing: its door object} (Doors.cpp classes, as test_kitchen_doors.py finds them)."""
        sys.path.insert(0, os.path.join(TOOLS, "scratch")); from clip_scan_regions import regions
        import test_kitchen_doors as K
        p = self.g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000; want = np.array([v + rb for v in K.VTS], "<u4"); out = {}
        for base, size in regions(p.h):
            try: b = p.read(base, size)
            except OSError: continue
            a = np.frombuffer(b[: len(b) // 4 * 4], "<u4")
            for i in np.nonzero(np.isin(a, want))[0]:
                d = base + 4 * int(i)
                try: nm = p.cstr(p.u32(p.u32(d + 0x91) + 0x34), 48)
                except OSError: continue
                if nm in WINGS and p.u32(d + 0x7d) <= 3: out.setdefault(nm, d)
        return out
    def gap(self, W, z):
        """In front of the wing that stands open (the other one stays shut, and holds him if he walks at the middle): the middle of its half, at z."""
        p = self.g.p; o = [n for n in WINGS if n in W and p.u32(W[n] + 0x7d) in (0, 1)] or [WINGS[1]]
        x = {WINGS[0]: 5656.0, WINGS[1]: 5942.0}[o[-1]]; print("    open: %s" % o, flush=True); return (x, z)
    def open(self, W, name):
        """Up to the gate until it stops him, as the player does (from 85 cm the key does nothing, at the stock doors either), then the action key;
        True when a wing moves within 2 s."""
        d = W.get(name)
        if not d: return False
        best = self.pos()
        for _ in range(16):
            self.g.hold("forward", 0.2); self.g.advance(0.1); p = self.step(1)
            if np.linalg.norm(p - best) < 2.0: break
            best = p
        print("    at the gate: %s" % self.pos().round().astype(int).tolist(), flush=True); self.g.press("action")
        for _ in range(20):
            self.g.advance(0.1); self.step(1)
            if any(self.g.p.u32(v + 0x7d) in (0, 1, 2) for v in W.values()): return True       # whichever wing he stands nearer to
        return False
    def climb(self, spot, look, done, keys=("forward",), secs=25.0):
        """Up to `spot`, face `look`, hold the key until done(pos). -> seconds, or None"""
        g = self.g
        for key in keys:
            self.walk(spot, near=12.0, secs=8.0); self.turn_to(look); t0 = g.time(); g.key_down(key); ys = []
            while g.time() - t0 < secs:
                p = self.step(3); ys.append(p[1])
                if done(p): g.key_up(key); self.step(8); print("    climbed with %s in %.1f s, y %.0f..%.0f" % (key, g.time() - t0, min(ys), max(ys)), flush=True); return g.time() - t0
                if len(ys) > 40 and max(ys[-40:]) - min(ys[-40:]) < 2: break
            g.key_up(key); self.step(8); print("    %s does not take him there: at %s" % (key, self.pos().round().tolist()), flush=True)
        return None

def place(g, x, y, z, deg):
    from test_suspicion import place as put
    put(g, (x, y, z), deg)

def way(film=None):
    r = Rig(res="1280x720" if film or SHOTS else "800x600"); g = r.g; res = {}; rec = None; n = 0
    def legs(L, name, mod=None):
        nonlocal n
        for q in L:
            if not r.walk(q, mod=mod): return False
            n += 1
            if not film: r.shot("way_%02d_%s" % (n, name))
        return True
    try:
        place(g, START[0], 15.0, START[1], 90.0); g.advance(1.0); W = r.wings(); print("  gate wings: %s" % sorted(W)); res["way: the gate's wings are doors in the game"] = len(W) == 2
        if film: r.quick = 40; rec = film(g)
        res["way: down the street to the gate"] = ok = legs(STREET, "street")
        if ok: r.turn_to((5790, 1300)); res["way: the action key opens the gate from the street"] = ok = r.open(W, WINGS[1]) or r.open(W, WINGS[0])
        if ok: g.advance(1.2); r.shot("gate_open"); res["way: over the yard to the ladder"] = ok = legs([r.gap(W, 1120), r.gap(W, 1450)] + YARD[1:], "yard")
        if ok: up = r.climb(FOOT, (4100, 4250), lambda p: p[1] > 690 and p[0] < 4200); res["way: up the ladder"] = ok = up is not None
        if ok: res["way: over the stairs"] = ok = legs(STAIRS, "stairs") and r.pos()[1] > 1150
        if ok: dn = r.climb((3185, 4250), (3400, 4250), lambda p: p[1] < 717 and p[0] < 2990, keys=("back",)); res["way: backwards down the roof ladder, climbed, not fallen"] = ok = dn is not None and dn > 3
        if ok: res["way: on the roof"] = ok = legs([(2960, 4450)], "roof")
        if rec: g.advance(1.0); rec.on = False
        if ok and not film:
            res["back: up from the roof"] = ok = legs([(2880, 4250)], "roof2") and r.climb((3055, 4250), (3200, 4250), lambda p: p[1] > 1225 and p[0] > 3150) is not None
            if ok: res["back: over the stairs"] = ok = legs([(3230, 4250), (4090, 4250)], "stairs2") and 690 < r.pos()[1] < 800
            if ok: dn = r.climb((4165, 4250), (3900, 4250), lambda p: p[1] < 20 and p[0] > 4360, keys=("back",)); res["back: backwards down the ladder, climbed, not fallen"] = ok = dn is not None and dn > 4
            if ok: res["back: over the yard to the gate"] = ok = legs([(4680, 4200), (4680, 3510), (5350, 3300), (5350, 2300), (5790, 1370)], "yard2")
            if ok:
                g.advance(12); st = {k: g.p.u32(d + 0x7d) for k, d in W.items()}; print("  gate now: %s" % st); res["the gate has shut itself (or stands as he left it)"] = all(v in (0, 1, 2, 3) for v in st.values())
                r.turn_to((5790, 1100)); res["back: the gate opens from inside"] = ok = st[WINGS[1]] in (0, 1) or r.open(W, WINGS[1]) or r.open(W, WINGS[0])
            if ok: g.advance(1.2); res["back: out into the street"] = legs([r.gap(W, 1390), r.gap(W, 1050), (5700, 60)], "out")
        res["way: he is always in a room of the level (else nothing is drawn)"] = "ROOT" not in r.rooms and "" not in r.rooms; res["way: no empty picture"] = not r.empty
        print("  rooms %s, empty pictures %s" % (sorted(map(str, r.rooms)), r.empty))
    finally:
        r.close()
        if rec: res["the clip is made, no picture missed"] = bool(rec.finish()) and rec.fails == 0
    return res

def guard(g, name="RedDragonMemberRoof"):
    """(his script's state, position) - as tools/re/mansion_watch.py reads it"""
    p = g.p
    for t in g.characters():
        try:
            if p.cstr(p.u32(p.u32(t + 0x44) + 0x34), 64) != name: continue
            vm = p.u32(t + 0xa43); return (p.cstr(p.u32(vm + 0xb9), 96) or "").split(".")[-1] if vm else "", np.array(g.char_pos(t))
        except OSError: pass
    return None, None

def sneak(film=None):
    """The timing: in 7 s after he leaves point 4, straight behind his back (scratch/lei_gate/route.py: 3 s to spare all the way)."""
    r = Rig(seen=True, res="1280x720" if film else "800x600", film=bool(film)); g = r.g; res = {}; rec = None; P4 = np.array((5805.0, 1580.0)); log = []
    try:
        place(g, STREET[-1][0], 15.0, STREET[-1][1], 90.0); g.advance(1.0); W = r.wings(); near = False; t0 = None; still = None
        while g.time() < 220:                                # wait until he has stood at the gate and leaves it
            g.advance(0.25); st, p = guard(g); d = float(np.hypot(*(p[[0, 2]] - P4))) if p is not None else 9e9
            if d < 60 and not near: near = True; still = g.time()
            if near and d > 90: t0 = g.time(); break
        print("  he came to the gate at %s, left at %s (state %s)" % (still, t0, st)); res["sneak: the guard stands at the gate about 8 s"] = t0 is not None and 5 < t0 - still < 13
        calm = st
        if t0 is None: return res
        if film: r.quick = 40; r.turn_to((5790, 1300)); g.advance(max(0.1, 3.0 - (g.time() - t0))); rec = film(g)
        g.advance(max(0.1, 5.5 - (g.time() - t0))); r.turn_to((5790, 1300)); ok = r.open(W, WINGS[1]) or r.open(W, WINGS[0]); g.advance(1.0); t1 = g.time(); a = r.pos(); s = 0.0
        for i, q in enumerate([r.gap(W, 1120), r.gap(W, 1450)] + YARD[1:]):       # film: past the guard he walks upright, else it is over a minute
            b = r.pos(); ok = ok and r.walk(q, mod=None if film and i > 2 else "sneak"); s += float(np.hypot(*(r.pos() - b)[[0, 2]])); log.append((round(g.time() - t0, 1), guard(g)[0]))
            if not ok: break
        print("  he sneaks %.0f cm/s (reckoned with 133)" % (s / max(0.1, g.time() - t1)))
        up = r.climb(FOOT, (4100, 4250), lambda p: p[1] > 690 and p[0] < 4200) if ok else None; log.append((round(g.time() - t0, 1), guard(g)[0]))
        ok = up is not None and all(r.walk(q, mod=None if film else "sneak") for q in STAIRS); log.append((round(g.time() - t0, 1), guard(g)[0]))
        print("  ladder %s s (reckoned with 6.5-11); guard's states %s, calm = %s" % (up and round(up, 1), log, calm))
        if film:
            ok = ok and r.climb((3185, 4250), (3400, 4250), lambda p: p[1] < 717 and p[0] < 2990, keys=("back",)) is not None; res["film: down the other side"] = bool(ok); g.advance(1.5); rec.on = False
            log.append((round(g.time() - t0, 1), guard(g)[0]))
        res["sneak: 47 is over the stairs"] = bool(ok); res["sneak: the guard never noticed"] = len(log) > 5 and all(s == calm for _, s in log)
    finally:
        r.close()
        if rec: res["the clip is made, no picture missed"] = bool(rec.finish()) and rec.fails == 0
    return res

def lei():
    r = Rig(start="PlayCutSeq_GoodBye"); g = r.g; res = {}
    try:
        place(g, GOODBYE[0], 15.0, 1500.0, -90.0); g.advance(1.0); W = r.wings(); r.turn_to((5790, 1100)); res["lei: 47 has opened the gate before"] = r.open(W, WINGS[1]) or r.open(W, WINGS[0])
        place(g, GOODBYE[0], 15.0, 1500.0, -90.0); g.advance(1.0); g.press("action"); t = None; first = {}; far = []; me = None
        while g.time() < 140:
            g.advance(0.25)
            if t is None and any("RRLG start" in l for l in g.take_log()): t = g.time()
            if t and me is None and g.time() - t > 13.5:     # after the sequence she is the one next to him
                pos = {c: np.array(g.char_pos(c)) for c in g.characters()}; h = r.pos(); me = min((c for c in pos if np.linalg.norm(pos[c] - h) > 50), key=lambda c: np.linalg.norm(pos[c] - h))
            if me: far.append(np.array(g.char_pos(me)).round())
            if far and far[-1][0] > 7600: break
        way_ = far[::12]; print("  she runs: %s" % [tuple(int(v) for v in p[[0, 2]]) for p in way_][:40])
        res["lei: she runs away east past the roadblock"] = bool(far) and far[-1][0] > 7600
        res["lei: without standing still for 3 s"] = len(far) > 12 and all(np.linalg.norm(far[i + 12] - far[i]) > 30 for i in range(len(far) - 12))
        g.advance(3); r.shot("lei_after"); res["lei: the picture is there afterwards"] = not r.empty
    finally: r.close()
    return res

def save():
    """The built level through its laptop: saved behind the open gate, on the roof, and on the ladder; loaded from the street each time."""
    import shutil, glob, headless, test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4
    shutil.rmtree(ts.SAVES, ignore_errors=True); g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI]); res = {}
    call = lambda n, *a: g.plugin_call(tc.ASI, n, a); r = Rig.__new__(Rig); r.g = g; r.path = ""
    r.sign = -1; r.rooms = set(); r.empty = []; r.quick = 200; r.n = 0; r.held = set(); r.last = None
    def tough(): g.cmd("god 1"); g.cmd("invisible 1"); g.p.write(g.hero() + 0x3024, struct.pack("<i", 30000))
    def reload(tag, away=(2750, 15.0, -900)):
        was = r.pos(); n = len(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)); g.press("f5"); blocked = call("c47menu_sv_blocked"); tc.run(g, 4.0)
        made = len(glob.glob(os.path.join(ts.SAVES, "**", "*.sav"), recursive=True)) > n; print("  %s: saved %s (blocked %#x) at %s" % (tag, made, blocked, was.round().tolist()), flush=True)
        if not made: return False, 0.0
        place(g, away[0], away[1], away[2], 90.0); g.advance(1.0); loads = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9"); ok = t4.wait_load(g, call, loads, tag)
        if not ok: raise StopIteration
        g._hero = 0; g.advance(1.0); tough(); g.advance(3.0); d = float(np.linalg.norm(r.pos() - was)); print("  %s: loaded, 47 at %s, %.0f cm from there" % (tag, r.pos().round().tolist(), d), flush=True); return True, d
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.capture_log(); tough(); g.advance(1.0)
        place(g, STREET[-1][0], 15.0, STREET[-1][1], 90.0); g.advance(1.0); tough(); W = r.wings(); r.turn_to((5790, 1300)); res["save: the gate opens"] = r.open(W, WINGS[1]) or r.open(W, WINGS[0]); g.advance(1.0)
        ok = r.walk(r.gap(W, 1120)) and r.walk(r.gap(W, 1450)); made, d = reload("behind the gate"); res["save: loaded behind the gate"] = ok and made and d < 60
        W = r.wings(); st = {k: g.p.u32(v + 0x7d) for k, v in W.items()}; print("  gate after the load: %s" % st); r.turn_to((5790, 1100))
        res["save: the gate opens again after the load (or stands open)"] = len(W) == 2 and (1 in st.values() or 0 in st.values() or r.open(W, WINGS[1]) or r.open(W, WINGS[0])); g.advance(1.0)
        ok = all(r.walk(q) for q in YARD[1:]) and r.climb(FOOT, (4100, 4250), lambda p: p[1] > 690 and p[0] < 4200) is not None; res["save: up the yard ladder"] = ok
        ok = ok and all(r.walk(q) for q in STAIRS) and r.climb((3185, 4250), (3400, 4250), lambda p: p[1] < 717 and p[0] < 2990, keys=("back",)) is not None and r.walk((2880, 4250)); res["save: down on the roof"] = ok
        made, d = reload("on the roof"); res["save: loaded on the roof"] = made and d < 60
        res["save: up the roof ladder after the load"] = r.climb((3055, 4250), (3200, 4250), lambda p: p[1] > 1225 and p[0] > 3150) is not None
        place(g, 4330, 15.0, 4250, 180.0); g.advance(1.0); tough(); r.turn_to((4100, 4250)); g.hold("forward", 4.0); made, d = reload("on the ladder")      # allowed or refused, but never stuck
        r.turn_to((4900, 4250)); a = r.pos(); g.hold("forward", 1.5); g.advance(1.5); m = float(np.linalg.norm(r.pos() - a)); print("  after that he moves %.0f cm, at %s" % (m, r.pos().round().tolist())); res["save: on the ladder - he is not stuck afterwards"] = m > 100
    except StopIteration: res["save: the load is done"] = False
    finally: g.close()
    return res

def nodes():
    """[(x, y, z, [free directions])] every 2 m over the new ground: from the level's own data."""
    import walkgrid as W
    out = []; tmp = os.path.join(OUT, "grid_%d.zip" % os.getpid()); os.makedirs(OUT, exist_ok=True); lv = S.Level(FRESH); G.apply(lv, "C1_4"); lv.dirty.add(lv.objects[0]); lv.save(tmp)
    try:
        for lo, hi, st, area in (((1900, -180, -1250), (7700, 260, 6050), (2750, -20, -150), lambda x, z: x > 3150), ((1150, 640, 3400), (4300, 1560, 5150), (4150, 705, 4250), lambda x, z: True),
                                 ((1150, 640, 3400), (4300, 1560, 5150), (3110, 700, 4250), lambda x, z: True)):
            g = W.Grid(tmp, lo, hi, 40 if hi[1] < 300 else 20, WINGS); seen = g.flood([st]); done = set()
            for i, j, h in sorted(seen):
                x, _, z = g.spot((i, j, h)); k = (round(x / 200), round(z / 200), round(h / 200))
                if k in done or not area(x, z): continue
                done.add(k); free = []
                for d, (a, b) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
                    if all(any((i + a * s, j + b * s, q) in seen for q in range(h - 60, h + 61, 5)) for s in range(1, 14)): free.append(90 * d)
                out.append((x, h, z, free))
    finally: os.remove(tmp)
    return out

def grid():
    N = nodes(); r = Rig(); g = r.g; res = {}; stick = []; fell = []; empty = []; held = []; tested = 0
    print("  %d places" % len(N), flush=True)
    try:
        for i, (x, y, z, free) in enumerate(N):
            place(g, x, y + 20, z, 0.0); r.step(6); p = r.pos()
            if abs(p[1] - y) > 80 or r.room() == "ROOT": fell.append((round(x), y, round(z), p.round().tolist())); continue
            for d in range(0, 360, 45):
                place(g, p[0], p[1], p[2], float(d)); g.step(3)
                if r.shot("grid_%d_%d_%d_%d" % (x, y, z, d)): empty.append((round(x), y, round(z), d))
            for d in free:
                place(g, p[0], p[1], p[2], float(d)); g.step(3); a = r.pos(); g.hold("forward", 1.0); b = r.pos(); tested += 1
                known = (y < 100 and z < 1320 and d == 270) or (y == 700 and z < 4030 and d in (0, 180))       # the shut gate; put down touching the roof's north wall (12-25: walked there he always gets off)
                if np.hypot(*(b - a)[[0, 2]]) < 40: (held if known else stick).append((round(x), y, round(z), d, b.round().tolist()))
            if i % 25 == 0: print("  %d/%d: %d stick, %d fell, %d empty pictures" % (i, len(N), len(stick), len(fell), len(empty)), flush=True)
    finally: r.close()
    for n, l in (("sticks", stick), ("held by the gate or the roof wall, known", held), ("does not stand", fell), ("empty picture", empty)): print("  %s: %s" % (n, l[:40]))
    res["grid: he can walk wherever the data says so (%d tries)" % tested] = tested > 100 and not stick; res["grid: he stands on every spot"] = not fell; res["grid: the world is drawn everywhere"] = not empty
    return res

def main():
    ok = True
    for part in WANT:
        print("== %s%s" % (part, " (clean level)" if STOCK else ""), flush=True)
        try: res = {"data": data, "way": way, "sneak": sneak, "lei": lei, "save": save, "grid": grid}[part]()
        except Exception as e:
            import traceback; traceback.print_exc(); res = {"%s runs through" % part: False}
        for k, v in res.items(): print("  %-4s %s" % ("ok" if v else "FAIL", k))
        ok = ok and bool(res) and all(res.values())
        if STOCK and not ok: break                            # one failing part is the proof
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__": main()
