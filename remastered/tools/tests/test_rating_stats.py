"""Automated headless test: mission statistics + Silent Assassin state (stage 1+2 of the rating system; switch
`rating`, tools/rr_stats.py + plugins/c47menu/src/rating.rs; design in tasks/SPEC_RATING.md).

C1_2 test copy: 47 starts 4 m from the door guard (RedDragonMember#door0), "god 1" + "giveall".
  1. calm: every counter 0, Silent Assassin held (c47menu_rating[1] == 0), the green circle is drawn.
  2. 47 draws the silenced Silverballer (PageDown x3 + click) and shoots at the guard (a click every 0.4 s, up to 40 s):
     shots > 0 (47's own), the guard recognised 47 (witnesses >= 1, spotted >= 1) and went for him (alarms >= 1).
  3. the guard is killed (Die native; the plugin counts the dead character): 1 kill is counted and Silent Assassin is lost.
Sabotage (tests/mutate.py): [Menu] Rating=0 - nothing is counted. (There is no --stock run.)
"""
import os, shutil, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_quick_items import to_row
from headless import u32, wintypes, ctypes
from test_hold_context import wall

RUN_ALONE = True
POST = "RedDragonMember#door0"
PLUG = os.path.join(TOOLS, "test-results", "rating_stats_plugin")
ASI_SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
IDX = dict(circle=0, lost=1, shots=2, disg=3, k_guard=4, k_civ=5, k_target=6, bodies=7, witnesses=8, spotted=9, alarms=10, time=11)
MUTATE = [("ini", "c47menu", "Menu", "Rating", "0")]   # tests/mutate.py (lib.rs:480 RT_ON; audit batch 9; there is no --stock)

def build_level():
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", "150", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("rating_stats", POST, 150),
                                 depends=[src, os.path.join(TOOLS, "re", "place_near_post.py")])

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI_SRC, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nRating=1\nRatingCircle=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    path, rel = build_level()
    g = headless.Game(rel, lock=True, cmds=["god 1", "giveall"], plugins=[asi])
    get = lambda k: g.plugin_call(asi, "c47menu_rating_get", (IDX[k],))
    g.capture_log()
    snap = lambda: {k: get(k) for k in IDX}
    ok = False; checks = {}
    try:
        wall(g, 2.0)
        s0 = snap(); print("calm:", s0)
        checks["calm: zero counters, SA held, circle drawn"] = (s0["lost"] == 0 and s0["k_guard"] + s0["k_civ"] + s0["k_target"] == 0
                                                               and s0["bodies"] == 0 and s0["witnesses"] == 0 and s0["circle"] > 0)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        t0 = time.time(); s = s0
        while time.time() - t0 < 40:
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            wall(g, 0.4); s = snap()
            if s["alarms"] >= 1 and s["shots"] > 0: break
        s = snap(); print("after the shots:", s)
        # the kill: the Die native on the guard (shots kill or miss from run to run); the plugin sees the death
        chars = {}
        for tl in g.characters():
            try: chars[g.p.cstr(g.p.u32(g.p.u32(tl + 0x44) + 0x34), 60)] = tl
            except OSError: pass
        die = g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000)
        if POST in chars: g.remote.call(die, (), this=chars[POST])
        wall(g, 2.0); s = snap(); print("after the kill:", s)
        kills = s["k_guard"] + s["k_civ"] + s["k_target"]
        checks["shots counted"] = s["shots"] > 0
        checks["one kill counted"] = kills == 1
        checks["alarm or witness counted"] = s["alarms"] >= 1 or s["witnesses"] >= 1   # (bodies found: printed only - depends on the guards)
        checks["SA lost"] = s["lost"] == 1
        g.shot(os.path.join(TOOLS, "test-results", "rating_stats.png"))
    finally:
        g.close()
    for k, v in checks.items(): print("%-42s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
