"""Probe: crouch + reload. Pistol (quick key 4), 2 shots, then A) crouch held -> reload, B) reload -> Ctrl during it.
Prints the playing slot (+0x945), the state word and the crouch plugin's state every 4 frames.
usage: mv_reload_probe.py [A|B] [old]"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_crouch
u32 = headless.u32
PD = os.path.join(r"J:\GameDev\C47" if "old" in sys.argv else C47, "mod", "assets", "plugins")
MENU = os.path.join(PD, "c47menu.asi"); TURN = os.path.join(PD, "c47turn.asi")
mode = "B" if "B" in sys.argv else "N" if "N" in sys.argv else "A"
path, rel = headless.cached_level("C1_HongKong", test_crouch.build, key=("crouch", 1),
    depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[TURN, MENU])
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    g.press("4"); g.advance(2.5)
    for _ in range(2):
        u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(4); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(1.0)
    name = lambda a: g.p.cstr(a, 30) if a > 0x10000 else "-"
    def show(tag):
        cur = g.p.u32(h + 0x945)
        clip = struct.unpack("<i", g.p.read(g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000 + 0x0ff05e9c, 4))[0]
        c = g.p.u32(g.p.u32(h + 0x1f6) + 0x28); pa = g.p.u32(c + 0x7c)
        print("%-6s clip %2d act %d %-18s state %#010x cur %-24s amb %-20s crouch %#x" % (tag, clip, g.p.read(c + 0x88, 1)[0],
              name(pa) if pa > 0x10000 else hex(pa), g.p.u32(h + 0x3034),
              name(g.p.u32(cur)) if cur > 0x10000 else "", name(g.p.u32(h + 0x1001)), g.plugin_call(MENU, "c47menu_crouch")), flush=True)
    show("start")
    shots = []
    if mode == "N":
        g.press("reload")
        for k in range(20):
            g.step(4); show("r%d" % k)
            if k in (3, 8): shots.append(g.shot())
    elif mode == "A":
        g.key_down("ctrl"); g.step(10); show("ctrl")
        g.press("reload")
        for k in range(20):
            g.step(4); show("r%d" % k)
            if k in (3, 8): shots.append(g.shot())
        g.key_up("ctrl"); g.step(4); show("up")
    else:
        g.press("reload"); g.step(4); show("rel")
        g.key_down("ctrl")
        for k in range(20):
            g.step(4); show("c%d" % k)
            if k in (3, 8): shots.append(g.shot())
        g.key_up("ctrl"); g.step(4); show("up")
    from PIL import Image
    im = Image.new("RGB", (640, 240))
    for i, x in enumerate(shots[:2]): im.paste(x.resize((320, 240)), (320 * i, 0))
    im.save(os.path.join(TOOLS, "test-results", "mv_reload_%s.png" % mode))
finally:
    g.close()
