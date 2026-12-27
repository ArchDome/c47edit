"""Automated headless test: discrete saves (c47menu saves.rs, feature saves; spec section 8).

Real route (menu -> level list -> C1_2 -> laptop -> power), one game, difficulty Normal (c47menu_sv_set_difficulty):
  1. state A: 47 moved 3 m, health 90, the nearest NPC killed (Die native), 20 s of play (patrols walk off their
     start - a restart alone would put them back; NPCs are not teleported: vfunc 0x5a0 from Python NaNs them).
     Then F6 -> the save /
     load screen opens (game time frozen) -> Enter on "+ New save" -> Esc (time runs again).
     Expected: C47Saves\\m<level>_01.sav + .bmp (384x216, not black), 1 save used.
  2. state B: 47 moved 6 m away, a second NPC killed.
  3. F6 -> Down (the save) -> Enter (Load): the plugin loads it the checkpoint's way
     (restart under the curtain; the test presses the briefing laptop's power button like test_checkpoint).
     Expected: 47 within 50 cm of A with health 90, NPC 1 dead, NPC 2 (killed after the save) alive, >= 75 % of the
     walkers nearer their saved spot than their start, the plugin placed > 0 living characters.
  4. limits: Normal = 5 saves per mission (the loaded save counts 1 -> 4 more fit, then none: no "New save" row);
     Professional = F6 does not open the screen; Easy = saving allowed again.
`--stock`: without the plugin (expected to FAIL: F6 does nothing).
"""
import glob, os, shutil, sys, time, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from PIL import Image
import test_checkpoint as tc                      # chars, run, move, to_mission (same real route)

RUN_ALONE = True      # real menu route + wall-clock plugin logic
# mutate.py: saves off ([Saves] Enabled=0, saves.rs:146: sv_key / sv_tick return at once) -> F6 opens nothing -> red at
# "screen opens" / "save written" (the plugin stays loaded: every call() works)
MUTATE = [("feature_off", "saves")]
ASI = tc.ASI
headless.Game.KEYS["f6"] = (0x75, 0x40)
SAVES = os.path.join(headless.GAME, "C47Saves")

def save_files(ext="sav"):
    """The profile folders' save files (recursive), without the save browser's archive\\, loads\\ and Scenarios\\ (12-23)."""
    skip = ("archive", "loads", "scenarios")
    return [f for f in glob.glob(os.path.join(SAVES, "**", "*." + ext), recursive=True)
            if not any(p.lower() in skip for p in os.path.relpath(f, SAVES).split(os.sep)[:-1])]

def quick_saves(ext="sav"):
    """The F5 quicksave files: the old fixed slot 99, or (Q51, 12-23: every F5 a NEW save) any player slot whose Head.used
    has the quick tag (bit 16). `ext` "sav" / "bmp" / "*" (both)."""
    out = []
    for f in glob.glob(os.path.join(SAVES, "**", "m*_[0-9][0-9].sav"), recursive=True):
        slot = int(f[-6:-4])
        if slot == 0: continue
        if slot != 99:
            b = open(f, "rb").read(20)
            if len(b) < 20 or not struct.unpack("<5I", b)[4] & 0x10000: continue
        out += [f] if ext == "sav" else [f[:-3] + "bmp"] if ext == "bmp" else glob.glob(f[:-3] + "*")
    return out

