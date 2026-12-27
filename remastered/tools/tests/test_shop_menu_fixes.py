"""Automated headless test: playtest 030 shop fixes (c47menu markers.rs, dual_buy.rs).

Own c47menu.ini: [Profiles] Enabled=1 PickAtStart=0, [Menu] DualBuy=1 ShopSilverballers=1. A test profile is picked
(the SA / BA markers draw only with a profile), then the real menus to the briefing laptop's Equipment page
(argv level, default C1_4, where the owner saw it):
  1. no SA / BA markers on the shop page: c47menu_markers[5] (frames the shop page was seen) > 0 and no marker frame
     drawn while it is up ([0] unchanged), before and after the list scrolls (PageDown),
  2. the "[2x]" boxes exist and none overlaps another text of the page (test_shop_dual.clashes, from
     c47menu_shop_rects), before and after the scroll; each stays on its row's line. Every screen shape: test_shop_dual.
Screens: test-results/shop_fixes_top.png, shop_fixes_scrolled.png.  exit 0 = pass
"""
import os, shutil, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)
import headless
import test_checkpoint as tc
from test_profiles import key_for

RUN_ALONE = True
NAME = "RR Test Shop"
LEVEL = next((a for a in sys.argv[1:] if a.startswith("C")), "C1_4")   # the owner's playtest 030 shop
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "shop_fixes_plugin")
ASI = os.environ.get("C47_SUS_ASI") or tc.ASI
MUTATE = [("ini", "c47menu", "Menu", "DualBuy", "0")]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # set-up only: the marker / overlap fixes have no switch

def main():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Profiles]\nEnabled=1\nPickAtStart=0\n[Menu]\nDualBuy=1\nShopSilverballers=1\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    root = os.path.join(headless.GAME, "C47Saves"); pdir = os.path.join(root, key_for(NAME))
    pini = os.path.join(root, "profiles.ini"); pini_before = open(pini, "rb").read() if os.path.exists(pini) else None
    sav = os.path.join(headless.GAME, "Hitman.sav"); bak = sav + ".rrshopfix"; shutil.copy2(sav, bak)
    if os.path.isdir(pdir): shutil.rmtree(pdir)
    g = headless.Game(None, lock=True, timeout=180, own_profile=True, plugins=[asi])
    call = lambda name, *a: g.plugin_call(asi, name, a)
    pick = lambda: call("c47menu_profile_pick", g.remote.alloc(NAME.encode() + b"\0"))
    checks = {}
    def markers():
        k = g.remote.call(g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"],
                          (g.plugin_handles[asi], g.remote.alloc(b"c47menu_markers\0")))
        return struct.unpack("<8I", g.p.read(k, 32))
    def layout():
        import test_shop_dual as SD
        rs = SD.rects(g, asi); bad = SD.clashes(rs)
        return [(sum(1 for a, b in bad if r in (a, b)), 0 if SD.count_of(rs, r) else 1) for r in rs if r["kind"] == 3]
    try:
        tc.run(g, 1.0)
        pick()
        g.menu_level_list(); pick(); g.advance(0.3)
        row = g.LEVEL_ROWS.index(LEVEL)
        g.menu_click(60, 190 + 18 * row); g.step(10); g.press("enter"); g.advance(10)
        for _ in range(7):                                   # briefing pages -> Equipment (the shop page is seen)
            seen = markers()[5]
            pick(); g.press("enter"); g.advance(1.5)
            if markers()[5] > seen: break
        pick(); g.menu_point(320, 330); g.advance(1.0)
        m0 = markers(); l0 = layout()
        g.shot(os.path.join(OUT, "shop_fixes_top.png"))
        mv0 = call("c47menu_dual_moves")
        for _ in range(3): g.press("pagedown"); g.step(4); g.advance(0.3)
        g.menu_point(320, 330); g.advance(0.5)
        m1 = markers(); l1 = layout(); mv1 = call("c47menu_dual_moves")
        print("level %s: boxes moved with their rows %d -> %d" % (LEVEL, mv0, mv1))
        g.shot(os.path.join(OUT, "shop_fixes_scrolled.png"))
        print("markers top %r\nmarkers scrolled %r" % (m0, m1))
        print("2x boxes top (overlaps, 1 = off its line) %r\n2x boxes scrolled %r" % (l0, l1))
        checks["shop page seen, no markers drawn"] = m0[5] > 0 and m1[5] > m0[5] and m1[0] == m0[0]
        checks["2x boxes found"] = len(l0) >= 2
        checks["2x boxes overlap no text (top)"] = bool(l0) and all(o == 0 for o, _ in l0)
        checks["2x boxes overlap no text (scrolled)"] = all(o == 0 for o, _ in l1)
        checks["2x boxes stay on their rows"] = all(d == 0 for _, d in l0 + l1)
    finally:
        g.close()
        if os.path.isdir(pdir): shutil.rmtree(pdir)
        if pini_before is None:
            if os.path.exists(pini): os.remove(pini)
        else: open(pini, "wb").write(pini_before)
        shutil.copy2(bak, sav); os.remove(bak)
    for k, v in checks.items(): print("%-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and bool(checks); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
