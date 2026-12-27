"""Automated headless test: [ and ] change the draw distance, live and kept per level (c47menu draw_dist.rs, feature
draw_distance_keys; owner 2026-12-25: "lets bring back [ and ] keys adjusting draw distance").

The gameplay camera ("MouseConCam") holds its range as a double at +0x186 (test_draw_distance.py). A private plugin copy with
its own c47menu.ini: [Menu] DrawDistance=250, [DrawDistance] (the levels' defaults) C1_2=150, C1_4=175 (no step of its own).
Part 0 (no game): the shipped table (build_mod.py DRAW_LEVELS) has C2_1, C2_2, C4_1, C4_2 and C4_3 at 150, the rest at DRAW_DEFAULT 250.
Part 1 (C1_4, started directly): 175 % at the start; ] to 400, 400; [ down past 175 (= the default again: the kept choice is
  gone from [DrawDistanceMine]) to 50, 50; back up past 100 = the level's own number bit for bit; after every press the camera's range is exactly level x percent (never x percent twice);
  the line on screen says it; a held key steps about three times a second, not per repeat; nothing with the console open; no other camera of the level is touched (but Camera01,
  which the stock engine sets to the game camera's range by itself: `--copy` shows it without the plugin); the ini keeps the last value under [DrawDistanceMine], the
  defaults untouched; the level's own number is the one the game has without the plugin.
Part 2 (menu -> C1_2 -> laptop): 150 from its default; ] = 200; F5, F9, then F11 F11: still level x 2.00 each time;
  nothing on the Esc menu;
  then out to the main menu and C1_4 in the same process: nothing with its briefing laptop up, then that level's
  value from part 1.
Part 3 (new process, C1_2): 200.
`--stock`: without the plugin; MUTATE: DrawDistanceKeys=0 (both must FAIL). `--part N`: only that one. Screens: test-results/draw_keys/.
exit 0 = pass
"""
import functools, os, re, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE); sys.path.insert(1, TOOLS)
import headless
import test_checkpoint as tc

RUN_ALONE = True      # real menu route, wall-clock key repeats
MUTATE = [("ini", "c47menu", "Menu", "DrawDistanceKeys", "0")]
OUT = os.path.join(TOOLS, "test-results", "draw_keys")
PLUG = os.path.join(OUT, "plugin"); ASI = os.path.join(PLUG, "c47menu.asi"); INI = os.path.join(PLUG, "c47menu.ini")
K = headless.Game.KEYS
K["less"] = (0xDB, 0x1A); K["more"] = (0xDD, 0x1B); K["f11"] = (0x7A, 0x57); K["f5"] = (0x74, 0x3F); K["f9"] = (0x78, 0x43)
STOCK = "--stock" in sys.argv
u32 = headless.u32
res = {}

def check(name, good, *info):
    res[name] = res.get(name, True) and bool(good)
    print("   %-58s %s  %s" % (name, "ok" if good else "FAIL", " ".join(str(i) for i in info)), flush=True)

def cams(g):
    """{address: (name, range)} of the level's cameras: the gameplay camera and every object of its class."""
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); objs = []
    main = None
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            n = g.p.cstr(g.p.u32(p + 0x34), 40); objs.append((p, g.p.u32(p), n))
            if n == "MouseConCam": main = p
        except OSError: pass
    if not main: return None, {}
    vt = g.p.u32(main)
    return main, {p: (n, g.p.read(p + 0x186, 8)) for p, v, n in objs if v == vt}

def far(g):
    m, _ = cams(g); return struct.unpack("<d", g.p.read(m + 0x186, 8))[0] if m else 0.0

def state(g):
    if STOCK: return (0,) * 8
    from pe_util import Bin
    b = Bin(ASI); return struct.unpack("<8I", g.p.read(g.p.modules()["c47menu.asi"] + b.exports["c47menu_dd_state"] - b.base, 32))

def toast(g):
    if STOCK: return ""
    a = g.plugin_call(ASI, "c47menu_dd_toast"); return g.p.cstr(a, 32) if a else ""

def settle(g, n=12):
    for _ in range(n): g.step(1); time.sleep(0.02)

def tap(g, k): g.press(k); settle(g)

def right(g, base, pct): return base and abs(far(g) - base * pct / 100.0) < 0.1

def ini():
    """{section: {key: value}} of the private ini."""
    out, sec = {}, None
    for l in open(INI, encoding="latin-1").read().splitlines():
        m = re.match(r"\s*\[(.+?)\]", l)
        if m: sec = out.setdefault(m.group(1), {}); continue
        if sec is not None and "=" in l and not l.lstrip().startswith(";"): k, v = l.split("=", 1); sec[k.strip()] = v.strip()
    return out

def plugins(): return [] if STOCK else [ASI]

