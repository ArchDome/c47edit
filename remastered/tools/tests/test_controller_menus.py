"""Automated headless test: menus by controller (c47menu [Controller], input actions - plugins/c47menu/src/input.rs).

The XInput source is fed through its own poll path by the test export c47menu_fake_pad(buttons, lx, ly) (XInput
button bits: D-pad up 0x1 / down 0x2 / left 0x4 / right 0x8, A 0x1000, B 0x2000; stick -32768..32767):
  1. main menu: D-pad Right x3 lands the pointer on Options (~497, 409, like the arrow keys); A opens OptionsScreen;
     B (the game's back key) pops it again (back to the main menu; up to 3 presses - the game now and then drops one
     that lands while the Options screen is still coming up)
  2. new game -> level list: left stick down x3 = Training, C1_1, C1_2 (rows 18 px apart); A selects, A again
     starts it -> C1_2's laptop is pushed
  3. a held D-pad auto-repeats (informational: count of actions sent while held ~0.75 s, wall clock)
`--stock`: without the plugin (expected to FAIL: no fake pad, nothing moves).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_menu_keys import pointer, keys, scenes

RUN_ALONE = True      # menu input, like test_menu_keys
MUTATE = [("ini", "c47menu", "Controller", "Enabled", "0"), ("no_plugin", "c47menu")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RIGHT, DOWN, A, B = 0x8, 0x2, 0x1000, 0x2000

class Pad:
    """Fake controller 0. The plugin's worker polls it every ~10 ms (wall clock) and posts actions to the game
    window, which lockstep frames then handle: hold the state for some real time while a few frames run."""
    def __init__(self, g):
        self.g = g; self.ok = ASI in g.plugin_handles
    def set(self, buttons=0, lx=0, ly=0):
        if not self.ok: return
        try: self.g.plugin_call(ASI, "c47menu_fake_pad", (buttons, lx & 0xffffffff, ly & 0xffffffff))
        except Exception as e: print("fake pad unavailable: %s" % e); self.ok = False
    def tap(self, buttons=0, lx=0, ly=0, after=0.4):
        n0 = self.dbg() >> 8 if self.ok else 0; self.set(buttons, lx, ly)
        # the plugin's worker polls the fake pad every ~10 ms but can stall for 100+ ms under load (crash catcher, scans),
        # which swallowed a ~90 ms press whole (flaky B in Options): hold until the worker has sent its action
        t0 = time.time()
        self.g.step(1); time.sleep(0.03)
        while self.ok and (buttons or lx or ly) and (self.dbg() >> 8) == n0 and time.time() - t0 < 2.0:
            self.g.step(1); time.sleep(0.03)
        if buttons or lx or ly: self.g.step(2)                    # the game takes the posted action; (a fixed 3 steps + sleeps outlived the
        self.set(0)                                               # 400 ms repeat delay on a slow PC: a 4th D-pad Right, pointer at 589 not 497)
        for _ in range(3): self.g.step(1); time.sleep(0.03)
        self.g.advance(after)
    def dbg(self):
        try: return self.g.plugin_call(ASI, "c47menu_paddbg")
        except Exception: return 0

def main():
    stock = "--stock" in sys.argv
    plugins = [] if stock else [ASI]
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    at = opt = None; rep = 0; back = False
    try:
        g.capture_log()
        keys(g, "w3,esc,w3,esc,w4,esc,w4,esc,w4"); g.take_log()
        pad = Pad(g)
        if stock: pad.ok = False
        print("pad debug at start: 0x%x (bit0 source on, bit1 XInput found)" % pad.dbg())
        for _ in range(3): pad.tap(RIGHT)
        at = pointer(g)
        pad.tap(A, after=1.5); opt = any("OptionsScreen" in s for s in scenes(g))
        print("main menu: pointer after D-pad Right x3 %s, A opened Options %s" % (at, opt))
        # B -> Esc to the game. Now and then the first one lands while the Options screen is still coming up and the game
        # drops it (2026-12-11: 1 of 5 alone runs over commits with no menu change; bisect over the 023 merges): press again
        for tries in range(1, 4):
            pad.tap(B, after=1.5); sc = scenes(g); back = any("Pop Scene" in s for s in sc)
            if back: break
        print("Options: B (game's back key) -> scenes %s = back to the main menu %s (B pressed %d x)" % (sc, back, tries))
        # auto-repeat: hold D-pad down ~0.75 s wall clock (first step, then every ~120 ms after 400 ms)
        n0 = pad.dbg() >> 8
        pad.set(DOWN)
        t = time.time()
        while time.time() - t < 0.75: g.step(1); time.sleep(0.02)
        pad.set(0); g.advance(0.3)
        rep = (pad.dbg() >> 8) - n0
        print("held D-pad down 0.75 s: %d actions sent (press + repeats + release; expect ~5)" % rep)
    finally:
        g.close()
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    row = None; laptop = False
    try:
        g.capture_log()
        keys(g, g.MENU_TO_LEVEL_LIST); g.take_log()
        pad = Pad(g)
        if stock: pad.ok = False
        for _ in range(3): pad.tap(ly=-30000)                     # left stick down
        row = pointer(g)
        pad.tap(A, after=1); pad.tap(A, after=10); pushed = scenes(g)
        laptop = any("C1_2_Laptop" in s for s in pushed)
        print("level list: pointer after stick down x3 %s, A A -> %s" % (row, pushed[-1:] if pushed else []))
    finally:
        g.close()
    # C47_WIDE (widescreen fix, 1280x720): the 640x480 menus sit centred, offset (320, 120) in pointer units
    ox, oy = (320, 120) if os.environ.get("C47_WIDE") == "1" else (0, 0)
    ok = (at is not None and abs(at[0] - 497 - ox) < 4 and abs(at[1] - 409 - oy) < 4 and opt and back
          and row is not None and abs(row[1] - 225 - oy) < 4 and laptop)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
