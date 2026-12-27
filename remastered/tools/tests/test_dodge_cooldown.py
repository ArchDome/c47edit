"""Automated test: aiming at a C4_1 guard close by does not keep him from shooting (tools/rr_dodge.py; feature
dodge_cooldown; tasks/notes/guards-1224.md).

Owner, playtest 038 (18:13): "when i'm right up next to them they don't even try and fight me ... he just tries to path
around me". Every time 47's pointer comes onto an attacking guard, stock sends him into EvadeLeftRight and starts his attack
over; a pointer that slides on and off him, as in a close fight, does that again and again.

Static: the patch fits the clean Guard.sdl once and comes out again byte for byte; the TEST install's C4_1 has it.
Live (headless, muted, god mode, 47 with a gun in his hand): a private copy of the TEST install's C4_1. 47 stays about 2.5 m in
  front of Delegation_Soldier_04 and his pointer slides on and off him, every 0.5 s and then every 1.2 s, 15 s each from the
  moment he attacks.
  Pass, both times: no EvadeLeftRight with 47 under 5.5 m away, the first shot within 3 s, and never more than 2.5 s without
  a shot. (First written with "at least 25 shots": wrong yardstick - a guard nobody disturbs, the pointer steady on him, fires
  only 20 to 41 in 15 s; his longest pause is 1.6 s. With the patch and a sliding pointer: 19 to 29 shots, 1.3 to 1.7 s.)
  Then 47 is held about 8 m away, the pointer sliding every 0.5 s, 30 s: he still dodges (at least twice), and never twice
  within 6 s.
`--stock`: the same copy with rr_dodge taken out - expected FAIL.
`--gog`: the unmodified game's C4_1 instead, its guards made to attack 47 on sight and this one unhurt - expected FAIL.
"""
import math, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy
import detection_rig as R
import rr_dodge as D

STOCK = "--stock" in sys.argv; GOG = "--gog" in sys.argv
MUTATE = [("const", "STOCK", True)]
CHAPTER = "C4_ColombianRainForest"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", CHAPTER, "C4_1.zip")
SRC = FRESH if GOG else os.path.join(headless.GAME, CHAPTER, "C4_1.zip")
GUARD, DIST, WATCH_S = "Delegation_Soldier_04", 250.0, 15.0
PERIODS = (0.5, 1.2)
FAR, FAR_S, FAR_GAP = 800.0, 30.0, D.DODGE_S - 0.2        # the state is read every 0.1 s
FIRST_S, PAUSE_S, NEAR = 3.0, 2.5, 550.0
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def member(z): return [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("/std/guard.sdl")][0]

def static():
    z = zipfile.ZipFile(FRESH)
    t = z.read(member(z)).decode("latin-1"); r = D.patch_guard(t)
    check("fits the clean script once, comes out again", r is not None and D.patch_guard(r) is None and D.unpatch(r) == t)
    check("other levels are left alone", D.patch("C1_1", z.read, z.namelist()) == {})

def make_level(path):
    z = zipfile.ZipFile(SRC); n = member(z); t = z.read(n).decode("latin-1"); z.close()
    if GOG:                                               # 47 counts as armed; what he does then is untouched
        t = t.replace("\r\n", "\n"); a = "\t\tif (iStatus == 1) {\n\t\t\treturn 0;\n\t\t}\n"; assert t.count(a) == 1
        t = t.replace(a, a + "\t\tif (rObject == iRefHitman) {\n\t\t\treturn rObject;\n\t\t}\n")
    else: check("the TEST install's C4_1 has the patch", D.MARK in t)
    if STOCK:
        t = D.unpatch(t)
        assert t is not None, "the patch does not come out of the TEST install's script"
    testcopy.make(SRC, path, drop=("",) if GOG else (), scripts={n: t.encode("latin-1")})

