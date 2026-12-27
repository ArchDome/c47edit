"""Automated headless test: laptop Backspace / Esc press the REAL on-screen buttons (c47menu.asi, LaptopKeys).

The stock back key calls the state's back function silently; the on-screen buttons (StateBackgroundBase/ButtonBack,
StateMain/ButtonPower) play their click sounds. Real menu route to the C1_2 briefing laptop:
  1. Enter, Enter (Target page), Backspace -> the menu cursor now sits on ButtonBack, the Mission page is back,
     and the plugin counts one finished back-button click
  2. Esc -> one finished power-button click and the laptop closes ("Pop Scene"), 47 in the mission
`--stock`: same without the plugin (expected to FAIL).
"""
import os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from PIL import Image

RUN_ALONE = True      # menu clicks: under the full parallel suite cursor moves get lost (see HEADLESS.md)
MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]   # tests/mutate.py: lib.rs:377 (no_plugin would crash in plugin_call; batch 6 notes)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results", "laptop_buttons")
VT_POINTER, VT_BUTTON = 0x0feb3ce0, 0x0feb8be8


def shown(g, name, vt):
    """(object, x, y) of the shown object named `name`... (the pointer is MousePointer_<n>) with vtable `vt`; x, y = its centre in layout units (pointer: its
    own position, like c47menu's pointer())."""
    dlc = g.p.modules()["hitmandlc.dlc"]; vt = dlc + (vt - 0x0fcc0000)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p) != vt or not g.p.u32(p + 0x3c) & 0x100000 or not g.p.cstr(g.p.u32(p + 0x34), 32).startswith(name): continue
            x, y = struct.unpack("<2f", g.p.read(p + 8, 8))
            if name == "MousePointer": return p, x, y
            hx, hy = struct.unpack("<2f", g.p.read(p + 0x20, 8)); cur = p
            for _ in range(24):                           # parents up to the ZWindows root (vtable 0x0feb86e8)
                par = g.p.u32(cur + 0x44)
                if not par or g.p.u32(par) == dlc + (0x0feb86e8 - 0x0fcc0000): break
                px, py = struct.unpack("<2f", g.p.read(par + 8, 8)); x += px; y += py; cur = par
            return p, x + hx, y + hy
        except OSError:
            pass
    return None


def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[] if stock else [ASI])
    ok = False
    clicks = lambda: 0 if stock else g.plugin_call(ASI, "c47menu_lap") & 0xffffffff
    try:
        g.capture_log()
        g.menu_start_level("C1_2"); g.advance(3); g.take_log()
        if not stock: g.plugin_call(ASI, "c47menu_laptop_space", (3,))   # LaptopSpace off: this tests Esc = power on the briefing
        def shot(tag):
            p = os.path.join(OUT, "test_%s.png" % tag); g.shot(p)
            return np.asarray(Image.open(p).convert("L"), dtype=np.int16)
        g.press("enter"); g.advance(3); p1 = shot("page1")
        g.press("enter"); g.advance(3); p2 = shot("page2")
        back = shown(g, "ButtonBack", VT_BUTTON)
        g.press("backspace"); g.advance(3); s = shot("backspace")
        d1, d2 = float(np.abs(s - p1).mean()), float(np.abs(s - p2).mean())   # (the cursor moved: d1 is not 0)
        ptr = shown(g, "MousePointer", VT_POINTER)
        c1 = clicks()
        on_back = bool(back and ptr and abs(ptr[1] - back[1]) < 4 and abs(ptr[2] - back[2]) < 4)
        g.press("esc"); g.advance(6)
        popped = any("Pop Scene" in l for l in g.take_log())
        c2 = clicks()
        try: hero = [round(v) for v in g.hero_pos()]
        except Exception: hero = None
        print("ButtonBack at %s, cursor after Backspace at %s (on it: %s), diff to page 1 %.1f, to page 2 %.1f, clicks %#x"
              % (back and tuple(round(v) for v in back[1:]), ptr and tuple(round(v) for v in ptr[1:]), on_back, d1, d2, c1))
        print("Esc: power clicks %d, laptop closed %s, 47 at %s" % (c2 >> 16, popped, hero))
        ok = (on_back and d1 < 2.5 and (d2 > d1 + 2.0 or (d2 > 3 * d1 and d2 > 1.0)) and c1 & 0xffff == 1 and c2 >> 16 == 1 and popped
              and hero is not None and hero != [0, 0, 0] and g.alive())
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
