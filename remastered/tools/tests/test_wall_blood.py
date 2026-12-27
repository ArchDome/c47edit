"""Automated headless test: blood on the wall behind a man who is shot (feature wall_blood; c47menu wall_blood.rs;
tasks/notes/wall-blood.md). Muted, hidden desktop, mouse never clipped (headless.Game).

C1_2 copies, 47 with the silenced Beretta in first person, a real shot at a real man (his damage factors at 1 % so that
he stays alive); every case is its own game:
  near       the door guard, a wall about 1 m behind him. After one hit: exactly one wall stain; its middle and normal are
             where a ray through the LEVEL FILE's own faces (not the game's) says the bullet's line meets the wall; the
             decal object lives, all its corners lie in one plane. Pictures (the guard moved away): with the stain, then
             with the stain taken away, same camera - the changed spot is in the middle part of the picture, redder and
             not brighter than the bare wall; two pictures with nothing changed differ far less. The stain follows its
             surface when that is moved. 60 injected hits: never more than Max marks, the game lives.
  switch_off [WallBlood] Enabled=0: nothing hooked, no stain object in the level after the same shots.
  no_blood   the game's own blood switch off: the hit is seen, no stain.
  far        ReachCm=50, so that the wall is out of reach, Floor=0: the hit is seen, no stain.
  floor      the same with Floor=1: one stain, on the floor just behind him.
  door       the guard in front of a door leaf (doors were refused at first: the engine marks them as moving); a
             big one over the gap is on both leaves.
  wall_only  a shot at the wall beside the guard: an impact, no hit on a man, no stain (bullet holes counted, printed).
python tests/test_wall_blood.py [case ...]     --stock = [WallBlood] off in every case: expected FAIL
exit 0 = pass. Pictures: test-results/wall_blood_*.png"""
import math, os, shutil, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
from PIL import ImageFilter
import headless
import c47spk as S, c47mesh as M, c47_tex_context as X
import test_lure as L

RUN_ALONE = True      # mouse aiming (as test_lure)
MUTATE = [("feature_off", "wall_blood"), ("ini", "c47menu", "WallBlood", "ReachCm", "50")]   # the wall is 75-110 cm away
OUT = os.path.join(TOOLS, "test-results")
STOCK = "--stock" in sys.argv
MAX = 24                                                            # small, so that the limit is reached soon
# character, direction the bullet flies (degrees, 0 = +z, 90 = +x), 47's distance. Measured in the level file 2026-12-25
NEAR = ("RedDragonMember#door0", 45, 300)                           # Wall_103 75-106 cm behind his post, 7 m free before him
CASES = {"near": (NEAR, {}), "switch_off": (NEAR, {"Enabled": 0}), "no_blood": (NEAR, {}), "far": (NEAR, {"Floor": 0, "ReachCm": 50}),
         "floor": (NEAR, {"ReachCm": 50}), "wall_only": (NEAR, {}), "door": (NEAR, {})}
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True); return bool(cond)

def build_level(who, ang, dist):
    def build(p):
        a = math.radians(ang)
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", who, "--dist", str(dist),
                        "--dx=%.4f" % -math.sin(a), "--dz=%.4f" % -math.cos(a), "--out", p], check=True, capture_output=True)
    return headless.cached_level("C1_HongKong", build, key=("wall_blood", who, ang, dist),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "re", "place_near_post.py")])

