"""Scratch: first-person up/down look (dev c47menu DLL). Level vs looking up: screenshots + the bullets' ray
direction (the projectile raycast caller HitmanDlc 0xfdd7123) - do shots follow the pitched view?"""
import os, sys, struct, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
from headless import u32, wintypes, ctypes
from PIL import Image, ImageDraw
import numpy as np
OUT = os.path.join(TOOLS, "test-results", "fps")
DLL = os.path.join(TOOLS, "..", "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
ini = DLL[:-4] + ".ini"
if os.path.exists(ini): os.remove(ini)
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall"], plugins=[DLL])
try:
    g.advance(2)
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    for _ in range(3): g.press("pagedown"); g.step(3)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
    g.press("v"); g.advance(1); g.press("v"); g.advance(2)
    si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
    dlc = g.p.modules()["hitmandlc.dlc"]; shot_ret = dlc + (0xfdd7123 - 0xfcc0000)
    tiles = []
    def fire(tag):
        res = []
        t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=2.0, deref=(0, 24))))
        t.start(); time.sleep(0.6)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c)
        for k in range(12):
            g.step(2)
            if k == 3:
                p = os.path.join(OUT, "pitchaim_%s.png" % tag); g.shot(p)
                im = Image.open(p).resize((320, 240)); ImageDraw.Draw(im).text((6, 222), tag, fill=(255, 255, 0)); tiles.append(im)
        u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        t.join()
        dirs = [np.array(struct.unpack("<6f", ray)[3:]) for ret, a, e, ray in res if ret == shot_ret]
        if dirs:
            d = dirs[0]; elev = np.degrees(np.arctan2(d[1], np.hypot(d[0], d[2])))
            print("%-6s bullet rays %d, first dir %s -> elevation %+.1f deg" % (tag, len(dirs), np.round(d, 1), elev))
        else:
            print("%-6s no bullet ray traced" % tag)
    fire("level")
    g.turn(0, -300); g.step(10); fire("up")
    g.turn(0, 600); g.step(10); fire("down")
    s = Image.new("RGB", (960, 240))
    for i, im in enumerate(tiles): s.paste(im, (320 * i, 0))
    s.save(os.path.join(OUT, "pitchaim_sheet.png"))
finally:
    g.close()
