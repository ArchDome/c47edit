"""Automated headless test: C1_4 trespass warning + escort (feature guard_escort, rr_trespass).

47 starts in the VIP corridor's restricted box next to RedDragonMember_sf_vip_Corr01Elevator (re/place_near_guard.py).
Lockstep run, HUD text keys + 47 / guard positions read from memory:
  1. the trespass warning (HUD C1_4/Info/RRTrespass) within 10 s, and a guard comes within 3 m of 47
  2. 47 walks out of the zone (away from the box; the key that moves him that way is found by trying) and the guard
     keeps following him (stays within 4 m) until the HUD says he left (C1_4/Info/RRLeftArea). Found by trying: from
     this spot 'right' leaves the box in ~2 s ('back' runs into a wall).
  3. no final warning and no hostility on the way out
  4. a second game (cut_short, 2026-12-24): 47 stays in the box; 2 s into the escort the guard goes off to look at a shot
     (the switch Guard.sdl makes for a gunshot, put into the test copy at that moment). Calm again, he must warn 47 again.
     UNFIX (--unfix): RREscortOver / RREscortStale emptied = as before the fix: no guard says a word any more.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, place_near_guard

GUARD, BOX = "RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2"
# the module switch (tests/mutate.py const): every script rr_trespass patches back to the CLEAN install's (guard_escort
# off; 47's placement stays)
STOCK = "--stock" in sys.argv
UNFIX = "--unfix" in sys.argv
MUTATE = [("const", "STOCK", True), ("const", "UNFIX", True)]
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")

def cut_script(t):
    """C1_4_AlarmGuard.sdl with an escort that is cut short once (RR_TestCut)."""
    import re
    nl = "\r\n" if "\r\n" in t else "\n"; t = t.replace("\r\n", "\n")
    a = "\t\t\tif (TrackLinkObj.GetDistanceToObject(iRefHitman) > 4.0)\n"; assert t.count(a) == 1
    t = t.replace(a, """\t\t\tif (Com.GetSceneInt("RR_TestCut") == 0 && System.GetTime() - fRRStart > 2.0)
\t\t\t{
\t\t\t\tCom.SetSceneInt("RR_TestCut", 1);
\t\t\t\tSystem.print("RRTEST escort cut short");
\t\t\t\tDieInfo.fDist = 1.0;
\t\t\t\tDieInfo.fTime = System.GetTime();
\t\t\t\ttLastSuspectPos = TrackLinkObj.GetPosition();
\t\t\t\tDieInfo.fx = tLastSuspectPos.fx;
\t\t\t\tDieInfo.fy = tLastSuspectPos.fy;
\t\t\t\tDieInfo.fz = tLastSuspectPos.fz;
\t\t\t\tswitchAbsDerivedState(Alert.ApproachCrimeScene);
\t\t\t}
""" + a)
    if UNFIX:
        for f in ("RREscortOver", "RREscortStale"):
            t, n = re.subn(r"(\tfunction %s\(\)\n\t\{\n).*?(\n\t\}\n)" % f, r"\1\2", t, flags=re.S); assert n == 1, f
    return t.replace("\n", nl)

def cut_short():
    import zipfile, testcopy
    def build(p):
        place_near_guard.run(GUARD, BOX, dst=p)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if n.replace("\\", "/").lower().endswith("/c1_4_alarmguard.sdl")][0]
        t = cut_script(z.read(m).decode("latin-1")); z.close()
        testcopy.make(p, p, scripts={m: t.encode("latin-1")})
    path, rel = headless.cached_level("C1_HongKong", build, key=("escort_cut", GUARD, BOX, UNFIX),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "re", "place_near_guard.py"), os.path.abspath(__file__)])
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
        try:
            g.capture_log(); hud = []; cut = None; t0 = g.time(); log = []
            while g.time() - t0 < 75 and not (cut and [t for t, k in hud if t > cut + 0.5]):
                g.advance(0.25); log += [l.strip() for l in g.take_log()]
                hud += [(g.time(), k.rsplit("/", 1)[-1]) for _, k, _ in g.take_text() if "/Info/RRTrespass" in k]
                if cut is None and any("RRTEST escort cut" in l for l in log): cut = g.time()
            again = [round(t - cut, 1) for t, k in hud if cut and t > cut + 0.5]
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("cut short: %s scripts, escort cut at %s; warnings %s; again after %s s"
          % (g.scripts, cut and round(cut - t0, 1), [(round(t - t0, 1), k) for t, k in hud], again[:1]))
    good = bool(cut and hud and hud[0][0] < cut and again)
    print("%s a guard warns 47 again after an escort that was cut short" % ("ok  " if good else "FAIL")); return good

def main():
    if UNFIX:                          # (parts 1-3 do not touch the fix: not again)
        ok = cut_short(); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
    def build(p):
        place_near_guard.run(GUARD, BOX, dst=p)
        if STOCK:
            import zipfile, testcopy, rr_trespass
            fz = zipfile.ZipFile(FRESH); out, _ = rr_trespass.patch(fz.read)
            testcopy.make(p, p, drop=tuple(os.path.basename(m) for m in out), scripts={m: fz.read(m) for m in out})
    path, rel = headless.cached_level("C1_HongKong", build, key=("escort", GUARD, BOX, STOCK),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), os.path.join(TOOLS, "re", "place_near_guard.py"),
                 os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    hud = []; notes = []; ok = False
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
        try:
            chars = g.characters()
            def hero(): return np.array(g.hero_pos())
            def nearest():
                h = hero(); return min((float(np.linalg.norm((np.array(g.char_pos(c)) - h)[[0, 2]])), c) for c in chars)
            def collect(): hud.extend(k.rsplit("/", 1)[-1] for _, k, _ in g.take_text() if "/Info/RR" in k)
            start = hero()
            for _ in range(20):                                       # 1. warning within 10 s
                g.advance(0.5); collect()
                if "RRTrespass" in hud: break
            g.advance(1.5); collect()
            d0, escort = nearest()
            notes.append("warning %s, nearest guard %.0f cm" % ("RRTrespass" in hud, d0))
            # 2. walk out: from this spot 'right' leaves the box in ~2 s ('back' hits a wall); others as fallback
            far = 0.0; used = []
            for key in ("right", "back", "left", "forward"):
                used.append(key)
                for _ in range(4):
                    g.hold(key, 1.0); collect()
                    far = max(far, float(np.linalg.norm((np.array(g.char_pos(escort)) - hero())[[0, 2]])))
                    if "RRLeftArea" in hud: break
                if "RRLeftArea" in hud: break
            notes.append("walked out with %s, guard at most %.0f cm away while following" % ("/".join(used), far))
        finally:
            g.close()
        for n in notes: print(n)
        print("HUD:", hud)
        ok = ("RRTrespass" in hud and d0 < 300 and "RRLeftArea" in hud and far < 400
              and "RRTrespassFinal" not in hud and "RRTrespassHostile" not in hud)
        if not STOCK: ok = cut_short() and ok
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
