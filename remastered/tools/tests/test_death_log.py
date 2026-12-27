"""Automated headless test: no garbage health in the playtest log after a death (c47menu playtest.rs hero_live; playtest 042
log 12:31:42: "47 died, health -4142893 (was -3)", "-16711423", "-16710390" within a second of the real death).

The debug log reads 47 through a pointer it refreshes once a second; when the mission ends, 47 is freed and the memory is
something else's until the next refresh.
1. C1_2 by the real route, PlaytestDebug=1: the pointer is set to a readable block that is not a 47 (no player vtable, health
   -4142893, position 1e9) through the test export c47menu_pt_test_hero before each of 12 frames: no
   "died" / "hit" event, no such "hp" or position in the log. (An F12 snapshot looks 47 up afresh: not at risk.)
2. The log finds the real 47 again (his health in the position lines), then he dies and Enter 2.5 s later ends the
   camera: over the laptop's first seconds the log holds exactly one death, and no health outside -1000..1000.
"""
import glob, json, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
from test_death_wait import kill, ASI

RUN_ALONE = True      # real menu route, wall-clock log timing
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]
BAD = -4142893

def main():
    d = os.path.join(TOOLS, "test-results", "death_log"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=1\nDeathCamSecs=4\n")
    feed = os.path.join(headless.GAME, "Feedback"); shutil.rmtree(feed, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=[asi])
    checks = {}
    def lines():
        out = []
        for p in glob.glob(os.path.join(feed, "session_*.jsonl")):
            for l in open(p, encoding="latin-1"):
                try: out.append(json.loads(l))
                except ValueError: pass                       # the line being written now
        return out
    wild = lambda ls: [l for l in ls if abs(l.get("hp", 0)) > 1000 or abs(l.get("x", 0.0)) > 1e8
                       or (l.get("e") in ("death", "hit") and any(abs(int(w)) > 1000 for w in l["d"].replace(")", "").split() if w.lstrip("-").isdigit()))]
    deaths = lambda ls: [l["d"] for l in ls if l.get("e") == "death"]
    try:
        tc.to_mission(g); tc.wait_limo(g); tc.run(g, 2.5)
        n0 = len(lines())
        # 1. a pointer whose 47 is gone
        blk = bytearray(0x4000); struct.pack_into("<I", blk, 0, 0x11111111)
        struct.pack_into("<3f", blk, 0x8e8, 1e9, 1e9, 1e9); struct.pack_into("<2i", blk, 0x3024, BAD, 77)
        p = g.remote.alloc(bytes(blk))
        # planted again before every frame: on a busy PC a few frames can take longer than the refresh second
        try:
            for i in range(12):
                g.plugin_call(asi, "c47menu_pt_test_hero", (p,))
                g.step(1)
            planted = True
        except KeyError: planted = False                      # a build without the export
        if planted:
            tc.run(g, 0.5)
            new = lines()[n0:]
            print("1. planted freed 47: deaths logged %s, wild lines %d %s" % (deaths(new), len(wild(new)), [str(l)[:160] for l in wild(new)[:2]]))
            checks["1: nothing of the freed block in the log"] = not wild(new) and not deaths(new)
        else: print("1. no test export in this build")
        checks["1: ran"] = planted
        # 2. the real death
        tc.run(g, 3.0); n1 = len(lines()); hp = [l["hp"] for l in lines() if "hp" in l][-1:]
        checks["2: the real 47 is logged again (health 150)"] = hp == [150]
        g.take_log(); kill(g); g.advance(2.5); g.press("enter"); lap = False
        for _ in range(60):
            tc.run(g, 0.1); lap = lap or any("_Laptop" in l for l in g.take_log())
        new = lines()[n1:]
        print("2. health before %s; laptop %s; deaths logged %s; wild lines %d %s" % (hp, lap, deaths(new), len(wild(new)), [str(l)[:160] for l in wild(new)[:3]]))
        checks["2: the laptop came"] = lap
        checks["2: exactly one death, no wild health"] = len(deaths(new)) == 1 and not wild(new)
    finally:
        g.close()
    for k, v in checks.items(): print("  %-52s %s" % (k, "ok" if v else "FAIL"))
    ok = len(checks) == 5 and all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
