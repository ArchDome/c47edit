"""Automated headless test: the laptop map with a controller (owner, playtest 021: "right stick pans, triggers zoom,
with clear glyphs next to those buttons on the laptop"; c47menu laptop.rs map_pad / map_pad_draw).

Menu route to C1_4's briefing laptop (as test_map_zoom), c47menu with [Controller] Enabled=1 and a fake pad (c47menu_fake_pad / _fake_pad2), Enter x3 ->
the map page (StateLocation: camera distance double at +0xa3, the page's key bits at +0x9e):
  1. RT held 1 s   -> the distance shrinks (zoom in); LT held 1 s -> it grows again;
  2. (zoomed in) right stick right 1 s -> the picture moves, the distance stays; the pad's bits are Right (8) meanwhile;
  3. everything released -> none of the pad's bits are left set;
  4. the labels next to the hand / magnifier were drawn (c47menu_map_pad_drawn), screenshot labels.png;
  5. (playtest 022) the RT zoom is about the viewport centre (c47menu_map_anchor = 369, 273.5 of the centred 640x480
     page), screens labels.png -> zoomed_in.png; the LEFT stick pans too (bits Right, picture moves).
`--stock` = no fake pad (expected FAIL: nothing moves).   exit 0 = pass
"""
import os, sys, shutil, struct
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_map_zoom import find_location, zoom

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Controller", "Enabled", "0"), ("ini", "c47menu", "Menu", "LaptopKeys", "0")]   # input.rs:190 pad_init / lib.rs:377
OUT = os.path.join(TOOLS, "test-results", "map_pad")
PLUG = os.path.join(OUT, "plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")


def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(SRC, asi)
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Controller]\nEnabled=1\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        def pad(rx=0, ry=0, lt=0, rt=0, lx=0):
            if stock: return
            g.plugin_call(asi, "c47menu_fake_pad", (0, lx, 0)); g.plugin_call(asi, "c47menu_fake_pad2", (rx, ry, lt, rt))
        def shot(tag):
            p = os.path.join(OUT, tag + ".png"); g.shot(p)
            return np.asarray(Image.open(p).convert("L"), dtype=np.int16)
        g.menu_start_level("C1_4"); g.advance(3)
        for _ in range(3): g.press("enter"); g.advance(3)
        pad()
        p = find_location(g); assert p is not None, "map page not up"
        g.advance(1.0)
        print("paddbg 0x%x laptop_up %d state 0x%x" % (g.plugin_call(asi, "c47menu_paddbg"), g.plugin_call(asi, "c47menu_laptop_up"), g.plugin_call(asi, "c47menu_state") & 0xffffffff))
        z0 = zoom(g, p); a0 = shot("labels")
        pad(rt=255); g.advance(1.0); z_in = zoom(g, p); pad(); g.advance(0.3)
        anc = 0 if stock else g.plugin_call(asi, "c47menu_map_anchor"); shot("zoomed_in")
        cx, cy = (a0.shape[1] - 640) // 2 + 369, (a0.shape[0] - 480) // 2 + 273
        print("RT zoom anchor (%d, %d), viewport centre (%d, %d)" % (anc >> 16, anc & 0xffff, cx, cy))
        res["zoom about centre"] = abs((anc >> 16) - cx) <= 1 and abs((anc & 0xffff) - cy) <= 1
        b0 = shot("before_pan"); zb = zoom(g, p)
        pad(rx=30000); g.advance(0.5); bits = 0 if stock else g.plugin_call(asi, "c47menu_map_pad"); g.advance(0.5)
        b1 = shot("after_pan"); za = zoom(g, p)
        d = float(np.abs(b1 - b0).mean())
        print("right stick right 1 s: pad bits 0x%x, picture change %.2f, zoom %.0f -> %.0f" % (bits & 0xff, d, zb, za))
        res["right stick pans"] = bits & 0xff == 8 and d > 1.0 and abs(za - zb) < 1.0
        pad(); g.advance(0.3); c0 = shot("before_lpan")
        pad(lx=30000); g.advance(0.5); lbits = 0 if stock else g.plugin_call(asi, "c47menu_map_pad"); g.advance(0.5)
        c1 = shot("after_lpan"); dl = float(np.abs(c1 - c0).mean())
        print("left stick right 1 s: pad bits 0x%x, picture change %.2f" % (lbits & 0xff, dl))
        res["left stick pans"] = lbits & 0xff == 8 and dl > 1.0
        pad(lt=255); g.advance(1.0); z_out = zoom(g, p)
        print("zoom: start %.0f, RT 1 s %.0f, LT 1 s %.0f" % (z0, z_in, z_out))
        res["triggers zoom"] = z_in < z0 * 0.9 and z_out > z_in * 1.1
        pad(); g.advance(0.5)
        left = 0 if stock else g.plugin_call(asi, "c47menu_map_pad")
        print("released: pad bits 0x%x, map key byte 0x%x" % (left & 0xff, left >> 8 & 0xff))
        res["released clean"] = (left & 0xff) == 0 and (left >> 8 & 0x3f) == 0
        drawn = 0 if stock else g.plugin_call(asi, "c47menu_map_pad_drawn")
        print("label frames drawn: %d" % drawn)
        res["labels drawn"] = drawn > 0
        res["alive"] = g.alive()
    finally:
        try: g.close()
        except Exception: pass
    for k, v in res.items(): print("%-18s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
