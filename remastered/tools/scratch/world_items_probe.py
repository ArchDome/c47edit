"""Probe (saves, full save step 4): world items. 'Item' wrappers (class 0xfec78fc, made for an item in hand or lying
in the world; tasks/FIXES.md inventory research) in the object table: holder +0x48, model name via +0x70, parent
(+0x44) and positions. Then 47 drops the item in his hand (quick key 4 = pistol, then the drop key G) and the probe
prints the wrappers again, so a dropped item's record shows (new wrapper / holder cleared / position).
`world_items_probe.py [level]` (default C1_2, giveall).
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
from test_quick_items import ASI

VT_ITEM = 0x0fec78fc

def wrappers(g):
    p = g.p; rb = p.modules()["hitmandlc.dlc"] - 0x0fcc0000
    raw = np.frombuffer(p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = []
    for o in raw[(raw != 0) & (raw != 0xffffffff)]:
        o = int(o)
        try:
            if p.u32(o) != VT_ITEM + rb: continue
            holder = p.u32(o + 0x48); m = p.u32(o + 0x70)
            model = p.cstr(p.u32(m + 0x34), 40) if m else ""
            par = p.u32(o + 0x44)
            pname = p.cstr(p.u32(par + 0x34), 40) if par else ""
            pos = struct.unpack("<3f", p.read(o + 8, 12)); ppos = struct.unpack("<3f", p.read(par + 8, 12)) if par else ()
            mpos = struct.unpack("<3f", p.read(m + 8, 12)) if m else ()
            mpar = p.u32(m + 0x44) if m else 0
            mparn = p.cstr(p.u32(mpar + 0x34), 40) if mpar else ""
            out.append((o, holder, model, pname, tuple(round(v) for v in pos), tuple(round(v) for v in ppos),
                        tuple(round(v) for v in mpos), mparn, p.u32(o - 4)))
        except OSError: continue
    return out

def show(tag, ws, hero):
    print(tag, len(ws), "Item wrappers")
    for o, holder, model, pname, pos, ppos, mpos, mparn, ref in ws:
        print("   %#x ref %#x holder %s model %-14r parent %-16r pos %s parent pos %s | model pos %s model parent %r"
              % (o, ref, "47" if holder == hero else hex(holder), model, pname, pos, ppos, mpos, mparn))

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip"
    g = headless.Game(level, lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        hero = g.hero()
        show("level start:", wrappers(g), hero)
        g.press("4"); g.advance(1.5)
        print("in hand (hero+0x4c): %#x" % g.p.u32(hero + 0x4c))
        headless.Game.KEYS.setdefault("g", (0x47, 0x22))
        g.press("g"); g.advance(2.0)
        show("after dropping:", wrappers(g), hero)
        print("47 at", [round(v) for v in g.hero_pos()])
    finally:
        g.close()

if __name__ == "__main__":
    main()