def main():
    stock = "--stock" in sys.argv
    # --profiles: profile storage on ([Profiles] Enabled=1 PickAtStart=0, what armory / notoriety builds get since
    # 2026-12-12): the saves go to C47Saves\\<profile key>\\ and must work the same
    asi = ASI
    if "--profiles" in sys.argv:
        d = os.path.join(TOOLS, "test-results", "saves_profiles_plugin"); os.makedirs(d, exist_ok=True)
        shutil.copy2(ASI, os.path.join(d, "c47menu.asi")); asi = os.path.join(d, "c47menu.asi")
        open(os.path.join(d, "c47menu.ini"), "w").write("[Profiles]\nEnabled=1\nPickAtStart=0\n")
    shutil.rmtree(SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda name, *a: 0) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    checks = {}
    try:
        tc.to_mission(g)
        call("c47menu_sv_set_difficulty", 1)
        start = {nm: np.array(g.char_pos(t)) for nm, t in tc.chars(g).items()}   # where a fresh start puts everyone
        h = g.hero(); p0 = np.array(g.hero_pos())
        tc.move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        hp = np.array(g.hero_pos())
        near = sorted(tc.chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))
        (n1, t1), (n2, t2) = near[0], near[1]
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=t1)
        g.p.write(h + 0x3024, struct.pack("<i", 90))
        tc.run(g, 20.0)                                      # patrols walk off their start; thumbnails every 2 s
        tc.wait_limo(g)                                      # C1_2's limo window: F5/F6 saves are refused until the passengers left the car
        save_pos = np.array(g.hero_pos())
        at_save = {nm: np.array(g.char_pos(t)) for nm, t in tc.chars(g).items() if nm not in (n1, n2)}
        walked = [nm for nm, q in at_save.items() if nm in start and np.all(np.isfinite(q)) and np.linalg.norm(q - start[nm]) > 300]
        print("state A: 47 at %s, killed %s; %d characters walked > 3 m from their start" % (save_pos.round(), n1, len(walked)))
        g.press("f6"); tc.run(g, 1.5)
        gt0 = g.time(); tc.run(g, 1.0); gt1 = g.time()
        frozen = gt1 - gt0 < 0.05
        print("game time while the screen is up: %.3f -> %.3f (frozen: %s)" % (gt0, gt1, frozen))
        st = call("c47menu_sv_state"); shots = call("c47menu_sv_shots")
        print("screen: state %#x, thumbnails %d, screen frames %d" % (st, shots & 0xffff, shots >> 16))
        checks["screen opens"] = st & 1 == 1 and (shots >> 16) > 0 and frozen and (shots >> 16) > 0
        g.press("enter"); tc.run(g, 1.0)
        st = call("c47menu_sv_state")
        files = sorted(glob.glob(os.path.join(SAVES, "**", "*.*"), recursive=True))
        print("after Enter: state %#x (used %d, rows %d), files %s" % (st, (st >> 4) & 0xff, (st >> 16) & 0xff,
              [os.path.basename(f) for f in files]))
        sav = [f for f in files if f.endswith("_01.sav")]; bmp = [f for f in files if f.endswith("_01.bmp")]
        checks["save written"] = len(sav) == 1 and (st >> 4) & 0xff == 1
        if bmp:
            im = Image.open(bmp[0]); m = float(np.asarray(im.convert("L")).mean())
            print("thumbnail %s %dx%d, mean brightness %.1f" % (os.path.basename(bmp[0]), im.size[0], im.size[1], m))
            checks["thumbnail"] = im.size == (384, 216) and m > 15
        else: checks["thumbnail"] = False
        g.press("esc"); tc.run(g, 1.0)
        gt0 = g.time(); tc.run(g, 1.0); gt1 = g.time()
        print("game time after closing: %.3f -> %.3f" % (gt0, gt1))
        checks["screen closes"] = call("c47menu_sv_state") & 1 == 0 and gt1 - gt0 > 0.5
        # state B
        tc.move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.remote.call(die, (), this=t2); tc.run(g, 1.0)
        # load
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.press("f6"); tc.run(g, 1.5); print("load screen: state %#x" % call("c47menu_sv_state")); g.press("arrowdown"); tc.run(g, 0.4)
        print("before Load: ck %#x sv %#x hero hp %d" % (call("c47menu_checkpoint"), call("c47menu_sv_state"), struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]), flush=True)
        g.take_log(); g.press("enter")
        seen = []; t0 = time.time()
        for i in range(240):                                 # death screen, briefing laptop
            tc.run(g, 0.25); new = [l for l in g.take_log() if "cene" in l]; seen += new
            if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]): break
        tc.power_briefing(g)           # the laptop's power button starts the mission
        tc.run(g, 4.0); end = time.time() + 60
        while not stock and time.time() < end:
            if ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0 and (call("c47menu_sv_state") >> 28) == 0: break
            tc.run(g, 0.5)
        tc.run(g, 0.3)
        g._hero = 0
        h = g.hero(); p = np.array(g.hero_pos()); hp2 = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
        cs = tc.chars(g)
        dead = lambda nm: bool(cs.get(nm) and g.p.read(cs[nm] + 0x76e, 1)[0])
        d47 = float(np.linalg.norm(p - save_pos))
        # a fresh start would put the walkers back at their start; the load puts them where they were (then they
        # walk on - patrols move at once, so compare: nearer the saved spot than the start?)
        back = [nm for nm in walked if nm in cs and np.linalg.norm(np.array(g.char_pos(cs[nm])) - at_save[nm])
                < np.linalg.norm(np.array(g.char_pos(cs[nm])) - start[nm])]
        for nm in walked[:8]:
            if nm in cs: print("   %-28s %5.0f cm from its saved spot, %5.0f cm from its start" % (nm,
                np.linalg.norm(np.array(g.char_pos(cs[nm])) - at_save[nm]), np.linalg.norm(np.array(g.char_pos(cs[nm])) - start[nm])))
        dbg = call("c47menu_sv_dbg")
        print("after the load: 47 %.0f cm from A, health %d; %s dead %s, %s dead %s (killed after the save); %d of %d "
              "walkers nearer their saved spot than their start; plugin dbg %#x (loads %d, living placed %d)" % (d47, hp2,
              n1, dead(n1), n2, dead(n2), len(back), len(walked), dbg, (dbg >> 8) & 0xff, (dbg >> 16) & 0xff))
        checks["load restores"] = (d47 < 50 and hp2 == 90 and dead(n1) and not dead(n2) and (dbg >> 16) & 0xff > 0
                                   and len(walked) > 0 and len(back) >= 0.75 * len(walked))
        # limits
        st = call("c47menu_sv_state"); print("after the load: used %d, can save %d" % ((st >> 4) & 0xff, (st >> 3) & 1))
        made = 0
        for i in range(4):
            g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8)
            made += 1; g.press("esc"); tc.run(g, 0.8)
        st = call("c47menu_sv_state")
        nsav = len(save_files())
        print("Normal after %d more saves: used %d, can save %d, %d save files" % (made, (st >> 4) & 0xff, (st >> 3) & 1, nsav))
        checks["normal limit 5"] = (st >> 4) & 0xff == 5 and (st >> 3) & 1 == 0 and nsav == 5
        call("c47menu_sv_set_difficulty", 2)
        g.press("f6"); tc.run(g, 1.2)
        st = call("c47menu_sv_state"); print("Professional: F6 -> state %#x" % st)
        checks["professional none"] = not stock and st & 1 == 0 and (st >> 3) & 1 == 0
        if st & 1: g.press("esc"); tc.run(g, 0.6)
        call("c47menu_sv_set_difficulty", 0)
        st = call("c47menu_sv_state"); print("Easy: state %#x" % st)
        checks["easy unlimited"] = not stock and (st >> 3) & 1 == 1
    except OSError as e:
        print("the game ended early:", e)
    finally:
        try:
            ev = [e for e in (getattr(g, "_crash", None) or []) if isinstance(e, dict)]
            if not g.alive(): print("game gone; last debug events:", ev[-4:])
            print("last game log lines:"); [print("   ", l.rstrip()) for l in g.take_log()[-25:]]
        except Exception as e: print("crash info:", e)
        g.close()
        shutil.rmtree(SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-18s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 8 and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
