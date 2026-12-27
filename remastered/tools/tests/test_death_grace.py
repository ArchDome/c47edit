"""Automated headless test: the click 47 was shooting with does not skip the death camera (c47menu death.rs dh_msg /
CUT_GRACE_S; playtest 042: two of the owner's deaths went to the laptop 0.2 s and 0.3 s after "Hitman died", the third
ran the whole DeathCamSecs - Feedback log 12:31:41, 13:10:51, 12:28:40).

Real route into C1_2 (as test_death_wait.py), GameOverScreen=0 so the ended camera stays visible as a held end. 47 goes
down the way a fatal hit ends him while E is held (pressed 0.5 s before). All times are game seconds after the death:
  0.2 left click, 0.5 Enter, 1.0 left click         - inside the 1.5 s grace: the camera runs on
  2.0 a second E key-down with no key-up between     - held since before the death: does not count, the camera runs on
  2.6 E released, 2.8 E pressed again                - counts: the camera ends (held) by 3.3, before its own 4 s
Pass = the end comes after the 2.8 E press (the last step sent before it; the press goes out 0.02 s early, so the time
limit is 2.75), exactly one cut, held by 3.3, the game alive. Before the fix: held at the first click.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_death_wait import kill, ASI

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "DeathCamSecs", "0")]      # no camera of ours: E never ends it
E_KEY = (0x45, 0x12)

def main():
    d = os.path.join(TOOLS, "test-results", "death_grace"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nWaitAfterDeath=1\nDeathCamSecs=4\nGameOverScreen=0\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    post = lambda msg, wp, lp: headless.u32.PostMessageW(g.hwnd, msg, wp, lp)
    vk, sc = E_KEY
    e_down = lambda: post(0x0100, vk, 1 | sc << 16)                       # no repeat bit: a fresh press as far as Windows says
    e_up = lambda: post(0x0101, vk, 1 | sc << 16 | 3 << 30)
    click = lambda: (post(0x0201, 1, 0), post(0x0202, 0, 0))
    steps = [(0.2, "click", click), (0.5, "Enter", lambda: g.press("enter")), (1.0, "click", click),
             (2.0, "E down again, never released", e_down), (2.6, "E up", e_up), (2.8, "E down", e_down)]
    ok = False
    try:
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10)
        held = lambda: (g.plugin_call(asi, "c47menu_death") >> 8) & 1
        cuts = lambda: g.plugin_call(asi, "c47menu_death_cuts")
        e_down(); g.advance(0.5)
        c0 = cuts(); kill(g); t0 = g.time(); held_at = None; last = "the death"; after = None; todo = list(steps)
        while held_at is None and g.time() - t0 < 6.0 and g.alive():
            if todo and g.time() - t0 >= todo[0][0] - 0.02: _, last, act = todo.pop(0); act()
            g.step(1)
            if held(): held_at = g.time() - t0; after = last
        n = cuts() - c0; alive = g.alive()
        print("the camera ended %s; cuts %d; alive %s" % ("%.2f s after the death, after: %s" % (held_at, after) if held_at is not None else "never (6 s)", n, alive))
        # the end must come after the 2.8 s E press (sent 0.02 s early), not after the E up at 2.6 or anything before
        ok = held_at is not None and 2.75 <= held_at <= 3.3 and after == "E down" and n == 1 and alive
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
