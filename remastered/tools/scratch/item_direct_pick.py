"""Scratch: direct pick? Open the menu, find the 'selection' object (the stack arg whose +0x50 follows PageDown), check
what +0x50 points at, then write +0x50 = target row button (+ the bar) and click."""
import os, sys, threading, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, watch
import numpy as np
from test_quick_items import menu, held
def objs_named(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); out = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try: out[p] = (g.p.u32(p), g.p.cstr(g.p.u32(p + 0x34), 40), g.p.u32(p + 0x44))
        except OSError: pass
    return out
g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"])
try:
    g.advance(1.5); g.press("pagedown"); g.step(3)
    lst, rows = menu(g)
    res = {}
    t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, lst + 0xd4, size=4, kind="w", secs=2.0, stack=4)))
    t.start(); time.sleep(0.5); g.press("pagedown"); g.step(3); t.join()
    (eip, st), _n = list(res.items())[0]
    sel_bar, ctl = st[0], st[1]
    O = objs_named(g)
    p50 = g.p.u32(ctl + 0x50)
    print("ctl %08x vt %08x name %s | +0x50 -> %08x %s (parent %s)" % (ctl, g.p.u32(ctl), O.get(ctl, ("", "?"))[1], p50,
          O.get(p50, (0, "?", 0))[1], O.get(O.get(p50, (0, 0, 0))[2], (0, "?"))[1]))
    # the row buttons of the list: name -> object
    btn = {v[1]: p for p, v in O.items() if v[2] == lst and v[0] == 0x0feb8be8}
    print("button for row under bar:", [n for n, p in btn.items() if p == p50] or "none (not a row button)")
    target = "CloseCombatPianoWire"; b = btn[target]
    y = struct.unpack("<f", g.p.read(b + 0xc, 4))[0]
    g.p.write(ctl + 0x50, struct.pack("<I", b))
    if "--bar" in sys.argv: g.p.write(lst + 0xd4, struct.pack("<f", y + 4)); g.p.write(sel_bar + 0xc, struct.pack("<f", y + 4))
    g.step(2)
    u = headless.u32; u.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)
    g.advance(1.0)
    print("after direct write + click:", held(g)[0])
finally:
    g.close()

