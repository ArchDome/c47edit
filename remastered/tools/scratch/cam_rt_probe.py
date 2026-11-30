"""Real-time (not lockstep) mouse-turn probe: small mouse moves posted at a high rate, as a real mouse at a high frame
rate delivers them. Turn per posted pixel in the stock view vs first person. argv: px per move, ms between moves."""
import math, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

def wrap(a): return (a + 180) % 360 - 180
ASI = os.path.join(headless.GAME, "scripts", "c47menu.asi")
PX = int(sys.argv[1]) if len(sys.argv) > 1 else 3
MS = float(sys.argv[2]) if len(sys.argv) > 2 else 4

g = headless.Game("C1_HongKong/C1_2.zip", cmds=["god 1"], sound=True)
try:
    time.sleep(3)
    b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
    fv = lambda: struct.unpack("<16f", g.p.read(va, 64))
    vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(fv())
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    cx, cy = r.right // 2, r.bottom // 2
    headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); time.sleep(0.3)
    def phase(tag, dx, secs):
        h0 = g.hero_yaw(); f0 = fv()[12]; t0 = time.perf_counter(); n = 0
        while time.perf_counter() - t0 < secs:
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + dx) & 0xffff)); n += 1
            time.sleep(MS / 1000)
        time.sleep(0.5)
        fps = (fv()[12] - f0) / (time.perf_counter() - t0)
        d = wrap(g.hero_yaw() - h0)
        print("%-12s %5d moves x %+d px = %6d px -> 47 %+7.1f deg = %.4f deg/px   (view fps %.0f)" % (
            tag, n, dx, n * dx, d, abs(d) / max(1, abs(n * dx)), fps))
    phase("stock +", PX, 1.5); phase("stock -", -PX, 1.5)
    g.key_down("v"); time.sleep(0.1); g.key_up("v"); time.sleep(0.5); g.key_down("v"); time.sleep(0.1); g.key_up("v"); time.sleep(1.5)
    phase("FP +", PX, 1.5); phase("FP -", -PX, 1.5)
    phase("FP big +", 40, 1.0)
finally:
    g.close()