@functools.lru_cache(None)                                   # one game per level
def stock_range(level):
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1"], plugins=[])
    try:
        g.advance(1.5); m, a = cams(g); f = m and far(g)
        if "--copy" in sys.argv and m:                       # does the engine itself hand the game camera's range to others?
            num = lambda b: struct.unpack("<d", b)[0]
            for v in (15000.0, 9000.0, f):
                g.p.write(m + 0x186, struct.pack("<d", v)); g.advance(1.5); b = cams(g)[1]
                print("   stock, game camera set to %.0f: other cameras changed: %s" % (v, [(a[p][0], num(a[p][1]), num(b[p][1])) for p in b if p in a and p != m and a[p][1] != b[p][1]]))
        return f
    finally: g.close()

def part1():
    print("part 1: C1_4"); base = stock_range("C1_HongKong/C1_4.zip"); print("   the level's own range:", base)
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins())
    try:
        g.advance(2.5); settle(g, 60)
        before = cams(g)[1]
        check("start = the level's default, 175 %", right(g, base, 175), far(g))
        for key, want in [("more", w) for w in (200, 250, 300, 400, 400)] + [("less", w) for w in (300, 250, 200, 175, 150, 125, 100, 75, 50, 50)] \
                + [("more", w) for w in (75, 100, 125, 150)]:
            tap(g, key); f = far(g); t = toast(g)
            check("each step: range = level x percent", right(g, base, want), "%s -> %d %%: %.2f" % (key, want, f))
            check("each step: the line on screen", t == "Draw distance %d %%" % want + (" (default)" if want == 175 else ""), repr(t))
            if not STOCK: m = ini().get("DrawDistanceMine", {}).get("C1_4"); check("each step: kept, and nothing at the default", m == (None if want == 175 else str(want)), m)
            if want == 100: check("100 % = the level's own number exactly", f == base, f)
            if want in (50, 150, 400): g.shot(os.path.join(OUT, "c1_4_%d.png" % want))   # (looked at by eye: the fog follows)
        # a held key (now at 150): repeats every ~33 ms for 1.2 s of wall time
        n0 = state(g)[1]; vk, sc = K["less"]; t0 = time.time(); reps = 0
        g.key_down("less")
        while time.time() - t0 < 1.2: g.step(1); time.sleep(0.03); reps += 1; u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))
        g.key_up("less"); settle(g); n = state(g)[1] - n0
        check("held: steps slowly", 2 <= n <= 5, "%d steps for %d repeats" % (n, reps))
        tap(g, "more"); now = state(g)[0]; steps = state(g)[1]
        def blocked(what):
            tap(g, "more"); tap(g, "less"); tap(g, "more"); check("no step with %s" % what, not STOCK and state(g)[1] == steps, state(g)[:2])
        g.press("tilde"); settle(g); blocked("the console open"); g.press("tilde"); settle(g)
        tap(g, "more"); check("keys work again after it", state(g)[1] == steps + 1, state(g)[:2])
        after = cams(g)[1]; m = cams(g)[0]
        others = [(before[p][0], struct.unpack("<d", before[p][1])[0], struct.unpack("<d", after[p][1])[0]) for p in before if p in after and p != m and before[p][1] != after[p][1]
                  and before[p][0] != "Camera01"]          # the stock engine itself hands Camera01 the game camera's range (--copy shows it)
        check("the level's other cameras untouched (%d)" % (len(after) - 1), not others, others[:4])
        s = state(g)
        settle(g, 30); i = ini() if not STOCK else {}
        check("the ini keeps it per level", i.get("DrawDistanceMine") == {"C1_4": str(s[0])} and i["DrawDistance"] == {"C1_2": "150", "C1_4": "175"}
              and i["Menu"].get("DrawDistance") == "250", i.get("DrawDistance"), i.get("DrawDistanceMine"))
        return s[0]
    finally: g.close()

def stock_c14(): return 6000.0                              # part 1 checks it is the level's own

def exit_row(g):
    """Menu position of the hub's "Exit to main menu"."""
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); vt = g.p.modules()["hitmandlc.dlc"] + 0x0feb8be8 - 0x0fcc0000
    for o in raw[(raw != 0) & (raw != 0xffffffff)]:
        o = int(o)
        try:
            if g.p.u32(o) != vt or g.p.cstr(g.p.u32(g.p.u32(o + 0x44) + 0x34), 20) != "StateMainMenu": continue
            x, y = struct.unpack("<2f", g.p.read(o + 8, 8)); hx, hy = struct.unpack("<2f", g.p.read(o + 0x20, 8))
        except OSError: continue
        if 300 < y < 360: return x + hx, y + hy

