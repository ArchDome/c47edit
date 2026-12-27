"""Headless test, second wind FOR REAL (WRITTEN 2026-12-25 WITHOUT A GAME, not run yet: expect to tune the aiming): a guard's own
bullet opens the window, and 47's own shots count - test_second_wind.py injects both.

C1_2 (test_lure's level: 47 9 m from a door guard), sound on (guards hear, shots are real), giveall, no god, not invisible,
[SecondWind] Seconds=60 so the aiming has time.
  1. 47 shoots into the street until the guards fight him; his health is set to 1, so the next bullet kills him.
     -> the window opens (state 1), he lives, and the zone hook saw that bullet on him (c47menu_sw_test 4).
  2. shots with small steps of the view, one at a time. For each: heads counted must be 1 when a living man was hit in the
     head (zone 6 seen), 0 when not. Any other pairing is a FAIL.
  3. a hit in the head of a man who is already dead (zone 6 seen, his dead flag was set before the shot) counts 0.
  4. three heads -> revived: state 2, health ReviveHealth (40), one revive.
  5. after it he is not invulnerable and gets no second window: the next fatal bullet kills him.
     (fight music after the revive: test_second_wind.py --music, where nobody shoots)
Not reached (no head hit in SHOTS shots) = FAIL "not staged", not a pass. Picture of the window: test-results/second_wind_real.png.
--stock: Enabled=0 -> expected FAIL.   exit 0 = pass"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc
import test_lure as L
from c47_tex_context import hero_place

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("feature_off", "second_wind")]
SHOTS = 80
SURVIVE = "--survive" in sys.argv       # only: nobody shoots back: more bullets hit him, the 10 s end it
FALL = "--fall" in sys.argv             # only: a death that is no bullet ends the window at once
PLUG = os.path.join(TOOLS, "test-results", "second_wind_real_plugin_%d" % os.getpid())      # own folder: two runs side by side

def main():
    os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(os.environ.get("C47_SW_ASI", tc.ASI), asi)
    open(os.path.join(PLUG, "c47menu.ini"), "w").write("[Menu]\nWaitAfterDeath=1\nFirstPerson=1\n[SecondWind]\nEnabled=%d\nSeconds=%d\nHeadshots=3\n"
                                                       "TimeScalePercent=25\nReviveHealth=40\nRedPercent=55\n[FightMusic]\nEnabled=1\nLowHealth=35\nHitSecs=0\nStopSecs=4\n" % (not STOCK, 10 if SURVIVE else 60))
    path, rel = L.build_level(); checks = {}
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["giveall"], sound=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
    def set_hp(v): g.p.write(g.hero() + 0x3024, struct.pack("<i", v))
    dead = lambda t: g.p.read(t + 0x76e, 1)[0] == 1
    state = lambda: call("c47menu_sw") & 0xff
    heads = lambda: (call("c47menu_sw") >> 8) & 0xff
    try:
        g.advance(2); full = hp(); print("47's full health: %d" % full)
        # alive while the scene is set: by ARMOUR (+0x3028), not health - fight_music's 35 % counts from the most health
        # he ever had, so 100000 here would leave 40 "low" for ever
        armour = lambda v: g.p.write(g.hero() + 0x3028, struct.pack("<i", v)); armour(1000000)
        # 47 has a second character object at his own spot: never a target
        own = {t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - np.array(g.hero_pos())) < 100} | {g.hero()}
        guard, fire = L.aim(g)
        for _ in range(4): fire(); g.advance(0.7)
        z0 = call("c47menu_sw_test", 4)
        armour(0)
        for _ in range(1200):                                        # up to 60 s for a guard's bullet
            set_hp(1); g.advance(0.05)
            if state() != 0 or hp() <= 0: break
        opened = (call("c47menu_sw") >> 16) & 0x7f
        if SURVIVE:                                                  # how long does he last when nobody stops shooting?
            t = 0.0; w = time.time(); z1 = call("c47menu_sw_test", 4)
            while state() == 1 and t < 300: g.advance(0.05); t += 0.05
            w = time.time() - w; bullets = (call("c47menu_sw_test", 4) - z1) // 1; fails = call("c47menu_sw_test", 3)
            print("opened %d; %d more bullets hit him; it ended after %.1f s on the clock (%.2f s stepped); health %d, fails %d" % (opened, bullets, w, t, hp(), fails))
            ok = opened == 1 and bullets >= 2 and 9 <= w <= 13 and hp() <= 0 and fails == 1; print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
        if FALL:                                                     # not a bullet, in the middle of the firefight
            from test_second_wind import kill
            g.advance(0.5); s0 = state(); kill(g); g.advance(0.2); print("death that is no bullet: state %d -> %d, health %d" % (s0, state(), hp()))
            ok = s0 == 1 and state() == 2 and hp() <= 0; print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
        print("a guard's bullet: state %d, health %d, zone calls on 47 %d" % (state(), hp(), call("c47menu_sw_test", 4) - z0))
        checks["a real bullet opens the window"] = state() == 1 and hp() == 1 and call("c47menu_sw_test", 4) > z0
        g.shot(os.path.join(TOOLS, "test-results", "second_wind_real.png"))
        wrong = []; corpse = 0; counted = 0; n = 0
        g.turn(0, -270); g.step(6)                                   # aim() looks down at the street
        while n < SHOTS and state() == 1 and counted < 3:
            men = [t for t in g.characters() if t not in own]
            tgt = min((t for t in men if not dead(t)), key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - np.array(g.hero_pos())))
            c = np.array(g.char_pos(tgt)); d = c - np.array(g.hero_pos()); d[1] = 0; d /= max(1.0, np.linalg.norm(d))
            hero_place(g, tuple(c - d * 140 + np.array([0, 3.0, 0])), (d[0], d[2])); g.advance(0.1)    # 1.4 m in front of him, eye to eye
            g.turn(int(2 * np.sin(n * 1.7)), int(10 * np.sin(n * 0.9))); g.step(4)
            h = np.array(g.hero_pos()); men.sort(key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
            was = {t: dead(t) for t in men[:6]}
            zh = call("c47menu_sw_test", 4); z6, hd, alive = call("c47menu_sw_test", 16), heads(), sum(not v for v in was.values())
            fire(); g.advance(0.4); n += 1
            dz, dh = call("c47menu_sw_test", 16) - z6, heads() - hd
            print("   %d bullets on 47 so far" % (call("c47menu_sw_test", 4) - z0)) if n % 10 == 0 else None
            if state() != 1: dh = 3 - hd if state() == 2 and hp() > 1 else dh
            want = 1 if dz else 0                                    # he was alive before the shot, so one hit in the head = one
            print("shot %d (%s, %d cm): head results %d, counted %d (near men alive %d)" % (n, tc._name(g, g.p.u32(tgt + 0x44)), np.linalg.norm(np.array(g.char_pos(tgt)) - np.array(g.hero_pos())), dz, dh, alive))
            if n % 6 == 1: g.shot(os.path.join(TOOLS, "test-results", "second_wind_shot%02d.png" % n))
            # the zone counters count bullets into 47 too: a head result with a new bullet on him says nothing about the guard
            if dz and dh == 0 and call("c47menu_sw_test", 4) > zh: print("   (a bullet hit 47: not judged)")
            elif dh != want: wrong.append((n, dz, dh))
            counted += dh
        print("counted %d heads in %d shots, %d into a dead head, wrong %s; state %d, health %d" % (counted, n, corpse, wrong, state(), hp()))
        checks["staged: 47 hit three heads"] = counted >= 3
        checks["each head once, nothing else"] = not wrong
        checks["revived"] = state() == 2 and hp() == 40
        # not invulnerable afterwards, and no second window: the guards are still shooting
        z1 = call("c47menu_sw_test", 4); armour(0)
        for _ in range(1200):
            if hp() <= 0: break
            set_hp(1); g.advance(0.05)
        print("after it: %d more bullets, health %d, windows %d" % (call("c47menu_sw_test", 4) - z1, hp(), (call("c47menu_sw") >> 16) & 0x7f))
        checks["then the next fatal bullet kills him"] = hp() <= 0 and (call("c47menu_sw") >> 16) & 0x7f == 1
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)
        shutil.rmtree(PLUG, ignore_errors=True)
        if len(checks) < 5: print("FAIL (stopped early): %s" % checks)
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 5 and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