class Faces:
    """The level file's own solid faces (Shot and BlockSight on), for rays that do not ask the game."""
    def __init__(self, path):
        lv = S.Level(path); par = {}; T = []; self.names = []
        for o in lv.objects:
            for sc in o.chunk.subchunks: par[id(sc)] = o
        for o in lv.objects:
            if o.classname not in ("ZSTDOBJ", "ZSNDOBJ"): continue
            try:
                if not M.has_mesh(lv, o) or not o.get("Shot") or not o.get("BlockSight"): continue
                m = M.mesh_raw(lv, o)
            except Exception: continue
            p = "/".join(o.path)
            if p.startswith("Characters") or "Items.zip" in p: continue
            V = np.frombuffer(m["verts"], np.float32).reshape(-1, 3); P = np.c_[V, np.ones(len(V))]; c = o
            while c is not None: P = P @ X.matrix(lv, lv.header(c.hoff)); c = par.get(id(c.chunk))
            F = [[x // 2 for x in struct.unpack_from("<3H", m["tris"], i * 6)] for i in range(m["p"][12])] + \
                [[x // 2 for x in struct.unpack_from("<4H", m["quads"], i * 8)] for i in range(m["p"][11])]
            for f in F:
                for t in ((0, 1, 2), (0, 2, 3)) if len(f) == 4 else ((0, 1, 2),):
                    T.append(P[[f[k] for k in t], :3]); self.names.append(o.name)
        T = np.array(T, float); self.A = T[:, 0]; self.E1 = T[:, 1] - T[:, 0]; self.E2 = T[:, 2] - T[:, 0]
    def ray(self, o, d):
        """(distance, unit normal, object name) of the first face along unit d."""
        h = np.cross(d, self.E2); a = (self.E1 * h).sum(1); g = np.abs(a) > 1e-6; f = np.where(g, 1 / np.where(g, a, 1), 0)
        s = o - self.A; u = f * (s * h).sum(1); q = np.cross(s, self.E1); v = f * (q @ d); t = f * (self.E2 * q).sum(1)
        k = np.where(g & (u >= -1e-4) & (v >= -1e-4) & (u + v <= 1.0001) & (t > 1), t, 1e9); i = int(k.argmin())
        n = np.cross(self.E1[i], self.E2[i]); n = n / np.linalg.norm(n)
        return float(k[i]), n, self.names[i]

class Rig:
    def __init__(self, case, ini, level=None, cmds=("god 1", "invisible 1", "giveall"), more="", res="640x480"):
        d = os.path.join(OUT, "wall_blood_plugins_" + case); os.makedirs(d, exist_ok=True)
        self.asi = os.path.join(d, "c47menu.asi"); shutil.copy2(L.ASI, self.asi)
        k = {"Enabled": 1, "ReachCm": 250, "Size": 100, "Max": MAX, "Floor": 1}; k.update(ini)
        if STOCK: k["Enabled"] = 0
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[WallBlood]\n" + "".join("%s=%d\n" % x for x in k.items()) + more)
        self.g = g = headless.Game(level, lock=True, cmds=list(cmds), plugins=[self.asi], timeout=150, res=res) if level else None
        if g: g.advance(1.5)
    def _var(self, name, n, fmt):
        g = self.g; k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        a = g.remote.call(k, (g.plugin_handles[self.asi], g.remote.alloc(name.encode() + b"\0")))
        return struct.unpack("<%d%s" % (n, fmt), g.p.read(a, 4 * n))
    def dbg(self): return self._var("c47menu_wall_blood", 24, "i")
    def why(self):
        """Why surfaces were refused (c47menu_wall_blood_why), only what is not 0, and the last refused one."""
        w = self._var("c47menu_wall_blood_why", 17, "i"); o, met = (self.g.obj(w[k] & 0xffffffff) if w[k] else None for k in (11, 16)); name = lambda x: self.g.p.cstr(self.g.p.u32(x + 0x34), 24) if x else None
        up, x = [], o
        while x and len(up) < 12: up.append((name(x), hex(self.g.p.u32(x + 0x3c)))); x = self.g.p.u32(x + 0x44)
        if w[15]:
            P = self.g.p; m = w[15] & 0xffffffff; b = P.modules()["hitmandlc.dlc"]; vt = P.u32(m)
            print("   material %s, vtable %x, calls %s, fields %s" % (P.cstr(P.u32(m + 0x18), 40), vt - b + 0xfcc0000, [hex(P.u32(vt + i) - b + 0xfcc0000) for i in range(0, 0x24, 4)], P.read(m, 0x48).hex(" ", 4)))
        nm = ("taken", "no mesh", "person", "hidden", "animated", "no faces", "no material", "glass/water/flesh", "Undefined", "no normal", "from behind")
        return {**{nm[i]: w[i] for i in range(11) if w[i]}, "shot met": name(met), "above": up, "last": (name(o), w[12], hex(w[13] & 0xffffffff), w[14], hex(w[15] & 0xffffffff))}
    def met(self):
        o = self.g.obj(self._var("c47menu_wall_blood_why", 17, "i")[16] & 0xffffffff); return self.g.p.cstr(self.g.p.u32(o + 0x34), 24) if o else None
    def last(self): return self._var("c47menu_wall_blood_last", 16, "f")
    def hit(self, pos, d, zone=5, dmg=3.0, victim=0):
        """One hit put in as if the engine had reported it."""
        return self.g.plugin_call(self.asi, "c47menu_wall_blood_hit", (self.g.remote.alloc(struct.pack("<7f", *pos, *d, dmg)), zone, victim))
    def clear(self): self.g.plugin_call(self.asi, "c47menu_wall_blood_clear"); self.g.step(2)
    def objects(self, *names):
        """How many ZSTDOBJs of the level carry each name."""
        g = self.g; vt = g.p.modules()["hitmandlc.dlc"] + 0xfec46c8 - 0xfcc0000; n = dict.fromkeys(names, 0)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                b = g.p.read(int(p), 0x38)
                if struct.unpack_from("<I", b)[0] != vt: continue
                s = g.p.cstr(struct.unpack_from("<I", b, 0x34)[0], 24)
                if s in n: n[s] += 1
            except OSError: pass
        return n

def put_char(g, t, pos):
    bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)

def shoot_man(r, tries=10, man=None, fire=None):
    """Aim at the nearest man and fire until the plugin sees a hit on him. After a miss the bullet's own line says how far
    off the aim is (first person: the shot leaves above his head height and a little beside 47): (man, fire)."""
    g = r.g; os.environ["LURE_DY"] = "0"
    if man is None: man, fire = L.aim(g)
    seen = r.dbg()[2] + r.dbg()[3]; gain, before, sent = [8.0, 8.0], None, None                # mouse counts per degree, learnt on the way
    for k in range(6): g.p.write(man + 0x1fa + 4 * k, struct.pack("<f", 0.01))       # his SetDmgMult factors (test_disarm)
    angles = lambda v: np.degrees([math.atan2(v[2], v[0]), math.atan2(v[1], math.hypot(v[0], v[2]))])
    for i in range(tries):
        fire(); g.advance(0.4); m = np.array(r._var("c47menu_wall_blood_met", 9, "f"))
        if r.dbg()[2] + r.dbg()[3] > seen: break
        if STOCK or not m.any(): continue                                            # nothing hooked: nothing to learn from
        have = angles(m[3:6]); e = (angles(np.array(g.char_pos(man)) + [0, 115.0, 0] - m[6:9]) - have + 180) % 360 - 180
        if before is not None:
            for k in range(2):
                moved = (have[k] - before[k] + 180) % 360 - 180
                if abs(sent[k]) > 8 and moved * sent[k] < 0: gain[k] = min(max(-sent[k] / moved, 2.0), 30.0)
        print("   shot %d met %s, off by %.1f / %.1f degrees" % (i + 1, r.met(), *e))
        sent = [int(-min(max(e[k], -45), 45) * gain[k]) for k in range(2)]; before = have; g.turn(*sent); g.step(6)
    print("  shots fired: %d" % (i + 1)); return man, fire

def decal_corners(g, ref):
    o = g.obj(ref)
    if not o: return None
    n = g.p.u32(o + 0x5c)                                             # corners: count +0x5c, list +0x64 (0x0fd8ad20)
    return np.frombuffer(g.p.read(g.p.u32(o + 0x64), 12 * n), np.float32).reshape(-1, 3) if 3 <= n < 5000 else None

def pictures(r, man, hit, dr):
    """Changed pixels between the wall with a stain and the bare wall, same camera. The view breathes a little, other guards
    and flags move: a pixel counts only when it is further from EVERY one of the bare pictures (taken over some seconds)
    than those are from each other. Control: one of the bare pictures judged the same way."""
    g = r.g; p = np.array(g.char_pos(man)); put_char(g, man, p + [0, 0, -3000.0]); r.clear()
    g.shot(os.path.join(OUT, "wall_blood_with.png")); g.advance(2.5)      # (the first picture of a game shows a stray blue strip, blood or not)
    def a(n):
        g.advance(0.3); im = g.shot(os.path.join(OUT, "wall_blood_%s.png" % n)).convert("RGB")
        return np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)), np.int16)
    b = [a("without") for _ in range(12)]; r.hit(hit, dr, 5, 8.0); g.step(2)
    if not check("picture: a stain was made for it", r.dbg()[16] >= 1): return
    w = [a("with") for _ in range(4)]; far = lambda x, y: np.abs(x - y).max(2)
    def changed(ims, bare):                                           # in every one of ims
        noise = np.max([np.min([far(x, y) for y in bare if y is not x], 0) for x in bare], 0)
        return np.min([np.min([far(x, y) for y in bare], 0) for x in ims], 0) > noise + 8
    diff = changed(w, b); H, W = diff.shape; ys, xs = np.nonzero(diff); n = len(ys); ctl = int(changed(b[-4:], b[:-4]).sum())
    print("  pictures: %d pixels changed by the stain; control, bare wall against bare wall: %d" % (n, ctl))
    check("picture: control: far fewer without a stain", ctl < 0.2 * n)
    if not check("picture: a stain is seen", 60 < n < 0.4 * W * H): return
    cx, cy = np.median(xs) / W, np.median(ys) / H; w2, b0 = w[-1], b[0]
    box = [np.percentile(q, k) for q in (xs, ys) for k in (5, 95)]; print("  the change lies in x %d-%d, y %d-%d" % tuple(box))
    check("picture: the change is one spot, not scattered", (box[1] - box[0]) < 0.4 * W and (box[3] - box[2]) < 0.5 * H)
    red = lambda im: float((im[..., 0] - (im[..., 1] + im[..., 2]) / 2)[diff].mean()); lum = lambda im: float(im[diff].mean())
    print("  middle of the change %.2f %.2f, red %.1f -> %.1f, brightness %.1f -> %.1f" % (cx, cy, red(b0), red(w2), lum(b0), lum(w2)))
    share = lambda im: red(im) / max(lum(im), 1.0)                   # the stain darkens the wall: red compared to its brightness
    check("picture: behind where he stood", 0.2 < cx < 0.8 and 0.15 < cy < 0.9)
    check("picture: redder for its brightness, and darker than the bare wall", share(w2) > share(b0) and lum(w2) < lum(b0) - 2, "%.2f -> %.2f" % (share(b0), share(w2)))

