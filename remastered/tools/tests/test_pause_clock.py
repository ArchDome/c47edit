"""Automated test (a3-clock 2026-12-24): an Esc pause does not wipe the guards' suspicion or restart the rating's copy.

The engine's clock (sysinterface+0x37c5) is the top scene's: with the pause hub up it reads the hub's own time from 0,
and closing the hub gives the mission's clock back where it stood (tools/scratch/clock_pause_probe.py). c47menu's
overlay runs in the hub too: suspicion.rs sus_decay took the hub's 0 for "a new level" and emptied every watcher (the
meter gone after any pause), rating.rs rt_draw started a new copy (c47menu_rating_backs). The fix: common/clock.rs holds
c47menu's clock (sus_now) still from the hub's load until the mission runs frames again.

Live (headless, muted, god 1, the four plugins; C1_2 by test_checkpoint.to_mission, the route of the probe: a level
loaded straight has no pause hub, and 12-24 Esc opened none in a menu-started C4_1 either. `--c4`: C4_1, 47 in his
jungle suit as test_detection_arrows, [Spotting] StillPercent=40 - part 1 raises a meter there, but 12-24 the hub did
not open (FAIL as not covered: open). In C1_2 part 1 finds no soldier and the meter is printed as NOT covered, the
rest is judged. 12-24: PASS (rating restarts 3 -> 3, held 1 / 0); --stock FAIL (3 -> 4, held 0)):
  1. 47 is put 1200 cm in front of a Colombian soldier (the next one if he doesn't see him in 4 s) until the meter
     (c47menu_sus[4], the top watcher x 1000) reaches 300, then out of everyone's sight (60 m behind him, 30 m up; the
     meter must stop rising there) and Esc at once.
  2. The hub is up 3 s: the last scene loaded is OptionsScreen and the engine's clock reads the hub's time (it went
     back) - else the pause was not made (FAIL as not covered).
  3. Esc again, 0.5 s: the engine's clock is the mission's again (past where it stood).
Judged: c47menu_clock_held = 1 in the hub and 0 after; the meter after the hub >= half of what it was before it (the
decay is 0.15/s after 1.5 s unseen: a wiped watcher reads 0); c47menu_rating_backs unchanged over the pause.
--stock / MUTATE env C47MENU_CLOCK_RAW=1: the raw clock (as before): expected FAIL (meter 0, a rating restart).
About 1 min, one game.
"""
import math, os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import detection_rig as R
import shutil
sys.path.insert(0, HERE)
import test_checkpoint as tc

STOCK = "--stock" in sys.argv
LEVEL = "C4_1" if "--c4" in sys.argv else "C1_2"    # 12-24: Esc opened no hub in C4_1 started through the menus
MUTATE = [("env", "C47MENU_CLOCK_RAW", "1")]
GUARDS = ("ColumbianSoldier", "ColumbianOfficer")   # (the game spells it so: test_detection_arrows)
CLOCK = 0x37c5
D = 1200.0
results = {}

def check(name, ok, detail=""):
    results[name] = bool(ok); print("%-64s %s  %s" % (name, "ok" if ok else "FAIL", detail)); sys.stdout.flush()

