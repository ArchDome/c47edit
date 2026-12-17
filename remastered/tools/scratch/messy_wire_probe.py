"""Soak A2 2026-12-12 probe: C1_2, the messy soak's wire kill on --victim (missed -> engine death), F5, F9; 47's spot
and health after. [--how wire|gun|none] [--settle s: seconds between the kill and F5]. Muted headless, posted keys only."""
import os, sys, struct, shutil, random
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for p in (TOOLS, os.path.join(TOOLS, "re"), HERE, os.path.join(TOOLS, "tests")): sys.path.insert(0, p)
sys.argv += ["--levels", "C1_2"]
import numpy as np, headless
import test_playthrough_messy as M
import test_checkpoint as tc, test_saves as ts, test_saves_all_levels as al
def arg(n, d): return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d
VICTIM = arg("--victim", "RegularAsianMale_1"); HOW = arg("--how", "wire"); SETTLE = float(arg("--settle", "2"))
def st(c, tag):
    g = c.g; h = g.hero()
    hp = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    busy = g.p.u32(h + 0x3034)
    print("  %-16s 47 %s hp %d busy %x, 0x8e8 %s, hand %r" % (tag, np.round(g.hero_pos()), hp, busy & 0x8000000,
          np.round(struct.unpack("<3f", g.p.read(h + 0x8e8, 12))), M.held(g)), flush=True)
    return hp
def main():
    M.write_plugin("C1_2"); shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[M.ASI], cmds=["giveall"])
    c = M.Ctx(g); c.level = "C1_2"; c.saved_fire = False; c.spotted_at = 0.0
    M.R.level = "C1_2"; M.keep_alive(c)
    try:
        M.enter_level(c); st(c, "in mission")
        t = tc.chars(g).get(VICTIM)
        print("victim", VICTIM, t and np.round(al.pos(g, t)))
        if HOW != "none":
            orig = M.guard_victim
            M.guard_victim = lambda c_, r_: (VICTIM, t)
            M.act_kill(c, random.Random(1), HOW); M.guard_victim = orig
        mx = lambda tag: print("  matrix %-8s" % tag, np.round(struct.unpack("<9f", g.p.read(g.hero() + 0x8c4, 36)), 3))
        mx("before")
        if "--take" in sys.argv: print("took", M.take_item(g, lambda n: n.startswith(arg("--take", "PianoWire")))); tc.run(g, 1.0)
        mx("after")
        if "--only-mx" in sys.argv: return
        for k in range(int(SETTLE)): st(c, "after kill +%d" % k); tc.run(g, 1.0)
        print("ck_hero / sv state", hex(c.call("c47menu_sv_state") or 0), "falling", hex(c.call("c47menu_sv_falling") or 0))
        M.act_save(c, random.Random(1)); st(c, "after F5")
        loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
        if "--skip" in sys.argv: c.call("c47menu_sv_skip", int(arg("--skip", "0"))); print("sv_skip", arg("--skip", "0"))
        c.floor[0] = 0; g.take_log(); g.press("f9"); tc.run(g, 0.3)
        done = al.wait_load(g, c.call, loads0, "C1_2", True, [0]) and g.alive(); print("load done", done)
        if not done:
            buf = g.remote.alloc(bytes(1024)); nb = c.call("c47menu_shown_buttons", buf, 1024) or 0
            print("STUCK: buttons", g.p.read(buf, 1024).split(bytes(1))[0], {n: hex(c.call("c47menu_" + n) or 0) for n in
                  ("sv_state", "sv_dbg", "rs", "checkpoint", "ck_why", "ck_repower", "ck_cutskip", "sv_respawns", "death", "ck_land", "sv_menu_esc")})
            g.shot(os.path.join(os.environ.get("TEMP", "."), "wire_stuck.png")); return
        g._hero = 0; g.hero(); c.floor[0] = M.HP_FLOOR
        hp = 0
        for k in range(10): hp = st(c, "load +%.1fs" % (k * 0.5)); tc.run(g, 0.5)
        if "--mx" in sys.argv: mx("loaded")
        print("ck_land", hex(c.call("c47menu_ck_land") or 0), "land_y", c.call("c47menu_ck_land_y"), "drown", hex(c.call("c47menu_drown") or 0))
        print("RESULT", "DEAD" if hp <= 0 else "OK")
        if "--respawns" in sys.argv:                 # the soak's "level gone" hang: respawns of a 47 dead right after a load
            for r in range(int(arg("--respawns", "3"))):
                if (M.hp(g) or 0) > 0: print("respawn %d: 47 alive, stop" % r); break
                held_ = False
                for _ in range(80):
                    if ((c.call("c47menu_death") or 0) >> 8) & 1: held_ = True; break
                    tc.run(g, 0.5)
                tc.run(g, 1.5); loads0 = ((c.call("c47menu_sv_dbg") or 0) >> 8) & 0xff
                c.floor[0] = 0; g.take_log(); g.press("enter"); tc.run(g, 0.3)
                done = al.wait_load(g, c.call, loads0, "C1_2", True, [0]) and g.alive()
                print("respawn %d: prompt held %s, done %s" % (r, held_, done), flush=True)
                if not done:
                    buf = g.remote.alloc(bytes(1024)); c.call("c47menu_shown_buttons", buf, 1024)
                    print("STUCK: buttons", g.p.read(buf, 1024).split(bytes(1))[0], {n: hex(c.call("c47menu_" + n) or 0) for n in
                          ("sv_state", "sv_dbg", "rs", "checkpoint", "ck_why", "ck_repower", "ck_menu_route", "sv_respawns", "death", "sv_f5", "sv_err")})
                    g.shot(os.path.join(TOOLS, "test-results", "respawn_stuck_%d.png" % r)); break
                g._hero = 0; tc.run(g, 6.0); g._hero = 0
                try: st(c, "after respawn %d" % r)
                except Exception as e: print("  no 47:", e)
    finally:
        g.close()
if __name__ == "__main__": main()
