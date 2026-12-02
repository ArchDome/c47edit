"""Automated headless test: the death jingle (c47menu death_music.rs, ini DeathJingle; Sounds/DeathJingle.wav).

Real route (menu -> level list -> C1_2 -> laptop -> start), then 47 dies the way a fatal hit ends him (as
test_death_wait.py). Pass = the plugin started the jingle once (c47menu_death_music: starts 1, playing) within 3 s of
the death, it is still playing 6 s later (30 s file), and after Enter (the held failed end runs, the mission is left)
it is still the one jingle (starts stays 1; it plays on over the mission-failed laptop and ends with the mission's hero). Needs the TEST install built with death_jingle on (the file Sounds/DeathJingle.wav).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_death_wait import kill, ASI

RUN_ALONE = True      # real menu route

def main():
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[ASI])
    ok = False
    try:
        g.capture_log()
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.press("esc"); g.advance(10); g.take_log()
        before = g.plugin_call(ASI, "c47menu_death_music")
        kill(g); g.advance(3.0)
        a = g.plugin_call(ASI, "c47menu_death_music"); g.advance(6.0)
        b = g.plugin_call(ASI, "c47menu_death_music")
        g.press("enter"); g.advance(8.0)
        c = g.plugin_call(ASI, "c47menu_death_music") if g.alive() else -1
        print("jingle state (starts | playing << 8): before %#x, 3 s after the death %#x, 9 s %#x, after Enter %#x" % (before, a, b, c))
        ok = before == 0 and a == 0x101 and b == 0x101 and c & 0xff == 1     # (it plays on over the mission-failed laptop; the next mission's 47 stops it)
    finally:
        g.close()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
