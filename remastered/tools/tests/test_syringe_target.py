"""Automated headless test: [Syringe] TargetPolicy=0 refuses the syringe on a mission target with [Menu] Rating=0
(tasks/notes/bughunt-ai.md 4, branch ai-fix).

The bug: sedative.rs asks rating.rs is_target, whose table ([RatingTargets] <level>) was only loaded by rt_draw - which
returns at once with Rating=0. So with the rating off the table stayed empty and every target could be sedated.
Fix: rating.rs rt_level_frame keeps the level tag + target table current with Rating on or off (and clears the previous
level's list at a new 47).

Private copy of C5_1 (test_syringe's level: 47 placed by the bath attendant, intro skipped). The C5_1 target is Kovacs
(group "Scientist_Assistant", rating_targets.py). c47menu copied with the TEST install's ini plus [Menu] Rating=0,
[Syringe] Enabled=1 Uses=2 TargetPolicy=0.
  1. 4 s into the mission: c47menu_rating_get(14) = "C5_1" and (15) = the first bytes of the target list ("Scie").
  2. the syringe in hand (item menu, as test_syringe), 47 moved live 55 cm from Kovacs, facing him, from up to 8 sides:
     each strike is refused (c47menu_syringe refusals >= 1), no hit, nobody sedated, Kovacs alive.
`--stock`: the pre-fix plugin (C47_PREFIX_ASI, default J:\\GameDev\\C47-wt\\ai-fix-prefix\\c47menu.asi) - expected FAIL.
"""
import math, os, shutil, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_syringe as TS

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("ini", "c47menu", "Syringe", "TargetPolicy", "2")]     # tests/mutate.py: the sleep policy sedates anyone = FAIL
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_target_plugin")
PREFIX_ASI = os.environ.get("C47_PREFIX_ASI", r"J:\GameDev\C47-wt\ai-fix-prefix\c47menu.asi")
TARGET = "Scientist_Assistant"

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(PREFIX_ASI if STOCK else TS.SRC_ASI, os.path.join(PLUG, "c47menu.asi"))
    base = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read()
    ini = headless.ini_set(base, "Menu", {"Rating": "0"})
    ini = headless.ini_set(ini, "Syringe", {"Enabled": "1", "Uses": "2", "TargetPolicy": "0"})
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write(ini)
    return os.path.join(PLUG, "c47menu.asi")

def main():
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    def build(p): shutil.copy2(src, p); TS.place_behind(p, 55.0, True)
    path, rel = headless.cached_level("C5_Sanitarium", build, key=("syringe", 55.0, True),
        depends=[src, os.path.join(HERE, "test_syringe.py"), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    asi = make_plugin()
    res = {}
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=150, lock=True, plugins=[asi])
    u32 = headless.u32
    def call(name, *a):
        try: return g.plugin_call(asi, name, a)
        except KeyError: return None
    def cname(t):
        try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: return "?"
    def dead(t):
        try: return g.p.read(t + 0x76e, 1)[0] == 1
        except OSError: return None
    try:
        g.advance(1.5)
        g.press("esc"); g.advance(4.0)                       # the intro cutscene
        tag = call("c47menu_rating_get", 14); tgt = call("c47menu_rating_get", 15)
        b = lambda v: struct.pack("<i", v or 0).rstrip(b"\0").decode("latin-1")
        print("rating tag %r, target list starts %r" % (b(tag), b(tgt)))
        res["target table loaded (Rating=0)"] = b(tag) == "C5_1" and b(tgt) == TARGET[:4]
        import test_quick_items as Q
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(40):                                  # step the item menu's bar onto the syringe
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held == "PoisonInjection": break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(1.0)
        print("item menu: bar on %s" % held)
        res["syringe in hand"] = held == "PoisonInjection"
        kov = [t for t in g.characters() if cname(t).startswith(TARGET)]
        print("targets: %s" % [(cname(t), np.round(g.char_pos(t))) for t in kov])
        res["Kovacs found"] = bool(kov)
        s1 = call("c47menu_syringe") or 0
        if kov:
            v = kov[0]
            for off in (0, 90, 180, -90, 45, -45, 135, -135):
                vpos = np.array(g.char_pos(v)); a = math.radians(off)
                d = np.array([math.cos(a), 0.0, math.sin(a)])
                TS.place_live(g, tuple(float(x) for x in vpos - d * 55.0 + np.array([0, 5.0, 0])), math.degrees(math.atan2(d[2], d[0])))
                g.advance(0.5)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6)        # prepare
                u32.PostMessageW(g.hwnd, 0x0202, 0, centre)                         # strike
                g.advance(2.0); s1 = call("c47menu_syringe") or 0
                print("side %+4d: 47 %.0f cm from him; uses %d, sedated %d, hits %d, refusals %d"
                      % (off, np.linalg.norm(np.array(g.hero_pos()) - np.array(g.char_pos(v))), s1 & 0xff, (s1 >> 8) & 0xff,
                         (s1 >> 16) & 0x7f, (s1 >> 24) & 0x7f))
                if (s1 >> 24) & 0x7f or (s1 >> 16) & 0x7f or (s1 >> 8) & 0xff: break
                g.advance(1.0)
            g.advance(3.0); s1 = call("c47menu_syringe") or 0
            res["refused on the target"] = (s1 >> 24) & 0x7f >= 1
            res["no hit, nobody sedated, 2 uses left"] = (s1 >> 16) & 0x7f == 0 and (s1 >> 8) & 0xff == 0 and s1 & 0xff == 2
            res["Kovacs alive"] = dead(v) is False
        res["game alive"] = g.alive()
    finally:
        g.close()
    for k, v in res.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    ok = len(res) == 7 and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
