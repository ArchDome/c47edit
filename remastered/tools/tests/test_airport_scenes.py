"""In game (lockstep, muted, off-screen; the real menu route): airport mode (c47menu airport.rs) loads the airport's
scenes in place of Budapest's.

Setup: this checkout's TEST install gets C3_BudapestHotel/Airport.zip = clean C3_1 with 47's LevelControl class
switched to LevelControl5_2 (one tools/c47ed.py set op: easy to tell apart in game, C5_2's class makes no objectives),
plus Airport_Laptop.zip / Airport_Pre.zip = copies of C3_1's. A private c47menu copy runs with
[Menu] AirportMission=1, AirportMissionActive=1. Main menu -> level list -> click Budapest (C3_1) -> its briefing
laptop -> the power button -> the mission.
Pass: the engine pushed C3_BudapestHotel\\Airport_Pre and C3_BudapestHotel\\Airport (its log; the briefing laptop is
not a scene load on this route - it comes from inside the _Pre scene - only the death / fail route loads "..._Laptop"
by name), the live
LevelControl is C5_2's, 47 is in the world, and the plugin counted the rewrites. The files are removed afterwards.
--stock: AirportMission=0 (no hook): Budapest loads as always -> expected FAIL.   exit 0 = pass
"""
import os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47ed as E
from objectives_probe import find_level_control, read_tables

MUTATE = [("ini", "c47menu", "Menu", "AirportMission", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
OUT = os.path.join(TOOLS, "test-results")
POWER = (503, 413)                                   # laptop power button (re/menu_smoke.py)
CH = os.path.join(headless.GAME, "C3_BudapestHotel")
FILES = ["Airport.zip", "Airport_Laptop.zip", "Airport_Pre.zip"]


def make_airport():
    lv = E.replay({"base": "C3_BudapestHotel/C3_1.zip", "ops": []})
    routs = E.resolve(lv, "Characters/Hero/Ground").get("Routs")
    j = {"name": "airport_test", "base": "C3_BudapestHotel/C3_1.zip", "out": "C3_BudapestHotel/Airport.zip",
         "ops": [{"op": "set", "obj": "Characters/Hero/Ground", "member": "Routs",
                  "value": routs.replace("LevelControl3_1", "LevelControl5_2")}]}
    E.build(j, os.path.join(CH, "Airport.zip"))
    for src, dst in (("C3_1_Laptop.zip", "Airport_Laptop.zip"), ("C3_1_Pre.zip", "Airport_Pre.zip")):
        shutil.copyfile(os.path.join(CH, src), os.path.join(CH, dst))


def plugin(on):
    d = os.path.join(OUT, "airport_plugin_%d" % on); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nAirportMission=%d\nAirportMissionActive=1\n" % on)
    return os.path.join(d, "c47menu.asi")


def main():
    stock = "--stock" in sys.argv
    make_airport()
    asi = plugin(0 if stock else 1)
    ok = False
    try:
        g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
        try:
            g.capture_log()
            g.advance(3)
            st0 = g.plugin_call(asi, "c47menu_airport")
            print("at boot: hooked %d, loads seen %d" % (st0 >> 1 & 1, st0 >> 24 & 0xff))
            g.menu_start_level("C3_1")
            st1 = g.plugin_call(asi, "c47menu_airport")
            print("on the laptop: hooked %d, loads seen %d, rewrites %d" % (st1 >> 1 & 1, st1 >> 24 & 0xff, st1 >> 8 & 0xff))
            log = g.take_log()
            g.menu_click(*POWER); g.advance(10)
            log += g.take_log()
            pushed = [l.split(")")[-1].replace("Execute Push Scene", "").strip() for l in log if "Push Scene" in l]
            for _ in range(2):                           # a mission intro cut sequence: skip it
                try: pos = [round(v) for v in g.hero_pos()]
                except Exception: pos = [0, 0, 0]
                if pos != [0, 0, 0]: break
                g.press("esc"); g.advance(4)
            hero = pos != [0, 0, 0]
            lc = find_level_control(g)
            objs, _, _ = read_tables(g)
            st = g.plugin_call(asi, "c47menu_airport")
            low = [p.lower() for p in pushed]
            airport_pre = any(p.endswith("airport_pre") for p in low)
            airport = any(p.endswith("\\airport") or p.endswith("/airport") for p in low)
            print("pushed: %s" % " -> ".join(pushed))
            print("plugin: on %d hooked %d mode %d, rewrites %d, missing %d, loads seen %d" % (
                st & 1, st >> 1 & 1, st >> 2 & 1, st >> 8 & 0xff, st >> 16 & 0xff, st >> 24 & 0xff))
            print("LevelControl %s, objectives %s, 47 at %s" % (lc and lc[0], [o for o, _ in (objs or [])], pos))
            ok = g.alive() and airport_pre and airport and hero and lc is not None and lc[0] == "C5_2" and (st >> 8 & 0xff) >= 2
        finally:
            g.close()
    except Exception as e:
        print("error:", type(e).__name__, str(e)[:200])
    finally:
        for f in FILES:
            for _ in range(20):
                try:
                    if os.path.exists(os.path.join(CH, f)): os.remove(os.path.join(CH, f))
                    break
                except PermissionError: time.sleep(1)
    print("airport scenes: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
