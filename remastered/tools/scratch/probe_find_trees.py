"""Scratch (a2, leaves flicker): list C1_4 objects whose name has tree / leaf / plant / bush, with their world
position (sum of the parents' +8) and flags. python scratch/probe_find_trees.py [pattern ...]"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc

def main():
    pats = [a.lower() for a in sys.argv[1:]] or ["tree", "leaf", "leav", "plant", "bush", "palm"]
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, timeout=200, cmds=["god 1"], plugins=[tc.ASI])
    try:
        tc.run(g, 2.0)
        si = g.p.u32(g._globals()["?g_pSysInterface@@3PAVZSysInterface@@A"])
        root = g.p.u32(g.p.u32(si + 0x59) + 0x10a)
        stack = [(root, (0.0, 0.0, 0.0))]; seen = set(); n = 0; hits = []
        while stack and len(seen) < 60000:
            o, par = stack.pop()
            if not o or o in seen: continue
            seen.add(o)
            try:
                nm = g.p.cstr(g.p.u32(o + 0x34), 48); fl = g.p.u32(o + 0x3c)
                loc = struct.unpack("<3f", g.p.read(o + 8, 12))
            except Exception: continue
            w = tuple(par[i] + loc[i] for i in range(3))
            if any(p in nm.lower() for p in pats):
                hits.append((((w[0] + 883) ** 2 + (w[2] - 412) ** 2) ** 0.5, nm, w, fl, o)); n += 1
            try:
                c = g.p.u32(o + 0x70)
                while c and c not in seen: stack.append((c, w)); c = g.p.u32(c + 0x48)
            except Exception: pass
        for d, nm, w, fl, o in sorted(hits)[:25]:
            print("%6.0f cm  %-34s world (%7.0f %6.0f %7.0f) flags %08x obj %#x" % (d, nm, w[0], w[1], w[2], fl, o))
        print(n, "found (nearest the C1_4 restaurant entrance -883, 412 first)")
    finally: g.close()

if __name__ == "__main__":
    main()
