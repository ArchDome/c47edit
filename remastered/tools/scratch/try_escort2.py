"""Scratch: escort - which way out works? One run per direction, 47's path per second, HUD keys."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, place_near_guard
for key in sys.argv[1:] or ["back", "forward", "left", "right"]:
    path, rel = headless.private_level("C1_HongKong")
    try:
        place_near_guard.run("RedDragonMember_sf_vip_Corr01Elevator", "NoGoVipArea2", dst=path)
        g = headless.Game(rel.replace(chr(92), "/"), cmds=["god 1"], lock=True, text=True)
        try:
            hud = []
            g.advance(4.0); hud += [k.rsplit("/", 1)[-1] for _, k, _ in g.take_text() if "/Info/RR" in k]
            track = [np.round(g.hero_pos())]
            for s in range(10):
                g.hold(key, 1.0); track.append(np.round(g.hero_pos()))
                hud += [k.rsplit("/", 1)[-1] for _, k, _ in g.take_text() if "/Info/RR" in k]
                if "RRLeftArea" in hud: break
            print(key, hud, "path:", [tuple(int(v) for v in t[[0, 2]]) for t in track])
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
