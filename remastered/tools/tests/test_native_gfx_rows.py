"""Automated headless test: Options > Graphics "HUD size", "HUD", "Centre dot" and "Post FX & camera" are native game
menu rows (ZBUTTONs, c47menu native_rows.rs + fov.rs' page hooks), no longer drawn by the OpenGL overlay.

Main menu -> Options -> Graphics (a private c47menu.ini, c47hud for the HUD size):
- four ZBUTTON rows (vtable 0xfeb8be8) in StateDisplay with their labels and values (HUD "Shown", Centre dot "On"),
  shown, at the overlay's places (x 30, y 291 .. 366); the overlay lists no rows for this screen;
- clicks (the game's own pointer): HUD -> Hidden (the F4 state; mod settings bit 1), Centre dot -> Off (CenterDot=0),
  HUD size -> its next value, Post FX & camera -> the Post FX page opens;
- the arrows: Right on the HUD row steps it back to Shown.
Screenshot: tools/test-results/native_gfx_rows.png.   exit 0 = pass
"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]   # op_init (lib.rs:699): weak - nr_gfx_build itself has no ini switch
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "native_gfx_rows_plugin")
PREF = 0x0fcc0000
LABELS = [b"HUD size", b"HUD", b"Centre dot", b"Post FX & camera"]

def main():
    os.makedirs(PLUG, exist_ok=True)
    for n in ("c47menu.asi", "c47hud.asi"): shutil.copy2(os.path.join(G.PLUGINS, n), os.path.join(PLUG, n))
    ini = os.path.join(PLUG, "c47menu.ini")
    open(ini, "w").write("[HUD]\nCenterDot=1\n")
    open(os.path.join(PLUG, "c47hud.ini"), "w").write("[HUD]\nScale=auto\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[asi, os.path.join(PLUG, "c47hud.asi")])
    res = {}
    try:
        p = g.p
        def opt(): return g.plugin_call(asi, "c47menu_options")
        def mods(): return g.plugin_call(asi, "c47menu_mod_settings")
        def name(o):
            try: return p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            except OSError: return b""
        def txt(o): return p.read(p.u32(o + 0x10b), 24).split(b"\0")[0] if o else b""
        def rows():
            buf = g.remote.alloc(b"\0" * 32)
            n = g.plugin_call(asi, "c47menu_native_gfx", (buf,))
            v = struct.unpack("<8I", p.read(buf, 32))
            return n, v[:4], v[4:]
        G.boot(g)
        for _ in range(3):
            g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*G.GRAPHICS); g.advance(1.5)
            if G.wait_opt(opt, 2): break
            g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
        res["graphics up"] = opt() & 0xf == 2
        g.shot(os.path.join(OUT, "native_gfx_rows.png"))
        n, btns, vals = rows()
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda v: v - dlc + PREF
        info = []
        for b, v in zip(btns, vals):
            if not b: info.append(None); continue
            lab = [txt(o) for o in [int(q) for q in []]]
            x, y = struct.unpack("<2f", p.read(b + 8, 8))
            info.append((R(p.u32(b)), name(p.u32(b + 0x44)), bool(p.u32(b + 0x3c) & 0x100000), round(x), round(y), txt(v)))
        print("rows made %d: %s" % (n & 0xff, info))
        orb = g.remote.alloc(b"\0" * 800); ovf = g.remote.alloc(b"\0" * 8)
        overlay_rows = g.plugin_call(asi, "c47menu_op_rows", (orb, 40, ovf))
        print("overlay rows on the Graphics screen: %d" % overlay_rows)
        res["four native rows"] = all(i and i[0] == 0x0feb8be8 and i[1] == b"StateDisplay" and i[2] for i in info) \
            and [i[4] for i in info] == [291, 316, 341, 366] and info[1][5] == b"Shown" and info[2][5] == b"On"
        res["no overlay rows"] = overlay_rows == 0
        def click(i):
            b = btns[i]; x, y = struct.unpack("<2f", p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", p.read(b + 0x20, 8))
            g.menu_click(x + hx, y + hy); g.advance(0.6)
        size0 = txt(vals[0])
        click(1); hud = (txt(vals[1]), (mods() >> 1) & 1)
        click(2); dot = (txt(vals[2]), (mods() >> 2) & 1, "CenterDot=0" in open(ini).read())
        click(0); size1 = txt(vals[0])
        print("HUD -> %r (hidden bit %d); Centre dot -> %r (bit %d, ini %s); HUD size %r -> %r" % (hud + dot + (size0, size1)))
        res["HUD click -> Hidden"] = hud == (b"Hidden", 1)
        res["dot click -> Off, saved"] = dot == (b"Off", 0, True)
        res["HUD size click -> next"] = size1 != size0 and size1 != b""
        # Right on the HUD row (pointer on it): back to Shown
        b = btns[1]; x, y = struct.unpack("<2f", p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", p.read(b + 0x20, 8))
        g.menu_point(x + hx, y + hy); g.advance(0.3)
        g.press("arrowright"); g.advance(0.5)
        res["Right on HUD -> Shown"] = txt(vals[1]) == b"Shown" and (mods() >> 1) & 1 == 0
        click(3)
        res["Post FX row opens its page"] = g.plugin_call(asi, "c47menu_page") & 0xf == 1
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
