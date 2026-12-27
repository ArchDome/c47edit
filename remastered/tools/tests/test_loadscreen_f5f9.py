"""Automated headless test: the loading curtain around a REAL F5 / F9 (c47menu loadscreen.rs wired by saves.rs; coordinator's
request 2026-12-03). C1_4 from the level list, the plain test install (`--dsoal`: a game folder copy WITH the DSOAL layer installed (eax_reverb: dsound.dll =
c47load, dsoal.dll, dsoal-aldrv.dll - built once in tools/test-results/game_dsoal, 460 MB, on J:), c47menu with LoadScreen=1 and a
test tone as the track. F5, then F9 through the restart (briefing laptop powered by the load) and:
1. the curtain went up for the load and is down afterwards (ls_show / ls_hide counted, >30 curtain frames drawn);
2. no frame of the restart / replay / restore went out without the curtain (c47menu_ls_leak == 0: SwapBuffers count while the
   saves / checkpoint / restart state machines were busy and the curtain was not up) - no level-start flash;
3. the track started (winmm) - informational when there is no sound device;
4. the sound mute: OpenAL listener gain was set to 0 for the load (muted flag) and is back to what it was afterwards;
   needs the DSOAL layer in the process - "no OpenAL" fails it (that means the layer did not load);
5. the game is alive and 47 is where he was saved.
Screenshots (informational, saved to test-results/lsf5f9_*.png) one second apart during the load.
`--free`: real time instead of lockstep (try with --dsoal). `--dsoal` = the DSOAL game copy WITH sound (mute check; the game dies in this headless setup - Sound.dll + DSOAL under lockstep,
already in the level-list menus, before any curtain - so the default is the plain test install: the mute check is then skipped, printed).  exit 0 = pass
"""
import os, sys, shutil, time, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0")]   # lib.rs:722 ls_init (private copy: S.plugin_copy)
NOD = "--dsoal" not in sys.argv
GAME_SRC = os.path.join(C47, "build", "Hitman Codename 47 TEST")
GAME_D = os.path.join(TOOLS, "test-results", "game_dsoal")

def dsoal_copy():
    """The test install with the DSOAL layer (once)."""
    if not os.path.exists(os.path.join(GAME_D, "dsoal-aldrv.dll")):
        if os.path.exists(GAME_D): shutil.rmtree(GAME_D)
        shutil.copytree(os.environ.get("C47_GAME", GAME_SRC), GAME_D)
        sys.path.insert(0, os.path.join(TOOLS, "installer"))
        import c47rr_install as I
        I.DATA = os.path.join(C47, "mod")
        class Sw:
            def on(self, k): return True
        I.eax_reverb(GAME_D, Sw())
    return GAME_D

if not NOD:
    os.environ["C47_GAME"] = dsoal_copy()
    # the DSOAL layer's loader (dsound.dll = c47load) loads scripts\*.asi itself: without this the copy's own
    # c47menu (LoadScreen=0) ran next to the test's injected one, took F5 / F9, and the test read the idle copy
    own = os.path.join(GAME_D, "scripts", "c47menu.asi")
    if os.path.exists(own): os.replace(own, own + ".off")
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import numpy as np
import test_saves_c1_4 as S
import test_saves as ts
import test_checkpoint as tc
import headless

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    asi = S.plugin_copy(); S.ta.ASI = asi
    free = "--free" in sys.argv                    # real time, no lockstep (the DSOAL copy died under lockstep)
    g = headless.Game(None, lock=not free, timeout=240, own_profile=True, plugins=[asi], sound=not NOD)
    if free:                                       # the lockstep helpers become wall-clock waits (60 fps)
        g.step = lambda frames=1, timeout=60: time.sleep(frames / 60.0)
        g.advance = lambda secs: time.sleep(secs)
    call = lambda name, *a: g.plugin_call(asi, name, a)
    res = {}
    try:
        S.to_level(g)
        call("c47menu_sv_set_difficulty", 0)
        tc.run(g, 5.0)
        gain0 = call("c47menu_ls_gain")
        print("OpenAL listener gain before: %s" % ("none (no OpenAL in the process)" if gain0 == 0xffff else gain0 / 1000.0))
        g.press("f5"); tc.run(g, 1.5)
        res["saved"] = len(ts.quick_saves()) >= 1
        pos = np.array(g.hero_pos())
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        res["curtain down before"] = (call("c47menu_ls") & 1) == 0
        g.take_log(); g.press("f9")
        done = S.wait_load(g, call, loads0, "F9")
        res["load done"] = done
        res["alive"] = g.alive()
        tc.run(g, 2.0)
        ls = call("c47menu_ls"); leak = call("c47menu_ls_leak"); gain1 = call("c47menu_ls_gain")
        print("curtain %s, %d frames drawn, ls_show/ls_hide counter %#x, muted-flag %d, track %d, leaked frames %d, gain after %s" % (
            "up" if ls & 1 else "down", (ls >> 8) & 0xffff, ls >> 24, (ls >> 22) & 1, (ls >> 23) & 1, leak,
            "none" if gain1 == 0xffff else gain1 / 1000.0))
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        g.shot(os.path.join(TOOLS, "test-results", "lsf5f9_after.png"))
        res["curtain went up and down"] = ls & 1 == 0 and (ls >> 8) & 0xffff > 30 and (ls >> 24) >= 1
        res["no frame leaked without the curtain"] = leak == 0
        res["track started"] = call("c47menu_ls_tracks") >= 1
        if gain0 == 0xffff:
            print("no OpenAL layer in this process: mute check skipped" if NOD else "FAIL: DSOAL did not load")
            if not NOD: res["DSOAL loaded"] = False
        else:
            res["muted during the load"] = call("c47menu_ls_mutes") >= 1 and (ls >> 22) & 1 == 0
            res["gain restored"] = abs(gain1 - gain0) <= 1
        res["47 where he was"] = float(np.linalg.norm(np.array(g.hero_pos()) - pos)) < 100
    finally:
        g.close()
    for k, v in res.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
