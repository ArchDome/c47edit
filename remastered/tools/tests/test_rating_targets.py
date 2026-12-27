"""Automated headless test: target kills keep Silent Assassin, other kills lose it; no rating in the training mission
(rating.rs + tools/rating_targets.py, written into c47menu.ini [RatingTargets] / [Rating] NoRating by build_mod.py).

  1. C1_2 (real route, like test_rating_saves): the Blue Lotus emissary (BlueLotusNegotiator, a target there) is killed
     (Die native): 1 target kill, 0 guard / civilian kills, Silent Assassin held (c47menu_rating[1] == 0), circle drawn.
  2. then a Red Dragon member (a street guard in C1_2, not a target) dies: 1 guard kill, Silent Assassin lost.
  3. C0_1 (training): [Rating] NoRating -> the circle is never drawn (frames 0) and the level is flagged ([13] == 1).
`--stock`: no plugin -> expected FAIL.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import shutil
import headless
import test_checkpoint as tc
import rating_targets

RUN_ALONE = True
PLUG = os.path.join(TOOLS, "test-results", "rating_targets_plugin")
os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nRating=1\nRatingCircle=1\n" + rating_targets.ini_text())   # what build_mod.py writes
ASI = os.path.join(PLUG, "c47menu.asi")
# tests/mutate.py (rating.rs:113-115; audit batch 9): no target table for C1_2 / no NoRating list
MUTATE = [("ini", "c47menu", "RatingTargets", "C1_2", ""), ("ini", "c47menu", "Rating", "NoRating", "")]
IDX = dict(circle=0, lost=1, shots=2, disg=3, k_guard=4, k_civ=5, k_target=6, bodies=7, witnesses=8, spotted=9, alarms=10, time=11, norate=13)

def main():
    stock = "--stock" in sys.argv
    checks = {}
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[] if stock else [ASI])
    get = lambda k: 0 if stock else g.plugin_call(ASI, "c47menu_rating_get", (IDX[k],))
    try:
        tc.to_mission(g); tc.run(g, 2.0)
        cs = tc.chars(g)
        tgt = [n for n in cs if n.startswith("BlueLotusNegotiator")]; oth = [n for n in cs if n.startswith("RedDragonMember")]
        print("C1_2: target %s, other %s; circle frames %d" % (tgt[:1], oth[:1], get("circle")))
        die = g.p.modules()["hitmandlc.dlc"] + (tc.DIE - 0x0fcc0000)
        g.remote.call(die, (), this=cs[tgt[0]]); tc.run(g, 2.0)
        print("target killed: guards %d civ %d targets %d lost %d" % (get("k_guard"), get("k_civ"), get("k_target"), get("lost")))
        checks["target kill: counted as target, SA held"] = get("k_target") == 1 and get("k_guard") + get("k_civ") == 0 and get("lost") == 0
        g.remote.call(die, (), this=cs[oth[0]]); tc.run(g, 2.0)
        print("guard killed: guards %d civ %d targets %d lost %d" % (get("k_guard"), get("k_civ"), get("k_target"), get("lost")))
        checks["guard kill: SA lost, target count kept"] = get("k_guard") == 1 and get("k_target") == 1 and get("lost") == 1
    finally:
        g.close()
    g = headless.Game("C0_Training/C0_1.zip", lock=True, plugins=[] if stock else [ASI])
    try:
        g.advance(4.0)
        print("C0_1: circle frames %d, no-rating flag %d" % (get("circle"), get("norate")))
        checks["training: no rating"] = not stock and get("norate") == 1 and get("circle") == 0
    finally:
        g.close()
    for k, v in checks.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