def main():
    if STOCK: os.environ["C47MENU_CLOCK_RAW"] = "1"
    asi = R.plugin_dir("pause_clock_stock" if STOCK else "pause_clock", {"StillPercent": 40, "PeripheryPercent": 100, "Level": "C4_1"}, "Rating=1\n")
    d = os.path.dirname(asi); PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
    for n in ("c47turn", "c47gfx", "c47hud"): shutil.copy2(os.path.join(PL, n + ".asi"), d)
    others = [os.path.join(d, n + ".asi") for n in ("c47turn", "c47gfx", "c47hud")]
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=180, own_profile=True, plugins=others[:1] + [asi] + others[1:])
    try:
        call = lambda name, *a: g.plugin_call(asi, name, a)
        a_sus = R.sym(g, asi, "c47menu_sus")
        sus = lambda: struct.unpack("<16I", g.p.read(a_sus, 64))
        clock = lambda: struct.unpack("<d", g.p.read(g.sysinterface() + CLOCK, 8))[0]
        scene = lambda: g.p.read(call("c47menu_airport_last"), 64).split(b"\0")[0].decode("latin-1")
        if LEVEL == "C1_2": tc.to_mission(g); tc.wait_limo(g)
        else: g.capture_log(); g.menu_start_level(LEVEL); g.advance(4); g.briefing_power(); g.advance(10)   # the laptop: power
        for _ in range(20):                                       # an intro sequence: until 47 is up
            try: g._hero = 0; g.hero(); break
            except Exception: g.advance(1.0)
        c0 = call("c47menu_cutscene") & 0xffff; w0 = time.time()     # the intro sequence: to its end (no detection in it)
        while time.time() - w0 < 90:
            g.advance(2.0); c = call("c47menu_cutscene") & 0xffff
            if c == c0 and time.time() - w0 > 6: break
            c0 = c
        g.advance(2.0); g._hero = 0
        hero = g.hero()
        print("scene hook on: %s, last scene %r" % (bool(call("c47menu_airport") & 2), scene()))
        cands = [t for t in g.characters() if t != hero and (R.name_of(g, t) or "").startswith(GUARDS)
                 and "Heli" not in R.state(g, t)]
        def placed(t):
            try: g.char_pos(t); R.view_dir(g, t); return True
            except OSError: return False                          # not in the world (yet)
        cands = [t for t in cands if placed(t)]
        if R.outfit(g, hero) != "Jungle": cands = []                  # (C1_2: the meter part is not covered)
        # 1. a soldier's meter to 0.3, then 47 out of sight and Esc
        def away(t):
            gp = g.char_pos(t); fx, fz = R.view_dir(g, t)
            R.place(g, (gp[0] - fx * 6000, gp[1] + 3000, gp[2] - fz * 6000))
        A = None
        for t in cands[:12]:
            if not placed(t): continue
            gp = g.char_pos(t); fx, fz = R.view_dir(g, t)
            pos = (gp[0] + fx * D, gp[1] + 150.0, gp[2] + fz * D)
            if any(placed(o) and R.hdist(g.char_pos(o), pos) < D - 50 for o in cands if o != t): continue
            R.place(g, pos, math.degrees(math.atan2(-fz, -fx))); g.step(2)
            t0 = g.time()
            while g.time() - t0 < 8.0 and sus()[4] < 300: g.step(1)
            if sus()[4] >= 300: A = t; break
            if placed(t): away(t)
            g.advance(1.0)
        if A is None:                                             # the clock / rating part still runs (printed)
            print("no soldier's meter reached 0.3: the meter is NOT covered this run")
        else: away(A); g.step(2)
        for _ in range(30):                                        # the meter stops rising (nobody sees him)
            a = sus()[4]; g.step(3)
            if sus()[4] <= a: break
        m0 = sus()[4]; n0 = sus()[11]; b0 = call("c47menu_rating_backs"); t0 = clock()
        print("watcher %s: meter %d, watchers %d, clock %.2f, rating restarts %d" % (A and R.name_of(g, A), m0, n0, t0, b0))
        g.press("esc"); g.advance(3.0)
        h_scene, h_clock, h_held, h_backs = scene(), clock(), call("c47menu_clock_held"), call("c47menu_rating_backs")
        print("hub: scene %r, engine clock %.2f, held %d, rating restarts %d, meter %d" % (h_scene, h_clock, h_held, h_backs, sus()[4]))
        check("coverage: the pause hub was up (OptionsScreen, the clock went back)", h_scene.lower() == "optionsscreen" and h_clock < t0 - 0.5,
              "%r %.2f < %.2f" % (h_scene, h_clock, t0))
        g.press("esc"); g.advance(0.5)
        a_clock, a_held, a_backs = clock(), call("c47menu_clock_held"), call("c47menu_rating_backs")
        m1 = sus()[4]
        print("after: engine clock %.2f, held %d, rating restarts %d, meter %d, watchers %d" % (a_clock, a_held, a_backs, m1, sus()[11]))
        check("coverage: the hub closed (the mission's clock is back)", a_clock > t0, "%.2f > %.2f" % (a_clock, t0))
        check("c47menu's clock held while the hub was up", h_held == 1, "held %d" % h_held)
        check("... and running again after it", a_held == 0, "held %d" % a_held)
        if A is not None: check("the meter kept over the pause (>= half)", m1 * 2 >= m0, "%d -> %d" % (m0, m1))
        check("no rating restart over the pause", a_backs == b0, "%d -> %d" % (b0, a_backs))
    finally:
        g.close()
    ok = len(results) >= 5 and all(results.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
