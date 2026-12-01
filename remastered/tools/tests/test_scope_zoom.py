"""Automated headless test: binoculars / sniper scope - the wheel zooms, WASD keeps walking (playtest 003; c47menu
camera.rs ScopeWheel / ScopeMove).

C1_2 with c47menu loaded (own ini: QuickTake=1; the rest defaults). The binoculars and the rifle scope are one camera (ScopeCamera); its zoom
is the render camera's double at [[cam+8]+0x16e] (smaller = closer), the sniper's zoom level [cam+0xd4]. The camera
object is the `this` the scope's zoom checks run with (c47menu_cam[8], recorded by the stubs).
  binoculars (giveall, the game's Binoculars key: scan code 6, virtual key 0): W held 1 s must walk 47 (> 50 cm) and leave the zoom alone (stock: W zooms in, 47 stands);
    one wheel notch up = zooming in until the next notch (zoom falls, then holds), a notch down = zooming out.
  sniper rifle (an R93 added to 47's inventory the way the level start does, quick key 6, X, click = the scope):
    a notch up = one level closer, a notch down = back; W held 1 s walks 47.
`--stock`: without the plugin (expected to FAIL: no wheel zoom, W zooms instead of walking, no quick key for the rifle).
"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
# "five" = the game's own Binoculars action (stock Hitman.cfg: scan code 6 = the 5 key), posted with virtual key 0:
# c47menu's quick key 5 (assault rifles since playtest 004) matches the virtual key, the game binds the scan code
headless.Game.KEYS["binoculars"] = (0, 0x06); headless.Game.KEYS.setdefault("six", (0x36, 0x07))
headless.Game.KEYS.setdefault("x", (0x58, 0x2D))

# its own copy + ini: the quick keys take at once (QuickTake=1, the way these scope tests were written; the default
# quick keys only highlight and the player clicks). Key 6 = sniper rifles (the default).
PLUG = os.path.join(TOOLS, "test-results", "scope_plugin_%d" % os.getpid())   # per process: the two scope tests run side by side
INI = "[Menu]\nQuickTake=1\n"

def plugin():
    import shutil
    os.makedirs(PLUG, exist_ok=True); shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    return os.path.join(PLUG, "c47menu.asi")


def give(g, item):
    """Add a template from the level's Items_Group to 47's inventory (MSG_ADDITEMTOINVENTORY, as the level start does:
    HitmanDlc ~0xfd03200; scratch/inv_add.py)."""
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


def run(level_cmds, stock, body):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=level_cmds, plugins=[] if stock else [plugin()])
    try:
        g.advance(2)
        mc = None
        if not stock:
            b = Bin(ASI); mc = g.p.modules()["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
        def cam():
            return struct.unpack("<12I", g.p.read(mc, 48))[8] if mc else 0
        g.stops = lambda: struct.unpack("<I", g.p.read(mc + 48, 4))[0] if mc else 0
        def zoom():
            c = cam()
            try: return struct.unpack("<d", g.p.read(g.p.u32(c + 8) + 0x16e, 8))[0], g.p.u32(c + 0xd4)
            except Exception: return float("nan"), -1
        def wheel(n):
            for _ in range(abs(n)):
                headless.u32.PostMessageW(g.hwnd, 0x020A, (120 if n > 0 else 65536 - 120) << 16, 0); g.step(4)
        def walk(secs):
            p0 = np.array(g.hero_pos()); g.hold("forward", secs); g.step(5)
            return float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]]))
        return body(g, zoom, wheel, walk)
    finally:
        g.close()


def binoculars(g, zoom, wheel, walk):
    g.press("binoculars"); g.advance(1.0)
    z0 = zoom()[0]
    moved = walk(1.0); z1 = zoom()[0]
    wheel(1); g.advance(0.7); z2 = zoom()[0]
    wheel(1); g.step(2); z3 = zoom()[0]; g.advance(0.7); z4 = zoom()[0]
    wheel(-1); g.advance(0.7); z5 = zoom()[0]
    g.advance(8.0); z6 = zoom()[0]; s6 = g.stops()          # zooming out runs into the limit: the wheel zoom ends there
    g.advance(1.0); z7 = zoom()[0]
    wheel(1); g.advance(8.0); s8 = g.stops()                # and in to the other limit
    print("limit: zoom out %.3f -> %.3f (stops %d); zoom in to the limit stops %d" % (z6, z7, s6, s8))
    limit_ok = abs(z7 - z6) < 0.0005 and s6 >= 1 and s8 >= 2
    g.shot(os.path.join(TOOLS, "test-results", "scope_binoculars.png"))
    print("binoculars: zoom %.3f; W 1 s -> walked %.0f cm, zoom %.3f; notch up -> %.3f; notch again -> %.3f, 0.7 s later "
          "%.3f; notch down -> %.3f" % (z0, moved, z1, z2, z3, z4, z5))
    return (z0 == z0 and moved > 50 and abs(z1 - z0) < 0.002 and z2 < z1 - 0.05 and abs(z4 - z3) < 0.002
            and z5 > z4 + 0.05 and limit_ok)


def sniper(g, zoom, wheel, walk):
    given = give(g, "RifleR93Tactical"); g.advance(1.0)
    g.press("six"); g.advance(1.5)
    g.press("x"); g.advance(1.0)
    headless.u32.PostMessageW(g.hwnd, 0x0201, 1, 0); g.step(3); headless.u32.PostMessageW(g.hwnd, 0x0202, 0, 0)
    g.advance(1.5)
    l0 = zoom()[1]
    wheel(1); g.advance(0.5); l1 = zoom()[1]
    wheel(-1); g.advance(0.5); l2 = zoom()[1]
    moved = walk(1.0); l3 = zoom()[1]
    g.shot(os.path.join(TOOLS, "test-results", "scope_sniper.png"))
    print("sniper: R93 given %s; scope level %d; notch up -> %d; notch down -> %d; W 1 s -> walked %.0f cm (level %d)"
          % (given, l0, l1, l2, moved, l3))
    return l0 == 0 and l1 == 1 and l2 == 0 and moved > 50 and l3 == 0


def main():
    stock = "--stock" in sys.argv
    ok_b = run(["god 1", "giveall"], stock, binoculars)
    ok_s = run(["god 1"], stock, sniper)
    ok = ok_b and ok_s
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
