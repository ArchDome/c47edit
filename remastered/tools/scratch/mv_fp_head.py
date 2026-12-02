"""First person and 47's head (007 notes: "47's face clips in when sprinting forward and shooting; the camera height
stays fixed when picking up a weapon instead of following his head"). C1_2, first person (V V), gun drawn; per frame
while standing / running (shift+W) / sneaking (space) / walking: 47's head point from player vfunc 0x520 (the scope's
call at 0xfcef061: thiscall (matrix out [0x60 bytes], position out)), the first-person eye (c47menu_fpview pos)
and 47's feet; printed relative to the feet in his facing frame (ahead / up).
python tools/scratch/mv_fp_head.py"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from pe_util import Bin
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[ASI])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(1); g.press("v"); g.advance(2)
    b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
    hero = g.hero(); fn = g.p.u32(g.p.u32(hero) + 0x520)
    mat = g.remote.alloc(bytes(0x100)); pos = g.remote.alloc(bytes(16))
    def row(tag):
        g.remote.call(fn, (mat, pos), this=hero)
        hp = struct.unpack("<3f", g.p.read(pos, 12)); f = g.hero_pos(); yaw = math.radians(g.hero_yaw())
        v = struct.unpack("<16f", g.p.read(va, 64)); eye = v[9:12]
        L = math.hypot(v[0], v[2]) or 1.0; fw = (v[0] / L, v[2] / L)          # the view's own heading
        rel = lambda p: ((p[0] - f[0]) * fw[0] + (p[2] - f[2]) * fw[1], p[1] - f[1])
        print("%-10s head ahead %+6.1f up %6.1f | eye ahead %+6.1f up %6.1f | raw head %s feet %s" % ((tag,) + rel(hp) + rel(eye)
              + (tuple(round(x, 1) for x in hp), tuple(round(x, 1) for x in f))))
        if tag == "stand": print("  matrix", [round(x, 3) for x in struct.unpack("<24f", g.p.read(mat, 96))])
    row("stand")
    g.key_down("run"); g.key_down("forward")
    for k in range(12): g.step(4); row("run %d" % k)
    g.key_up("forward"); g.key_up("run"); g.advance(1); row("stopped")
    g.key_down("sneak")
    for k in range(8): g.step(4); row("sneak %d" % k)
    g.key_up("sneak"); g.advance(1)
    g.key_down("forward")
    for k in range(6): g.step(4); row("walk %d" % k)
    g.key_up("forward")
finally:
    g.close()
