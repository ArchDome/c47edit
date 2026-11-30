"""Scratch: save-system piece - where are 47's health and armour? C1_2 copy with 47 2.5 m in front of the door guard,
no god mode: the guard attacks. Snapshot the hero object every 0.5 s; report 4-byte fields (int or float) that
only ever decrease and changed at least twice."""
import os, sys, struct, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
POST = "RedDragonMember#door0"
def build(p):
    subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                    "--dist", "250", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
path, rel = headless.cached_level("C1_HongKong", build, key=("health_probe", POST), depends=[src])
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["giveall"])
    try:
        g.advance(1); h = g.hero(); N = 0x3400
        for _ in range(3): g.press("pagedown"); g.step(3)           # Silverballer drawn: the guard attacks
        u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
        g.advance(1.5)
        snaps = []
        for k in range(30):
            snaps.append(g.p.read(h, N)); g.advance(0.5)
            if not g.alive(): break
        g.shot(os.path.join(TOOLS, "test-results", "health_probe.png"))
        S = [np.frombuffer(s, dtype="<f4") for s in snaps]; I = [np.frombuffer(s, dtype="<i4") for s in snaps]
        F = np.array(S); A = np.array(I)
        for i in range(F.shape[1]):
            for kind, col in (("f", F[:, i]), ("i", A[:, i])):
                d = np.diff(col)
                if (d <= 0).all() and (d < 0).sum() >= 2 and np.isfinite(col).all() and abs(col[0]) < 1e6:
                    print("+%04x %s  %s" % (4 * i, kind, " ".join(("%.2f" if kind == "f" else "%d") % v for v in col[::3])))
    finally:
        g.close()
finally:
    if os.path.exists(path): os.remove(path)
