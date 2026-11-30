"""Probe: crouch (Ctrl) / sneak + mouse turn while standing still - which slot plays (+0x945) and what the turn slots hold.
usage: mv_turn_probe.py [crouch|sneak] [noturn] [old]   (old = the main checkout's plugins, i.e. before this branch)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_crouch

PD = os.path.join(r"J:\GameDev\C47" if "old" in sys.argv else C47, "mod", "assets", "plugins")
MENU = os.path.join(PD, "c47menu.asi"); TURN = os.path.join(PD, "c47turn.asi")
mode = sys.argv[1] if len(sys.argv) > 1 else "crouch"
doturn = "noturn" not in sys.argv
path, rel = headless.cached_level("C1_HongKong", test_crouch.build, key=("crouch", 1),
    depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_crouch_port.py")])
g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[TURN, MENU])
try:
    g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
    name = lambda a: g.p.cstr(a, 30) if a > 0x10000 else "-"
    seen = {}
    def show(tag):
        cur = g.p.u32(h + 0x945)
        nm = name(g.p.u32(cur)) if cur > 0x10000 else ""
        seen[nm] = seen.get(nm, 0) + 1
        print("%-6s yaw %7.1f state %#010x cur +%#x %-24s turnL %-22s turnR %-22s act %s" % (tag, g.hero_yaw(), g.p.u32(h + 0x3034), cur - h, nm,
              name(g.p.u32(h + 0x20a9)), name(g.p.u32(h + 0x214d)), act()), flush=True)
    def act():
        try:
            c = g.p.u32(g.p.u32(h + 0x1f6) + 0x28); p = g.p.u32(c + 0x7c)
            return "%d %s" % (g.p.read(c + 0x88, 1)[0], name(p) if p > 0x10000 else hex(p))
        except Exception as e: return "?"
    show("start")
    if mode == "crouch": g.key_down("ctrl")
    elif mode == "sneak": g.press("sneak")
    g.step(10); show("down"); shots = [g.shot()]
    def ctl():
        c = g.p.u32(h + 0x1f6); out = []
        for o in range(0, 0x60, 4):
            p = g.p.u32(c + o)
            for q in (p, ):
                try:
                    pp = g.p.u32(q + 0x7c) if q > 0x10000 else 0
                    if pp > 0x10000:
                        nm = g.p.cstr(pp, 24)
                        if nm and nm[0].isalpha(): out.append("%x:%s" % (o, nm))
                except Exception: pass
        return " ".join(out)
    print("ctl", ctl())
    for k in range(16):
        if doturn:
            headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(1)
            g.turn(300 if k < 8 else -300)
        g.step(3); show("t%d" % k)
        if k in (2, 5, 10): shots.append(g.shot()); print("ctl", ctl())
    g.step(20); show("end")
    if mode == "crouch": g.key_up("ctrl")
finally:
    g.close()
from PIL import Image
im = Image.new("RGB", (320 * len(shots), 240))
for i, x in enumerate(shots): im.paste(x.resize((320, 240)), (320 * i, 0))
im.save(os.path.join(TOOLS, "test-results", "mv_turn_%s%s.png" % (mode, "_old" if "old" in sys.argv else "")))
print("clips playing:", seen)
