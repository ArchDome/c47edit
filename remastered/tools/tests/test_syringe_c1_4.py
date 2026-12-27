"""Automated headless test: the syringe sedates in C1_4 and every mission's shop sells it (owner, playtest 042: "I just
tried using the syringe after doing the give all cheat and it does appear that it counts as a guard kill ... for every
mission, I can buy two syringes from the shop and make sure ... these syringes actually sedate").

042 shipped with features.ini `syringe = no` (a merge dropped the owner's test switch): c47menu's [Syringe] Enabled=0,
no sedative hooks, the stock PoisonInjection killed and the rating counted a guard kill. tasks/notes/syringe-shop.md.
Static (the test install's levels, as built):
  1. every mission laptop (C*_*_Laptop.zip) has the PoisonInjection group and the shop bit (close-combat mask 0x100),
     and every mission (C?_?.zip) has the group, so a bought syringe is there - rr_syringe runs after the armory import
     or, with armory = no, after build_mod imports that one group alone.
  2. the installed c47menu.ini has [Syringe] Enabled=1 and Uses=2 (= two syringes' worth per mission).
In the game (the install's C1_4 and its own c47menu.ini; "giveall"):
  3. hooks in, 2 uses (c47menu_syringe bit 31, low byte 2); the item menu's bar on PoisonInjection, click = in hand.
  4. 47 is put behind a standing guard (8 sides tried): one hit, 1 use left, the guard counts as sedated (1).
  5. no kill: 6 s after the strike the death was seen in play (c47menu_rating_dead high word, RR_StKDead, up by 1: the
     sleeper has the engine's dead flag) and still the rating's guard / civilian / target kills (c47menu_rating_get
     4 / 5 / 6, rt_stats: the sedated taken off) are unchanged.
MUTATE: [Syringe] Enabled=0 (= playtest 042's install): no hooks, the stock syringe kills -> FAIL.
python tests/test_syringe_c1_4.py [--behind 55]
"""
import glob, math, os, struct, sys, shutil, configparser
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, c47spk as S, rr_syringe

