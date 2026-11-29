"""Scratch: what happens in an escort run (lockstep): log, HUD keys, guard distance."""
import os, sys, re
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, place_near_guard
path, rel = headless.private_level("C1_HongKong")
try:
    gp, pos = place_near_guard.run("RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2", dst=path)
    print("post", np.round(gp), "47", np.round(pos))
    g = headless.Game(rel.replace(chr(92), "/"), cmds=["god 1"], lock=True, text=True)
    try:
        g.capture_log(); chars = g.characters()
        for k in range(60):                                  # 30 s
            g.advance(0.5)
            h = np.array(g.hero_pos())
            near = min((np.linalg.norm((np.array(g.char_pos(c)) - h)[[0, 2]]), c) for c in chars)
            ev = [l for l in g.take_log() if "RR" in l] + ["HUD " + key for _, key, _ in g.take_text() if "RR" in key or "Info" in key]
            if ev or k % 4 == 0: print("%5.1f s  nearest char %4.0f cm  %s" % (g.time(), near[0], [e[-70:] for e in ev]))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
