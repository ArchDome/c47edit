"""Automated headless test: a load's sound (owner, 2026-12-10: "no distracting sounds during a load - the death-screen wind,
the laptop beeps, anything else. Instead the MAIN MENU THEME plays during the load and fades out as play starts").

C1_2, Normal, the game's sound on (sound=True: Sound.dll's DirectSound buffers are what the load mutes, dsmute.rs) - the test
game's audio session stays muted for the PC (muteaudio). F5, walk away, F9:
  - during the load: the game's DirectSound buffers muted, the theme stream (Sounds\\LoadScreen.wav = music-preview/Main/Main.wav)
    running and writing blocks;
  - after the curtain: the stream fades (at least one fade, its length on the plugin's clock c47menu_ls_fade_ms
    1000..4000 ms) and stops; the time from curtain down to the stop is printed, not judged (the test's samples can
    be > 2 s apart); the game's sound unmuted;
  - 47 back at the saved spot (the load itself).
Without Sounds\\LoadScreen.wav in the test install the stream cannot start (prints the error) - copy it there first.
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True      # F5 writes the quicksave into the shared test install's C47Saves (was not RUN_ALONE and left it there)
# mutate.py: [Menu] LoadScreen=0 (lib.rs:722: ls_init returns, no curtain / stream / art) -> red at "curtain up during
# the load"; [Menu] LoadScreenMute=0 (the curtain leaves the game's sound alone) -> red at "game sound muted during the
# load". plugin_copy() is private (test-results), so the ini edit reaches it.
# Q5 (audit batch 10): the mute checks used to read OpenAL's listener gain with a "gain0 == 0xffff or" escape, and the game
# ran without sound=True, so all three passed by that branch. The listener gain is also the wrong thing to judge: Sound.dll
# opens the SYSTEM DirectSound through COM, so the game's sounds are no OpenAL sources (dsmute.rs header), and with the
# DSOAL layer installed the plugin's thread reads gain 0 (no current context; test_loadscreen_f5f9 --dsoal, 12-22). The
# checks now judge the DirectSound mute (dsmute.rs, what the player hears) with sound=True; the gain is only printed. The
# "fade in" verdict went with it: the game's sound comes back at once on ls_hide (ds_mute(false)), only the theme fades.
MUTATE = [("ini", "c47menu", "Menu", "LoadScreen", "0"), ("ini", "c47menu", "Menu", "LoadScreenMute", "0")]
SAVES = os.path.join(headless.GAME, "C47Saves")
ASI = tc.ASI
SHOTS = os.path.join(TOOLS, "test-results", "load_theme_shots")

def plugin_copy():
    """The plugin in a folder of its own with the test install's c47menu.ini ([Menu] LoadScreen=1): c47menu reads the ini next
    to the .asi (the repo's mod/assets/plugins has none). The track: the test install's Sounds\\LoadScreen.wav."""
    import shutil
    d = os.path.join(TOOLS, "test-results", "load_theme_plugin"); os.makedirs(d, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(d, "c47menu.asi"))
    ini = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    if "\nLoadScreen=1" not in ini: ini = ini.replace("[Menu]\n", "[Menu]\nLoadScreen=1\n", 1)
    # the load screen's spinning object: the repo's turntables (the test install has no LoadScreen folder); --old-spin = the
    # polygon pistol as before (the "before" picture)
    tt = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "turntables")
    ini = ini.replace("[Menu]\n", "[Menu]\nLoadSpin=%d\nLoadSpinDir=%s\n" % (0 if "--old-spin" in sys.argv else 1, tt), 1)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1").write(ini)
    return os.path.join(d, "c47menu.asi")

def main():
    global ASI
    ASI = plugin_copy(); os.makedirs(SHOTS, exist_ok=True)
    wav = os.path.join(headless.GAME, "Sounds", "LoadScreen.wav")
    print("track:", wav, "present" if os.path.exists(wav) else "MISSING")
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=[ASI], sound=True)
    call = lambda n, *a: g.plugin_call(ASI, n, a)
    checks = {}
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1)
        gain0 = call("c47menu_ls_gain")
        dsm0 = call("c47menu_dsm")
        print("DirectSound mute hook (state | vtables << 4 | buffers << 16): %#x" % dsm0)
        if "--art-mode" in sys.argv: call("c47menu_ls_art_mode", int(sys.argv[sys.argv.index("--art-mode") + 1]))
        sc = call("c47menu_ls_scene")
        print("scene: %d chars, ends %r" % (sc & 0xff, bytes([sc >> 24 & 0xff, sc >> 16 & 0xff, sc >> 8 & 0xff])))
        print("listener gain before (x1000, 0xffff = no OpenAL):", gain0)
        g._hero = 0; h = g.hero()                      # (the hero cached before the limo arrival is stale)
        tc.move(g, h, np.array(g.hero_pos()) + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        save_pos = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.5)
        print("F5: sv_f5 %s, sv_msg %#x, saves state %#x" % (call("c47menu_sv_f5"), call("c47menu_sv_msg"), call("c47menu_sv_state")))
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); tc.run(g, 1.0)
        st0 = call("c47menu_ls_stream")
        g.press("f9"); t0 = time.time()
        during = []; ds_during = []; shots = []; arts = []; tts = []; barshot = None; t_down = None; t_stop = None; gains_after = []
        while time.time() - t0 < 60:
            tc.run(g, 0.25)
            dsm_now = call("c47menu_ds_muted")             # (before the curtain flag: ls_hide clears LS_UP before it unmutes, so
            ls = call("c47menu_ls"); st = call("c47menu_ls_stream") & 0xffffffff; gn = call("c47menu_ls_gain")   # a curtain-up sample read after the mute can't race the hide)
            if ls & 1:
                during.append((round(time.time() - t0, 1), gn, st & 0xffff, st >> 31)); ds_during.append(dsm_now)
                # the curtain's look: the level's own loading art, not black. The art comes once the level's _pre
                # scene was read back, which under load can be late in a long curtain: watch the art draw count over
                # the whole curtain and shoot once early, then when the art draws (a shot hitches the game: few, spaced)
                if barshot is None and (call("c47menu_ls_bar") & 0xffff) >= 200:     # the red bar, once a fifth long: red pixels along the bottom edge (left tenth)
                    im = g.shot(blank_ok=True); b = np.asarray(im.convert("RGB")).astype(int)[-2:, :int(im.size[0] * 0.1)]
                    barshot = int(((b[..., 0] > 100) & (b[..., 1] < 40) & (b[..., 2] < 40)).sum()); im.save(os.path.join(SHOTS, "bar.png"))
                tts.append(call("c47menu_ls_tt"))
                art = call("c47menu_ls_art"); now = time.time() - t0
                arts.append((round(now, 1), art))
                last = shots[-1] if shots else None
                if len(shots) < 4 and (len(during) == 2 or (art > 0 and (last is None or (art > last[2] and now - last[0] >= 2.0 and sum(1 for x in shots if x[2] > 0) < 2)))):
                    im = g.shot(blank_ok=True); m = float(np.asarray(im.convert("L")).mean())
                    shots.append((round(time.time() - t0, 1), round(m, 1), call("c47menu_ls_art")))
                    im.save(os.path.join(SHOTS, "load_%02d.png" % len(shots)))
            elif t_down is None and during: t_down = time.time() - t0
            if t_down is not None:
                gains_after.append(gn)
                if not st >> 31: t_stop = time.time() - t0; break
        print("after: checkpoint %#x, saves state %#x, sv_f5 %s, ls %#x" % (call("c47menu_checkpoint"), call("c47menu_sv_state"), call("c47menu_sv_f5"), call("c47menu_ls")))
        tc.run(g, 1.0)
        gain1 = call("c47menu_ls_gain"); st = call("c47menu_ls_stream") & 0xffffffff
        fade_ms = call("c47menu_ls_fade_ms")
        ds1 = call("c47menu_ds_muted"); dsm1 = call("c47menu_dsm"); dsmutes = call("c47menu_ds_mutes")
        print("DirectSound: muted on %d of %d curtain samples %s, muted now %d, mutes %d (buffers turned down by the last %d), hook %#x" % (
              sum(1 for x in ds_during if x), len(ds_during), ds_during, ds1, dsmutes & 0xffff, dsmutes >> 16, dsm1))
        print("during the curtain (t, gain, blocks, running):", during[::4][:12])
        print("curtain down %s s after F9, stream stopped %s s after F9; gains while fading %s" % (
              None if t_down is None else round(t_down, 1), None if t_stop is None else round(t_stop, 1), gains_after[:12]))
        print("stream: blocks %d, fades %d, error %d, the last fade ran %d ms (plugin clock); gain after %s (before %s)" % (
              st & 0xffff, st >> 16 & 0xff, st >> 24 & 0x7f, fade_ms, gain1, gain0))
        print("load art: ls_pre %#x, ls_art %s; shots (t, mean, art draws): %s" % (call("c47menu_ls_pre"), call("c47menu_ls_art"), shots))
        print("art draws over the curtain (t, draws):", arts[::4][:16])
        frames_seen = sorted(set(x >> 8 & 0xff for x in tts if x >> 16))
        ttf = call("c47menu_ls_tt_files")
        print("turntable: files found %d, read %d, read errors %d; %d frames in it, %d draws, frames seen while sampling %s" % (
              ttf & 0xff, ttf >> 8 & 0xff, ttf >> 16 & 0xff, (tts[-1] & 0xff) if tts else 0, (tts[-1] >> 16) if tts else 0, frames_seen))
        if shots:                                     # bottom-right corner of the first shot with the art: the spinning object
            from PIL import Image
            im = Image.open(os.path.join(SHOTS, "load_01.png")); W, H = im.size
            im.crop((W - int(H * 0.40), H - int(H * 0.40), W, H)).save(os.path.join(SHOTS, "corner_%s.png" % ("before" if "--old-spin" in sys.argv else "after")))
        bar = call("c47menu_ls_bar"); bar0 = call("c47menu_ls_bar0")
        print("red bar: in the captured frame %d/1000, last drawn %d/1000 over %d frames; red pixels in the left tenth of the bottom edge once a fifth long: %s" % (bar0, bar & 0xffff, bar >> 16, barshot))
        g._hero = 0
        d = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
        checks["curtain up during the load"] = len(during) >= 4
        checks["the game's sound hook is in (DirectSound buffers)"] = dsm1 & 0xf == 1 and (dsm1 >> 4 & 0xf) >= 1
        checks["game sound muted during the load"] = len(ds_during) >= 2 and all(ds_during[1:]) and (dsmutes & 0xffff) >= 1
        checks["theme streamed during the load"] = (st >> 24 & 0x7f) == 0 and any(x[3] for x in during) and during[-1][2] > (st0 & 0xffff) + 10
        # the fade's length on the plugin's clock: the test's samples around the curtain's end can be > 2 s apart with sound on
        # (12-22: curtain down and stream stopped in the same sample), so t_stop - t_down only says the stream did stop
        checks["theme faded out after the curtain"] = t_down is not None and t_stop is not None and 1000 <= fade_ms <= 4000 and (st >> 16 & 0xff) >= 1
        checks["game sound back"] = t_down is not None and ds1 == 0
        checks["the level's loading art behind the curtain"] = any(x[2] > 0 and x[1] > 20 for x in shots)
        if "--old-spin" not in sys.argv:
            checks["the turntable is drawn and turns (frames change)"] = (ttf >> 8 & 0xff) >= 1 and tts and (tts[-1] >> 16) > 10 and len(frames_seen) >= 3
        checks["the game's red bar goes on over the curtain"] = (bar >> 16) > 0 and (bar & 0xffff) > bar0 and (barshot or 0) > 50
        checks["47 at the saved spot (%d cm)" % d] = d < 50
    finally:
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-45s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
