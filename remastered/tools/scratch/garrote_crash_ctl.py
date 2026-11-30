"""Scratch control for garrote_crash.py: same C1_4 spot (HQ stairs landing), NO strangle / drag patch - does holding
back for 2 s still crash? argv[1] = "drag" uses the test's full build instead (for A/B in one script)."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, testcopy
import numpy as np
import test_garrote_drag as T

def build_plain(path):
    import c47spk as S
    shutil.copy2(os.path.join(headless.GAME, T.REL), path)
    lv = S.Level(path); W = testcopy.world_positions(lv)
    landing = W[[x for x in lv.objects if x.name == "StairRepo_03"][0].id][3, :3]
    testcopy.place_hero(path, landing + np.array([0, 20.0, 0]))

mode = sys.argv[1] if len(sys.argv) > 1 else "plain"
b = T.build if mode == "drag" else build_plain
path, rel = headless.cached_level("C1_HongKong", b, key=("garrote_ctl", mode), depends=[os.path.join(headless.GAME, T.REL)])
crash = []
g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], timeout=120, lock=True, crash=crash)
try:
    if "log" in sys.argv: g.capture_log(); print("log captured")
    g.advance(4.5)
    if "log" in sys.argv: print([l.strip()[-20:] for l in g.take_log() if "RRDRAG" in l])
    if "shot" in sys.argv: g.shot(os.path.join(TOOLS, "test-results", "garrote_ctl.png")); print("shot taken")
    for i in range(3):
        g.hold("back", 2.0); g.advance(0.3); g.hold("forward", 2.0); g.advance(0.3)
    print(mode, "survived 3 back/forward rounds")
except (OSError, RuntimeError) as e:
    print(mode, "died:", e)
finally:
    try: g.close()
    except Exception: pass
    if os.path.exists(path): os.remove(path)
ex = [e for e in crash if isinstance(e, dict) and "addr" in e]
if ex: print("first exception at %08x" % ex[0]["addr"])
