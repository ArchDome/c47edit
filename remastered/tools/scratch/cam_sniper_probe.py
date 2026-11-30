"""Probe: sniper scope (R93 added to 47's inventory the way the level start does - scratch/inv_add.py), entered
with quick key 6 + X (ToggleWeaponMode); wheel zoom levels, W walks, one click = how many shots."""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

headless.Game.KEYS["six"] = (0x36, 0x07); headless.Game.KEYS["x"] = (0x58, 0x2D)
SC = os.path.join(headless.GAME, "scripts")
stock = "--stock" in sys.argv


def give(g, item):
    """Add a template from the level's Items_Group to 47's inventory (MSG_ADDITEMTOINVENTORY, as the level start)."""
    rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    h = g.hero(); msys = g.p.u32(g.sysinterface() + 0x59)
    def call(func, args, this):
        res = g.remote.alloc(bytes(4)); code = b"\x53\x89\xE3"                 # push ebx; mov ebx, esp
        for a in reversed(args): code += b"\x68" + struct.pack("<I", a)
        code += b"\xB9" + struct.pack("<I", this) + b"\xB8" + struct.pack("<I", func) + b"\xFF\xD0"
        code += b"\x89\xDC\x5B\xA3" + struct.pack("<I", res) + b"\xC2\x04\x00"  # mov esp, ebx; pop ebx; mov [res], eax
        return g.remote._run(code, res, 60)
    vf = lambda o, off: g.p.u32(g.p.u32(o) + off)
    db = call(vf(msys, 0x30), (), msys); out = g.remote.alloc(bytes(4))
    call(vf(db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), db)
    grp = g.p.u32(out)
    if grp < 0x1000000: grp = g.obj(grp)
    t = call(vf(grp, 0x3fc), (g.remote.alloc(item.encode() + b"\0"), 0), grp)
    if not t: return False
    mid = call(vf(msys, 0xf8), (g.remote.alloc(b"MSG_ADDITEMTOINVENTORY\0"), 0x0fedfc98 + rb, 1), msys)
    call(vf(h, 0x268), (mid, g.p.u32(t - 4)), h)
    return True


if __name__ == "__main__":
    PATCH = [("hitmandlc.dlc", 0x2e615, bytes([0x90] * 6)), ("hitmandlc.dlc", 0x2e932, bytes([0x90] * 6))] if "--move" in sys.argv else []
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], sound=not stock, text=True, patches=PATCH)
    try:
        g.advance(2)
        mods = g.p.modules()
        mc = None
        if not stock:
            b = Bin(os.path.join(SC, "c47menu.asi")); mc = mods["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
        def slots(): return struct.unpack("<12I", g.p.read(mc, 48)) if mc else (0,) * 12
        def zoom():
            try:
                sc = slots()[8]
                return "%.4f lvl %d" % (struct.unpack("<d", g.p.read(g.p.u32(sc + 8) + 0x16e, 8))[0], g.p.u32(sc + 0xd4))
            except Exception: return "-"
        def show(tag):
            m = slots()
            print("%-26s zoom %s  47 at %s  bino %d sniper %d wheel %d  state %08x  8a1 %d" % (
                tag, zoom(), [round(v) for v in g.hero_pos()], m[5], m[6], m[7], g.p.u32(g.hero() + 0x3034),
                g.p.read(g.hero() + 0x8a1, 1)[0]))
        def wheel(n):
            for _ in range(abs(n)):
                headless.u32.PostMessageW(g.hwnd, 0x020A, (120 if n > 0 else (65536 - 120)) << 16, 0); g.step(4)
        print("R93 given:", give(g, "RifleR93Tactical")); g.advance(1)
        show("start")
        g.press("six"); g.advance(1.5); show("quick key 6")
        def click(frames=3):
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(frames); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, 0)
        click(); g.advance(1.5); show("click (fire)")
        if not slots()[6]:
            g.press("x"); g.advance(1.5); show("X (weapon mode)")
            click(); g.advance(1.5); show("click again")
        g.shot(os.path.join(TOOLS, "test-results", "cam_scope_sniper.png"))
        wheel(1); g.advance(0.5); show("wheel up 1")
        wheel(1); g.advance(0.5); show("wheel up 2")
        wheel(-1); g.advance(0.5); show("wheel down 1")
        g.hold("forward", 1.0); show("W held 1 s")
        g.capture_log(); g.take_log()
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, 0); g.advance(1.5)
        show("after click")
        g.shot(os.path.join(TOOLS, "test-results", "cam_scope_sniper2.png"))
    finally:
        g.close()
