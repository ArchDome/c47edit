"""Automated headless test: the rating code finds the level in every mission (playtest 035: C4_1 and C3_1 had no live
timer, no slow-mo meter and endless slow-mo - rating.rs load_level's object-name scan never matched there, so the rating,
ba_live_draw and the slow-mo drain never started; Plutonium Runs Loose (C5_1) worked).
Fix: the pushed level scene (playtest.rs level_from_scene) first, the name scan as fallback.

Per level (default C3_1 C4_1 C5_1; argv: other LEVEL_ROWS names): menu -> level -> laptop power (Esc) -> 8 s (the first
second at real speed: the laptop counts as up for 400 ms of real time after it closes, Q21; another Esc if the laptop is
still up then, at most 3, printed as "Escs"). --unpaced: one Esc, all 8 s lockstep (the old steps).
Pass: c47menu_rating_get(14) is the level tag, and the slow-mo meter runs frames (c47menu_slowmo_test 0,0 > 0).
c47menu with [Menu] Rating=1 RatingCircle=1, [SlowMo] Meter=1.
"""
import os, sys, shutil, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "rating_tag_plugin")
SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
# tests/mutate.py (audit batch 9): the rating off (no tag) / the slow-mo meter off. The fix (scene first) has no switch
MUTATE = [("ini", "c47menu", "Menu", "Rating", "0"), ("ini", "c47menu", "SlowMo", "Meter", "0")]

def make_plugin():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(SRC, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "Rating=1\nRatingCircle=1\n", "[SlowMo]": "Meter=1\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def paced(g, frames):
    """Frames at about real speed (30 / s), as a real game runs them."""
    for _ in range(frames): g.step(1); time.sleep(1 / 30)

def badass(g, asi):
    """c47menu_badass (data export): [7] played frames, [10..13] frames not played for: no mission UI frame, a load,
    the laptop, the pause hub."""
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    a = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_badass\0")))
    return struct.unpack("<16i", g.p.read(a, 64)) if a else (0,) * 16

def main():
    levels = [a for a in sys.argv[1:] if not a.startswith("-")] or ["C3_1", "C4_1", "C5_1"]
    asi = make_plugin()
    res = {}
    for lv in levels:
        g = headless.Game(None, lock=True, timeout=200, own_profile=True, unique_class=True, plugins=[asi])
        try:
            g.menu_start_level(lv)
            paced(g, 6)                                      # (real-time frames: laptop_up's 400 ms window means "now")
            up0 = g.plugin_call(asi, "c47menu_laptop_up", ()) & 1
            b0 = badass(g, asi); w0 = time.time(); escs = 0
            if "--unpaced" in sys.argv: g.briefing_power(); escs = 1; g.advance(8)   # the pre-Q21 steps (shows the cause)
            else:
                # Q21: c47menu counts the laptop as up for 400 ms of REAL time after its last frame (lib.rs ACTIVE_MS).
                # A lockstep game runs frames much faster than real time (8 s of game time in 0.5-1 s), so after the
                # power-off that window swallowed 120-220 of the 240 frames of advance(8), on a fast streak all of
                # them (0 slow-mo frames). The second after the Esc runs at real speed, as in a real game; then lockstep.
                # A laptop still up after that second gets another Esc (at most 3; seen once in 15 level starts: one
                # Esc left C3_1's laptop up). Never an Esc once it is down: that opens the Options screen.
                while escs < 3:
                    g.briefing_power(); escs += 1; paced(g, 30)
                    if not g.plugin_call(asi, "c47menu_laptop_up", ()) & 1: break
                g.advance(7)
            wall = time.time() - w0
            t = g.plugin_call(asi, "c47menu_rating_get", (14,)) & 0xffffffff
            tag = t.to_bytes(4, "little").rstrip(b"\0").decode("latin-1")
            sm = g.plugin_call(asi, "c47menu_slowmo_test", (0, 0))
            b = [x - y for x, y in zip(badass(g, asi), b0)]
            print("%s: rating tag %r, slow-mo frames %d (since the Esc: played %d; not played: no UI frame %d, load %d, "
                  "laptop %d, pause hub %d; laptop up before the Esc %d, Escs %d; mission time %.1f s; Esc to end took %.2f s wall)" % (
                  lv, tag, sm, b[7], b[10], b[11], b[12], b[13], up0, escs, g.time(), wall))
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
