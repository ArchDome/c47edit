"""Probe: binoculars (key 5) - does the scope camera run, does W still zoom, does the wheel zoom, can 47 walk?
Prints the scope camera's zoom value ([cam+8]+0x16e double) found via the ScopeCamera object."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
import numpy as np

headless.Game.KEYS["five"] = (0x35, 0x06)
SC = os.path.join(headless.GAME, "scripts")
stock = "--stock" in sys.argv
NOP6 = bytes([0x90] * 6)
PATCH = [("hitmandlc.dlc", 0x2e615, NOP6), ("hitmandlc.dlc", 0x2e932, NOP6)] if "--move" in sys.argv else []
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], sound=not stock, patches=PATCH)
try:
    g.advance(2)
    mods = g.p.modules()
    mc = None
    if not stock:
        b = Bin(os.path.join(SC, "c47menu.asi")); mc = mods["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    scope = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try:
            if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "ScopeCamera": scope = int(p); break
        except OSError: pass
    print("ScopeCamera object", hex(scope) if scope else None)
    def zoom():
        try:
            sc = struct.unpack("<12I", g.p.read(mc, 48))[8]
            return struct.unpack("<d", g.p.read(g.p.u32(sc + 8) + 0x16e, 8))[0]
        except Exception: return float("nan")
    def show(tag):
        m = struct.unpack("<12I", g.p.read(mc, 48)) if mc else (0,) * 12
        print("%-24s zoom %.4f  47 at %s  bino frames %d sniper frames %d wheel steps %d  state %08x" % (
            tag, zoom(), [round(v) for v in g.hero_pos()], m[5], m[6], m[7], g.p.u32(g.hero() + 0x3034)))
    def wheel(n):
        for _ in range(abs(n)):
            headless.u32.PostMessageW(g.hwnd, 0x020A, (120 if n > 0 else (65536 - 120)) << 16, 0); g.step(3)
    r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r)); g._cx, g._cy = r.right // 2, r.bottom // 2
    show("start")
    g.press("five"); g.advance(1.0); show("binoculars up")
    g.shot(os.path.join(TOOLS, "test-results", "cam_scope_a.png"))
    g.hold("forward", 1.0); show("W held 1 s")
    g.shot(os.path.join(TOOLS, "test-results", "cam_scope_b.png"))
    g.hold("left", 1.0); show("A held 1 s")
    mouse = lambda dx, n: [headless.u32.PostMessageW(g.hwnd, 0x0200, 0, ((g._cy) << 16) | ((g._cx + dx) & 0xffff)) or g.step(1) for _ in range(n)]
    h0 = g.hero_yaw(); mouse(20, 30); g.step(5); print("   mouse +600 px: 47 turned %.1f deg" % (g.hero_yaw() - h0))
    g.press("action"); g.advance(0.5); show("fire/action")
    wheel(1); g.advance(1.0); show("wheel up + 1 s")
    wheel(1); z = zoom(); g.advance(1.0); show("wheel up again (stop)"); print("   moved since stop %.4f" % (zoom() - z))
    wheel(-1); g.advance(1.0); show("wheel down + 1 s")
    wheel(-1); g.advance(0.3); show("wheel down again (stop)")
    g.shot(os.path.join(TOOLS, "test-results", "cam_scope_bino.png"))
    g.press("five"); g.advance(1.0); show("binoculars down")
finally:
    g.close()
