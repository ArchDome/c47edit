"""Automated headless test: the C5_1 hospital SWAT search fairly (Q57 part A, switch swat_fair_search, tools/rr_swat.py).

C5_1 test copy of the test install's level (god 1, c47menu with [Coin] Enabled=1). Test-only prints in TeamCtrl
("RRT spot": a member sees 47 as the target). 47 waits out the arrival, then (invisible to the AI) stands at
TriggerSwat on the 2nd floor, which starts the SWAT raid; the squads come out of hiding ~15 s later and sweep.
1. coin: once a SWAT man is within 7-16 m of 47 (still invisible: the squad is calm), 47 faces him and throws a coin
   (lands ~6 m ahead). Expected: a squad member walks to within 2.5 m of the landing spot (RRSWAT investigate) while
   the point man holds (RRSWAT hold), then the sweep resumes (RRSWAT noise done).
2. search: 47 visible again until a squad sees him ("RRT spot") + 3 s; that spot = P (last known). Then 47 invisible
   and teleported to H (the ground-floor lobby, ~30 m away, other floor). For 25 s every SWAT man's distance to H and
   to P is sampled. Expected: none who was > 15 m from H at the hide comes within 8 m of H (stock: the takecover loop
   and the other squads' PrepareCoordAttack home in on 47's true position), and the squad searches P (someone within
   6 m of P, RRSWAT search).
`--stock`: the clean install's SWAT scripts in the same copy = expected FAIL.
Not covered here: the bullet-impact spot (needs sound=True and aimed shooting: separate test), how it plays.
"""
import math, os, re, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
from test_suspicion import place
import numpy as np

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "c5_swat_plugins")
CLEAN = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C5_Sanitarium", "C5_1.zip")
P0 = (931.0, 600.0, 2138.0)        # TriggerSwat (2nd floor, by Kovacs's office): starts the raid
H = (6.0, 151.0, -705.0)           # TriggerZone3-2 (ground-floor lobby)

def member(z, base): return [n for n in z.namelist() if n.lower().endswith("/" + base)][0]

def build(p):
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    z = zipfile.ZipFile(src); sw = {}
    if STOCK:
        zc = zipfile.ZipFile(CLEAN)
        for b in ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl"):
            sw[member(z, b)] = zc.read(member(zc, b))
    n = member(z, "teamctrl.sdl"); t = (sw.get(n) or z.read(n)).decode("latin-1")
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    a = "\t\t\tSpotTarget: {\n\t\t\t\tiTgtVisible[ev.iMemberRank] = 1;\n"
    assert t.count(a) == 1, "TeamCtrl SpotTarget"
    t = t.replace(a, a + '\t\t\t\tif (ev.iIsTarget) { System.print("RRT spot " # ev.iMemberRank); }\n')
    sw[n] = t.replace("\n", nl).encode("latin-1")
    testcopy.make(src, p, drop=("",), scripts=sw)

def world_spots(g, tlos):
    """Each character's world position (TLO vfunc 0x190, ret 8; test_playthrough_messy.world_spots) in one call."""
    if not tlos: return []
    P = lambda v: struct.pack("<I", v)
    buf = g.remote.alloc(bytes(64 + 16 * len(tlos)))
    code = b"\x60"
    for i, t in enumerate(tlos):
        code += b"\x68" + P(buf + 64 + 16 * i) + b"\x68" + P(buf) + b"\xb9" + P(t) + b"\x8b\x01\xff\x90" + P(0x190)
    code += b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)
    raw = g.p.read(buf + 64, 16 * len(tlos))
    return [np.array(struct.unpack_from("<3f", raw, 16 * i)) for i in range(len(tlos))]

def d2(a, b): return float(np.linalg.norm((np.asarray(a) - np.asarray(b))[[0, 2]]))

