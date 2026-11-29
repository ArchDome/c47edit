"""Automated headless test: menus by keyboard (feature menu_keys, scripts\\c47menu.asi).

Real menu route with c47menu loaded:
  1. main menu: Right x3 lands the pointer on Options (~497, 409); Enter opens OptionsScreen
  3. Options: Down x2 + Enter = Graphics, Right = Shadows knob, Left x2 drags it, Ok -> ShadowDetail changes
  2. new game: level list: Down x3 = Training, C1_1, C1_2 (rows 18 px apart); Enter selects, Enter again starts it
     -> C1_2's laptop is pushed
`--stock`: without the plugin (expected to FAIL: arrows do nothing).
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # menu input: under the full parallel suite cursor moves get lost (see HEADLESS.md)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def pointer(g):
    vt = g.p.modules()["hitmandlc.dlc"] + 0x1f3ce0
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000 and g.p.cstr(g.p.u32(p + 0x34), 16).startswith("MousePointer"):
                return struct.unpack("<2f", g.p.read(p + 8, 8))
        except OSError: pass
    return None

def keys(g, seq):
    for s in seq.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        elif s in ("arrowleft", "arrowright"):
            # a slider drag is timed in wall-clock ms by the plugin (press ~50 ms after the key, move, release after
            # the key-up): lockstep frames can outrun that, so let real time pass while frames run
            g.press(s)
            for _ in range(12): g.advance(0.05); time.sleep(0.03)
        else: g.press(s); g.advance(0.4)

def scenes(g): return [l.split(")", 1)[-1].strip() for l in g.take_log() if "Scene" in l]

def main():
    stock = "--stock" in sys.argv
    plugins = [] if stock else [ASI]
    ok = False
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        g.capture_log()
        keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4"); g.take_log()
        keys(g, "arrowright,arrowright,arrowright"); at = pointer(g)
        keys(g, "enter,w1.5"); opt = any("OptionsScreen" in s for s in scenes(g))
        print("main menu: pointer after Right x3 %s, Enter opened Options %s" % (at, opt))
        # 3. Options: Down x2 = Graphics, Enter; Right = the Shadows knob; Left x2 drags it; Ok -> ini changed
        before = [l for l in open(g.ini, encoding="latin-1").read().splitlines() if l.startswith("ShadowDetail")]
        keys(g, "arrowdown,arrowdown,enter,w1,arrowright,arrowleft,w0.6,arrowleft,w0.6")
        g.menu_click(567, 387); g.advance(2)
        after = [l for l in open(g.ini, encoding="latin-1").read().splitlines() if l.startswith("ShadowDetail")]
        slid = before != after
        print("graphics: Shadows by arrows %s -> %s" % (before, after))
    finally:
        g.close()
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        g.capture_log()
        keys(g, g.MENU_TO_LEVEL_LIST); g.take_log()
        keys(g, "arrowdown,arrowdown,arrowdown"); row = pointer(g)
        keys(g, "enter,w1,enter,w10"); pushed = scenes(g)
        laptop = any("C1_2_Laptop" in s for s in pushed)
        print("level list: pointer after Down x3 %s, Enter Enter -> %s" % (row, pushed[-1:] if pushed else []))
    finally:
        g.close()
    ok = (at is not None and abs(at[0] - 497) < 4 and abs(at[1] - 409) < 4 and opt and slid
          and row is not None and abs(row[1] - 225) < 4 and laptop)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
