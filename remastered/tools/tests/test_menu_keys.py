"""Automated headless test: menus by keyboard (feature menu_keys, scripts\\c47menu.asi).

Real menu route with c47menu loaded:
  1. main menu: Right x3 lands the pointer on Options (~497, 409); Enter opens OptionsScreen
  3. Options: Down x2 + Enter = Graphics, Right = Shadows knob, Left x2 drags it, Ok -> ShadowDetail changes
  2. new game: level list: Down x3 = Training, C1_1, C1_2 (rows 18 px apart); Enter selects, Enter again starts it
     -> C1_2's laptop is pushed
`--stock`: without the plugin (expected to FAIL: arrows do nothing). `--wide`: with the widescreen fix at 1280x720
(the player's setup): Options opens, a Graphics slider drags, the level list starts C1_2's laptop.
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # menu input: under the full parallel suite cursor moves get lost (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "MenuKeys", "0")]   # lib.rs:395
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

def wide_plugins():
    """The widescreen fix (h1w.asi + h47.ini, private copy) for --wide runs: like the player's install."""
    import shutil, uuid
    d = os.path.join(headless.RUNS, "menuwide_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    for n in ("h1w.asi", "h47.ini"): shutil.copy2(os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts", n), d)
    return [os.path.join(d, "h1w.asi")]

def main():
    stock = "--stock" in sys.argv
    wide = "--wide" in sys.argv or os.environ.get("C47_WIDE") == "1"   # widescreen fix + 1280x720: functional checks only
    plugins = ([] if stock else [ASI])
    extra = {"res": "1280x720"} if wide else {}
    if wide: plugins = wide_plugins() + plugins
    ok = False
    # Options -> Ok writes the TEST install's Hitman.cfg (shared by every test); put it back after each game
    # (run_all's state guard caught the leak, 2026-12-21)
    cfg = os.path.join(headless.GAME, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins, **extra)
    try:
        g.capture_log()
        keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4"); g.take_log()
        keys(g, "arrowright,arrowright,arrowright"); at = pointer(g)
        keys(g, "enter,w1.5"); opt = any("OptionsScreen" in s for s in scenes(g))
        print("main menu: pointer after Right x3 %s, Enter opened Options %s" % (at, opt))
        if wide:
            # Graphics: Right picks a slider knob (Resolution here: the pointer starts elsewhere than stock), Left x2
            # must drag it (the pointer moves left with the knob); nothing is applied (no Ok)
            keys(g, "arrowdown,arrowdown,enter,w1,arrowright"); k0 = pointer(g)
            keys(g, "arrowleft,w0.6,arrowleft,w0.6"); k1 = pointer(g)
            slid = bool(k0 and k1 and k0[0] - k1[0] > 40)
            print("graphics: knob %s dragged to %s" % (k0, k1))
            raise StopIteration
        # 3. Options: Down x2 = Graphics, Enter; Right = the Shadows knob; Left x2 drags it; Ok -> ini changed
        before = [l for l in open(g.ini, encoding="latin-1").read().splitlines() if l.startswith("ShadowDetail")]
        keys(g, "arrowdown,arrowdown,enter,w1,arrowright,arrowleft,w0.6,arrowleft,w0.6")
        g.menu_click(567, 387); g.advance(2)
        after = [l for l in open(g.ini, encoding="latin-1").read().splitlines() if l.startswith("ShadowDetail")]
        slid = before != after
        print("graphics: Shadows by arrows %s -> %s" % (before, after))
    except StopIteration:
        pass
    finally:
        g.close(); open(cfg, "wb").write(cfg_keep)
    if wide: plugins = wide_plugins() + [ASI]
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins, **extra)
    try:
        g.capture_log()
        keys(g, g.MENU_TO_LEVEL_LIST); g.take_log()
        keys(g, "arrowdown,arrowdown,arrowdown"); row = pointer(g)
        keys(g, "enter,w1,enter,w10"); pushed = scenes(g)
        laptop = any("C1_2_Laptop" in s for s in pushed)
        print("level list: pointer after Down x3 %s, Enter Enter -> %s" % (row, pushed[-1:] if pushed else []))
    finally:
        g.close(); open(cfg, "wb").write(cfg_keep)
    if wide: ok = opt and laptop
    else:
        ok = (at is not None and abs(at[0] - 497) < 4 and abs(at[1] - 409) < 4 and opt and slid
              and row is not None and abs(row[1] - 225) < 4 and laptop)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
