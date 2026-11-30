"""Scratch: is HitmanDlc global 0x0ff05e9c (14 -> 13 -> 12 -> 11 per pistol shot, clip_scan.py) the real magazine?
Set it to 2, fire 3 shots: a real magazine reloads early (reserve drops by a clip). Also: does it follow a weapon
switch (pistol -> Uzi -> pistol)?"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from test_quick_items import ASI
u32 = headless.u32
CLIP = 0x0ff05e9c
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
try:
    g.advance(2); g.press("esc"); g.advance(1)
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000; c = CLIP + rb; h = g.hero()
    def key(k):
        g.press(k); end = time.time() + 1.5
        while time.time() < end: g.step(1); time.sleep(0.01)
        g.advance(1.5)
    def state(tag):
        w = g.p.u32(h + 0x4c)
        res = g.remote.call(g.p.u32(g.p.u32(h) + 0x7d8), (w,), this=h) if w else None
        print("%-22s clip global %d, in hand %r, reserve %s" % (tag, struct.unpack("<i", g.p.read(c, 4))[0],
              g.p.cstr(g.p.u32(g.p.u32(w + 0x70) + 0x34), 30) if w else None, res))
    def fire():
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.2)
    key("4"); state("pistol")
    g.p.write(c, struct.pack("<i", 2)); g.advance(0.3); state("set to 2")
    for i in range(3): fire(); state("shot %d" % (i + 1))
    g.advance(3); state("3 s later")
    key("6"); state("switched (key 6)")
    key("4"); state("back to pistol")
finally:
    g.close()
