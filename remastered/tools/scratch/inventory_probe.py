"""Scratch: save-system piece - 47's inventory. C1_2 without giveall (starting kit) and with giveall: which hero
fields (or one pointer deeper) point at objects named like item groups (GunHardBaller, CloseCombatPianoWire...)?"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
ITEMS = ("Gun", "Sub", "Rifle", "CloseCombat", "Closecombat", "Binoculars", "Compass", "Bomb", "Suitcase", "Envelope")
for cmds in (["god 1"], ["god 1", "giveall"]):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=cmds)
    try:
        g.advance(1.5); h = g.hero()
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); names = {}
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try: names[int(p)] = (g.p.cstr(g.p.u32(int(p) + 0x34), 40), g.p.u32(int(p)))
            except OSError: pass
        itemobj = {p: v for p, v in names.items() if v[0].startswith(ITEMS) and v[1] != 0x0feb8be8 and v[1] != 0x0feb4b48}
        own = {}
        for p, (nm, vt) in itemobj.items():
            try: b = g.p.read(p, 0x400)
            except OSError: continue
            offs = [o for o in range(0, 0x400 - 3, 1) if struct.unpack_from("<I", b, o)[0] == h]
            if offs: own[nm] = offs
        print(cmds[-1], "items pointing at 47:", len(own), sorted(own.items())[:12])
        sm = g._sysmem(); tab = g.p.u32(sm + 0xd); gen = g.p.u32(sm + 0x9)
        idx = {int(p): i for i, p in enumerate(raw) if int(p) in itemobj}
        refs = {(g.p.u32(gen + 4 * i) << 18) | i: itemobj[p][0] for p, i in idx.items()}
        hb2 = g.p.read(h, 0x3400); hits = []
        for off in range(0, 0x3400 - 3):
            v = struct.unpack_from("<I", hb2, off)[0]
            if v in refs: hits.append("+%04x=%s" % (off, refs[v]))
        print("   refs of items in the hero object:", hits[:20])
        # one level deeper: hero fields that point to blocks holding >= 2 item refs
        deep = []
        for off in range(0, 0x3400 - 3, 1):
            v = struct.unpack_from("<I", hb2, off)[0]
            if not 0x10000 < v < 0x7fff0000: continue
            try: blk = g.p.read(v, 0x100)
            except OSError: continue
            rr = [refs[w] for w in struct.unpack("<64I", blk) if w in refs]
            if len(rr) >= 2: deep.append("+%04x -> %d refs (%s)" % (off, len(rr), ", ".join(rr[:5])))
        print("   blocks with item refs:", deep[:6])
        under = []
        for p_, (nm, vt) in itemobj.items():
            q = p_
            for _ in range(8):
                try: q = g.p.u32(q + 0x44)
                except OSError: break
                if q == h or (q in names and names[q][0] == "Hero"): under.append(nm); break
                if q < 0x10000: break
        print("   item objects under Hero:", len(under), sorted(under)[:30])
        hb = g.p.read(h, 0x3400)
        found = []
        for off in range(0, 0x3400 - 3):
            v = struct.unpack_from("<I", hb, off)[0]
            if v in itemobj: found.append("+%04x -> %s" % (off, itemobj[v][0]))
            elif 0x10000 < v < 0x7fff0000 and off % 4 == 1 or (0x10000 < v < 0x7fff0000 and off % 4 == 0):
                try: inner = g.p.read(v, 0x40)
                except OSError: continue
                hits = [itemobj[w][0] for w in struct.unpack("<16I", inner) if w in itemobj]
                if len(hits) >= 2: found.append("+%04x -> [%s ...]" % (off, ", ".join(hits[:6])))
        print(cmds[-1], "-", len(itemobj), "item objects;", "; ".join(found[:12]))
    finally:
        g.close()
