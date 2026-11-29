"""Scratch: live window objects in a menu screen: every object in the engine's table whose vtable is in HitmanDlc
and whose +8/+0xc floats lie on the 640x480 screen; prints vtable, name (+0x34), pos, +0x20/+0x24, flags (+0x3c).
python scratch/list_menu_objects.py [main|options|levels]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

screen = sys.argv[1] if len(sys.argv) > 1 else "main"
g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
        g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    if screen == "options": g.menu_click(497, 408); g.advance(2)
    if screen == "levels":
        for s in "enter,w4,enter,w4".split(","):
            g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    dlc = g.p.modules()["hitmandlc.dlc"]
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    rows = []
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            vt = g.p.u32(p)
            if not dlc <= vt < dlc + 0x300000: continue
            h = g.p.read(p, 0x48)
        except OSError: continue
        x, y = struct.unpack_from("<2f", h, 8)
        if not (0 <= x <= 640 and 0 <= y <= 480) or (x == 0 and y == 0): continue
        try: name = g.p.cstr(struct.unpack_from("<I", h, 0x34)[0], 40)
        except OSError: name = "?"
        w, hh = struct.unpack_from("<2f", h, 0x20)
        flags = struct.unpack_from("<I", h, 0x3c)[0]
        parent = struct.unpack_from("<I", h, 0x44)[0]
        rows.append((vt - dlc, name, x, y, w, hh, flags, p, parent))
    for r in sorted(rows, key=lambda r: (r[0], r[3], r[2])):
        print("vt %06x %-28s pos %6.1f %6.1f  sz %7.2f %7.2f  flags %08x  obj %08x parent %08x" % r)
    print(len(rows), "objects")
finally:
    g.close()
