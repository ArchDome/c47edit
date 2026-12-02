"""Probe 2 (007 HUD auto-hide): hide the HUD groups with vfunc 0x214(1) - does it stick? What re-shows them?
C1_2 with c47menu. Steps: hide ActionGroup / ActiveGroup / AmmoDisplay; 2 s; flags + shot A. Press 2 (a pistol, quick
key); 2 s; flags + shot B. Also lists the objects named CrossHair* (the 3D dot) with flags.
Shots: tools/test-results/hud_hide_probe_{a,b}.png."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
from test_hold_context import ASI

g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[ASI])
def name(p):
    try:
        a = g.p.u32(p + 0x34)
        if a < 0x10000: return ""
        b = g.p.read(a, 48).split(b"\0")[0]
        return b.decode("latin1") if all(32 <= c < 127 for c in b) else ""
    except OSError:
        return ""
try:
    g.advance(2.0)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    objs = [int(p) for p in raw[(raw != 0) & (raw != 0xffffffff)]]
    headless.Game.KEYS.setdefault("2", (0x32, 3))
    want = {"ActionGroup": 0, "ActiveGroup": 0, "AmmoDisplay": 0, "MonitorPics": 0}
    xh = []
    for p in objs:
        try: vt = g.p.u32(p)
        except OSError: continue
        n = name(p)
        if n in want and g.p.u32(p + 0x3c) & 0x100000: want[n] = p
        if n == "CrossHair" and g.p.u32(p + 0x3c) & 0x100000: want["CrossHair"] = p
        if n.lower().startswith("crosshair"): xh.append(p)
    print("groups", {k: hex(v) for k, v in want.items()})
    for p in xh:
        print("crosshair obj %#x %r vt %#x fl %#x parent %r" % (p, name(p), g.p.u32(p), g.p.u32(p + 0x3c), name(g.p.u32(p + 0x44))))
    def flags(tag):
        print(tag, {k: "%#x" % g.p.u32(v + 0x3c) for k, v in want.items() if v})
    flags("before")
    for k in ("ActionGroup", "ActiveGroup", "AmmoDisplay", "CrossHair"):
        p = want[k]
        if p: g.remote.call(g.p.u32(g.p.u32(p) + 0x214), (1,), this=p)
    g.advance(2.0); flags("hidden +2s")
    g.shot().save(os.path.join(TOOLS, "test-results", "hud_hide_probe_a.png"))
    g.press("2"); g.advance(2.0); flags("after 2 +2s")
    g.shot().save(os.path.join(TOOLS, "test-results", "hud_hide_probe_b.png"))
finally:
    g.close()