def run():
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    path, rel = headless.cached_level("C5_Sanitarium", build, key=("c5_swat_search", 2, STOCK),
                                      depends=[src, CLEAN, __file__])
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Coin]\nEnabled=1\nKey=89\nThrowCm=600\nRadiusCm=1500\nFlightMs=700\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}; logs = []
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], text=True, lock=True, plugins=[asi], timeout=150)
        try:
            g.capture_log(); g.KEYS["y"] = (0x59, 0x15)
            def name(t): return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            def log():
                new = [l.strip() for l in g.take_log()]
                for l in new:
                    if "RRSWAT" in l and " tgt " not in l or "RRT " in l or ("rror" in l and "Unable to locate" not in l):
                        print("   log:", l[l.find("]") + 1:][:150])
                logs.extend(new); return new
            def swat():
                cs = [c for c in g.characters() if name(c).startswith("Police SWAT")]
                return list(zip(cs, world_spots(g, cs)))
            def coin():
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_coin\x00")))
                return struct.unpack("<8I", g.p.read(base, 32)) if base else None
            g.advance(40.0); log()
            g.cmd("invisible 1"); place(g, P0, 0.0); g.advance(1.0)
            spawn = {c: p for c, p in swat()}
            live = False
            for _ in range(90):
                g.advance(1.0); log()
                if any(d2(p, spawn.get(c, p)) > 200 for c, p in swat()): live = True; break
            res["SWAT out on their sweep"] = live
            print("SWAT live after %.0f s" % g.time())
            if not live: return res
            # 1. coin at a calm squad
            hp = np.array(g.hero_pos()); tgt = None
            for _ in range(90):
                g.advance(1.0); log()
                hp = np.array(g.hero_pos())
                near = sorted((d2(p, hp), c, p) for c, p in swat() if abs(p[1] - hp[1]) < 250)
                if near and 700 < near[0][0] < 1600: tgt = near[0]; break
            if tgt is None:
                print("no SWAT man came within 7-16 m of 47 on his floor")
                res["coin: a squad came near"] = False
            else:
                d, c, p = tgt
                deg = math.degrees(math.atan2(p[2] - hp[2], p[0] - hp[0]))
                place(g, tuple(hp), deg); g.step(2)
                c1 = coin(); g.take_log(); g.press("y"); g.advance(1.5); c2 = coin()
                spot = np.array([struct.unpack("<f", struct.pack("<I", c2[4 + i]))[0] for i in range(3)])
                told = c2[3]
                print("coin: SWAT man %.0f cm away; spot %s, landings +%d, told %d" % (d, np.round(spot), c2[1] - c1[1], told))
                start = {cc: d2(pp, spot) for cc, pp in swat()}
                best = {cc: v for cc, v in start.items()}
                for _ in range(24):
                    g.advance(0.5); log()
                    for cc, pp in swat():
                        best[cc] = min(best.get(cc, 1e9), d2(pp, spot))
                went = [(start[cc], best[cc]) for cc in start if start[cc] < 1800 and start[cc] - best[cc] > 150 and best[cc] < 250]
                print("coin: SWAT within 18 m of the spot %d; walked to it (start -> closest cm): %s"
                      % (sum(1 for v in start.values() if v < 1800), [(round(a), round(b)) for a, b in went]))
                res["coin: a SWAT man walks to the spot"] = len(went) >= 1
                g.advance(6.0); log()
                if not STOCK:
                    res["coin: point man holds, sweep resumes"] = any("RRSWAT hold" in l for l in logs) and any("RRSWAT noise done" in l for l in logs)
            # 2. contact, then 47 hides out of sight far away
            g.cmd("invisible 0"); n0 = len(logs); seen = False
            for _ in range(60):
                g.advance(0.5); log()
                if any("RRT spot" in l for l in logs[n0:]): seen = True; break
                if _ % 6 == 5:                     # walk 47 toward the nearest SWAT man (2 m a step) until one sees him
                    hp = np.array(g.hero_pos()); near = sorted((d2(p, hp), tuple(p)) for c, p in swat() if abs(p[1] - hp[1]) < 250)
                    if near and near[0][0] > 400:
                        q = np.array(near[0][1]); v = (q - hp) / max(near[0][0], 1.0)
                        place(g, (hp[0] + 200 * v[0], hp[1] + 10, hp[2] + 200 * v[2]), None)
            res["search: a squad saw 47"] = seen
            if not seen: return res
            g.advance(3.0); log()
            P = np.array(g.hero_pos())
            g.cmd("invisible 1"); place(g, H, 0.0); g.advance(0.5); Hp = np.array(g.hero_pos())
            print("contact at P %s; 47 hidden at H %s (%.0f cm away)" % (np.round(P), np.round(Hp), d2(P, Hp)))
            at_hide = {c: (d2(p, Hp), d2(p, P)) for c, p in swat()}
            closest = {c: v[0] for c, v in at_hide.items()}; nearP = min(v[1] for v in at_hide.values())
            for i in range(50):
                g.advance(0.5); log()
                for c, p in swat():
                    closest[c] = min(closest.get(c, 1e9), d2(p, Hp)); nearP = min(nearP, d2(p, P))
                if i % 10 == 9:
                    s = sorted((d2(p, Hp), d2(p, P)) for c, p in swat())
                    print("  t+%2.0f s: SWAT nearest H %s (cm to H, to P)" % ((i + 1) * 0.5, [(round(a), round(b)) for a, b in s[:5]]))
            homed = [(round(at_hide[c][0]), round(closest[c])) for c in at_hide if at_hide[c][0] > 1500 and closest[c] < 800]
            print("SWAT men from > 15 m that came within 8 m of hidden 47: %s; closest to P: %.0f cm" % (homed, nearP))
            res["search: nobody homes in on hidden 47"] = not homed
            res["search: the squad searches the last known spot"] = nearP < 600
            # "DialogScript.cpp ... Not in dialog mode": another C5_1 script's Dialog call (not the SWAT's; seen with and
            # without this patch's prints) - reported, not judged here
            errs = [l for l in logs if "rror" in l and "Unable to locate" not in l and "DialogScript.cpp" not in l]
            res["no script errors"] = not errs
            for e in errs[:5]: print("   ERR", e[:160])
            for e in [l for l in logs if "DialogScript.cpp" in l][:3]: print("   (not judged)", e[:160])
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    return res

if __name__ == "__main__":
    res = run()
    print(res)
    ok = bool(res) and all(res.values()) and len(res) >= 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)
