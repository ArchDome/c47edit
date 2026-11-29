"""Automated headless test: C1_4 trespass warning + escort (feature guard_escort, rr_trespass).

47 starts in the VIP corridor's restricted box next to RedDragonMember_sf_vip_Corr01Elevator (re/place_near_guard.py).
Lockstep run, HUD text keys + 47 / guard positions read from memory:
  1. the trespass warning (HUD C1_4/Info/RRTrespass) within 10 s, and a guard comes within 3 m of 47
  2. 47 walks out of the zone (away from the box; the key that moves him that way is found by trying) and the guard
     keeps following him (stays within 4 m) until the HUD says he left (C1_4/Info/RRLeftArea). Found by trying: from
     this spot 'right' leaves the box in ~2 s ('back' runs into a wall).
  3. no final warning and no hostility on the way out
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, place_near_guard

GUARD, BOX = "RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2"

def main():
    def build(p): place_near_guard.run(GUARD, BOX, dst=p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("escort", GUARD, BOX),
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
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
