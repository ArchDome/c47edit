"""Probe (saves, full save step 1): after a checkpoint load (F5 -> F9), are the re-killed NPCs' bodies kept and do
guards get alerted? Kills the 2 nearest characters with the Die native, F5, F9, starts the mission from the laptop,
then watches 25 s: the bodies' distance to the saved spot and dead flag, and every log line about shots / warnings.
"""
import os, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc

ASI = tc.ASI

def main():
    ck_file = os.path.join(headless.GAME, "c47_checkpoint.bin")
    if os.path.exists(ck_file): os.remove(ck_file)
    snd = os.environ.get("PROBE_SOUND") == "1"     # sound: the installed plugins load through the ASI loader (copy the build in first)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[] if snd else [ASI], sound=snd)
    if snd: g.plugin_handles[ASI] = g.p.modules()["c47menu.asi"]
    try:
        tc.to_mission(g)
        h = g.hero(); hp = np.array(g.hero_pos())
        near = sorted(tc.chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))[:2]
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.take_log()
        for nm, t in near: g.remote.call(die, (), this=t)
        for _ in range(16):
            tc.run(g, 0.25)
            for l in g.take_log():
                if any(k in l for k in ("hot", "arning", "lert", "Heard", "RR")): print("   kill:", l.rstrip()[:150])
        saved = {nm: np.array(g.char_pos(t)) for nm, t in near}
        print("killed", list(saved), "at", {k: v.round().tolist() for k, v in saved.items()})
        g.press("f5"); tc.run(g, 0.5)
        tc.run(g, 1.0); g.take_log(); g.press("f9")
        seen = []
        for _ in range(240):
            tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        g.advance(3); g.press("esc"); g.advance(1)
        g._hero = 0
        t0 = time.time(); last = None
        while time.time() - t0 < 30:
            tc.run(g, 0.25)
            for l in g.take_log():
                if any(k in l for k in ("hot", "arning", "lert", "Heard", "RR", "Die", "dead")): print("   %5.1f s  %s" % (time.time() - t0, l.rstrip()[:150]))
            cs = tc.chars(g); st = []
            for nm, sp in saved.items():
                t = cs.get(nm)
                st.append((nm, bool(t and g.p.read(t + 0x76e, 1)[0]), round(float(np.linalg.norm(np.array(g.char_pos(t)) - sp))) if t else None))
            ck = g.plugin_call(ASI, "c47menu_checkpoint")
            row = (st, ck >> 28)
            if row != last: print("   %5.1f s  bodies %s  ck phase %d" % (time.time() - t0, st, ck >> 28)); last = row
    finally:
        g.close()
        if os.path.exists(ck_file): os.remove(ck_file)

if __name__ == "__main__":
    main()
