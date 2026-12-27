"""Automated headless test: the death jingle (c47menu death_music.rs, ini DeathJingle; Sounds/DeathJingle.wav).

Real route (menu -> level list -> C1_2 -> laptop -> start), then 47 dies the way a fatal hit ends him (as
test_death_wait.py). Pass = the plugin started the jingle once (c47menu_death_music: starts 1, playing) within 3 s of
the death, still at 9 s, and when the mission-failed laptop is up (Q50; no save here, so since 12-25 that page comes after the
game's whole death scene, about 20 s; the jingle, 30 s long, was cut there until 12-24). Over that page the peak meter must read above 0.1 again, 1-3 s of
real time on. Then what ends it:
  1. the page's own arrow (a new mission, no route of the plugin's): it plays until the next living 47 appears, not longer;
  2. a second death, "Restart mission": silent within 1 s;
  3. a third one with a quicksave: it plays while the respawn is offered and over the page; "Load save": silent within 1 s.
Game time runs faster than real time here (lockstep), the jingle does not: the printed peaks carry both clocks. The wav
fades in over its first 0.25 s, which is why the first peak over 0.1 can come 3 s of GAME time after the death.
Sound on (Sound.dll / DirectSound loaded, as in the game; `--nosound`: without): the game's audio session must really carry
the jingle - its peak meter (tools/re/muteaudio.py peak_pid; the session stays muted for the PC, the meter still reads)
silent before the death and above 0.1 within 9 s after it (the jingle fades in). Needs the TEST install built with death_jingle on (the file Sounds/DeathJingle.wav).
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_saves as ts
from test_death_wait import kill, ASI
from test_saves_respawn import wait_hold

RUN_ALONE = True      # real menu route

STEP_S = 0.25           # sampling step (game time)
STARTED_WITHIN_S = 3.0  # the plugin has started the jingle (starts 1, playing) this long after the death
HEARD_WITHIN_S = 9.0    # the game's audio peak passes PEAK_MIN within this long after the death (the jingle fades in)
PEAK_MIN = 0.1          # peak meter (0..1) that counts as heard
QUIET_MAX = 0.05        # peak meter before the death (silent)
PAGE_WITHIN_S = 30.0    # the mission-failed laptop is up within this long after the death
STILL_PLAYING_AT_S = 9.0  # the plugin still reports the jingle playing (6 s after STARTED_WITHIN_S)
MUTATE = [("const", "HEARD_WITHIN_S", 0.25), ("const", "PEAK_MIN", 1.01),
          ("ini", "c47menu", "Menu", "DeathJingle", "0")]   # the consts prove the limits; DeathJingle=0 is the feature off

def ends(g):
    """What stops the jingle: the first page is up and it plays. {check: ok}"""
    res = {}; call = lambda n, *a: g.plugin_call(ASI, n, a)
    st = lambda: call("c47menu_death_music") & 0xffff                  # starts | playing << 8
    page = lambda: call("c47menu_gameover") & 0xf == 2
    def hp():
        g._hero = 0
        try: h = g.hero()
        except RuntimeError: h = 0                                     # the laptop: no 47
        return struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] if h else 0
    def wait_page(secs=60):
        end = time.time() + secs
        while time.time() < end and not page(): tc.run(g, 0.25)
        tc.run(g, 8.0); return page()                                  # ("Failed" written and read: GameOverReadMs)
    def click_layout(x, y):
        # menu_click takes screenshot pixels: layout units only at 640 x 480. This game's screen is wide (853 x 480, rendered
        # 1280 x 720) with the 640 x 480 laptop centred in it (12-24: without scale and margin every click fell short)
        si = g.sysinterface(); lw, lh = struct.unpack("<2i", g.p.read(si + 0x19, 8)); rs = g._render_size() or (lw, lh)
        x += (lw - 640) / 2; y += (lh - 480) / 2; g.menu_click(x * rs[0] / lw, y * rs[1] / lh)
        print("   click: layout %dx%d, render %dx%d, cursor at %s (layout; wanted %d, %d)" % (lw, lh, rs[0], rs[1], [c for _, c in g._menu_roots(lw, lh)], x, y))
    # 1. the page's own arrow (ButtonOk, 532..601 x 349..381 in layout units)
    wait_page(); g.take_log()
    pre = False; early = 0; alive = False; powered = False; clicks = 0; end = time.time() + 120; at = 0.0
    while time.time() < end:
        if not pre and time.time() >= at:                                # (the page takes no click before it is all written)
            if clicks == 4: break
            if st() != 0x101: early += 1                                 # (the new 47 can be there as soon as the click returns)
            click_layout(565, 362); clicks += 1; at = time.time() + 8
        s = st(); alive = hp() > 0                                       # (state first: a 47 born in between is no early stop)
        if s != 0x101 and not alive: early += 1
        log = g.take_log(); pre = pre or any("_Pre" in l and "ush" in l for l in log)
        if alive: break
        tc.run(g, 0.25)
        if pre and not powered and any("_Laptop" in l for l in log): tc.power_briefing(g); powered = True
    tc.run(g, 1.0); s = st()
    print("1. the page's arrow (%d clicks): _Pre pushed %s, new 47 %s; looks at a stopped jingle before he came: %d; state 1 s after %#x" % (clicks, pre, alive, early, s))
    res["plays until the next 47, then stops"] = pre and alive and early == 0 and s == 0x001
    if alive and not powered: tc.run(g, 6.0); tc.power_briefing(g)       # his briefing laptop is still up: not a place to die
    # 2. Restart mission
    if hp() > 0: tc.wait_limo(g); kill(g)                                # (else 1 failed: still on that page)
    up = wait_page(); a = st(); n = a & 0xff; p0 = call("c47menu_gameover_presses")
    if (call("c47menu_gameover") >> 4) & 0xf == 0: g.press("arrowright"); tc.run(g, 0.3)
    g.take_log(); g.press("enter"); tc.run(g, 1.0); b = st(); p1 = call("c47menu_gameover_presses")
    print("2. Restart mission: page %s, jingle over it %#x; presses %#x -> %#x, 1 s later %#x" % (up, a, p0, p1, b))
    res["Restart mission stops it"] = up and a == 0x100 + n and (p1 >> 8) & 0xff == ((p0 >> 8) & 0xff) + 1 and b == n
    # The restart goes page -> <level>_Pre -> the level -> its briefing laptop, 10 s and more. Power the laptop only once
    # it is up, and see it go down (12-24: powered after a fixed 6 s it was not there yet and stayed up; the kill below
    # then ran under it, where the engine looks message names up in the laptop's table: the death routine's
    # "ActorDeadRef" got the number of 47's MSG_PUSHBUTTON and his item handler crashed, hitmandlc+0xe5254. No player
    # dies under a briefing laptop: the mission stands still there.)
    end = time.time() + 90; lap = False
    while time.time() < end and not lap:
        lap = any("Push Scene" in l and "_Laptop" in l for l in g.take_log())
        if not lap: tc.run(g, 0.5)
    down = lap and not tc.power_briefing(g)                              # (False = it saw the pop itself)
    end = time.time() + 15
    while lap and not down and time.time() < end:
        down = any("Execute Pop Scene" in l for l in g.take_log())
        if not down: tc.run(g, 0.5)
    if not down: print("3. the restarted mission's briefing laptop: came up %s, went down %s" % (lap, down)); return res
    end = time.time() + 60
    while time.time() < end and hp() <= 0: tc.run(g, 1.0)
    # 3. a quicksave, the respawn given up, Load save
    tc.wait_limo(g); call("c47menu_sv_set_difficulty", 1); tc.run(g, 2.0)
    g.press("f5"); tc.run(g, 2.0)
    if hp() <= 0: print("3. no living 47 after Restart mission"); return res
    n += 1; kill(g); held = wait_hold(g, call); tc.run(g, 1.0); a = st()
    g.press("backspace"); up = wait_page(); b = st(); p0 = call("c47menu_gameover_presses")
    if (call("c47menu_gameover") >> 4) & 0xf != 0: g.press("arrowleft"); tc.run(g, 0.3)
    g.press("enter"); tc.run(g, 1.0); c = st(); p1 = call("c47menu_gameover_presses")
    print("3. respawn offer held %s, jingle %#x; page %s, jingle %#x; Load save: presses %#x -> %#x, 1 s later %#x" % (held, a, up, b, p0, p1, c))
    res["Load save stops it"] = held and a == 0x100 + n and up and b == 0x100 + n and p1 & 0xff == (p0 & 0xff) + 1 and c == n
    return res

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=600, own_profile=True, plugins=[ASI], sound="--nosound" not in sys.argv)
    import muteaudio
    peak = lambda: muteaudio.peak_pid(g.pid) or 0.0
    ok = False
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10); g.take_log()
        before = g.plugin_call(ASI, "c47menu_death_music")
        pk0 = []
        for _ in range(8): g.advance(0.25); pk0.append(peak())
        kill(g); pk1 = []; t = 0.0; w0 = time.time(); wall = []      # pk1: (seconds after the death, peak); wall: real seconds
        while t < STARTED_WITHIN_S - 1e-6: g.advance(STEP_S); t += STEP_S; pk1.append((t, peak())); wall.append(round(time.time() - w0, 2))
        a = g.plugin_call(ASI, "c47menu_death_music")
        dsm, duck = g.plugin_call(ASI, "c47menu_dsm"), g.plugin_call(ASI, "c47menu_ds_duck")   # playtest 030: the game ducked under the jingle
        while t < HEARD_WITHIN_S - 1e-6: g.advance(STEP_S); t += STEP_S; pk1.append((t, peak())); wall.append(round(time.time() - w0, 2))
        while t < STILL_PLAYING_AT_S - 1e-6: g.advance(STEP_S); t += STEP_S   # read at 9 s whatever HEARD_WITHIN_S is (mutation)
        b = g.plugin_call(ASI, "c47menu_death_music")
        # no save: the whole death scene runs first (DeathCamNoSaveSecs=0, ~20 s; test_game_over checks its length)
        while t < PAGE_WITHIN_S and g.plugin_call(ASI, "c47menu_gameover") & 0xf != 2: tc.run(g, STEP_S); t += STEP_S
        go = g.plugin_call(ASI, "c47menu_gameover") & 0xf
        page = []; end = time.time() + 3.0         # real time: the jingle over the page
        while time.time() < end: tc.run(g, 0.1); page.append(peak())
        over = go == 2 and max(page[len(page) // 3:]) > PEAK_MIN
        c = g.plugin_call(ASI, "c47menu_death_music")
        print("jingle state (starts | playing << 8 | in memory << 16): before %#x, 3 s after the death %#x, 9 s %#x, 3 real s later %#x" % (before, a, b, c))
        print("audio peaks of the game (0..1): 2 s before the death %s; after it %s" % ([round(x, 3) for x in pk0], [round(x, 3) for _, x in pk1]))
        print("real seconds after the death at those looks: %s" % wall)
        print("the mission-failed page is up at %.2f s: %s; peaks over it: %s -> %s" % (t, go == 2, [round(x, 2) for x in page], over))
        mem = bool(b >> 16 & 1)                    # read into memory before the death (no disk read at the death: 022 build)
        print("jingle read into memory before the death: %s" % mem)
        loud = [tt for tt, x in pk1 if x > PEAK_MIN and tt <= HEARD_WITHIN_S + 1e-6]
        heard = bool(loud) and max(pk0) < QUIET_MAX
        print("the jingle comes out of the game (peak meter): %s - first peak > %.2f at %s s after the death (limit %.1f s), max before %.3f (limit %.2f)" % (
              heard, PEAK_MIN, loud[0] if loud else "-", HEARD_WITHIN_S, max(pk0), QUIET_MAX))
        hooked = dsm & 0xf == 1
        ducked = not hooked or (duck & 0xffff >= 1 and struct.unpack("<h", struct.pack("<H", duck >> 16))[0] == -1500)
        print("game sound ducked under the jingle (dsmute hooked %s, %d buffers): ducks %d, level %d mB -> %s" % (
              hooked, dsm >> 16, duck & 0xffff, struct.unpack("<h", struct.pack("<H", duck >> 16 & 0xffff))[0], ducked))
        ok = ducked and heard and over and before & 0xffff == 0 and a & 0xffff == 0x101 and b & 0xffff == 0x101 and c & 0xffff == 0x101 and mem
        print("the jingle itself: %s" % ("ok" if ok else "FAIL"), flush=True)
        if ok:
            res = ends(g)
            for k, v in res.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
            ok = len(res) == 3 and all(res.values())
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
