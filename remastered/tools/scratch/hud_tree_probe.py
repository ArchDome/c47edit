"""Probe (007 HUD auto-hide): the UI-class objects (HitmanDlc vtables 0xfeb0000..0xfebc000) in the object table -
vtable, shown flag, name, parent chain, position and half size. C1_2 in play.
argv: [level]. Screenshot: tools/test-results/hud_tree_probe.png."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np

lvl = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip"
g = headless.Game(lvl, lock=True, cmds=["god 1", "invisible 1"])
def name(p):
    try:
        a = g.p.u32(p + 0x34)
        if a < 0x10000: return ""
        b = g.p.read(a, 40).split(b"\0")[0]
        return b.decode("latin1") if all(32 <= c < 127 for c in b) else ""
    except OSError:
        return ""
try:
    g.advance(2.0)
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    ui = {}
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try: vt = g.p.u32(p)
        except OSError: continue
        if 0x0feb0000 <= vt < 0x0febc000: ui[p] = vt
    print(len(ui), "UI objects")
    def chain(p):
        out = []
        for _ in range(12):
            try: par = g.p.u32(p + 0x44)
            except OSError: break
            if not par: break
            out.append(name(par) or ("%#x" % par)); p = par
        return "/".join(reversed(out))
    rows = []
    for p, vt in ui.items():
        fl = g.p.u32(p + 0x3c); geo = struct.unpack("<4f", g.p.read(p + 8, 8) + g.p.read(p + 0x20, 8))
        rows.append((chain(p) + "/" + name(p), p, vt, fl, geo))
    for path, p, vt, fl, geo in sorted(rows):
        print("%#010x vt %#x fl %#010x %s %-60s xy %.0f,%.0f hw %.0f,%.0f" % ((p, vt, fl, "S" if fl & 0x100000 else "-", path) + geo))
    g.shot().save(os.path.join(TOOLS, "test-results", "hud_tree_probe.png"))
finally:
    g.close()