RUN_ALONE = True                                       # item menu clicks
MUTATE = [("ini", "c47menu", "Syringe", "Enabled", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_c1_4_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def place_live(g, pos, deg):
    """47 at pos facing deg (x/z world angle, 0 = +x, 90 = +z), live (player vfunc 0x5a0)."""
    h = g.hero(); yaw = math.radians(deg - 180.0); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def static_checks(res):
    laps = sorted(glob.glob(os.path.join(headless.GAME, "C*", "C?_?_Laptop.zip")))
    bad = []
    for z in laps:
        lv = S.Level(z); o, e = rr_syringe.cc_entry(lv)
        mask = e[2] if o is not None and isinstance(e[2], int) else None
        if not rr_syringe.has_item(lv) or mask is None or not mask & rr_syringe.BIT: bad.append(os.path.basename(z))
    print("laptops: %d, without the syringe row: %s" % (len(laps), bad or "none"))
    res["every mission laptop sells the syringe"] = len(laps) >= 10 and not bad
    mis = sorted(glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))
    nomis = [os.path.basename(z) for z in mis if not rr_syringe.has_item(S.Level(z))]
    print("missions: %d, without the syringe item: %s" % (len(mis), nomis or "none"))
    res["every mission has the syringe item"] = len(mis) >= 10 and not nomis
    cp = configparser.RawConfigParser(strict=False); cp.optionxform = str
    cp.read(os.path.join(headless.GAME, "scripts", "c47menu.ini"))
    en, uses = cp.get("Syringe", "Enabled", fallback="?"), cp.get("Syringe", "Uses", fallback="?")
    print("installed c47menu.ini [Syringe] Enabled=%s Uses=%s" % (en, uses))
    res["installed ini: Enabled=1, Uses=2"] = en.strip() == "1" and uses.strip() == "2"

def main():
    behind = float(sys.argv[sys.argv.index("--behind") + 1]) if "--behind" in sys.argv else 55.0
    res = {}
    static_checks(res)
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(SRC_ASI, asi)
    shutil.copy2(os.path.join(headless.GAME, "scripts", "c47menu.ini"), os.path.join(PLUG, "c47menu.ini"))
    g = headless.Game("C1_HongKong/C1_4.zip", cmds=["god 1", "invisible 1", "giveall"], timeout=150, lock=True, plugins=[asi])
    u32 = headless.u32
    call = lambda n, *a: g.plugin_call(asi, n, a)
    def syr():
        try: return call("c47menu_syringe")
        except KeyError: return None
    try:
        g.advance(3.0)
        def cname(t):
            try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            except OSError: return "?"
        hp = np.array(g.hero_pos())
        cs = [t for t in g.characters() if "Guard" in cname(t) or "Bodyguard" in cname(t) or "RedDragon" in cname(t)]
        cs.sort(key=lambda t: float(np.linalg.norm((np.array(g.char_pos(t)) - hp)[[0, 2]])))
        for t in cs[:5]: print("   guard %-40s %s" % (cname(t), np.round(g.char_pos(t))))
        s0 = syr()
        print("syringe at start: %s" % (None if s0 is None else "%#x" % s0))
        res["hooks in, 2 uses"] = s0 is not None and s0 >> 31 == 1 and s0 & 0xff == 2
        import test_quick_items as Q
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        held = None
        for k in range(60):                                  # step the item menu's bar onto the syringe
            g.press("pagedown"); g.step(3)
            try: held = Q.bar_row(g)[1]
            except Exception: held = None
            if held == "PoisonInjection": break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(1.0)
        print("item menu: bar on %s" % held)
        res["syringe in hand"] = held == "PoisonInjection"
        k0 = [call("c47menu_rating_get", i) for i in (4, 5, 6)]; d0 = call("c47menu_rating_dead") >> 16
        s1 = 0; victim = None
        for v in cs[:3]:
            for off in (0, 90, 180, -90, 45, -45, 135, -135):
                vpos = np.array(g.char_pos(v)); a = math.radians(off)
                d = np.array([math.cos(a), 0.0, math.sin(a)])
                place_live(g, tuple(float(x) for x in vpos - d * behind + np.array([0, 5.0, 0])), math.degrees(math.atan2(d[2], d[0])))
                g.advance(0.5)
                u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6)        # prepare
                u32.PostMessageW(g.hwnd, 0x0202, 0, centre)                         # strike
                for _ in range(10):
                    g.advance(0.5); s1 = syr() or 0
                    if (s1 >> 8) & 0xff >= 1 or (_ >= 3 and not (s1 >> 16) & 0x7f): break
                print("   %s from %+4d: hits %d, sedated %d" % (cname(v), off, (s1 >> 16) & 0x7f, (s1 >> 8) & 0xff))
                if (s1 >> 16) & 0x7f: victim = v; break
                g.advance(1.0)
            if victim: break
        g.advance(6.0)
        g.shot(os.path.join(OUT, "syringe_c1_4_after.png"))
        k1 = [call("c47menu_rating_get", i) for i in (4, 5, 6)]; d1 = call("c47menu_rating_dead") >> 16
        print("after the strike: uses %d, sedated %d, hits %d; kills guard/civ/target %s -> %s, deaths in play %d -> %d"
              % (s1 & 0xff, (s1 >> 8) & 0xff, (s1 >> 16) & 0x7f, k0, k1, d0, d1))
        res["hit: 1 use left"] = s1 & 0xff == 1 and (s1 >> 16) & 0x7f == 1
        res["victim sedated"] = (s1 >> 8) & 0xff == 1
        # RR_StKDead counts every death the poll sees, the sleeper too (the engine's dead flag): rating.rs rt_stats then
        # takes the sedated off the guard / civilian kills. So: the death seen (d up) and still no kill counted.
        res["no kill counted"] = victim is not None and k1 == k0 and d1 >= d0 + 1
    finally:
        g.close()
    print("checks:", res)
    ok = all(res.values()) and len(res) == 8
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
