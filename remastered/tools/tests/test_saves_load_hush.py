"""Automated headless test: no game sound under the load curtain (owner, playtest 022: "a laptop beep or text-typing
sound for a split second on a load", with music off).

Sound.dll makes its device with CoCreateInstance(CLSID_DirectSound) - the system dsound.dll, DSOAL or not - so the
curtain silences the game's DirectSound buffers themselves (c47menu dsmute.rs): their shared vtable's Play / SetVolume
/ GetVolume / Release are hooked once 47 is in a mission; under the curtain every buffer is at -10000 and each one the
game starts is turned down first; after the curtain each gets its volume back.

C1_2, Normal, sound=True (Sound.dll loaded; the test game's audio session stays muted for the PC). F5, walk away, F9:
  - the hook is in (one or two vtables), the curtain muted (buffers turned down), the game started sounds under the
    curtain and they were silenced (the laptop / level start), and after the curtain nothing is muted any more;
  - 47 back at the saved spot.
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
from test_saves_load_theme import plugin_copy

RUN_ALONE = True      # F5 writes the quicksave into the shared test install's C47Saves (was not RUN_ALONE and left it there)
# mutate.py: [Menu] LoadScreen=0 (lib.rs:722 ls_init; dsmute.rs:137 / :234 hook nothing while LS_ON is 0) -> red at "the
# hook is in" / "muted while the curtain was up". The plugin copy is private, so the ini edit reaches it (sound=True:
# the install's own c47menu.asi is shadowed by the one passed in plugins=)
MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")

def main():
    asi = plugin_copy()
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi], sound=True)
    call = lambda n, *a: g.plugin_call(asi, n, a)
    checks = {}
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        ds0 = call("c47menu_dsm")
        print("before: state %#x, buffers in the table %d" % (ds0 & 0xffff, ds0 >> 16))
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); tc.run(g, 1.0)
        g.press("f9"); t0 = time.time(); up = 0; muted_seen = 0; down = None
        while time.time() - t0 < 90:
            tc.run(g, 0.5)
            ls = call("c47menu_ls")
            if ls & 1: up += 1; muted_seen += call("c47menu_ds_muted")
            elif up: down = time.time() - t0; break
        tc.run(g, 2.0)
        ds = call("c47menu_dsm"); hushed = call("c47menu_ds_hushed"); mutes = call("c47menu_ds_mutes"); now = call("c47menu_ds_muted")
        print("curtain: %d samples up (%d of them muted), down %s s after F9" % (up, muted_seen, None if down is None else round(down, 1)))
        print("after: state %#x, buffers %d, plays silenced %d, mutes %d (buffers turned down by the last %d), muted now %d" % (
              ds & 0xffff, ds >> 16, hushed, mutes & 0xffff, mutes >> 16, now))
        g._hero = 0
        d = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        checks["the hook is in (DirectSound buffer vtables)"] = ds0 & 0xf == 1 and (ds0 >> 4 & 0xf) >= 1
        checks["muted while the curtain was up"] = up >= 2 and muted_seen == up and (mutes & 0xffff) >= 1 and mutes >> 16 > 0
        checks["sounds started under the curtain were silenced"] = hushed > 0
        checks["nothing muted after the curtain"] = down is not None and now == 0
        checks["47 at the saved spot (%d cm)" % d] = d < 50
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-50s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
