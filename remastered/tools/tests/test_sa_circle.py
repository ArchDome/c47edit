"""Automated headless test: the Silent Assassin circle stays up all mission (the HUD auto-hide is gone for good: owner,
playtest 015; c47menu rating.rs rt_draw). An old player's ini that still says [HUD] HUDMode=1 must not hide it.

C1_4 straight from its zip, c47menu with Rating=1, RatingCircle=1 and the old HUDMode=1, wall-clock windows:
1. just after the start the circle is drawn (green: SA held) - the draw counter c47menu_rating[0] grows.
2. 9.5 s later it is still drawn: the counter grows over a second (auto-hide used to hide it here).
3. two NPCs are killed (Die native): SA lost; the circle is drawn (red) - the counter grows - and 8 s after that still.
exit 0 = pass
"""
import os, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless

RUN_ALONE = True
# mutate.py: [Menu] RatingCircle=0 (lib.rs:481, rating.rs:326: the circle is never drawn, its counter c47menu_rating[0]
# stays) -> red at "1 drawn at the start". The auto-hide removal itself has no switch: its code is gone, so there is
# nothing left to switch back on (the old --stock, a copy of main's plugin, has had the same fix since 015: removed, Q6)
MUTATE = [("ini", "c47menu", "Menu", "RatingCircle", "0")]
PLUG = os.path.join(TOOLS, "test-results", "sa_circle_plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def wall(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(2); time.sleep(0.02)

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nRating=1\nRatingCircle=1\n[HUD]\nHUDMode=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
    get = lambda i: g.plugin_call(asi, "c47menu_rating_get", (i,))
    res = {}
    try:
        wall(g, 1.5)
        c0 = get(0)
        res["1 drawn at the start"] = c0 > 0 and get(1) == 0
        wall(g, 8.0)
        a = get(0); wall(g, 1.0); b = get(0)
        print("after 9.5 s: circle frames %d -> %d (still up = growing)" % (a, b))
        res["2 still up after 9.5 s"] = b > a
        chars = []
        for tl in g.characters():
            try: chars.append((g.p.cstr(g.p.u32(g.p.u32(tl + 0x44) + 0x34), 60), tl))
            except OSError: pass
        hero = g.hero()
        npcs = [tl for n, tl in chars if tl != hero and "Hitman" not in n and "Hero" not in n]
        die = g.p.modules()["hitmandlc.dlc"] + (0xfe009c0 - 0x0fcc0000)
        for tl in npcs[:2]: g.remote.call(die, (), this=tl)
        wall(g, 1.0)
        lost = get(1); d0 = get(0); wall(g, 1.0); d1 = get(0)
        print("two killed (%d npcs found): lost %d, circle frames %d -> %d (red: growing)" % (len(npcs), lost, d0, d1))
        res["3a red after the loss"] = lost == 1 and d1 > d0
        wall(g, 8.0)
        e0 = get(0); wall(g, 1.0); e1 = get(0)
        print("8 s later: circle frames %d -> %d" % (e0, e1))
        res["3b still up 8 s later"] = e1 > e0
        res["alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("%-34s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
