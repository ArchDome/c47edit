"""Scratch: does arrow-key input in a mission make frames slow (c47menu's menu-pointer lookup rescans the object
table at most every 300 ms while no pointer is shown)? Lockstep: wall time per stepped frame, with and without an arrow
key repeat posted every frame. Also the worst frame."""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
u32 = headless.u32
for plug in ([ASI], []):
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plug)
    try:
        g.advance(2)
        res = {}
        for mode in ("idle", "arrows"):
            ts = []
            t_end = time.time() + 3.0
            while time.time() < t_end:
                if mode == "arrows": u32.PostMessageW(g.hwnd, 0x0100, 0x26, 1 | (0x148 << 16) | (1 << 30))
                t = time.perf_counter(); g.step(1); ts.append((time.perf_counter() - t) * 1000)
                time.sleep(0.005)
            u32.PostMessageW(g.hwnd, 0x0101, 0x26, 1 | (0x148 << 16) | (3 << 30))
            ts.sort(); res[mode] = (sum(ts) / len(ts), ts[int(len(ts) * 0.99)], ts[-1], len(ts))
        print("plugin" if plug else "stock ", " ".join("%s: avg %.2f ms, p99 %.2f, max %.2f (%d frames)" % ((m,) + v) for m, v in res.items()))
    finally:
        g.close()