def case_near(r, path):
    g = r.g; man, _ = shoot_man(r); g.step(4); d = r.dbg(); v = r.last(); print("  counters", d, r.why())
    if not check("a hit on the living man was seen", d[0] == 1 and d[2] >= 1): return
    if not check("one stain, on the wall", d[8] == 1 and d[9] == 0 and d[17] == 1): return
    p, n, hit, dr = (np.array(v[a:a + 3]) for a in (0, 3, 9, 12)); print("  last", [round(x, 2) for x in v])
    t, fn, name = Faces(path).ray(hit, dr)
    check("the spot is where the level file has the wall", np.linalg.norm(hit + dr * t - p) < 5 and abs(np.dot(fn, n)) > 0.99,
          "%s, %.0f cm behind him, %.1f cm off" % (name, t, np.linalg.norm(hit + dr * t - p)))
    check("within reach", 0 < v[8] <= 250)
    c = decal_corners(g, d[19] & 0xffffffff)
    if check("the stain's object lives and has faces", c is not None):
        q = c - c.mean(0); s = np.linalg.svd(q, compute_uv=False); off = float(np.abs(q @ np.linalg.svd(q)[2][2]).max())
        check("flat on the surface", off < 0.5 and s[0] > 1, "%d corners, %.2f cm out of the plane" % (len(c), off))
        check("no bigger than asked", np.linalg.norm(q, axis=1).max() < 2 * v[6] * v[7] * 1.5)
    pictures(r, man, hit, dr)
    # the rest with hits put in at the same spot
    r.hit(hit, dr); g.step(3); d = r.dbg(); check("a hit put in makes a stain", d[8] == 3 and d[16] >= 1)
    surf, dec = g.obj(d[20] & 0xffffffff), g.obj(d[19] & 0xffffffff)
    if surf and dec:                                                    # a moving surface (a door) takes its stain along
        old = g.p.read(surf + 8, 12); x = struct.unpack("<3f", old); g.p.write(surf + 8, struct.pack("<3f", x[0] + 25, x[1], x[2])); g.step(2)
        same = g.p.read(dec + 8, 12) == g.p.read(surf + 8, 12); g.p.write(surf + 8, old); g.step(2)
        check("a stain follows its surface", same and g.p.read(dec + 8, 12) == old and r.dbg()[15] >= 2)
        row = lambda o: g.p.read(g.p.u32(o + 4), 36)                     # a door that opens: the engine's own turn call, then back
        shut = row(surf); a, m = 0.6, np.array(struct.unpack("<9f", shut)).reshape(3, 3)
        def turn(b): g.remote.call(g.p.u32(g.p.u32(surf) + 0x148), (g.remote.alloc(b),), this=surf); g.step(2)
        R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
        turn((m @ R).astype("<f4").tobytes()); opened = row(surf) != shut and row(dec)[:24] == row(surf)[:24]; turn(shut)
        check("a stain turns with its surface, and back", opened and row(dec)[:24] == shut[:24])
    rng = np.random.default_rng(1); most = 0
    for i in range(60):
        e = dr + rng.normal(0, 0.35, 3); e /= np.linalg.norm(e); r.hit(hit, e, int(rng.integers(1, 7)), float(rng.choice([3, 6, 10, 20])))
        g.step(2); most = max(most, r.dbg()[16])
    d = r.dbg(); print("  counters", d)
    check("never more than the limit", MAX * 0.6 <= most <= MAX and d[14] > 0, "%d of %d, %d kilocycles at most in a frame" % (most, MAX, d[18]))
    g.advance(2); check("the game lives", g.alive())
    r.clear(); check("all taken away", r.dbg()[16] == 0 and r.objects("WallBlood")["WallBlood"] == 0)

