"""Playtest 004: "CRASH loading a checkpoint" - reproduce on C1_4 (the level the owner was playing).

Real route (menu -> level list -> C1_4 -> briefing laptop -> power), with the crash catcher (debugger from start).
  mode "file" <ck.bin>: put that checkpoint file in the test install first, then F8 (no F5)
  mode "f5": F5 in the mission, move 47, F8
Prints each scene push, the plugin's checkpoint state and, if the game dies, where (CRASHLOG).
usage: python ck_crash_c1_4.py file <path>  |  python ck_crash_c1_4.py f5 [give...]   (+ --wide: h1w, --sound)
"""
import os, sys, time, shutil, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
os.environ["C47_CRASHLOG"] = "1"
import headless
import test_checkpoint as tc
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
PLUGINS = [os.path.join(PL, n) for n in ("c47hud.asi", "c47turn.asi", "c47menu.asi")]
ASI = PLUGINS[-1]
WIDE = "--wide" in sys.argv; SOUND = "--sound" in sys.argv
sys.argv = [a for a in sys.argv if a not in ("--wide", "--sound")]
if WIDE:
    import uuid
    _d = os.path.join(headless.RUNS, "ckc_" + uuid.uuid4().hex[:6]); os.makedirs(_d)
    for n in ("h1w.asi", "h47.ini"): shutil.copy2(os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts", n), _d)
    PLUGINS = [os.path.join(_d, "h1w.asi")] + PLUGINS
POWER = (503, 413)

def run(g, secs):
    end = time.time() + secs
    while time.time() < end and g.alive(): g.step(1); time.sleep(0.02)

def main():
    mode = sys.argv[1]
    ck = os.path.join(headless.GAME, "c47_checkpoint.bin")
    if os.path.exists(ck): os.remove(ck)
    if mode == "file": shutil.copy2(sys.argv[2], ck)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=PLUGINS, sound=SOUND, **({"res": "1280x720"} if WIDE else {}))
    try:
        g.capture_log()
        g.menu_start_level("C1_4"); g.menu_click(*POWER); g.advance(10)
        print("in mission, 47 at", [round(v) for v in g.hero_pos()])
        if mode == "f5":
            for t in sys.argv[2:]: tc.give(g, t); g.advance(0.5)
            print("inventory:", [(m, a) for _, m, a in tc.inventory(g)])
            g.press("f5"); run(g, 1.0)
            print("ck items dbg %#x" % g.plugin_call(ASI, "c47menu_ck_items"))
        run(g, 1.0); g.take_log(); g.press("f8")
        t0 = time.time(); seen = []
        while time.time() - t0 < 90 and g.alive():
            run(g, 0.25)
            for l in g.take_log():
                if "cene" in l: print("  %5.1f %s" % (time.time() - t0, l.rstrip())); seen.append(l)
            if any(l.rstrip().endswith("C1_4_Laptop") for l in seen[-3:]) and any("Prescene push" in l for l in seen): break
        if g.alive():
            g.advance(3); g.press("esc"); g.advance(1)
            run(g, 15)
        if g.alive():
            d = g.plugin_call(ASI, "c47menu_checkpoint")
            print("alive; ck %#x prints %#x items %#x" % (d, g.plugin_call(ASI, "c47menu_ck_prints"), g.plugin_call(ASI, "c47menu_ck_items")))
            g._hero = 0; print("47 at", [round(v) for v in g.hero_pos()])
            print("inventory:", [(m, a) for _, m, a in tc.inventory(g)])
        else:
            print("GAME DIED")
    finally:
        g.close()
        if os.path.exists(ck): os.remove(ck)

if __name__ == "__main__":
    main()
