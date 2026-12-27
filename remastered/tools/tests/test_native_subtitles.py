"""Automated headless test: Options > Sound "Subtitles" is a native game menu object (owner 2026-12-06; c47menu
native_rows.rs), no longer the OpenGL overlay row.

Main menu -> Options -> Sound (a private c47menu.ini with Subtitles=1):
- the plugin made one ZBUTTON (vtable 0xfeb8be8) "RRSubtitles" in the StateSound window (left column, under Music quality), shown, with a "Subtitles"
  label and the value "On"; options.rs draws no overlay row there (its row list for the Sound screen is empty);
- inside the page, over no stock object of that page (nor the Labels group: clicks there never reach a button); drawn;
- a click (the game's own pointer and hit test) -> "Off", Subtitles=0 in the ini and the plugin's setting; again -> On;
- Sound again after Esc: the same row (no second one), value still right.
Screenshot: tools/test-results/native_subtitles.png.   `--stock` = without the plugin (expected FAIL).   exit 0 = pass
"""
import os, sys, struct, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import gfx_common as G

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "OptionsRows", "0")]   # op_init: weak - nr_init itself has no ini switch
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "native_subtitles_plugin")
SOUND = (191, 168)
PREF = 0x0fcc0000

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.path.join(G.PLUGINS, "c47menu.asi"), os.path.join(PLUG, "c47menu.asi"))
    ini = os.path.join(PLUG, "c47menu.ini")
    open(ini, "w").write("[Menu]\nSubtitles=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True,
                      plugins=[] if stock else [asi])
    res = {}
    try:
        p = g.p
        def opt(): return g.plugin_call(asi, "c47menu_options")
        def state():
            buf = g.remote.alloc(b"\0" * 12)
            on = g.plugin_call(asi, "c47menu_native_subs", (buf,))
            return (on,) + struct.unpack("<3I", p.read(buf, 12))
        def name(o):
            try: return p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            except OSError: return b""
        def objs():
            return [v for v in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
                    if v and v != 0xffffffff]
        def txt(o): return p.read(p.u32(o + 0x10b), 16).split(b"\0")[0]
        def sound():
            for _ in range(3):
                g.menu_click(*G.OPTIONS); g.advance(1.5); g.menu_click(*SOUND); g.advance(1.5)
                if G.wait_opt(opt, 1): return True
                g.press("esc"); g.advance(1.0); g.press("esc"); g.advance(1.0)
            return False
        G.boot(g)
        if stock: raise SystemExit("stock run: no plugin - FAIL")
        res["sound up"] = sound()
        if not res["sound up"]: raise SystemExit("the Sound page never came up (no options page): FAIL")   # not a read of a stale row
        img = g.shot(os.path.join(OUT, "native_subtitles.png"))
        on, dbg, b, v = state()
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda x: x - dlc + PREF
        print("native subs: hooked %d activations %d rows %d clicks %d button %#x value %#x" % (on, dbg & 0xff, dbg >> 8 & 0xff, dbg >> 16, b, v))
        if not b: raise SystemExit("no row")
        grp = p.u32(b + 0x44)                                           # Labels / CheckButtons (the hit test needs it)
        win = grp
        while win and name(win) != b"StateSound": win = p.u32(win + 0x44)
        # absolute page coordinates: the parents' offsets summed up to the page window
        def absbox(o):
            ox, oy = struct.unpack("<2f", p.read(o + 8, 8)); ohx, ohy = struct.unpack("<2f", p.read(o + 0x20, 8))
            q = p.u32(o + 0x44)
            while q and q != win:
                qx, qy = struct.unpack("<2f", p.read(q + 8, 8)); ox += qx; oy += qy; q = p.u32(q + 0x44)
            return (ox, oy, ox + 2 * ohx, oy + 2 * ohy) if q == win else None
        x, y, x2, y2 = absbox(b); hx, hy = (x2 - x) / 2, (y2 - y) / 2
        label = [o for o in objs() if R(p.u32(o)) == 0x0feb4b48 and p.u32(o + 0x44) == b and o != v]
        print("button %r vt %#x id %#x in %r flags %#x box (%.0f,%.0f)-(%.0f,%.0f) label %r value %r" % (
            name(b), R(p.u32(b)), p.u32(b + 0xb4), name(grp), p.u32(b + 0x3c), x, y, x + 2 * hx, y + 2 * hy,
            [txt(o) for o in label], txt(v)))
        res["one native row, On"] = (dbg >> 8 & 0xff) == 1 and R(p.u32(b)) == 0x0feb8be8 and name(grp) == b"StateSound" \
            and bool(win) and bool(p.u32(b + 0x3c) & 0x100000) and [txt(o) for o in label] == [b"Subtitles"] and txt(v) == b"On"
        # no overlay row on the Sound screen: the overlay's hover / row list stays empty with the pointer on our row
        g.menu_point(x + hx, y + hy); g.advance(0.3)
        res["no overlay row"] = (opt() >> 4) & 0xff == 0
        # playtest 030: hover = a darker grey (it was blue), and after the pointer leaves the original grey (it was red)
        def text_rgb(im, o):
            bb = absbox(o)
            (X0, Y0), (X1, Y1) = g.menu_px(bb[0], bb[1], im.size), g.menu_px(bb[2], bb[3], im.size)
            c = np.asarray(im.convert("RGB"), dtype=float)[Y0:Y1 + 1, X0:X1 + 1].reshape(-1, 3)
            c = c[(c[:, 0] - c[:, 1]) < 40]                               # not the page's red blood splats
            lum = c.sum(1); ink = c[lum <= np.percentile(lum, 8)]          # the text: the darkest pixels (white page)
            return tuple(int(t) for t in ink.mean(0))
        lab = label[0] if label else v
        col = lambda: "%#08x/%d" % (p.u32(lab + 0xb7), p.u32(b + 0xbc))   # label colour, button state
        c_before = col()
        before = text_rgb(img, lab)
        c_hover = col()
        hover = text_rgb(g.shot(os.path.join(OUT, "native_subtitles_hover.png")), lab)
        g.menu_point(600, 470); g.advance(0.5)
        c_after = col()
        after = text_rgb(g.shot(os.path.join(OUT, "native_subtitles_left.png")), lab)
        grey = lambda c: max(c) - min(c) <= 40
        print("label colour (darkest 8%% pixels) before %r, hover %r, after leaving %r" % (before, hover, after))
        print("label +0xb7 / button state +0xbc: before %s, hover %s, after %s" % (c_before, c_hover, c_after))
        # the engine recolours the row's texts per state from the button's RGB sets (HitmanDlc 0x0fd467c0: +0xd1 = 1,
        # state 1 -> +0xd2, hover 2/8 -> +0xde, pressed 4 -> +0xea, 0x10 -> +0xf6). On this page the engine's hover
        # test never reaches our button (state +0xbc stays 0, see above), so the sets are checked in memory.
        flag = p.read(b + 0xd1, 1)[0]; sets = [struct.unpack("<3f", p.read(b + 0xd2 + 12 * i, 12)) for i in range(4)]
        print("button colour sets: flag %d normal %r hover %r pressed %r 0x10 %r" % ((flag,) + tuple(tuple(round(c) for c in t) for t in sets)))
        near = lambda a, b: all(abs(x - y) <= 12 for x, y in zip(a, b))
        res["hover darker grey"] = flag == 1 and near(sets[0], before) and near(sets[3], before) and grey(sets[1]) \
            and sum(sets[1]) < sum(before) - 120 and sets[2] == sets[1]
        res["after leave original grey"] = grey(after) and abs(sum(after) - sum(before)) <= 45
        g.menu_point(x + hx, y + hy); g.advance(0.3)
        over = []
        for o in objs():
            try:
                if o in (b, v) or p.u32(o + 0x44) == b or not p.u32(o + 0x3c) & 0x100000: continue
                if R(p.u32(o)) not in (0x0feb8be8, 0x0feb4b48, 0x0febbab0, 0x0feb41c8, 0x0febb00c): continue
                bb = absbox(o)
                if not bb: continue
                if bb[0] < x + 2 * hx and x < bb[2] and bb[1] < y + 2 * hy and y < bb[3]: over.append((name(o), [round(c) for c in bb]))
            except OSError: pass
        a = np.asarray(img.convert("L"), dtype=int)
        (X0, Y0), (X1, Y1) = g.menu_px(x, y, img.size), g.menu_px(x + 2 * hx, y + 2 * hy, img.size)
        lit = int(((a[Y0:Y1, X0:X1] > 60) & (a[Y0:Y1, X0:X1] < 235)).sum())
        print("overlapping stock objects: %s; row pixels %d" % (over, lit))
        res["inside, no overlap"] = x >= 0 and x + 2 * hx <= 640 and y + 2 * hy <= 440 and not over
        res["drawn"] = lit > 150
        g.menu_click(x + hx, y + hy); g.advance(0.6)
        print("after the click: handler calls %d, our clicks %d, pointer %#x" % (state()[1] >> 24, state()[1] >> 16 & 0xff, g.plugin_call(asi, "c47menu_pointer")))
        off = txt(v); mods = g.plugin_call(asi, "c47menu_mod_settings") & 1; inis = open(ini).read()
        g.menu_click(x + hx, y + hy); g.advance(0.6)
        back = txt(v); mods2 = g.plugin_call(asi, "c47menu_mod_settings") & 1
        print("click: %r setting %d ini %r; again: %r setting %d" % (off, mods, [l for l in inis.split("\n") if "Subtitles" in l], back, mods2))
        res["click toggles, saved"] = off == b"Off" and mods == 0 and "Subtitles=0" in inis and back == b"On" and mods2 == 1
        g.press("esc"); g.advance(1.5); g.press("esc"); g.advance(1.5)
        res["sound again"] = sound()
        on, dbg2, b2, v2 = state()
        print("again: rows %d button %#x value %r" % (dbg2 >> 8 & 0xff, b2, txt(v2) if v2 else None))
        res["same row, value right"] = b2 != 0 and txt(v2) == b"On"
        res["alive"] = g.alive()
    except SystemExit as e:
        print(e)
    finally:
        g.close()
    for k, val in res.items(): print("%-26s %s" % (k, "ok" if val else "FAIL"))
    ok = bool(res) and all(res.values()) and len(res) >= 8
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