def stained(r):
    """Names of the door leaves with a piece of a big stain (over 30 cm, so no drop): a stain has its surface's place and group."""
    g = r.g; vt = g.p.modules()["hitmandlc.dlc"] + 0xfec46c8 - 0xfcc0000; at, st = {}, []
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            b = g.p.read(int(p), 0x48)
            if struct.unpack_from("<I", b)[0] != vt: continue
            nm = g.p.cstr(struct.unpack_from("<I", b, 0x34)[0], 24); k = (b[8:20], b[0x44:0x48])
            if nm == "WallBlood":
                m = struct.unpack("<I", g.p.read(int(p) + 0x5c, 4))[0]; c = np.frombuffer(g.p.read(g.p.u32(int(p) + 0x64), 12 * m), np.float32).reshape(-1, 3)
                if np.linalg.norm(c.max(0) - c.min(0)) > 30: st.append(k)
            elif nm.startswith("D0"): at[k] = nm
        except OSError: pass
    return [at.get(k) for k in st]

def case_door(r, path):
    """The guard put in front of the big blue door (D01 / D02, which open) and shot there."""
    g = r.g; man, fire = shoot_man(r); r.clear(); eye = np.array(r._var("c47menu_wall_blood_met", 9, "f")[6:9])
    if not eye.any(): check("door: a shot was seen", False); return
    t, n, name = Faces(path).ray(eye, np.array([0, 0, 1.0])); feet = g.char_pos(man); n0 = r.dbg()[8]
    put_char(g, man, [eye[0], feet[1], eye[2] + t - 60]); g.step(3); shoot_man(r, 10, man, fire); g.step(4)
    d = r.dbg(); print("  counters", d, r.why(), [round(x, 1) for x in r.last()])
    if not check("door: a stain on it", d[8] == n0 + 1 and name.startswith("D0"), name): return
    surf = g.obj(d[20] & 0xffffffff); check("door: the stain is on the leaf", surf and g.p.cstr(g.p.u32(surf + 0x34), 24).startswith("D0"))
    g.shot(os.path.join(OUT, "wall_blood_door_man.png"))
    put_char(g, man, np.array(feet) + [0, 0, -3000.0]); g.advance(1.5); g.shot(os.path.join(OUT, "wall_blood_door.png"))
    v = r.last(); r.clear(); r.hit(v[9:12], [0.35, 0.0, 0.94], 6, 10.0); g.step(4)      # a head hit with a strong gun, put in
    on = stained(r); check("door: a big stain over the gap is on both leaves", {"D01", "D02"} <= set(on), str(on))
    g.shot(os.path.join(OUT, "wall_blood_door_strong.png")); check("the game lives", g.alive())

