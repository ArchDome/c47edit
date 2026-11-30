"""Probe: first person under the real loader (h1w widescreen fix): walking straight, where on screen does the
picture expand from (focus of expansion)? Should be the screen centre (x 0.5) if view = walk direction."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from fp_probe import PL

def main():
    sound = os.environ.get("SOUND") == "1"
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], sound=sound,
                      plugins=[] if sound else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")])
    out = os.path.join(TOOLS, "test-results", "fps"); os.makedirs(out, exist_ok=True)
    try:
        g.advance(2); g.press("v"); g.advance(1); g.press("v"); g.advance(2)
        g.key_down("forward"); g.step(25)
        a = g.shot(); g.step(4); b = g.shot()
        g.key_up("forward")
        a.save(os.path.join(out, "foe_a.png")); b.save(os.path.join(out, "foe_b.png"))
        A = np.array(a.convert("L"), dtype=np.float32); B = np.array(b.convert("L"), dtype=np.float32)
        h, w = A.shape; P = 16; R = 10; pts = []; flows = []
        for y in range(int(h * 0.1), int(h * 0.7) - P, P):
            for x in range(R, w - P - R, P):
                blk = A[y:y + P, x:x + P]
                if blk.std() < 12: continue
                best = None
                for dy in range(-R, R + 1):
                    for dx in range(-R, R + 1):
                        if y + dy < 0 or y + dy + P > h: continue
                        e = np.abs(B[y + dy:y + dy + P, x + dx:x + dx + P] - blk).mean()
                        if best is None or e < best[0]: best = (e, dx, dy)
                if best[0] < 8 and (best[1] or best[2]): pts.append((x + P / 2, y + P / 2)); flows.append(best[1:])
        p0 = np.array(pts, float); f = np.array(flows, float)
        Am = np.stack([f[:, 1], -f[:, 0]], 1); bm = f[:, 1] * p0[:, 0] - f[:, 0] * p0[:, 1]
        foe = np.linalg.lstsq(Am, bm, rcond=None)[0]
        print("screen %dx%d, %d flow points, focus of expansion at x %.2f y %.2f (of width/height)" % (w, h, len(f), foe[0] / w, foe[1] / h))
    finally: g.close()
main()
