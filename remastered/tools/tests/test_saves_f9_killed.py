"""Automated headless test: 47 is killed right after F9, before the load has started (nightly 2026-12-24,
test_playthrough_messy C1_4 step 22: "F9 did not finish in 240 s", sv_err 6, every load state word idle, the respawn
prompt on screen; tasks/notes/saves-hunt-1224.md).

F9 is taken while 47 lives (saves.rs sv_key: SV_PEND), the worker hands the load to the game thread 0.6 s or more
later. Killed in that gap (under fire: the commonest moment to press F9), the restart's own kill refused a 47 already
dead: "That save could not be loaded", nothing loaded, the death screen left to the player.
test_saves_f9_dying covers the later gap (QuitLevel's keys sent, then the death).

C1_2, Normal, F5, walk away, F9 down; as soon as the plugin has counted the F9 (c47menu_sv_f9_n) 47 dies as a fatal hit
does (health 0, vfunc 0x920). Expected: within 90 s a living 47 within 100 cm of the saved spot with no load state left,
the load counted as started dead (c47menu_sv_load_dead), no respawn used up, sv_err not 6.
MUTATE: [Saves] LoadWhenDead=0 = as before -> red.
Muted, hidden desktop, no real mouse. RUN_ALONE (saves folder). Exit 0 = PASS.
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Saves", "LoadWhenDead", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")
ASI = tc.ASI


def main():
    checks = {}
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI])
    def call(n, *a):
        for _ in range(5):                          # a remote call can time out while a load holds the loader lock
            try: return g.plugin_call(ASI, n, a)
            except TimeoutError: g.step(3)
        return g.plugin_call(ASI, n, a)
    def die(h):                                     # restart.rs rs_kill: health 0, then 47's vfunc 0x920(1)
        g.p.write(h + 0x3024, struct.pack("<i", 0))
        g.remote.call(struct.unpack("<I", g.p.read(struct.unpack("<I", g.p.read(h, 4))[0] + 0x920, 4))[0], (1,), this=h)
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        g._hero = 0; h = g.hero()
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        saves = call("c47menu_sv_dbg") & 0xff
        tc.move(g, h, save_pos + np.array([-400.0, 10.0, 0.0])); tc.run(g, 1.0)
        n0 = call("c47menu_sv_f9_n") & 0xff; q0 = call("c47menu_ql_stats") & 0xff
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; resp0 = call("c47menu_sv_respawns") >> 24
        g.key_down("f9")
        for k in range(50):                         # until the plugin has taken the F9 (the game blocked between frames)
            g.step(1)
            if call("c47menu_sv_f9_n") & 0xff != n0: break
        g.key_up("f9")
        taken = call("c47menu_sv_f9_n") & 0xff != n0
        started = call("c47menu_ql_stats") & 0xff != q0 or (call("c47menu_sv_state") >> 28) != 0
        print("  F9 taken %s after %d frame(s); load already started when the kill comes: %s" % (taken, k + 1, started))
        die(h)
        t0 = time.time(); ok_at = None; d = None; scenes = []; g.take_log()
        while time.time() - t0 < 90:
            tc.run(g, 0.5)
            scenes += ["%.1f %s" % (time.time() - t0, l.strip()[-40:]) for l in g.take_log() if "cene" in l]
            if call("c47menu_sv_state") >> 28 != 0 or call("c47menu_checkpoint") >> 28 != 0: continue
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) == loads0: continue
            try:
                g._hero = 0; hp = g.hero_pos()
            except RuntimeError: continue
            d = float(np.linalg.norm(np.array(hp) - save_pos))
            if d < 100: ok_at = time.time() - t0; break
        err = call("c47menu_sv_err"); dead_loads = call("c47menu_sv_load_dead"); resp1 = call("c47menu_sv_respawns") >> 24
        print("  %s; 47 %s cm from the saved spot; sv_err %#x, sv_msg %d, loads started dead %d, respawns used %d -> %d, "
              "saves made %d, loads %d -> %d, death %#x" % ("back in %.1f s" % ok_at if ok_at else "NOT BACK in 90 s",
              None if d is None else round(d), err, call("c47menu_sv_msg") & 0xff, dead_loads, resp0, resp1, saves, loads0,
              (call("c47menu_sv_dbg") >> 8) & 0xff, call("c47menu_death")))
        print("  scenes:", scenes[-8:])
        checks["the save was made"] = saves >= 1
        checks["F9 was taken with 47 alive, the kill came before the load started"] = taken and not started
        checks["47 back at the saved spot"] = ok_at is not None
        checks["the load went the death route (sv_load_dead 1, sv_err not 6)"] = dead_loads == 1 and err & 0xf != 6
        checks["no respawn used up"] = resp1 == resp0
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-70s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
