"""Coordinator 2026-12-12: a clean repro of "a load puts 47 back dead" (soak: 47 at y -999883, health 0). --level C1_2 |
C5_1 (the soak's setup: [Syringe] on, rr_sleep level), 47 dropped onto the floor at --spot x,y,z (feet) from 50 cm up,
then he WALKS (--walk s forward, then back) so the save is a spot he stood and walked on; F5, then --loads F9s - 47's
spot / health after each. [--skip mask: c47menu_sv_skip before every F9 (saves.rs: 1 living, 2 states, 4 doors,
8 world items, 16 scene values, 32 the replay's 47 + kills + items, 64 ammo + bodies, 128 47's items, 256 47's
placement)] [--invisible]. Muted headless, posted keys only."""
import os, sys, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
LEVEL = arg("--level", "C5_1")
sys.argv += ["--levels", LEVEL]
import numpy as np, headless
import test_playthrough_messy as M
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
SPOT = tuple(float(v) for v in arg("--spot", "179,-29,-400").split(","))
def st(c, tag):
    g = c.g; g._hero = 0; h = g.hero()
    hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    print("  %-14s 47 %s hp %d hand %r" % (tag, np.round(g.hero_pos()), hp, M.held(g)[0]), flush=True)
    return hp
def main():
    lvl = bak = None
    if LEVEL == "C5_1":
        import test_syringe_sleep as SSL
        lvl = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip"); bak = lvl + ".rrsleep.bak"
        if not os.path.exists(bak): shutil.copy2(lvl, bak)
        shutil.copy2(bak, lvl); SSL.patch_level(lvl)
    M.write_plugin(LEVEL); shutil.rmtree(ts.SAVES, ignore_errors=True)
    cmds = ["giveall"] + (["invisible 1"] if "--invisible" in sys.argv else [])
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI], cmds=cmds)
    c = M.Ctx(g); c.level = LEVEL; c.saved_fire = False; c.spotted_at = 0.0; M.R.level = LEVEL
    M.keep_alive(c)
    res = []
    try:
        M.enter_level(c); st(c, "in mission")
        tc.move(g, g.hero(), (SPOT[0], SPOT[1] + float(arg("--drop", "50")), SPOT[2])); tc.run(g, 2.0); st(c, "placed")
        w = float(arg("--walk", "1.0"))
        g.hold("forward", w); g.step(2); g.hold("back", w); g.step(2); tc.run(g, 1.0); st(c, "walked")
        c.call("c47menu_alert_force", 0) if "--calm" in sys.argv else None
        M.act_save(c, None); st(c, "after F5")
        for k in range(int(arg("--loads", "3"))):
            if "--skip" in sys.argv: c.call("c47menu_sv_skip", int(arg("--skip", "0")))
            loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
            c.floor[0] = 0; g.take_log(); g.press("f9"); tc.run(g, 0.3)
            done = al.wait_load(g, c.call, loads0, LEVEL, True, [0]) and g.alive()
            tc.run(g, 3.0)
            try: hp = st(c, "F9 %d +3 s" % (k + 1))
            except Exception as e: hp = 0; print("  F9 %d: no 47 (%s)" % (k + 1, e))
            c.floor[0] = M.HP_FLOOR
            res.append("alive" if done and hp > 0 else "DEAD" if done else "NOT DONE")
            if res[-1] != "alive": break
            tc.run(g, 1.0)
    finally:
        g.close()
        if bak:
            try: shutil.copy2(bak, lvl)
            except OSError: pass
    print("RESULT", LEVEL, SPOT, res)
if __name__ == "__main__": main()