def run(case):
    (who, ang, dist), ini = CASES[case]; print("== " + case, flush=True)
    path, rel = build_level(who, ang, dist); r = Rig(case, ini, rel.replace("\\", "/"), res="1280x960" if case == "door" else "640x480"); g = r.g
    try:
        if case == "door": case_door(r, path); return
        if case == "near": case_near(r, path); return
        if case == "no_blood": g.p.write(g.sysinterface() + 0x4d, b"\0")
        if case == "wall_only":
            os.environ["LURE_DY"] = "0"; man, fire = L.aim(g); g.turn(400, 0); g.step(6)
            for _ in range(3):
                fire(); g.advance(0.5); m = r._var("c47menu_wall_blood_met", 9, "f"); q = np.array(g.char_pos(man)) - m[6:9]
                off = (math.degrees(math.atan2(m[5], m[3]) - math.atan2(q[2], q[0])) + 180) % 360 - 180; print("   %.0f degrees beside him, met %s" % (off, r.met()))
        else: man, _ = shoot_man(r, 3 if case == "switch_off" else 8)
        g.step(5); d = r.dbg(); n = r.objects("WallBlood", "BulletHole", "BloodPool"); print("  counters", d, n, r.why())
        if case == "switch_off": check("switched off: nothing hooked, no stain", d[0] == 0 and d[1] == 0 and n["WallBlood"] == 0)
        elif case == "no_blood": check("the game's blood switch off: hit seen, no stain", d[3] >= 1 and d[8] + d[9] == 0 and n["WallBlood"] == 0)
        elif case == "far": check("no wall near him: hit seen, no stain", d[2] >= 1 and d[10] + d[11] >= 1 and d[8] + d[9] == 0 and n["WallBlood"] == 0)
        elif case == "floor": check("no wall near him: on the floor", d[2] >= 1 and d[8] == 0 and d[9] == 1 and r.last()[4] > 0.7 and abs(r.last()[1] - g.char_pos(man)[1]) < 15 and math.hypot(r.last()[0] - r.last()[9], r.last()[2] - r.last()[11]) < 60, str([round(x) for x in r.last()[:3]]))
        elif case == "wall_only": check("only the wall hit: no blood", d[0] == 1 and d[1] >= 1 and d[2] == 0 and n["WallBlood"] == 0)
    finally: g.close()

def main():
    want = [a for a in sys.argv[1:] if not a.startswith("--")] or list(CASES)
    for c in want: run(c)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
