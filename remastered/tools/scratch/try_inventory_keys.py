"""Scratch: in-mission inventory list (PageDown) with c47menu: is a menu pointer shown, are the rows buttons, do
arrows + Enter pick an item? Prints shown buttons and the HUD item name after each step."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from PIL import Image, ImageDraw
ASI = os.path.join(TOOLS, "..", "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "inventory"); os.makedirs(OUT, exist_ok=True)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[ASI], text=True)
def shown():
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    ptr = btn = 0; names = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            vt = g.p.u32(p); fl = g.p.u32(p + 0x3c)
            if not fl & 0x100000: continue
            nm = g.p.cstr(g.p.u32(p + 0x34), 24)
            if vt == dlc + 0x1f3ce0 and nm.startswith("MousePointer"): ptr += 1
            if vt == dlc + 0x1f8be8: btn += 1; names.append(nm)
        except OSError: pass
    return ptr, btn, names[:8]
tiles = []
def snap(tag):
    p = os.path.join(OUT, tag + ".png"); g.shot(p)
    im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), tag, fill=(255, 255, 0)); tiles.append(im)
try:
    g.advance(2); g.take_text()
    print("mission:", shown())
    g.press("pagedown"); g.step(5); print("list open:", shown()); snap("1_list")
    g.press("arrowdown"); g.step(5); g.press("arrowdown"); g.step(5); print("after 2x down:", shown()); snap("2_down")
    g.press("enter"); g.advance(1.0); snap("3_enter")
    print("hud:", [k for _, k, _ in g.take_text()][-6:])
    s = Image.new("RGB", (960, 240))
    for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
    s.save(os.path.join(OUT, "inventory_sheet.png"))
finally:
    g.close()
