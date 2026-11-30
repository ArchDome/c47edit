"""Probe: take the clothes of a body 47 is dragging (real fibre-wire kill set-up of test_garrote_real -> drag).
Prints per 5 frames: state word, c47turn_disguise counters (starts, swaps, dropped), drag bit, the playing slot.
usage: mv_drag_clothes.py [old] [walk]   (walk = hold forward from the action press)"""
import os, re, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_garrote_real as T
from pe_util import Bin

PD = os.path.join(r"J:\GameDev\C47" if "old" in sys.argv else C47, "mod", "assets", "plugins")
TURN = os.path.join(PD, "c47turn.asi")
src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
def build(p):
    shutil.copy2(src, p); T.place_behind(p, 60.0, True); T.add_check(p)
path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", 60.0, True, False, T.CHECK),
    depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py"),
             os.path.join(TOOLS, "rr_garrote_drag.py")])
b = Bin(TURN); exp = b.exports.get("c47turn_disguise")
g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True, plugins=[TURN])
try:
    u32 = headless.u32; lines = []
    g.capture_log(); g.advance(1.0)
    for _ in range(T.WIRE_INDEX): g.press("pagedown"); g.step(3)
    r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
    centre = ((r.bottom // 2) << 16) | (r.right // 2)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
    g.advance(0.8)
    u32.PostMessageW(g.hwnd, 0x0201, 1, centre)
    for _ in range(8): g.advance(0.5); lines += g.take_log()
    u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
    for _ in range(16):
        g.advance(0.5); lines += g.take_log()
        if any("RRDRAGGING" in l for l in lines): break
    g.advance(1.2); lines += g.take_log()
    print([l for l in lines if "RRDRAG" in l])
    h = g.hero()
    def show(tag):
        cur = g.p.u32(h + 0x945); st = g.p.u32(h + 0x3034)
        d = struct.unpack("<3I", g.p.read(g.p.modules()["c47turn.asi"] + exp - b.base, 12)) if exp else ()
        nm = g.p.cstr(g.p.u32(cur), 24) if cur > 0x10000 else ""
        c = g.p.u32(g.p.u32(h + 0x1f6) + 0x28); pa = g.p.u32(c + 0x7c)
        an = g.p.cstr(pa, 24) if pa > 0x10000 else hex(pa)
        print("%-5s st %#010x drag %d dis %s cur %-22s act %d %-20s pos %s" % (tag, st, st & 0x200000 != 0, d, nm,
              g.p.read(c + 0x88, 1)[0], an, ["%.0f" % x for x in g.hero_pos()]), flush=True)
    show("pre")
    g.key_down("action"); g.step(5); g.key_up("action")
    if "walk" in sys.argv: g.key_down("forward")
    shots = []
    for k in range(40):
        g.step(5); show("f%d" % (5 * k + 5))
        if k % 4 == 1: shots.append(g.shot())
    if "walk" in sys.argv: g.key_up("forward")
    lines += g.take_log()
    print([l for l in lines if "lothes" in l or "isguise" in l][:10])
finally:
    g.close()
from PIL import Image
s = Image.new("RGB", (240 * 5, 180 * 2))
for i, im in enumerate(shots[:10]): s.paste(im.resize((240, 180)), ((i % 5) * 240, (i // 5) * 180))
s.save(os.path.join(TOOLS, "test-results", "mv_drag_clothes_%s.png" % ("old" if "old" in sys.argv else "new")))
