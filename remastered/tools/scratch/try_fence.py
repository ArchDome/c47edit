"""Scratch: can 47 walk through the C4_3 fence gap? Built level (shortcut) vs vanilla (fence intact)."""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy

FENCE_Z = -17160.0
START = np.array([51800.0, 120.0, -17000.0])
for label, src in (("built", os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_3.zip")),
                   ("vanilla", os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C4_ColombianRainForest", "C4_3.zip"))):
    path, rel = headless.private_level("C4_ColombianRainForest")
    try:
        shutil.copy2(src, path); testcopy.place_hero(path, START, hero_group="Jungle")
        g = headless.Game(rel.replace(chr(92), "/"), cmds=["god 1", "invisible 1"], lock=True)
        try:
            g.advance(10.5); p0 = np.array(g.hero_pos()); res = []        # C4_3: input locked ~10 s at start
            for key in ("forward", "back", "left", "right"):
                a = np.array(g.hero_pos()); g.hold(key, 2.5); b = np.array(g.hero_pos())
                res.append("%s: z %.0f -> %.0f" % (key, a[2], b[2]))
                if b[2] < FENCE_Z - 80: res.append("THROUGH"); break
            print(label, "start", np.round(p0), "|", "; ".join(res))
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
