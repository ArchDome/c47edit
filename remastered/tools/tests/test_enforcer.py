"""Automated headless test: enforcers (feature disguise_enforcers, tools/rr_enforcers.py).

Test copy of the built C1_4: 47 starts 1.5 m from Lee Hong's lobby guard (RedDragonMemberTriadHQLobby2) inside the
HQ, and that guard's script sees 47 in a Red Dragon disguise (its GetSuit line replaced by "RedDragon_Test", like
the Tzun disguise test). Expected within 40 s of game time (the guards poll between idle animations): the hint (C1_4/Info/RREnforcer), later the guard sees
through it (RREnforcerSpotted), in that order. Lockstep.
"""
import os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, place_near_guard, testcopy

GUARD, BOX = "RedDragonMemberTriadHQLobby2", "NoGoTraidHQ1"
MEMBER = "Scripts/C1_HongKong/C1_4_TriadLeaderGuard.sdl"

def build(p):
    place_near_guard.run(GUARD, BOX, dst=p)                     # copy of the TEST install's C1_4, 47 by the guard
    s = zipfile.ZipFile(p).read(MEMBER).decode("latin-1")
    line = "string szSuit = TrackLinkObj.GetSuit(iRefHitman);"
    assert s.count(line) >= 1, "GetSuit line not found"
    s = s.replace(line, 'string szSuit = "RedDragon_Test";')   # test only: the guards see a disguise
    testcopy.make(p, p, scripts={MEMBER: s.encode("latin-1")})

def main():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("enforcer", GUARD),
        depends=[src, os.path.join(TOOLS, "rr_enforcers.py"), os.path.join(TOOLS, "re", "place_near_guard.py"),
                 os.path.join(TOOLS, "re", "testcopy.py")])
    seen = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
        try:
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
        ok = "RREnforcer" in first and "RREnforcerSpotted" in first and first["RREnforcer"] < first["RREnforcerSpotted"]
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
