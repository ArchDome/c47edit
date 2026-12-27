"""Headless test: MISSION COMPLETE with profiles + notoriety + armory + the midair trophy all on (the owner's preset): six lines
under the statistics, none over another, all inside the panel (c47menu end_rows.rs; tasks/notes/end-screen-rows.md).

C1_2 with giveall, a new profile (so: first Silent Assassin, record, unlocked weapons), a time limit nobody meets, the midair
trophy set by the test, the mission ended well. Once at 640x480, once at 1280x720:
  - the plugin counted six lines and drew six;
  - in the picture, the right column's tenth row holds the green notoriety line, and between the rows of text in the middle of
    the panel there is a dark gap: at least 7 separate bands of text from the first line under the statistics to "Press Enter".
The unit test (test_plugin_units: end_rows) checks the places themselves for 0 to 6 lines.
Pictures: test-results/end_screen_rows_<w>x<h>.png.   C47_OLD_ASI=<c47menu.asi from before>: expected FAIL.   exit 0 = pass
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import numpy as np
import headless
import test_checkpoint as tc
import rating_targets, armory_lists
from test_profiles import key_for

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "StatsFont", "0")]                    # the statistics' own font (sa_font.rs)
NAME = "RR End Rows"
PLUG = os.path.join(TOOLS, "test-results", "end_rows_plugin")

def bands(img):
    """Separate rows of text in the middle of the panel, from 0.62 of the height to 0.92 (a row = pixel lines with bright text)."""
    a = np.asarray(img.convert("RGB"), dtype=int).max(axis=2); h, w = a.shape
    lit = (a[int(h * .62):int(h * .92), int(w * .34):int(w * .66)] > 170).sum(axis=1) > 2
    return int((lit[1:] & ~lit[:-1]).sum() + lit[0])

def run(res):
    asi = os.path.join(PLUG, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, timeout=200, cmds=["god 1", "invisible 1", "giveall"], plugins=[asi], res="%dx%d" % res)
    try:
        tc.run(g, 1.0)
        g.plugin_call(asi, "c47menu_profile_pick", (g.remote.alloc(NAME.encode() + b"\0"),)); tc.run(g, 3.0)
        try: g.plugin_call(asi, "c47menu_end_lines", (1,))
        except Exception as e: print("  no c47menu_end_lines (%s): an older plugin" % type(e).__name__)
        g.plugin_call(asi, "c47menu_profile_pick", (g.remote.alloc(NAME.encode() + b"\0"),))
        g.plugin_call(asi, "c47menu_rating_end_test"); tc.run(g, 1.5)
        img = g.shot(os.path.join(TOOLS, "test-results", "end_screen_rows_%dx%d.png" % res))
        try: v = g.plugin_call(asi, "c47menu_end_lines", (0,))
        except Exception: v = 0
        try: f = g.plugin_call(asi, "c47menu_sf_drawn", ()) or 0
        except Exception: f = 0
        font = f & 0xffff > 0 and f >> 16 == 0
        print("  lines in the statistics' own font %d, in Arial %d" % (f & 0xffff, f >> 16))
        n = bands(img); a = np.asarray(img.convert("RGB"), dtype=int); h, w, _ = a.shape
        part = a[int(h * .55):int(h * .63), int(w * .53):int(w * .80)]
        green = int(((part[..., 1] > 150) & (part[..., 1] > part[..., 0] + 40)).sum())
        print("  %dx%d: lines counted %d, drawn %d; %d separate rows of text; %d green pixels in the notoriety row" % (res + (v & 0xff, v >> 8 & 0xff, n, green)))
        return v & 0xff == 6 and v >> 8 & 0xff == 6 and n >= 7 and green > 40 and font
    finally:
        g.close()

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.environ.get("C47_OLD_ASI") or tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nRating=1\nRatingCircle=1\nRatingScreen=1\nWaitAfterDeath=1\nDifficulty=1\nDifficultyFromProfile=0\n" + rating_targets.ini_text()
                + "[Profiles]\nEnabled=1\nPickAtStart=0\n[ProfileTrophies]\nC1_2=1,2,3\n[Notoriety]\nEnabled=1\n" + armory_lists.ini_text(headless.GAME).replace("\r\n", "\n"))
    root = os.path.join(headless.GAME, "C47Saves"); pdir = os.path.join(root, key_for(NAME)); pini = os.path.join(root, "profiles.ini")
    before = open(pini, "rb").read() if os.path.exists(pini) else None
    ok = True
    try:
        for res in ((640, 480), (1280, 720)):
            if os.path.isdir(pdir): shutil.rmtree(pdir)                # (this test's own profile) a first Silent Assassin each time
            ok = run(res) and ok
    finally:
        if os.path.isdir(pdir): shutil.rmtree(pdir)
        if before is not None: open(pini, "wb").write(before)
        elif os.path.exists(pini): os.remove(pini)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
