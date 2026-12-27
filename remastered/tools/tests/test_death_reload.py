"""Automated headless test: a held "Mission failed" does not outlive its mission (c47menu death.rs; Antigravity review
2026-12-01: a hold kept across a reload pointed at a freed LevelControl and the next Accept called the game on it).

Real route into C1_2, 47 dies (test_death_wait's kill), the failed end is held. While it waits: the restart key twice
(F11) and the checkpoint load key (F9) - both refuse with 47 dead (rs_kill), the hold stays. (Esc opens no menu during
the death sequence, so "Exit to main menu" can't be reached from it either; the plugin still drops a hold whose
mission's CUI is gone, or whose object no longer looks like a LevelControl.) Enter -> the laptop. Start the mission
again: no hold in the new mission, and Enter / a click there do not end it; the game is alive.
The plugin copy has GameOverScreen=0: since Q50 (dd1ec0a4) a death with no save is not held any more but goes on to the
laptop by itself (test_game_over.py), so this test was red on main with the default. The hold is the same code a respawn
offer waits in.
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_death_wait import kill, ASI

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "WaitAfterDeath", "0")]
u32 = headless.u32

def key(g, vk, scan):
    u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (scan << 16)); g.step(4)
    u32.PostMessageW(g.hwnd, 0x0101, vk, 1 | (scan << 16) | (3 << 30)); g.step(4)

def main():
    d = os.path.join(TOOLS, "test-results", "death_reload"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\nGameOverScreen=0\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
    res = {}
    try:
        g.capture_log()
        g.menu_start_level("C1_2"); g.menu_click(503, 413); g.advance(8); log()
        kill(g)
        for _ in range(30):
            g.advance(1.0)
            if (g.plugin_call(asi, "c47menu_death") >> 8) & 1: break
        res["held after the death"] = (g.plugin_call(asi, "c47menu_death") >> 8) & 1 == 1
        key(g, 0x7a, 0x57); g.advance(0.5); key(g, 0x7a, 0x57); g.advance(2.0)          # F11 x2
        key(g, 0x78, 0x43); g.advance(3.0)                                              # F9
        res["still held, nothing reloaded"] = (g.plugin_call(asi, "c47menu_death") >> 8) & 1 == 1 \
            and not [l for l in log() if "Scene" in l]
        g.press("enter"); g.advance(6.0)
        res["Enter -> the laptop"] = any("_Laptop" in l for l in log())
        g.menu_click(503, 413); g.advance(8); log()                                     # the laptop's start: again
        d = g.plugin_call(asi, "c47menu_death")
        print("new mission: death state %#x, holds dropped %d" % (d, g.plugin_call(asi, "c47menu_death_forgot")))
        res["no hold in the new mission"] = (d >> 8) & 1 == 0
        g.press("enter"); g.advance(1.0); g.menu_click(320, 240); g.advance(4.0)
        res["Enter / click leave the mission alone"] = not [l for l in log() if "Terminatelevel" in l or "_Laptop" in l]
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 6
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
