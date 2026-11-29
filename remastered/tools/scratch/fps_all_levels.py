"""Scratch: every level with c47menu: V (shoulder) - walk/turn - V (first person) - walk/turn/look up+down - V (stock).
No crash, camera close to 47 in first person. 4 at a time."""
import os, struct, sys, glob, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
ASI = os.path.join(TOOLS, "..", "mod", "assets", "plugins", "c47menu.asi")
levels = sorted(os.path.relpath(p, headless.GAME).replace("\\", "/") for p in glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))

def run(rel):
    t0 = time.time()
    try:
        g = headless.Game(rel, lock=True, cmds=["god 1"], plugins=[ASI])
    except Exception as e:
        return rel, "START FAIL %s" % e
    try:
        g.advance(2)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        g.press("v"); g.advance(1); g.hold("forward", 1.0); g.turn(300); g.step(20)
        g.press("v"); g.advance(1.5)
        gap = None
        if cam:
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos())
            gap = float(np.linalg.norm((c - h)[[0, 2]]))
        g.hold("forward", 1.0); g.turn(-400); g.step(20); g.turn(0, -300); g.step(20); g.turn(0, 500); g.step(20)
        g.press("v"); g.advance(1.5)
        return rel, "OK (first-person camera %s cm from 47, %.0f s)" % (round(gap) if gap is not None else "?", time.time() - t0) if g.alive() else "CRASH"
    except Exception as e:
        return rel, "%s %s" % (type(e).__name__, str(e)[:80])
    finally:
        g.close()

with ThreadPoolExecutor(4) as ex:
    for rel, res in ex.map(run, levels): print("%-32s %s" % (rel, res))