def part2(c14):
    print("part 2: C1_2, F5 / F9, F11 F11, then C1_4"); base = stock_range("C1_HongKong/C1_2.zip"); print("   the level's own range:", base)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, plugins=plugins())
    g.briefing_power = lambda: g.press("esc")               # LaptopSpace=0 in our ini: Esc = the briefing's power button
    try:
        tc.to_mission(g); tc.wait_ready(g, STOCK); tc.wait_limo(g); settle(g, 60)
        check("C1_2 starts at its default, 150 %", right(g, base, 150), far(g))
        tap(g, "more"); check("] = 200 %", right(g, base, 200), far(g))
        if STOCK: return
        g.plugin_call(ASI, "c47menu_sv_set_difficulty", (1,)); tc.run(g, 1.0)      # Normal: a fresh profile is Professional (no saves)
        g.press("f5"); tc.run(g, 3.0); print("   F5: sv_f5", g.plugin_call(ASI, "c47menu_sv_f5"))
        n = (g.plugin_call(ASI, "c47menu_checkpoint") >> 8) & 0xff; g.take_log(); g.press("f9"); end = time.time() + 240
        while time.time() < end and ((g.plugin_call(ASI, "c47menu_checkpoint") >> 8) & 0xff) == n: tc.run(g, 0.5)
        loaded = ((g.plugin_call(ASI, "c47menu_checkpoint") >> 8) & 0xff) > n
        tc.wait_ready(g, False); tc.run(g, 3.0)
        check("after F9: still level x 2.00", loaded and right(g, base, 200), "loaded %s" % loaded, far(g))
        g.take_log(); g.press("f11"); tc.run(g, 0.5); g.press("f11"); seen = []; end = time.time() + 240
        while time.time() < end and not any("Prescene push" in l and "C1_2" in l for l in seen): tc.run(g, 0.5); seen += g.take_log()
        again = any("Prescene push" in l and "C1_2" in l for l in seen)
        tc.run(g, 6.0)
        if g.plugin_call(ASI, "c47menu_laptop_up") & 1: g.briefing_power(); tc.run(g, 6.0)
        tc.wait_ready(g, False); tc.run(g, 2.0)
        check("after F11 F11: still level x 2.00", again and right(g, base, 200), "restarted %s" % again, far(g))
        # another level in the same game: Esc hub -> "Exit to main menu" (between the mod's rows at y 285 and 365) -> level list
        g.press("esc"); g.advance(2.0); settle(g, 30); b = exit_row(g); print("   exit row:", b)
        g.shot(os.path.join(OUT, "hub.png"))
        s0 = state(g)[1]; tap(g, "less"); check("no step on the Esc menu", bool(b) and state(g)[1] == s0, state(g)[:2])
        if b: g.menu_click(*b); g.advance(1); g.menu_click(298, 258)       # "Are you sure?" Yes
        g.advance(5); g.shot(os.path.join(OUT, "menu.png")); g.take_log()
        g.press("enter"); g.advance(4); g.press("enter"); g.advance(4); g.shot(os.path.join(OUT, "list.png"))
        g.menu_click(60, 190 + 18 * g.LEVEL_ROWS.index("C1_4")); g.step(10); g.press("enter"); g.advance(10)
        there = any("C1_4" in l for l in g.take_log()); s0 = state(g)[1]; up = g.plugin_call(ASI, "c47menu_laptop_up") & 1
        tap(g, "more"); tap(g, "less"); tap(g, "more"); check("no step with the laptop open", up and state(g)[1] == s0, "up %d" % up, state(g)[:2])
        g.briefing_power(); g.advance(6); tc.wait_ready(g, False); settle(g, 60)
        check("another level in the same game: C1_4 at its own %d %%" % c14, there and right(g, stock_c14(), c14), "C1_4 up %s" % there, far(g))
    finally: g.close()

def part3():
    print("part 3: C1_2 in a new process"); base = stock_range("C1_HongKong/C1_2.zip")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins())
    try: g.advance(2.5); settle(g, 60); check("a new start: C1_2 at its own 200 %", right(g, base, 200), far(g))
    finally: g.close()

def main():
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(tc.ASI, ASI)
    with open(INI, "w", newline="\r\n") as f: f.write("[Menu]\nDrawDistance=250\nQuickRestart=1\nLaptopSpace=0\n[DrawDistance]\nC1_2=150\nC1_4=175\n")
    import build_mod as B
    t = B.draw_distance_ini(); got = dict(l.split("=") for l in t.splitlines() if l and l[0] not in ";[")
    check("the shipped defaults: five levels 150, else 250", got == dict.fromkeys(("C2_1", "C2_2", "C4_1", "C4_2", "C4_3"), "150") and B.DRAW_DEFAULT == 250, got)
    only = sys.argv[sys.argv.index("--part") + 1] if "--part" in sys.argv else "123"
    c14 = (part1() if "1" in only else 175) or 175
    if "2" in only: part2(c14)
    if "3" in only: part3()
    ok = res and all(res.values())
    for k, v in res.items(): print("%-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
