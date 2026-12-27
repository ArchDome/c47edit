"""Automated headless test: playtest 022 rating items (plugins/c47menu slowmo.rs, badass.rs live HUD, rating.rs).
Muted, off-screen, 60 fps lockstep; no clicks or Esc. C1_2 started the real way, c47menu with Rating=1,
[Menu] LiveTimer=1 LiveStats=1, [SlowMo] Meter=1 Start=50 Seconds=3:
  1. the mission time keeps counting in play; the menus do NOT restart it (owner, 022: the menu's time started from
     0 on every open): with the pause-menu block up (forced: the harness can't open Esc or the in-mission laptop) the
     time shown is the time before it opened and holds there; back in play it goes on.
  2. in game: the live timer + stats box (top centre) and the meter (bottom left) are drawn; screenshot
     test-results/slowmo_hud.png.
  3. bullet time (F = the engine's SlowMotion, time scale 0.1) drains the bar; with 10 percent left it runs out
     and the time scale goes back to 1.0 by itself.
  4. F with an empty bar: no bullet time (the scale is back at 1.0 within a few frames).
  5. a headshot kill (shot + hit through the real hit path, as test_badass_rating) refills Headshot=70 percent (the build's ini; 35 before 12-23);
     F then gives bullet time again (0.1) - the engine's toggle still works after the meter ended it.
`--stock`: no plugin -> expected FAIL.   exit 0 = pass
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "slowmo_plugin")
MUTATE = [("ini", "c47menu", "SlowMo", "Meter", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)
HEAD_CM = (172, 168, 176, 164, 180)
headless.Game.KEYS.setdefault("f", (0x46, 0x21)); headless.Game.KEYS.setdefault("i", (0x49, 0x17))   # I = the laptop (camera.rs)

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingScreen=1\nRatingCircle=1\nWaitAfterDeath=1\nLiveTimer=1\nLiveStats=1\nBulletTimeKey=70\n",
            "[SlowMo]": "Meter=1\nStart=50\nSeconds=3\n"}   # the refill table: the build's own (owner 12-23: 2x)
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    asi = make_plugin()
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda name, *a: -1) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    sm = lambda op, v=0: struct.unpack("<i", struct.pack("<I", call("c47menu_slowmo_test", op, v) & 0xffffffff))[0]
    fill = lambda: sm(0, 1) / 10.0
    scale = lambda: sm(2) / 1000.0
    res = {}
    try:
        tc.to_mission(g); tc.run(g, 3.0)
        call("c47menu_sv_set_difficulty", 2); tc.run(g, 1.0)   # Professional: no passive refill (12-23) to blur the numbers
        tc.wait_limo(g)
        tc.run(g, 4.0)
        # 1. the time in the laptop
        # (the harness cannot open the in-mission laptop or the Esc menu - test_laptop_remember: the pause-menu
        #  block is forced on instead; rt_draw shows the same held stats for both)
        t_play = call("c47menu_rating_get", 11) / 10.0
        call("c47menu_badass_test", 4, 1, 0, 0); tc.run(g, 0.5)
        t_hub = call("c47menu_rating_get", 11) / 10.0
        tc.run(g, 2.0)
        t_hub2 = call("c47menu_rating_get", 11) / 10.0; ms_hub = call("c47menu_badass_get", 11) / 1000.0
        g.shot(os.path.join(OUT, "slowmo_pause_time.png"))
        call("c47menu_badass_test", 4, 0, 0, 0); tc.run(g, 1.0)
        t_back = call("c47menu_rating_get", 11) / 10.0
        print("time in play %.1f s; pause block: %.1f s, 2 s later %.1f s (counter %.1f s); back in play %.1f s"
              % (t_play, t_hub, t_hub2, ms_hub, t_back))
        res["time counts in play"] = t_play > 2.0
        res["pause block shows the mission time (no restart)"] = t_hub >= t_play - 0.5 and t_hub > 2.0
        res["pause block holds the last played time"] = abs(t_hub2 - t_hub) < 0.05
        res["time goes on after the menu"] = t_back >= t_hub
        # 2. the HUD items
        d0 = (sm(0, 6), call("c47menu_badass_test", 5, 9, 0, 0))
        tc.run(g, 1.0)
        d1 = (sm(0, 6), call("c47menu_badass_test", 5, 9, 0, 0))
        g.shot(os.path.join(OUT, "slowmo_hud.png"))
        print("meter frames drawn %d -> %d, live box %d -> %d, fill %.1f" % (d0[0], d1[0], d0[1], d1[1], fill()))
        res["meter drawn"] = d1[0] > d0[0]
        res["live timer / stats drawn"] = d1[1] > d0[1]
        res["bar starts at Start=50"] = abs(fill() - 50.0) < 1.0
        # 3. bullet time drains, runs out
        sm(1, 10)
        g.press("f"); tc.run(g, 0.2)
        s_on = scale(); f_on = fill()
        end = time.time() + 6
        while time.time() < end and scale() < 0.5 and not stock: tc.run(g, 0.1)
        print("F: scale %.2f fill %.1f -> after the bar ran out: scale %.2f fill %.1f, stops %d" % (s_on, f_on, scale(), fill(), sm(0, 3)))
        res["F gives bullet time"] = abs(s_on - 0.1) < 0.01
        res["bar drains in bullet time"] = f_on < 10.0
        res["empty bar ends bullet time"] = abs(scale() - 1.0) < 0.01 and fill() == 0.0 and sm(0, 3) >= 1
        # 4. F with an empty bar
        g.press("f"); tc.run(g, 0.3)
        print("F with an empty bar: scale %.2f" % scale())
        res["no bullet time with an empty bar"] = abs(scale() - 1.0) < 0.01
        if abs(scale() - 1.0) >= 0.01: sm(3, 1000)
        # 5. a headshot kill refills
        p0 = np.array(g.hero_pos())
        cs = sorted([(n, t) for n, t in tc.chars(g).items() if not g.p.read(t + 0x76e, 1)[0]
                     and not n.lower().startswith(("bluelotus", "limodriver"))],
                    key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - p0))
        tl = cs[0][1]; wref = call("c47menu_disarm_gunref", tl); cm = list(HEAD_CM)
        r0 = sm(0, 4)
        for i in range(12):
            call("c47menu_badass_test", 1, 0, 0, 0); tc.run(g, 0.1)
            call("c47menu_badass_test", 2, tl, wref, cm[0]); tc.run(g, 0.6)
            if g.p.read(tl + 0x76e, 1)[0]: break
            if call("c47menu_badass_test", 5, 2, 0, 0) != 6 and len(cm) > 1: cm.pop(0)
        tc.run(g, 1.5)
        print("after a headshot kill (%s): fill %.1f, refills %d -> %d, last +%.1f, hs kills %d"
              % (cs[0][0], fill(), r0, sm(0, 4), sm(0, 5) / 10.0, call("c47menu_badass_get", 5)))
        res["headshot kill refills 70 (2x)"] = abs(fill() - 70.0) < 1.0
        # the kill was the rating's kill too: its own poll must not pay a second time
        tc.run(g, 2.0)
        res["paid once"] = abs(fill() - 70.0) < 1.0
        g.press("f"); tc.run(g, 0.2)
        s2 = scale()
        print("F after the refill: scale %.2f" % s2)
        res["F gives bullet time again"] = abs(s2 - 0.1) < 0.01
        if abs(s2 - 1.0) > 0.01: g.press("f"); tc.run(g, 0.2)
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
