"""Automated headless test: feature `quick_items` = no ([Menu] QuickItems=0) leaves the rest of c47menu whole.

items.rs cui_hook records the mission's UI object and counts its frames (CUI_PTR / CUI_FRAMES). It was installed only
with QuickItems=1, but the rating's play time, the slow-motion meter, the load replay (checkpoint.rs: 10 mission frames),
the F4 HUD key and the death hold read it. C1_2 started the real way, the build's own c47menu.ini with QuickItems=0 on top:
  1. the mission's UI is seen (c47menu_ctx) and the mission time counts.
  2. bullet time (F) drains the meter: with 10 % left it ends by itself and the time scale is 1.0 again.
  3. F4 hides the HUD (moved off screen: c47menu_hud_off bit 1), F4 again brings it back.
  4. F5, 47 moved 6 m and hurt, F9: the save is replayed within 90 s, 47 back within 50 cm with his health.
  5. 47 dies (GameOverScreen=0): the end is held with the message, Enter goes on to the laptop.
`--asi FILE`: another c47menu.asi (red run: a build without the fix must FAIL 1 - 4; of 1 only the UI object, the mission
time of c47menu_rating_get counted without the fix too, seen 2026-12-24).   exit 0 = pass
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
from test_death_wait import kill

RUN_ALONE = True      # real menu route
PLUG = os.path.join(TOOLS, "test-results", "quick_items_off_plugin")
KEYS = headless.Game.KEYS
KEYS.setdefault("f", (0x46, 0x21)); KEYS.setdefault("f4", (0x73, 0x3E))
SRC = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else tc.ASI

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    text = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    over = {"[Menu]": "QuickItems=0\nRating=1\nWaitAfterDeath=1\nGameOverScreen=0\nBulletTimeKey=70\n",
            "[SlowMo]": "Meter=1\nStart=50\nSeconds=3\n", "[HUD]": "HUDToggleKey=115\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    asi = make_plugin(); res = {}
    saves = os.path.join(headless.GAME, "C47Saves"); shutil.rmtree(saves, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    sm = lambda op, v=0: struct.unpack("<i", struct.pack("<I", call("c47menu_slowmo_test", op, v) & 0xffffffff))[0]
    health = lambda h: struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
    try:
        tc.to_mission(g); tc.wait_ready(g, False); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 1); tc.run(g, 1.0)           # Normal: a fresh profile is Professional (no saves)
        # 1. the UI object, the mission time
        cui = call("c47menu_ctx") & 0x7fffffff
        t0 = call("c47menu_rating_get", 11) / 10.0; tc.run(g, 3.0); t1 = call("c47menu_rating_get", 11) / 10.0
        print("mission UI %#x; mission time %.1f -> %.1f s" % (cui, t0, t1))
        res["the mission's UI is seen"] = cui != 0
        res["the mission time counts"] = t1 > t0 + 1.0
        # 2. the slow-motion meter
        sm(1, 10); g.press("f"); tc.run(g, 0.2); on = sm(2) / 1000.0
        end = time.time() + 8
        while time.time() < end and sm(2) < 500: tc.run(g, 0.1)
        print("F: time scale %.2f, then %.2f with the meter at %.1f, stops %d" % (on, sm(2) / 1000.0, sm(0, 1) / 10.0, sm(0, 3)))
        res["F gives bullet time"] = abs(on - 0.1) < 0.01
        res["the meter runs out and ends it"] = abs(sm(2) / 1000.0 - 1.0) < 0.01 and sm(0, 3) >= 1
        if sm(2) < 500: g.press("f"); tc.run(g, 0.3)                    # (red run: off by hand)
        # 3. F4
        g.press("f4"); tc.run(g, 2.0); off = call("c47menu_hud_off", 9)
        g.press("f4"); tc.run(g, 2.0); back = call("c47menu_hud_off", 9)
        print("F4: HUD state %d (3 = asked + moved off screen), again: %d" % (off, back))
        res["F4 hides the HUD and brings it back"] = off == 3 and back == 0
        # 4. F5 / F9
        h = g.hero(); p0 = np.array(g.hero_pos())
        tc.move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        g.p.write(h + 0x3024, struct.pack("<i", 90)); at = np.array(g.hero_pos())
        g.press("f5"); tc.run(g, 1.0); f5 = call("c47menu_sv_f5")
        tc.move(g, h, at + np.array([-600.0, 10.0, 0.0])); g.p.write(h + 0x3024, struct.pack("<i", 60)); g.advance(1.0)
        away = float(np.linalg.norm(np.array(g.hero_pos()) - at))
        n0 = (call("c47menu_checkpoint") >> 8) & 0xff; g.take_log(); g.press("f9"); s = time.time(); done = None
        while time.time() - s < 90 and g.alive():
            tc.run(g, 0.5); d = call("c47menu_checkpoint")
            if (d >> 8) & 0xff != n0 and d >> 28 == 0: done = time.time() - s; break
        tc.run(g, 1.0); g._hero = 0; h = g.hero()
        dist = float(np.linalg.norm(np.array(g.hero_pos()) - at)) if h else 9999.0; hp = health(h) if h else -1
        print("F5 (%d), 47 %.0f cm away; F9: %s; 47 %.0f cm from the saved spot, health %d (saved 90); plugin %#x"
              % (f5, away, "replayed after %.0f s" % done if done else "NOT replayed in 90 s", dist, hp, call("c47menu_checkpoint")))
        res["F9 replays the F5 save"] = done is not None and away > 300 and dist < 50 and hp == 90
        # 5. death
        if done is not None:
            g.take_log(); kill(g); g.advance(9.0)
            held = call("c47menu_death"); a = call("c47menu_toast", 0); g.advance(1.0); b = call("c47menu_toast", 0)
            g.press("enter"); lap = None
            for i in range(16):
                g.advance(0.5)
                if any("_Laptop" in l for l in g.take_log()): lap = 0.5 * (i + 1); break
            print("death: held %d, message frames %d -> %d; Enter -> %s" % ((held >> 8) & 1, a, b, "laptop after %.1f s" % lap if lap else "no laptop in 8 s"))
            res["death is held, Enter goes on"] = (held >> 8) & 1 == 1 and b > a and lap is not None
        res["alive"] = g.alive()
    finally:
        g.close(); shutil.rmtree(saves, ignore_errors=True)
    for k, v in res.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) == 8 and all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
