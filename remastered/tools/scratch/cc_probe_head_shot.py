"""Probe (fp-jitter, steady head): screenshots of 47 from behind with HeadFollow=1 after the camera was turned ~40 deg
(body holds, head follows the camera): the back of his head should face the camera (a profile = the wrong turn direction).
PNG files in tools/test-results/headshot/ (local only).  Needs the built plugins."""
import os, shutil, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
os.environ["C47_CRASHLOG"] = "0"
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def main():
    sign = sys.argv[1] if len(sys.argv) > 1 else "1"
    d = os.path.join(headless.RUNS, "headshot_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Camera]\nHeadFollow=1\nHeadFollowAngle=60\n")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")])
    out = os.path.join(TOOLS, "test-results", "headshot"); os.makedirs(out, exist_ok=True)
    try:
        g.advance(3)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        g.shot(os.path.join(out, "a_straight.png"))
        for side, dx in (("right", 40), ("left", -40)):
            for _ in range(36):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(1)
            g.step(6); g.advance(0.5)
            g.shot(os.path.join(out, "b_%s.png" % side)); print("shot", side)
            for _ in range(36):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx - dx) & 0xffff)); g.step(1)
            g.step(6); g.advance(1.0)
    finally:
        g.close()

if __name__ == "__main__":
    main()
