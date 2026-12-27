"""Automated headless test: enforcers (feature disguise_enforcers, tools/rr_enforcers.py).

Test copy of the built C1_4: 47 starts 1.5 m from Lee Hong's lobby guard (RedDragonMemberTriadHQLobby2) inside the
HQ, and that guard's script sees 47 in a Red Dragon disguise (its GetSuit line replaced by "RedDragon_Test", like
the Tzun disguise test). Expected within 40 s of game time (the guards poll between idle animations): the hint (C1_4/Info/RREnforcer), later the guard sees
through it (RREnforcerSpotted), in that order. Lockstep.
He walks a round on an 80 s clock (mansion_patrols: away from 4 s, home again at about 66 s, turned to his post's direction by
70): 47 waits in the street until second 70 of the clock, then stands 1.5 m in front of him, and the 40 s count from there.
He must be at his post then, in every build. (Not "invisible 1" and then 0: no guard sees 47 after that, in 044 neither.)
"""
import math, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, mansion_watch, place_near_guard, testcopy

GUARD, BOX = "RedDragonMemberTriadHQLobby2", "NoGoTraidHQ1"
POST = (-873.0, 12209.0)          # x, z of his guard point in the level
CLOCK, HOME = 80.0, 70.0          # rr_mansion_patrols.PERIOD; he stands at his post from there to second 84
STREET = (-430.0, 110.0, -4790.0)
MEMBER = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"
# the module switch (tests/mutate.py const): the guard script from the CLEAN install (disguise_enforcers off; the
# placement and the test-only disguise line stay)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")

def build(p):
    place_near_guard.run(GUARD, BOX, dst=p)                     # copy of the TEST install's C1_4, 47 by the guard
    s = zipfile.ZipFile(FRESH if STOCK else p).read(MEMBER).decode("latin-1")
    line = "string szSuit = TrackLinkObj.GetSuit(iRefHitman);"
    assert s.count(line) >= 1, "GetSuit line not found"
    s = s.replace(line, 'string szSuit = "RedDragon_Test";')   # test only: the guards see a disguise
    testcopy.make(p, p, drop=(os.path.basename(MEMBER),), scripts={MEMBER: s.encode("latin-1")})

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("enforcer", GUARD, STOCK),
        depends=[src, os.path.join(TOOLS, "rr_enforcers.py"), os.path.join(TOOLS, "re", "place_near_guard.py"),
                 os.path.join(TOOLS, "re", "testcopy.py")])
    seen = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
        try:
            man = [t for n, t in mansion_watch.guards(g).items() if mansion_watch.GUARD + n == GUARD][0]
            hero = g.hero(); m47 = g.p.read(hero + 0x8c4, 36)
            def put(x, y, z):
                bm = g.remote.alloc(m47 + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", x, y, z) + bytes(4))
                g.remote.call(g.p.u32(g.p.u32(hero) + 0x5a0), (bm, bp), this=hero); g.advance(0.5)
            put(*STREET)
            while g.time() % CLOCK < HOME or g.time() % CLOCK > HOME + 5: g.advance(0.5)
            off = math.dist(POST, g.char_pos(man)[::2]); print("clock %.1f s, the guard is %.0f cm from his post" % (g.time() % CLOCK, off))
            a = g.char_pos(man); y = math.radians(mansion_watch.yaw(g, man))
            g.take_text(); put(a[0] + 150 * math.sin(y), a[1] + 10, a[2] + 150 * math.cos(y))
            print("47 stands %.0f cm from him" % math.dist(a, g.hero_pos()))
            for _ in range(80):                                     # up to 40 s of game time
                g.advance(0.5)
                for tm, k, _ in g.take_text():
                    k = k.rsplit("/", 1)[-1]
                    if k.startswith("RREnforcer"): seen.append((round(tm, 1), k))
                if any(k == "RREnforcerSpotted" for _, k in seen): break
        finally:
            g.close()
        first = {}
        for tm, k in seen: first.setdefault(k, tm)
        print("HUD:", sorted(first.items(), key=lambda kv: kv[1]))
        ok = off < 60 and "RREnforcer" in first and "RREnforcerSpotted" in first and first["RREnforcer"] < first["RREnforcerSpotted"]
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
