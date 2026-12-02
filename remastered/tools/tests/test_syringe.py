"""Automated headless test: the sedative syringe (c47menu sedative.rs; tasks/notes/re-nonlethal.md stage 2; feature
`syringe`, default off).

Private copy of C5_1 (the only levels with the syringe item: C5_1 / C5_2): 47 starts BEHIND the bathroom attendant
(Characters/1stFloor/SP_BathRoom/Ground), facing the same way (placement as test_garrote_real; tune with --behind).
c47menu copied with its own ini: [Syringe] Enabled=1, Uses=2.
1. hooks in + uses read (c47menu_syringe: bit 31, uses left 2).
2. "giveall", the item menu stepped (PageDown) until its bar is on PoisonInjection, click = in hand.
3. fire pressed + released (prepare / strike) -> one hit, uses left 1, and within 4 s the victim counts as sedated (1).
4. informational: a second strike on nobody (miss) uses nothing.
`--stock`: the main checkout's c47menu.asi (no syringe module) - expected to FAIL.
python tests/test_syringe.py [--behind 55] [--forward]
"""
import os, struct, sys, time, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, testcopy, c47spk as S

RUN_ALONE = True
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
VICTIM_PATH, VICTIM = ["Characters", "1stFloor", "SP_BathRoom"], "Ground"

def place_behind(path, behind, flip):
    lv = S.Level(path); W = testcopy.world_positions(lv)
    d = [o for o in lv.objects if o.name == VICTIM and o.path == VICTIM_PATH][0]
    m = W[d.id]; fwd = m[2, :3] * (-1 if flip else 1)
    pos = m[3, :3] - fwd * behind + np.array([0, 5.0, 0])
    testcopy.place_hero(path, pos)
    lv = S.Level(path)
    hero = [o for o in lv.objects if o.name == "Hero" and o.path == ["Characters"]][0]
    heads = bytearray(lv.phea.maindata)
    struct.pack_into("<I", heads, hero.hoff + 12, lv.header(d.hoff)[3])        # same facing as the victim
    lv.phea.maindata = bytes(heads); lv.dirty.add(lv.objects[0])
    tmp = path + ".t.zip"; lv.save(tmp); shutil.move(tmp, path)

def main():
    stock = "--stock" in sys.argv
    behind = float(sys.argv[sys.argv.index("--behind") + 1]) if "--behind" in sys.argv else 55.0
    flip = "--forward" not in sys.argv
    src = os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip")
    def build(p): shutil.copy2(src, p); place_behind(p, behind, flip)
    path, rel = headless.cached_level("C5_Sanitarium", build, key=("syringe", behind, flip),
        depends=[src, os.path.abspath(__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_ASI if stock else SRC_ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Syringe]\nEnabled=1\nUses=2\n")
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True, plugins=[asi])
    u32 = headless.u32
    def syr():
        try: return g.plugin_call(asi, "c47menu_syringe")
        except KeyError: return None
    try:
        g.advance(1.5)
        s0 = syr()
        print("syringe at start: %s" % (None if s0 is None else "%#x" % s0))
        res["hooks in, 2 uses"] = s0 is not None and s0 >> 31 == 1 and s0 & 0xff == 2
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
        res["syringe in hand"] = held == "PoisonInjection"
        g.shot(os.path.join(OUT, "syringe_before.png"))
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6)        # prepare
        u32.PostMessageW(g.hwnd, 0x0202, 0, centre)                         # strike
        s1 = None
        for _ in range(10):
            g.advance(0.5); s1 = syr() or 0
            if (s1 >> 8) & 0xff >= 1: break
        g.shot(os.path.join(OUT, "syringe_after.png"))
        print("after the strike: uses %d, sedated %d, hits %d, refusals %d" % (s1 & 0xff, (s1 >> 8) & 0xff, (s1 >> 16) & 0x7f, (s1 >> 24) & 0x7f))
        res["hit: 1 use left"] = s1 & 0xff == 1 and (s1 >> 16) & 0x7f == 1
        res["victim sedated"] = (s1 >> 8) & 0xff == 1
        g.advance(5.0)                                                      # the animation and lock-out end
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6); u32.PostMessageW(g.hwnd, 0x0202, 0, centre); g.advance(1.5)
        s2 = syr() or 0
        print("informational, second strike (nobody in front): uses %d, hits %d" % (s2 & 0xff, (s2 >> 16) & 0x7f))
        res["alive"] = g.alive()
    finally:
        g.close()
    print(res)
    ok = all(res.values()) and len(res) == 5
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
