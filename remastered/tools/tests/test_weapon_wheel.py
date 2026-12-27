"""Automated headless test: the controller's weapon wheel (c47menu wheel.rs; re-controller.md stage 5; feature
`weapon_wheel`, default off).

C1_2 with "giveall", c47menu copied with its own ini [Controller] WeaponWheel=1 (no [ControllerMap]: Wheel = LB,
PrevItem none). Fake pad (c47menu_fake_pad / c47menu_fake_pad2):
1. LB held -> the wheel is up (c47menu_wheel state 3) with the owned items (>= 3 entries); the selection starts on the
   item in hand. c47menu_padmap: Wheel (17) = LB, PrevItem (6) = none.
2. right stick pushed towards the next entry clockwise -> that entry is selected; 47 does not turn meanwhile.
3. LB let go (stick still pushed) -> the wheel closes, one take (c47menu_wheel bits 24+), and the item in hand is a
   different one than before (test_quick_items.held).
Screenshot of the ring: tools/test-results/weapon_wheel.png.
`--stock`: [Controller] WeaponWheel=0 (the wheel off) - expected to FAIL. (It used to load the main checkout's c47menu.asi,
from before the wheel; main has the wheel now, so that proved nothing - batch 13 audit.)
"""
import os, sys, shutil, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = True      # wall-clock polling by the plugin
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "weapon_wheel_plugins")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MUTATE = [("ini", "c47menu", "Controller", "WeaponWheel", "0")]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
LB = 0x100

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nQuickItems=1\n[Controller]\nEnabled=1\nGameplay=1\nRumble=0\nWeaponWheel=%d\n" % (0 if stock else 1))
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    res = {}
    def run(secs, frames=0):
        end = time.time() + secs; n = 0
        while time.time() < end or n < frames: g.step(1); n += 1; time.sleep(0.02)
    def wheel():
        try: return g.plugin_call(asi, "c47menu_wheel")
        except KeyError: return None
    def pad(buttons=0, rx=0, ry=0):
        g.plugin_call(asi, "c47menu_fake_pad2", (rx & 0xffffffff, ry & 0xffffffff, 0, 0))
        g.plugin_call(asi, "c47menu_fake_pad", (buttons, 0, 0))
    def wait(cond, secs=3.0):
        t = time.time()
        while time.time() - t < secs:
            run(0.3, 2)       # dense frames: the plugin's PageDown down/up are 40 ms apart in wall time, and a plugin_call
                              # poll (~100 ms) between short bursts of steps lets both land in ONE frame = no menu (flaky)
            if cond(): return True
        return False
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        import test_checkpoint as tc
        tc.wait_limo(g)                  # C1_2 starts in the limo: giveall gives nothing until 47 has left the car
        g.cmd("giveall"); run(1.0, 10)
        import test_quick_items as Q
        before = Q.held(g)[0]; run(0.5, 15)
        try: mp = (g.plugin_call(asi, "c47menu_padmap", (17,)), g.plugin_call(asi, "c47menu_padmap", (6,)))
        except KeyError: mp = None
        res["map: Wheel = LB, PrevItem none"] = mp == (LB, 0)
        y0 = g.hero_yaw()
        pad(LB)
        up = wait(lambda: (wheel() or 0) & 0xff == 3)
        w = wheel() or 0; n = (w >> 8) & 0xff; sel0 = (w >> 16) & 0xff
        print("held %r; wheel %#x: %d entries, selected %d" % (before, w, n, sel0))
        res["LB = wheel up with the items"] = up and n >= 3
        g.shot(os.path.join(OUT, "weapon_wheel.png"))
        k = (sel0 + 1) % max(n, 1)
        a = k * 2 * math.pi / max(n, 1)                   # bearing: 0 = up, clockwise
        rx, ry = int(30000 * math.sin(a)), int(30000 * math.cos(a))
        pad(LB, rx, ry)
        picked = wait(lambda: ((wheel() or 0) >> 16) & 0xff == k)
        turned = abs((g.hero_yaw() - y0 + 180) % 360 - 180)
        print("stick (%d, %d) -> selected %d (want %d); 47 turned %.1f deg" % (rx, ry, ((wheel() or 0) >> 16) & 0xff, k, turned))
        res["stick selects the next entry, 47 does not turn"] = picked and turned < 3.0
        pad(0, rx, ry)                                        # let go of LB, stick still pushed
        closed = wait(lambda: (wheel() or 0) & 0xff == 0)
        pad(0, 0, 0); run(1.0, 30)
        takes = ((wheel() or 0) >> 24) & 0xff
        g.plugin_call(asi, "c47menu_fake_pad", (0xffffffff, 0, 0))
        after = Q.held(g)[0]
        print("closed %s, takes %d, now holding %r" % (closed, takes, after))
        res["let go = take a different item"] = closed and takes >= 1 and after != before
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
