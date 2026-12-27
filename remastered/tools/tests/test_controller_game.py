"""Automated headless test: a controller plays a mission (c47menu stage 2: pad_game.rs, [Controller] Gameplay).

C1_2 with c47menu; the XInput source is fed by the test exports c47menu_fake_pad (buttons, left stick) and
c47menu_fake_pad2 (right stick, triggers) through the plugin's own poll path. Checks, each with real-time pauses
(the plugin polls the pad every ~10 ms on its own thread):
  1. left stick forward 1.2 s -> 47 walks > 100 cm, mostly straight ahead
  2. right stick right 1.0 s -> 47's heading turns > 20 deg
  3. D-pad up (quick key 2: the item menu opens on a pistol) + RT (the click takes it) -> a pistol in hand (read through the item menu at the end)
  4. RT held 0.3 s -> the gun fires (c47menu's first-shot counter grows); one short rumble per RT press (2: the take
     click of step 3 buzzes too - the plugin rumbles on RT, not on the shot)
`--stock`: without the plugin (expected to FAIL).
`--menus-off`: [Controller] Enabled=0 ("Controller in missions" without "Controller in menus", a3-camkeys);
`--no-menukeys`: [Menu] MenuKeys=0 instead. Both: checks 1-4 must pass (the pad used to stay off), and then 5: in the
pause menu (Esc) D-pad down posts no menu press (c47menu_paddbg >> 8 stays 0) while the source is on (bit 0).
"""
import os, sys, time, struct, math
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np

RUN_ALONE = "timing"  # wall-clock polling by the plugin
MUTATE = [("ini", "c47menu", "Controller", "Gameplay", "0")]
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "controller_game_plugins")
ASI = os.path.join(PLUG, "c47menu.asi")
# the owner's default map (2026-12-02) has no quick keys on the pad: this test binds Quick2 to D-pad up itself (and keeps
# RunAt 0 = no stick run, as the default)
INI = "[Controller]\nEnabled=1\nGameplay=1\nRumble=1\n[ControllerMap]\nQuick2=DpadUp\nMenuUp=None\n"

def main():
    stock = "--stock" in sys.argv
    menus_off = "--menus-off" in sys.argv or "--no-menukeys" in sys.argv
    ini = INI.replace("Enabled=1", "Enabled=0") if "--menus-off" in sys.argv else INI
    if "--no-menukeys" in sys.argv: ini = "[Menu]\nMenuKeys=0\n" + ini
    import shutil
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC_ASI, ASI)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(ini)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[] if stock else [ASI])
    ok = False
    def pad(buttons=0, lx=0, ly=0, rx=0, ry=0, lt=0, rt=0):
        if stock: return
        g.plugin_call(ASI, "c47menu_fake_pad2", (rx & 0xffffffff, ry & 0xffffffff, lt, rt))
        g.plugin_call(ASI, "c47menu_fake_pad", (buttons, lx & 0xffffffff, ly & 0xffffffff))
    def run(secs, min_frames=0):
        # wall-clock (the plugin's pad worker polls in real time) AND at least min_frames game frames (under load the
        # wall-clock wait alone ran too few frames: the pistol was still coming out when RT fired, 2026-11-30)
        end = time.time() + secs; n = 0
        while time.time() < end or n < min_frames: g.step(1); n += 1; time.sleep(0.02)
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        shots0 = 0 if stock else g.plugin_call(ASI, "c47menu_firstshots")
        p0 = np.array(g.hero_pos()); y0 = g.hero_yaw()
        pad(ly=32000); run(1.2, 36); pad(); run(0.4, 12)       # (+ a frame floor: under load 1.2 s ran too few frames)
        p1 = np.array(g.hero_pos()); walked = float(np.linalg.norm((p1 - p0)[[0, 2]]))
        pad(rx=26000); run(1.0); pad(); run(0.3)
        turned = abs((g.hero_yaw() - y0 + 180) % 360 - 180)
        pad(buttons=0x1); run(0.15); pad(); run(2.0, 90)                  # D-pad up = quick key 2 (pistols): menu on it
        pad(rt=255); run(0.15, 6); pad(); run(2.0, 90)                    # RT = the click: takes the highlighted pistol
        pad(rt=255); run(0.3, 12); pad(); run(0.8, 30)                    # RT = fire
        shots = 0 if stock else g.plugin_call(ASI, "c47menu_firstshots")
        rumbles = 0 if stock else g.plugin_call(ASI, "c47menu_rumbles")
        if not stock: g.plugin_call(ASI, "c47menu_fake_pad", (0xffffffff, 0, 0))   # back to the real pad (none)
        import test_quick_items as Q
        held = Q.held(g)[0]
        menu_posts = None
        if menus_off and not stock:       # 5. the pause menu: the pad posts no menu presses
            g.press("esc"); run(1.0, 30)
            pad(buttons=0x2); run(0.3, 9); pad(); run(0.5, 15)
            dbg = g.plugin_call(ASI, "c47menu_paddbg"); menu_posts = (dbg & 1, dbg >> 8)
            g.plugin_call(ASI, "c47menu_fake_pad", (0xffffffff, 0, 0))
            g.press("esc"); run(0.5, 15)
        print("left stick: walked %.0f cm; right stick: turned %.1f deg; D-pad up -> holding %s; RT -> shots %d -> %d, rumbles %d"
              % (walked, turned, held, shots0, shots, rumbles))
        ok = walked > 100 and turned > 60 and held and held.startswith("Gun") and shots > shots0 and rumbles == 2
        if menus_off:
            print("menus off: source on %s, menu presses posted %s" % menu_posts if menu_posts else "menus off: not checked")
            ok = ok and menu_posts == (1, 0)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
