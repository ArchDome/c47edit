"""Automated headless test: the menu pointer starts on the likely button (owner, playtest 030; c47menu mouse_start.rs,
[Menu] PointerStart=1 default on). Only the game's own cursor moves (the harness stubs SetCursorPos anyway).

Boot -> intros skipped (Esc) -> main menu:
  1. the game's pointer (MousePointer +8/+0xc, layout units) lies inside the "Start game" button (ZBUTTON id 3 in
     StateIntro) and c47menu_pointer_start counts one placement on it;
  2. Enter -> the profile box (StateLoadGame): the pointer lies inside its "Ok" button;
  3. Enter -> the level list: the pointer is given its old place back (it was not moved), so arrow-key flows start
     where they always did.
Screens: test-results/pointer_start_menu.png, pointer_start_profile.png.  `--stock` = no plugin (expected FAIL).
exit 0 = pass
"""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PointerStart", "0")]   # tests/mutate.py (lib.rs MS_ON; audit batch 9)
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "pointer_start_plugin")
PREF = 0x0fcc0000
VT_BUTTON, VT_CHAROBJ, VT_WINDOWS, VT_STATEWIN = 0x0feb8be8, 0x0feb4b48, 0x0feb86e8, 0x0feb41c8

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nPointerStart=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[] if stock else [asi])
    res = {}
    try:
        p = g.p
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda x: x - dlc + PREF
        def name(o):
            try: return p.read(p.u32(o + 0x34), 24).split(b"\0")[0]
            except OSError: return b""
        def objs():
            return [v for v in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4))
                    if v and v != 0xffffffff]
        def vt(o):
            try: return R(p.u32(o))
            except OSError: return 0
        def shown(o): return bool(p.u32(o + 0x3c) & 0x100000)
        def absbox(o):
            x, y = struct.unpack("<2f", p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", p.read(o + 0x20, 8))
            q = p.u32(o + 0x44)
            while q and vt(q) != VT_WINDOWS:
                qx, qy = struct.unpack("<2f", p.read(q + 8, 8)); x += qx; y += qy; q = p.u32(q + 0x44)
            return (x, y, x + 2 * hx, y + 2 * hy)
        def inside(o, win):
            for _ in range(12):
                o = p.u32(o + 0x44)
                if not o: return False
                if o == win: return True
            return False
        def pointer():
            for o in objs():
                if vt(o) == 0x0feb3ce0 and name(o).startswith(b"MousePointer") and shown(o):
                    return struct.unpack("<2f", p.read(o + 8, 8))
            return None
        def window(nm):
            return next((o for o in objs() if vt(o) == VT_STATEWIN and name(o) == nm and shown(o)), 0)
        def label(b):
            for o in objs():
                if vt(o) == VT_CHAROBJ and p.u32(o + 0x44) == b:
                    try: return p.read(p.u32(o + 0x10b), 16).split(b"\0")[0]
                    except OSError: pass
            return b""
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        g.advance(1.0)
        intro = window(b"StateIntro")
        start = next((o for o in objs() if vt(o) == VT_BUTTON and p.u32(o + 0x44) == intro and p.u32(o + 0xb4) == 3), 0)
        pt = pointer(); box = absbox(start) if start else None
        cnt = 0 if stock else g.plugin_call(asi, "c47menu_pointer_start")
        g.shot(os.path.join(OUT, "pointer_start_menu.png"))
        print("main menu: StateIntro %#x Start game %#x box %s pointer %s placements %#x" % (intro, start, box, pt, cnt))
        within = lambda pt, b: pt is not None and b is not None and b[0] <= pt[0] <= b[2] and b[1] <= pt[1] <= b[3]
        res["pointer on Start game"] = within(pt, box) and (cnt & 0xff) >= 1
        g.press("enter"); g.advance(1.0)
        placed = lambda sh: 0 if stock else (g.plugin_call(asi, "c47menu_pointer_start") >> sh) & 0xff
        for _ in range(20):                                  # the worker places it (150 ms ticks, wall clock)
            if placed(8): break
            g.advance(0.25)
        g.advance(0.5)
        load = window(b"StateLoadGame")
        btns = [o for o in objs() if vt(o) == VT_BUTTON and shown(o) and load and inside(o, load)]
        labs = [(label(b), b) for b in btns]
        okb = next((b for l, b in labs if l.lower() == b"ok"), 0)
        pt = pointer(); box = absbox(okb) if okb else None
        cnt = 0 if stock else g.plugin_call(asi, "c47menu_pointer_start")
        g.shot(os.path.join(OUT, "pointer_start_profile.png"))
        print("profile box: StateLoadGame %#x buttons %r Ok box %s pointer %s placements %#x" % (
            load, [l for l, _ in labs], box, pt, cnt))
        res["pointer on Ok in the profile box"] = within(pt, box) and (cnt >> 8 & 0xff) >= 1
        g.press("enter"); g.advance(2.0)                    # Ok -> the level list: the old place back (keyboard flow)
        for _ in range(20):
            if placed(24): break
            g.advance(0.25)
        g.advance(0.5)
        cnt = 0 if stock else g.plugin_call(asi, "c47menu_pointer_start"); pl = pointer()
        print("level list: pointer %s placements %#x" % (pl, cnt))
        res["level list: pointer given back"] = (cnt >> 24 & 0xff) >= 1 and not within(pl, box)
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
