r"""Probe: C2_1 from the owner's 004 spot (pop-in of distant buildings), c47menu DrawDistance 150 / 250 / 300. python tools/c47_drawdist_probe.py [VALUES=150,250,300]
-> tasks/notes/img/tex017/drawdist_<value>.png + drawdist_all.png; prints the camera Far and the frame time (60 lockstep frames) per value. Muted, hidden."""
import os, re, sys, shutil, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); WT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "tests")); sys.path.insert(0, os.path.join(HERE, "re")); sys.path.insert(0, HERE)
import headless, numpy as np
from PIL import Image
import test_checkpoint as tc
import c47_tex_context as X
from test_draw_distance import find_cam
import struct
from gfx_common import SCRIPTS
OUT = os.path.join(WT, "tasks", "notes", "img", "tex017")
CRLF = chr(13) + chr(10)
POS = [20891.6, 14.0, -2070.3]; YAW = 74.7

def main():
    vals = (sys.argv[1] if len(sys.argv) > 1 else "150,250,300").split(",")
    ini = os.path.join(os.path.dirname(tc.ASI), "c47menu.ini"); bak = ini + ".dd_bak"; had = os.path.exists(ini)   # the harness loads the DLL from mod/assets/plugins: its ini sits next to it
    if os.path.exists(bak): shutil.copy2(bak, ini); had = True
    if had: shutil.copy2(ini, bak)
    shots = []
    try:
        for v in vals:
            open(ini, "w", newline="").write("[Menu]" + CRLF + "DrawDistance=%s" % v + CRLF)
            g = headless.Game("C2_RotterdamHarbor/C2_1.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[tc.ASI], timeout=240)
            try:
                g.advance(2.5); a = math.radians(YAW)
                for _ in range(2): X.hero_place(g, POS, (math.sin(a), math.cos(a))); g.advance(0.6)
                cam = find_cam(g); far = struct.unpack("<d", g.p.read(cam + 0x186, 8))[0]
                best = 1e9
                for _ in range(3):
                    t0 = time.time(); g.step(60); best = min(best, (time.time() - t0) / 60 * 1000)
                p = os.path.join(OUT, "drawdist_%s.png" % v); g.shot(p); shots.append(p)
                print("DrawDistance=%s: camera Far %.0f, %.2f ms/frame" % (v, far, best), flush=True)
            finally: g.close()
    finally:
        if had: shutil.copy2(bak, ini); os.remove(bak)
        else: os.remove(ini)
    ims = [Image.open(p).convert("RGB") for p in shots]; w, h = ims[0].size
    W = Image.new("RGB", (w, h * len(ims)))
    for i, im in enumerate(ims): W.paste(im, (0, i * h))
    W.thumbnail((1000, 2000)); W.save(os.path.join(OUT, "drawdist_all.png"))
if __name__ == "__main__": main()
