"""Automated headless test: the sedative syringe (c47menu sedative.rs; tasks/notes/re-nonlethal.md stage 2; feature
`syringe`, default off).

Private copy of C5_1 (the only levels with the syringe item: C5_1 / C5_2). The intro cutscene is skipped (Esc) and
puts 47 back at the start, so he is moved LIVE (player vfunc 0x5a0) `--behind` cm from a victim, facing him: first the
patient "Madman - Tv2" (stands still upstairs), then the bathroom attendant (walks). NPCs carry no facing, so the
strike is tried from up to 8 sides until one hits; every try printed.
c47menu copied with its own ini: [Syringe] Enabled=1, Uses=2.
1. hooks in + uses read (c47menu_syringe: bit 31, uses left 2).
2. "giveall", the item menu stepped (PageDown) until its bar is on PoisonInjection, click = in hand.
3. per try: fire pressed + released (prepare / strike) -> one hit, uses left 1, and within 4 s the victim counts as sedated (1).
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
# tests/mutate.py: sedative.rs:427 [Syringe] Enabled=0 (sd_init returns: no hooks, c47menu_syringe bit 31 clear). Its
# --stock (main's c47menu, "no syringe module") is no fix-off any more once the feature is merged to main.
MUTATE = [("ini", "c47menu", "Syringe", "Enabled", "0")]
OUT = os.path.join(TOOLS, "test-results")
PLUG = os.path.join(OUT, "syringe_plugins")
SRC_ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
VICTIM_PATH, VICTIM = ["Characters", "1stFloor", "SP_BathRoom"], "Ground"
VICTIMS = ["Madman - Tv2", "SP_BathRoom"]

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

def victim_frame(path, flip):
    """(the attendant's level-data world position, his forward vector) from a level zip."""
    lv = S.Level(path); W = testcopy.world_positions(lv)
    d = [o for o in lv.objects if o.name == VICTIM and o.path == VICTIM_PATH][0]
    m = W[d.id]; return m[3, :3], m[2, :3] * (-1 if flip else 1)

def place_live(g, pos, deg):
    """Put 47 at pos facing deg (x/z world angle, 0 = +x, 90 = +z; test_suspicion's convention)."""
    import math
    h = g.hero(); yaw = math.radians(deg - 180.0); c, s = math.cos(yaw), math.sin(yaw)
    m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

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
        g.press("esc"); g.advance(3.0)                       # C5_1 opens with an intro cutscene ("Esc to skip")
        # the cutscene puts 47 back at the level start: move him behind the attendant again, live (his NPC position)
        import math
        lpos, fwd = victim_frame(src, flip)
        def cname(t):
            try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
            except OSError: return "?"
        cs = sorted(g.characters(), key=lambda t: float(np.linalg.norm((np.array(g.char_pos(t)) - lpos)[[0, 2]])))
        for t in cs[:6]: print("   char %-30s %s" % (cname(t), np.round(g.char_pos(t))))
        # victims, in order: the TV-room patient upstairs, who stands still (hit from +90 on 2026-12-02), then the
        # attendant, who walks his rounds (~70 cm/s: usually gone before the strike lands; Madman - C104 wanders too).
        # Track-link objects carry the group's name.
        byname = {cname(t): t for t in cs}
        victims = [byname[n] for n in VICTIMS if n in byname]
        f = np.array([fwd[0], 0.0, fwd[2]]); f /= np.linalg.norm(f)
        def approach(near, deg_off):
            """47 `behind` cm from the attendant's live position, facing him; deg_off turns the approach direction
            around him (NPC track-link objects carry no facing, so the strike tries several sides)."""
            vpos = np.array(g.char_pos(near)); a = math.radians(deg_off)
            d = np.array([f[0] * math.cos(a) - f[2] * math.sin(a), 0.0, f[0] * math.sin(a) + f[2] * math.cos(a)])
            hpos = vpos - d * behind + np.array([0, 5.0, 0])
            place_live(g, tuple(float(x) for x in hpos), math.degrees(math.atan2(d[2], d[0]))); g.advance(0.5)
            print("approach %+4d: attendant at %s, 47 %.0f cm away" % (deg_off, np.round(vpos), np.linalg.norm(np.array(g.hero_pos()) - vpos)))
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
            if k < 3 or held == "PoisonInjection": print("menu step %d: bar on %s" % (k, held))
            if held == "PoisonInjection": break
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(1.0)
        res["syringe in hand"] = held == "PoisonInjection"
        s1 = 0
        tries = [(v, off) for v in victims for off in (90, 0, 180, -90, 45, -45, 135, -135)]
        for k, (v, off) in enumerate(tries):
            print("victim %s" % cname(v), end=": "); approach(v, off)
            if k == 0: g.shot(os.path.join(OUT, "syringe_before.png"))
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.advance(0.6)        # prepare
            armed = g.p.read(g.hero() + 0x78b, 1)[0]
            u32.PostMessageW(g.hwnd, 0x0202, 0, centre)                         # strike
            for _ in range(10):
                g.advance(0.5); s1 = syr() or 0
                if (s1 >> 8) & 0xff >= 1 or (_ >= 3 and not (s1 >> 16) & 0x7f): break
            print("   armed %d, hits %d, sedated %d" % (armed, (s1 >> 16) & 0x7f, (s1 >> 8) & 0xff))
            if (s1 >> 16) & 0x7f: break
            g.advance(1.0)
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
