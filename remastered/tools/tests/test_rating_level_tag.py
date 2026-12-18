"""Automated headless test: the rating code finds the level in every mission (playtest 035: C4_1 and C3_1 had no live
timer, no slow-mo meter and endless slow-mo - rating.rs load_level's object-name scan never matched there, so the rating,
ba_live_draw and the slow-mo drain never started; Plutonium Runs Loose (C5_1) worked).
Fix: the pushed level scene (playtest.rs level_from_scene) first, the name scan as fallback.

Per level (default C3_1 C4_1 C5_1; argv: other LEVEL_ROWS names): menu -> level -> laptop power (Esc) -> 8 s.
Pass: c47menu_rating_get(14) is the level tag, and the slow-mo meter runs frames (c47menu_slowmo_test 0,0 > 0).
c47menu with [Menu] Rating=1 RatingCircle=1, [SlowMo] Meter=1.
"""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "rating_tag_plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def make_plugin():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingCircle=1\n", "[SlowMo]": "Meter=1\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    levels = [a for a in sys.argv[1:] if not a.startswith("-")] or ["C3_1", "C4_1", "C5_1"]
    asi = make_plugin()
    res = {}
    for lv in levels:
        g = headless.Game(None, lock=True, timeout=200, own_profile=True, unique_class=True, plugins=[asi])
        try:
            g.menu_start_level(lv); g.press("esc"); g.advance(8)
            t = g.plugin_call(asi, "c47menu_rating_get", (14,)) & 0xffffffff
            tag = t.to_bytes(4, "little").rstrip(b"\0").decode("latin-1")
            sm = g.plugin_call(asi, "c47menu_slowmo_test", (0, 0))
            print("%s: rating tag %r, slow-mo frames %d" % (lv, tag, sm))
            res[lv + " tag"] = tag == lv
            res[lv + " slow-mo runs"] = sm > 0
        finally:
            g.close()
    print(res)
    ok = all(res.values()) and len(res) == 2 * len(levels)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
