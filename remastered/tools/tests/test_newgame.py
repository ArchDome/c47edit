"""Automated headless test: the new-game screen shows each difficulty's rules and a Permadeath toggle, and a mission
takes its difficulty from the profile (c47menu newgame.rs + respawn.rs; spec section 8 "Difficulty screen,
permadeath").

1. Main menu -> Start game -> New (the game's StateNewGame: name box + "SliderDifficulty"). Pass = the plugin sees the
   screen, its panel is drawn (frame counter grows), and it follows the slider: Normal at first, Easy / Professional
   after the slider's own setter (vfunc 0x4f8(position, 1)); screenshots test-results/newgame_*.png.
2. Tab (= the PageNext action here) -> Permadeath on, written to c47campaign.ini next to the plugin's ini
   ([NewGame] Permadeath=1); Tab again -> off (=0).
3. Real route into C1_2: the mission's difficulty is the profile's (harness profile: 2) - c47menu_difficulty() has a
   synced mission with that value, and saves.rs (c47menu_sv_state bits 12+) and the meter use it.
`--stock`: NewGameRules=0 + DifficultyFromProfile=0 in its ini (expected to FAIL).
"""
import os, re, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # real menu route
MUTATE = [("ini", "c47menu", "Menu", "NewGameRules", "0"), ("ini", "c47menu", "Menu", "DifficultyFromProfile", "0")]   # lib.rs:697 / 694
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
DIR = os.path.join(TOOLS, "test-results", "newgame_plugin")
headless.Game.KEYS.setdefault("tab", (0x09, 0x0F))

def plugin(stock):
    os.makedirs(DIR, exist_ok=True); shutil.copy2(ASI, os.path.join(DIR, "c47menu.asi"))
    nl = chr(10)
    with open(os.path.join(DIR, "c47menu.ini"), "w") as f:
        f.write("[Menu]" + nl + ("NewGameRules=0" + nl + "DifficultyFromProfile=0" + nl if stock else ""))
    camp = os.path.join(DIR, "c47campaign.ini")
    if os.path.exists(camp): os.remove(camp)
    return os.path.join(DIR, "c47menu.asi")

def slider(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.u32(p + 0x3c) & 0x100000 and g.p.cstr(g.p.u32(p + 0x34), 40) == "SliderDifficulty": return p
        except OSError: pass

def perma_file():
    camp = os.path.join(DIR, "c47campaign.ini")
    if not os.path.exists(camp): return None
    m = re.search(r"Permadeath=(\d)", open(camp).read())
    return int(m.group(1)) if m else None

def screen_part(stock):
    asi = plugin(stock)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    ok = True
    try:
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        g.menu_click(402, 408); g.advance(2.0)        # Start game
        g.menu_click(492, 408); g.advance(2.0)        # New
        st = lambda: g.plugin_call(asi, "c47menu_newgame")
        s0 = st(); g.advance(0.5); s1 = st()
        print("new-game screen: plugin sees it %d, difficulty %d, panel frames %d -> %d"
              % (s0 & 1, (s0 >> 1) & 3, s0 >> 16, s1 >> 16))
        g.shot(os.path.join(TOOLS, "test-results", "newgame_normal.png"))
        ok = s0 & 1 == 1 and (s0 >> 1) & 3 == 1 and (s1 >> 16) > (s0 >> 16)
        sl = slider(g)
        if sl:
            setpos = g.p.u32(g.p.u32(sl) + 0x4f8)
            for pos, name in ((0, "easy"), (2, "professional")):
                g.remote.call(setpos, (pos, 1), this=sl); g.advance(0.5)
                d = (st() >> 1) & 3
                g.shot(os.path.join(TOOLS, "test-results", "newgame_%s.png" % name))
                print("slider set to %d -> panel shows difficulty %d" % (pos, d))
                ok = ok and d == pos
        else:
            print("no SliderDifficulty shown"); ok = False
        g.press("tab"); g.advance(0.5); a = st(); fa = perma_file()
        g.shot(os.path.join(TOOLS, "test-results", "newgame_permadeath.png"))
        g.press("tab"); g.advance(0.5); b = st(); fb = perma_file()
        print("Tab -> permadeath %d (file %s); Tab -> %d (file %s); toggles %d"
              % ((a >> 4) & 1, fa, (b >> 4) & 1, fb, (b >> 8) & 0xff))
        ok = ok and (a >> 4) & 1 == 1 and fa == 1 and (b >> 4) & 1 == 0 and fb == 0
    finally:
        g.close()
    return ok

def mission_part(stock):
    asi = plugin(stock)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=[asi])
    try:
        for s in g.MENU_TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s); g.advance(0.4)
        for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
        g.advance(4); g.briefing_power(); g.advance(10)
        d = g.plugin_call(asi, "c47menu_difficulty"); sv = g.plugin_call(asi, "c47menu_sv_state")
        synced, diff, svd = d & 0xff, (d >> 8) & 0xff, (sv >> 12) & 0xf
        print("C1_2: missions synced %d, profile difficulty %d, saves use %d" % (synced, diff, svd))
        return synced >= 1 and diff == 2 and svd == 2
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    a = screen_part(stock)
    b = mission_part(stock)
    ok = a and b
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