class Pointer:
    """Keeps the pointer level with his chest with the mouse, and counts the looks at him. 47 is put by detection_rig.place,
    which sets where he faces, not how high he looks: from his own eye height (165 cm) the camera looked 10 deg over the
    guard's head, so the pointer never came onto him (12-24; the old rig stood 47 on his head, camera at 107 cm, and hit)."""
    def __init__(self, g, asi):
        self.g = g; self.a = R.sym(g, asi, "c47menu_fpview"); self.gain = -0.003; self.last = None; self.on = 0; self.off = 0.0
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)   # mouse look needs an active window
    def look(self, G):
        g = self.g; v = struct.unpack("<16f", g.p.read(self.a, 64)); p = g.char_pos(G)
        d = (p[0] - v[9], p[1] + 120.0 - v[10], p[2] - v[11]); l = math.sqrt(sum(x * x for x in d)) or 1.0
        if sum(v[i] * d[i] for i in range(3)) / l > math.cos(math.radians(2.5)): self.on += 1
        for k in range(6): g.p.write(G + 0x1fa + 4 * k, struct.pack("<f", 0.01))
        err = d[1] / l - v[1]; self.off = err
        if self.last is not None:                          # what the last move did: how far a pixel turns the camera, and which way
            k = (v[1] - self.last[0]) / self.last[1]
            if 0.0002 < abs(k) < 0.05: self.gain = k
        self.last = None
        if abs(err) > 0.02:
            r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
            dy = int(max(-60, min(60, err / self.gain))) or (1 if err * self.gain > 0 else -1); self.last = (v[1], dy)
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((r.bottom // 2 + dy) & 0xffff) << 16) | ((r.right // 2) & 0xffff))

def fight(g, asi, G, period, ptr):
    call = lambda e, a=(): g.plugin_call(asi, e, a)
    def put(first=False):
        p = g.char_pos(G); h = g.hero_pos()
        if first: fx, fz = R.view_dir(g, G); pos = (p[0] + fx * DIST, p[1] + 20, p[2] + fz * DIST)
        else:
            dd = R.hdist(p, h) or 1.0; pos = h
            if dd > DIST * 1.5: pos = (p[0] + (h[0] - p[0]) * DIST / dd, p[1] + 20, p[2] + (h[2] - p[2]) * DIST / dd)
        on = g.time() % period < period * 0.6
        R.place(g, pos, math.degrees(math.atan2(p[2] - pos[2], p[0] - pos[0])) + (0 if on else 180))
    home = g.char_pos(G); put(True); g.step(3); ptr.on = 0
    t0 = g.time(); att = first = item = last = None; shots = near = 0; seq = []; times = []
    while g.time() - t0 < (WATCH_S if att is None else att + WATCH_S):
        put(); ptr.look(G); g.step(3); now = g.time() - t0; s = R.state(g, G)
        if att is None and "AttackTarget" in s: att = now
        if item is None:
            hd = call("c47menu_disarm_hand", (G,)) & 0x7fffffff
            if hd:
                item = call("c47menu_disarm_item", (hd, g.remote.alloc(bytes(16)))); call("c47menu_disarm_watch", (item,))
        n = call("c47menu_disarm_shots") if item else 0
        if n > shots:
            if first is None: first = now
            shots = n; times.append(now)
        if s != last:
            seq.append("%.1f:%s" % (now, s.split(".")[-1])); last = s
            if "EvadeLeftRight" in s and R.hdist(g.char_pos(G), g.hero_pos()) < NEAR: near += 1
    end = g.time() - t0; pause = max(b - a for a, b in zip([att or 0.0] + times, times + [end]))
    late = None if first is None or att is None else first - att
    check("pointer on and off every %.1f s: he keeps shooting" % period, near == 0 and late is not None and late <= FIRST_S and pause <= PAUSE_S,
          "| close dodges %d, first shot after %s s, longest pause %.1f s, %d shots | %s" % (near, "-" if late is None else "%.1f" % late, pause, shots, " ".join(seq)))
    check("  the pointer was on him", ptr.on >= 20, "in %d looks, %.1f deg too high at the end" % (ptr.on, -math.degrees(ptr.off)))
    R.place(g, (home[0] + 9000, 3000.0, home[2] + 9000), 0); g.advance(12)

def far(g, G, ptr):
    """47 held about FAR cm in front of him, the pointer sliding on and off: when does he dodge?"""
    p = g.char_pos(G); fx, fz = R.view_dir(g, G); t0 = g.time(); att = last = None; at = []; seq = []; ds = []; ptr.on = 0
    while g.time() - t0 < (FAR_S if att is None else att + FAR_S):
        p = g.char_pos(G); h = g.hero_pos(); dd = R.hdist(p, h) or 1.0; now = g.time() - t0; pos = h
        if now < 0.05 or dd > 3 * FAR: pos = (p[0] + fx * FAR, p[1] + 20, p[2] + fz * FAR)
        elif abs(dd - FAR) > 120: pos = (p[0] + (h[0] - p[0]) * FAR / dd, p[1] + 20, p[2] + (h[2] - p[2]) * FAR / dd)
        on = g.time() % 0.5 < 0.3
        R.place(g, pos, math.degrees(math.atan2(p[2] - pos[2], p[0] - pos[0])) + (0 if on else 180))
        ptr.look(G); g.step(3); now = g.time() - t0; s = R.state(g, G); ds.append(R.hdist(g.char_pos(G), g.hero_pos()))
        if att is None and "AttackTarget" in s: att = now
        if s != last:
            seq.append("%.1f:%s" % (now, s.split(".")[-1])); last = s
            if "EvadeLeftRight" in s: at.append(now)
    check("  the pointer was on him", ptr.on >= 20, "in %d looks, %.1f deg too high at the end" % (ptr.on, -math.degrees(ptr.off)))
    gap = min([b - a for a, b in zip(at, at[1:])] or [0.0]); ds.sort()
    check("47 about 8 m away: he still dodges, at most every 6-9 s", att is not None and len(at) >= 2 and gap >= FAR_GAP,
          "| %d dodges, shortest time between two %.1f s, distance %.0f / %.0f / %.0f cm | %s" % (len(at), gap, ds[0], ds[len(ds) // 2], ds[-1], " ".join(seq)))

def live():
    path, rel = headless.private_level(CHAPTER); make_level(path)
    d = os.path.join(TOOLS, "test-results", "dodge_cooldown_plugins"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(R.ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Disarm]\nEnabled=1\nChance=0\n")
    g = None
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "giveall"], lock=True, timeout=180, plugins=[asi])
        check("all scripts compiled", g.scripts >= (15 if GOG else 16), str(g.scripts))
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        headless.Game.KEYS.setdefault("three", (0x33, 0x04)); g.press("three"); g.advance(3.0)      # a gun in his hand
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
        headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(2.0)
        G = R.chars_by_name(g).get(GUARD); check("the guard is there", G)
        # a guard of his own for each case. In the unmodified game the first one drops the fight after a few dodges and never
        # attacks again; in ours he hunts 47 in between and the next case found him among others, who shot him dead (12-24)
        by = R.chars_by_name(g); men = [G, by.get("Patrol_02_Soldier_02"), by.get("Patrol_03_Solder_02")]
        check("three guards", all(men))
        for m in men:                                     # next to no damage to them (0.01 as in test_disarm), kept up by Pointer.look
            if m:
                for k in range(6): g.p.write(m + 0x1fa + 4 * k, struct.pack("<f", 0.01))
        ptr = Pointer(g, asi)
        for m, p in zip(men, PERIODS):
            if m: fight(g, asi, m, p, ptr)
        if men[2]: far(g, men[2], ptr)
        check("they lived through it (else the cases above measured nothing)", not any("SleepForEver" in R.state(g, m) for m in men if m))
        check("the game is still running", g.alive())
    finally:
        if g: g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
