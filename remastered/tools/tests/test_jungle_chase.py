"""Automated test: guards chase 47 through the jungle, off the trails (feature hunt_ai; tools/rr_hunt_ai.py RRHuntLeg /
AttackTargetNoPath; tasks/notes/hunt-ai.md "Jungle chase").

Owner, playtest 035: "Lets work on pathfinding in the jungle. Its unsatisfying that guards dont chase you." The 035 log:
C4_1 ColumbianSoldier_01/02 "Dist15Meters > AttackTargetNoPath" and "RRHUNT at lkp path -1" over and over - the
pathfinder has no path to a spot off the trails, and the stock guard stands still.

Live (headless, muted, god 1; a private copy of the TEST install's C4_1 with the current rr_hunt_ai applied; --stock: the
same with the hunt AI taken out = stock Guard.sdl):
  For each of 8 directions (a new game each): 47 is put 10 m from the paired guards (ColumbianSoldier_01/02, the
  first soldiers on the way) on each side in turn until one attacks, then runs (6 m/s) to 30 m away in that direction,
  off the trail, and stands there 25 s. Pass: in the directions where a guard was alerted (>= 5 of 8),
  one catches up to 10 m (the stock Dist15 firing range) in all but one; within 6 m is reported. Reported: each guard's closest distance, when, and his distance every 5 s.
--stock = expected FAIL.
"""
import math, os, shutil, sys, zipfile
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import headless, testcopy
import rr_hunt_ai as H
import test_hunt_ai as T

STOCK = "--stock" in sys.argv
DIRS = (0, 45, 90, 135, 180, 225, 270, 315)   # degrees from the guards (x axis = 0)
for _a in sys.argv[1:]:
    if _a.startswith("--dirs="): DIRS = tuple(int(v) for v in _a[7:].split(","))
OFF_CM = 3000
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def state(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0xa43) + 0xb9), 96)
    except OSError: return "?"

def make_level(path):
    src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    zf = zipfile.ZipFile(src); cur = {}
    for n in zf.namelist():
        b = os.path.basename(n.replace("\\", "/")).lower()
        if b in ("guard.sdl", "c4_1_columbianguard.sdl") or b in H.C41_ORDERS:
            t = zf.read(n).decode("latin-1")
            t = T.strip_any(t) if b == "guard.sdl" else (H.unpatch(t) or t)
            if not STOCK:
                t = H.patch("C4_1", lambda m, t=t: t.encode("latin-1"), [n])[n].decode("latin-1")
            cur[n] = t.encode("latin-1")
    zf.close()
    testcopy.make(src, path, scripts=cur)

def one(rel, k):
    """One game: trigger the paired guards at 10 m, 47 runs 30 m off in direction k (6 m/s) and stands there 25 s.
    Returns (closest cm, nopath legs) or None."""
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=180, plugins=[os.path.join(T.PLUG, "c47menu.asi")])
    try:
        g.advance(8.0); g._hero = 0
        if getattr(g, "scripts", 0) < 16:
            check("all 16 C4_1 scripts compiled", False, "%s" % getattr(g, "scripts", "?")); return None
        ch = {}
        for t in g.characters():
            if t != g.hero() and "Heli" not in state(g, t): ch.setdefault(T.name_of(g, t), t)
        A, B = ch.get("ColumbianSoldier_01"), ch.get("ColumbianSoldier_02")
        if not (A and B): check("found the paired guards", False); return None
        g.capture_log(); g.take_log()
        a0 = g.char_pos(A); seen = False
        alert = lambda: any(w in state(g, X) for X in (A, B) for w in ("Attack", "Dist", "Hunt"))
        for j in range(8):                      # each side twice, 3 s each, until one of them fights
            aj = math.radians(90 * j)
            T.place(g, (a0[0] + 1000 * math.cos(aj), a0[1] + 150, a0[2] + 1000 * math.sin(aj)))
            for _ in range(12):
                g.advance(0.25)
                if alert() or any("OV bad guy detected" in l for l in g.take_log()): seen = True; break
            if seen: break
        h = g.hero_pos(); a = math.radians(k)
        goal = (a0[0] + OFF_CM * math.cos(a), a0[2] + OFF_CM * math.sin(a))
        for s in range(1, 21):                  # run there: 20 steps of 0.25 s
            f = s / 20.0
            T.place(g, (h[0] + (goal[0] - h[0]) * f, h[1] + 150, h[2] + (goal[1] - h[2]) * f)); g.advance(0.25)
        P = g.hero_pos(); t0 = g.time()
        dmin = {A: 1e9, B: 1e9}; when = {A: None, B: None}; every = {A: [], B: []}; nxt = 0.0; states = {A: [], B: []}
        while g.time() - t0 < 25:
            g.advance(0.25)
            seen = seen or alert()
            for X in (A, B):
                d = T.hdist(g.char_pos(X), P)
                if d < dmin[X]: dmin[X] = d; when[X] = g.time() - t0
                s = state(g, X).split(".")[-1]
                if not states[X] or states[X][-1] != s: states[X].append(s)
            if g.time() - t0 >= nxt:
                for X in (A, B): every[X].append(round(T.hdist(g.char_pos(X), P) / 100))
                nxt += 5.0
        logs = g.take_log()
        legs = sum(1 for l in logs if "RRHUNT nopath leg" in l)
        print("dir %3d (%s): 47 ran to %s, %d nopath legs" % (k, "alerted" if seen else "NOT ALERTED - not counted", [round(v) for v in P], legs))
        for X, nm in ((A, "ColumbianSoldier_01"), (B, "ColumbianSoldier_02")):
            print("   %-20s closest %5.1f m at %4.1f s; m every 5 s %s; %s" % (nm, dmin[X] / 100, when[X] or 0, every[X], " > ".join(states[X])[:200]))
        if not g.alive(): check("game alive", False)
        return (min(dmin.values()), legs) if seen else None
    finally:
        g.close()

def live():
    path, rel = headless.private_level("C4_ColombianRainForest")
    make_level(path)
    try:
        os.makedirs(T.PLUG, exist_ok=True)
        shutil.copy2(T.ASI, os.path.join(T.PLUG, "c47menu.asi"))
        with open(os.path.join(T.PLUG, "c47menu.ini"), "w") as f: f.write(T.INI)
        res = [one(rel, k) for k in DIRS]
        res = [r for r in res if r]             # only directions where a guard fought / hunted
        n = len(res)
        hits = sum(1 for r in res if r[0] <= 600)
        near = sum(1 for r in res if r[0] <= 1000)
        check("the guards were alerted in >= %d of %d directions" % (len(DIRS) - 3, len(DIRS)), n >= len(DIRS) - 3, "%d" % n)
        print("info a guard got within 6 m of 47 in %d of %d alerted directions" % (hits, n))
        # stock (2026-12-17): within 10 m in 3 of 7 alerted directions (the rest stand down ~22-30 m away, back to post)
        check("a guard catches up to firing range (<= 10 m, the stock Dist15 range) in all but one alerted direction",
              n > 0 and near >= n - 1, "%d of %d" % (near, n))
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

if __name__ == "__main__":
    live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
