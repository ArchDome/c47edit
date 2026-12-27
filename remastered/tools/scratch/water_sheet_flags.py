"""Q48 diagnosis: the live geom flag word (+0x3c) of C2_2's harbour water sheets (WaterTop_ / WaterBottom_) and of the
backdrop grid, with 47 standing on the Pier_02 / Pier_01 edge vs 47 over the water. Which bits change with where 47 is?
python scratch/water_sheet_flags.py            (one headless C2_2 game, private copy of the built level, muted, off-screen)
"""
import glob, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless
import numpy as np
import test_checkpoint as tc

NAMES = ("WaterTop_", "WaterBottom_", "Grid Obj02", "InsideBound", "insidebound", "PierWall_6_13")
SPOTS = [("Pier_02 edge", (8454, 814, 2600)), ("over water bound 15", (12000, 915, 0)), ("Pier_01 edge", (-8600, 880, 2600)),
         ("over water bound 16", (-19000, 915, 0)), ("quay north", (-5299, 814, 12017))]

def objects(g):
    sm = g._sysmem()
    raw = np.frombuffer(g.p.read(g.p.u32(sm + 0xd), 0x40000 * 4), dtype="<u4")
    out = []
    for p in raw[raw != 0]:
        p = int(p)
        try:
            nm = g.p.cstr(g.p.u32(p + 0x34), 40)
        except OSError:
            continue
        if nm.startswith(NAMES):
            try: par = g.p.cstr(g.p.u32(g.p.u32(p + 0x44) + 0x34), 40)
            except OSError: par = "?"
            out.append((p, nm, par))
    return out

def main():
    src = glob.glob(os.path.join(headless.GAME, "C*", "C2_2.zip"))[0]
    path, rel = headless.private_level(os.path.basename(os.path.dirname(src))); shutil.copy2(src, path)
    g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=150, cmds=["god 1", "invisible 1"])
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        objs = objects(g); print("%d objects" % len(objs), flush=True)
        rows = {p: [nm, par] for p, nm, par in objs}
        for label, pos in SPOTS:
            tc.move(g, g.hero(), pos); g.step(2)
            for p in rows: rows[p].append(g.p.u32(p + 0x3c))
            print("47 at %s (%s)" % ([round(v) for v in g.hero_pos()], label), flush=True)
        print("%-16s %-26s %s" % ("name", "parent", "  ".join("%-10s" % s[0][:10] for s in SPOTS)))
        for p, r in sorted(rows.items(), key=lambda kv: (kv[1][1], kv[1][0])):
            print("%-16s %-26s %s%s" % (r[0], r[1][:26], "  ".join("%#010x" % v for v in r[2:]), "   *" if len(set(r[2:])) > 1 else ""))
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    main()
