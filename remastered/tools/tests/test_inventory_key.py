"""Automated headless test: the camera's laptop inventory key (c47menu.ini [Menu] LaptopInventoryKey, I) opens the
in-mission laptop (playtest 042: "pressing I doesn't bring up the laptop").

It used to be posted as a new WM_KEYDOWN with no virtual key (camera.rs cam_key), which never opened the laptop. Now
lappage.rs map_redirect rewrites the I key's own messages in place to Hitman.cfg's ShowLaptop scan code, the way the map
key (M) has opened the laptop since playtest 007, so the game gets the ShowLaptop key itself.

C1_2 in REAL TIME (lockstep frames stop when the laptop scene is pushed), c47menu loaded, god / invisible. tools/re/
laptop.py lets a game that was started straight into a level open its laptop (before 2026-12-24 this harness could not,
and the I key was judged by its redirect alone):
  1. I -> c47menu_inv_redirects counts the press and its scan code is I's (0x17); the game pushes the laptop scene
     within 6 s and c47menu_laptop_up says it is up
  2. Esc closes it again ("Pop Scene"; up to 4 presses, the count is printed)
  3. the game is alive at the end
MUTATE: LaptopInventoryKey=0 (I off: nothing counted, no laptop -> FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, laptop

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True      # real time: the laptop scene stops the lockstep frames
MUTATE = [("ini", "c47menu", "Menu", "LaptopInventoryKey", "0")]
OUT = os.path.join(TOOLS, "test-results", "inventory_key")

def wait_scene(g, what, secs):
    end = time.time() + secs; lines = []
    while time.time() < end and g.alive():
        time.sleep(0.25); lines += g.take_log()
        if any(what in l for l in lines): return True, lines
    return False, lines

def main():
    os.makedirs(OUT, exist_ok=True)
    laptop.prepare("C1_HongKong/C1_2.zip")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=False, cmds=["god 1", "invisible 1"], plugins=[ASI], timeout=120)
    ok = False
    try:
        g.capture_log()
        time.sleep(6.0); g.take_log()
        laptop.allow(g)
        g.press("i")
        pushed, log = wait_scene(g, "Push Scene", 6.0)
        time.sleep(2.0)
        r, up = (g.plugin_call(ASI, "c47menu_inv_redirects"), g.plugin_call(ASI, "c47menu_laptop_up")) if g.alive() else (0, 0)
        n, sc = r & 0xffff, r >> 16
        print("I: redirected %d, scan 0x%x, laptop pushed %s, laptop up %d" % (n, sc, pushed, up))
        for l in log:
            if "Scene" in l: print("   ", l.strip()[:110])
        if pushed: g.shot(os.path.join(OUT, "after_i.png"))
        g.take_log(); closed, presses = False, 0
        # one Esc sent about 2 s after the laptop came up was ignored in 2 of 3 runs (2026-12-24, cause not known; the
        # I key had worked): Esc may be pressed again, the laptop must still close
        while pushed and not closed and presses < 4 and g.alive():
            g.press("esc"); presses += 1
            closed, _ = wait_scene(g, "Pop Scene", 4.0)
        time.sleep(2.0)
        alive = g.alive()
        print("Esc closed it: %s (%d presses), alive at the end: %s" % (closed, presses, alive))
        ok = n >= 1 and sc == 0x17 and pushed and up == 1 and closed and alive
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
