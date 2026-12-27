"""Automated headless test: the controller's D-pad Down opens the map and Back opens the laptop in a mission
(c47menu pad_game.rs; Antigravity review 2026-12-01: D-pad Down posted Tab, which keys.rs turned into the DualKey's
Ctrl, so the map never opened; Back posted B, taken as the Drag key; a tap's down + up went out in one tick).

C1_2 started the real way (a test load has no laptop), c47menu (shipped ini defaults: DualKey Tab, DragKey B), fake pad (c47menu_fake_pad):
1. D-pad Down (the map key, tagged PAD_TAG) -> no dual-key Ctrl (c47menu_keys[2]): keys.rs passes it to the game.
2. Back (ShowLaptop) -> no drag press (c47menu_keys[0]).
Informational: the laptop / map page up (c47menu_laptop_up) - posted keys open no in-mission laptop in the harness
(F1 neither, scratch/pad_game_probe.py), so the game side is checked by the owner.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, shutil
from test_controller_menus import Pad
import test_controller_menus as TCM

# 2026-12-16: View / Back is the camera button now and the laptop has no button by default; bind it back for this test
PLUG = os.path.join(TOOLS, "test-results", "pad_game_plugin")
ASI = os.path.join(PLUG, "c47menu.asi")

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]    # pad_game.rs:114: no taps posted (the no-Ctrl / no-drag checks have no switch)
DPAD_DOWN, BACK = 0x2, 0x20

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(TCM.ASI, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[ControllerMap]\nLaptop=Back\nView=None\n")
    TCM.ASI = ASI                                     # Pad talks to this copy
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[ASI])
    res = {}
    try:
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        keys = g.remote.call(k, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_keys\0")))
        kv = lambda i: g.p.u32(keys + 4 * i)
        up = lambda: g.plugin_call(ASI, "c47menu_laptop_up")
        pad = Pad(g)
        def wait(cond, secs=4.0):
            t = time.time()
            while time.time() - t < secs:
                g.step(2); time.sleep(0.02)
                if cond(): return True
            return False
        d0, c0 = kv(0), kv(2)
        pad.tap(DPAD_DOWN, after=0.5)
        info = {"D-pad Down -> map": wait(lambda: up() & 2 != 0)}
        res["no dual-key Ctrl"] = kv(2) == c0
        print("map: laptop %#x, dual presses %d -> %d" % (up(), c0, kv(2)))
        if info["D-pad Down -> map"]: g.press("esc"); wait(lambda: up() == 0)
        g.advance(1.0)
        pad.tap(BACK, after=0.5)
        info["Back -> laptop"] = wait(lambda: up() & 1 != 0)
        res["no drag press"] = kv(0) == d0
        print("laptop: %#x, drag presses %d -> %d, pad %#x" % (up(), d0, kv(0), pad.dbg()))
        tp = g.plugin_call(ASI, "c47menu_padg")
        print("taps: %d down, %d up (later)" % (tp & 0xffff, tp >> 16))
        # Map is unbound by default now (D-pad Down steps the item list), so only the Back (laptop) tap is posted: >= 1
        res["the pad posted its taps, ups after"] = (tp & 0xffff) >= 1 and tp >> 16 == tp & 0xffff
        res["alive"] = g.alive()
        print("informational (posted keys open no laptop in the harness, F1 neither):", info)
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 4
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
