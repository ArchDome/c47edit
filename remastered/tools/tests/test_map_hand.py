"""Automated headless test: the laptop map's pan hand is picked on every route (c47menu laptop.rs map_hand_*).

Owner, playtest 021: "zoom / pan don't work until Pan is selected" on the briefing laptop at level load AND on the
in-game map. test_map_zoom covers the menu route (main menu -> level -> briefing). This one loads C1_4's laptop scene
directly (the scene a level load / restart pushes) and checks the map tool mode ([StateLocation+0x46], 1 = hand):
  1. paging: Enter x3 -> the map page;
  2. the in-mission map key's route: sStateOverride = StateLocationBase (lappage.rs map_redirect), opened straight on
     the map page (c47menu_laptop_test_state + c47menu_laptop_test_go, as test_laptop_remember);
  3. (playtest 022: the log showed tool modes 190 / 100 / 255 on later openings, so the hand was never picked) a
     leftover garbage mode byte (190) on the map page -> the hand is picked anyway.
`--level C1_2` another laptop.  `--stock` = without c47menu (expected FAIL: mode 0).   exit 0 = pass
"""
import ctypes, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_map_zoom import find_location

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "LaptopKeys", "0")]   # lib.rs:377: no build_map_zoom -> no map_hand_tick
OUT = os.path.join(TOOLS, "test-results", "map_hand")
LAPTOPS = {"C1_4": "C1_HongKong/C1_4_Laptop.zip", "C1_2": "C1_HongKong/C1_2_Laptop.zip"}


def main():
    os.makedirs(OUT, exist_ok=True)
    stock = "--stock" in sys.argv
    level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_4"
    g = headless.Game(LAPTOPS[level], lock=True, plugins=[] if stock else [ASI])
    ok = False
    try:
        k32 = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        go = g.remote.call(k32, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_laptop_test_go\0")))
        def mode():
            p = find_location(g)
            return (None, 0) if p is None else (g.p.read(p + 0x46, 1)[0], g.plugin_call(ASI, "c47menu_map_hand"))
        g.advance(3)
        for _ in range(3): g.press("enter"); g.advance(2)       # Mission -> Target -> Location (map)
        g.advance(1.0); m1 = mode(); g.shot(os.path.join(OUT, "paged.png"))
        print("1. paged to the map: tool mode %s, hand state %s" % m1)
        g.press("enter"); g.advance(2)                           # off the map page
        g.plugin_call(ASI, "c47menu_laptop_test_state", (g.remote.alloc(b"StateLocationBase\0"),))
        g.game_thread_call(go, 1); g.advance(3.0)
        m2 = mode(); g.shot(os.path.join(OUT, "direct.png"))
        print("2. opened straight on the map (map key route): tool mode %s, hand state %s" % m2)
        p = find_location(g)
        if p is not None: g.p.write(p + 0x46, bytes([190]))
        g.advance(1.5); m3 = mode()
        print("3. garbage mode 190 written: tool mode %s, hand state %s" % m3)
        ok = m1[0] == 1 and m2[0] == 1 and m3[0] == 1 and g.alive()
    finally:
        try: g.close()
        except Exception: pass
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
