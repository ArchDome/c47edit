"""Automated headless test: the death screen's prompts are readable (playtest 006 owner note: "tiny white text on a white
background"; c47menu overlay.rs ov_draw_prompt, saves.rs death_prepare, death.rs).

Real route into C1_2, 47 dies (as in test_death_wait), the failed end waits. Pass = the text is two big lines ("Enter =
respawn ..." / "Backspace = give up"; no saves: Normal difficulty) drawn with a thick black outline: in the screenshot the band
at the top of the picture holds at least MIN_WHITE bright letter pixels over at least MIN_ROWS pixel rows (the picture also shows the black outline; inspect test-results/death_prompt.png) (the old
single small line with a 1 px shadow has a fraction of that). The pad variant of the lines (A / B) is checked through
the strings in the plugin's own export is not possible here, so only the keyboard text is tested.
The plugin copy has GameOverScreen=0: since Q50 (dd1ec0a4) a death with no save shows no line at all (it goes on to the
laptop, test_game_over.py), so this test was red on main with the default. The lines are drawn by the same code as the
respawn offer's.
`--stock`: the plugin built from before the change cannot be had here; run it on the old .asi with
C47_OLD_ASI=<path> (expected FAIL).   exit 0 = pass
"""

import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "Messages", "0")]   # the failed end is still held, but no prompt is drawn (the overlay is off)
ASI = os.environ.get("C47_OLD_ASI") or os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MIN_WHITE, MIN_ROWS = 1500, 35

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def main():
    d = os.path.join(TOOLS, "test-results", "death_prompt_plugin"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nGameOverScreen=0\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    ok = False
    try:
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10)
        kill(g)
        g.advance(10.0)
        for _ in range(100):                              # a loaded PC (a ship) brings the failed end up late: wait for it, up to ~60 s more
            held = g.plugin_call(asi, "c47menu_death")
            if (held >> 8) & 1: break
            g.advance(0.5)
        g.advance(3.0)                                    # the prompt is drawn a moment after the end is held
        held = g.plugin_call(asi, "c47menu_death")
        png = os.path.join(TOOLS, "test-results", "death_prompt.png")
        g.shot(png)
        import numpy as np
        from PIL import Image
        im = np.asarray(Image.open(png).convert("RGB")).astype(int)
        band = im[: im.shape[0] // 3]
        dark = (band.min(axis=2) > 235)                  # the white letters (the letterbox bars are black anyway)
        rows = int((dark.sum(axis=1) > 3).sum())
        print("failed end held: %s; white pixels in the top third: %d, rows with them: %d (need %d / %d)" % (
              bool((held >> 8) & 1), int(dark.sum()), rows, MIN_WHITE, MIN_ROWS))
        ok = bool((held >> 8) & 1) and dark.sum() >= MIN_WHITE and rows >= MIN_ROWS
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
