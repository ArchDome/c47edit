"""Probe: first person in REAL time (no lockstep, game's own frame rate): mouse X -> view yaw / hero yaw."""
import math, os, struct, sys, time, ctypes
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
from fp_probe import PL
u32 = ctypes.windll.user32

def main():
    views = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    asi = os.path.join(PL, "c47menu.asi"); b = Bin(asi)
    g = headless.Game("C1_HongKong/C1_2.zip", cmds=["god 1"], plugins=[os.path.join(PL, "c47turn.asi"), asi])
    try:
        time.sleep(3)
        va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
        def view():
            v = struct.unpack("<16f", g.p.read(va, 64)); return math.degrees(math.atan2(v[2], v[0])), v[12]
        for _ in range(views): g.press("v"); time.sleep(1.5)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        t0 = time.time(); n0 = view()[1]
        for i in range(40):
            u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | ((cx + 60) & 0xFFFF)); time.sleep(0.01)
            if i % 4 == 0: print("t %.2f view yaw %.1f hero %.1f frames %d" % (time.time() - t0, view()[0], g.hero_yaw() + 180, view()[1] - n0))
        time.sleep(0.5); print("end view %.1f hero %.1f fps %.0f" % (view()[0], g.hero_yaw() + 180, (view()[1] - n0) / (time.time() - t0)))
    finally: g.close()
main()
