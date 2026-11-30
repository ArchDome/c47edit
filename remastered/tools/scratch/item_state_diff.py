"""Scratch: save-system piece - how does the game know 47 owns an item? Same item objects (by name) in C1_2 without and
with giveall: small-int fields (< 64) of the item's objects that differ. Also the item 47 holds (Silverballer drawn)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
WANT = ("SubUzi", "GunDeserteagle", "CloseCombatPianoWire", "Compass")
snap = {}
for tag, cmds in (("none", ["god 1"]), ("all", ["god 1", "giveall"])):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=cmds)
    try:
        g.advance(1.5)
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            p = int(p)
            try: nm = g.p.cstr(g.p.u32(p + 0x34), 40); vt = g.p.u32(p)
            except OSError: continue
            if nm in WANT and vt not in (0x0feb8be8, 0x0feb4b48, 0x0feb3ce0):
                snap.setdefault((nm, vt), {})[tag] = g.p.read(p, 0x300)
    finally:
        g.close()
for (nm, vt), d in sorted(snap.items()):
    if "none" not in d or "all" not in d: print(nm, hex(vt), "only in", list(d)); continue
    a, b = d["none"], d["all"]
    diffs = []
    for o in range(0, 0x300, 1):
        x, y = a[o], b[o]
        if x != y and x < 64 and y < 64: diffs.append("+%03x:%d->%d" % (o, x, y))
    print("%-22s vt %08x  %s" % (nm, vt, " ".join(diffs[:14])))
