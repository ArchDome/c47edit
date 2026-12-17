"""Probe: after a kill, find the CRagDoll (vtable 0xfece1d0) by a memory scan and print what points at it, to learn
the path from the track-link object to it (re-h2-ragdoll.md section 4). python re/c47_ragdoll_find.py"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves_all_levels as al
from mem import regions

def scan(g, val):
    out = []; pat = struct.pack("<I", val)
    for b, s, t in regions(g.p):
        if b < 0x10000000 and t == 0x1000000: continue          # images (code constants) - not objects
        for o in range(0, s, 0x1000000):
            n = min(0x1000000, s - o)
            try: d = g.p.read(b + o, n)
            except OSError: continue
            i = d.find(pat)
            while i >= 0:
                if i % 4 == 0: out.append(b + o + i)
                i = d.find(pat, i + 1)
    return out

BECOME_RAGDOLL = 0x0fe009f0     # thiscall(TLO, float vec6[6] = hit pos, direction), ret 4

def ragdoll_kill(g, t, push=(0.0, 0.0, 0.0)):
    """The shot death: BecomeRagDoll with the hit at the character's position (+1 m) and the given push."""
    p = g.char_pos(t)
    v = g.remote.alloc(struct.pack("<6f", p[0], p[1] + 100.0, p[2], *push))
    fn = g.p.modules()["hitmandlc.dlc"] + (BECOME_RAGDOLL - 0x0fcc0000)
    code = (bytes([0x68]) + struct.pack("<I", v) + bytes([0xb9]) + struct.pack("<I", t) + bytes([0xb8]) + struct.pack("<I", fn)
            + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00]))
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def main():
    g = headless.Game("C1_4", cmds=["god 1", "invisible 1"], lock=True, timeout=240)
    try:
        cs = tc.chars(g); t = cs["AsianBodyguard_YoungGardenPtrl"]
        ragdoll_kill(g, t); tc.run(g, 6.0)
        vt = g.p.modules()["hitmandlc.dlc"] + (0x0fece1d0 - 0x0fcc0000)
        rds = scan(g, vt)
        print("t %x  CRagDoll objects: %s" % (t, [hex(x) for x in rds]))
        for rd in rds:
            print(" CRagDoll %x: +4 %x +8 %x +0x14 %x" % (rd, g.p.u32(rd + 4), g.p.u32(rd + 8), g.p.u32(rd + 0x14)))
            for ref in scan(g, rd):
                print("   pointed at from %x (t%+x)" % (ref, ref - t))
                r = ref - 8
                for ref2 in scan(g, r)[:6]: print("      routine %x pointed at from %x (t%+x)" % (r, ref2, ref2 - t))
                for ref2 in scan(g, r + 4)[:6]: print("      routine+4 %x pointed at from %x (t%+x)" % (r + 4, ref2, ref2 - t))
        rs = g.p.u32(t + 0x50); lst = g.p.u32(rs + 4)
        hdr = struct.unpack("<7I", g.p.read(lst, 28)); print("list", [hex(x) for x in hdr])
        print("items", [hex(x) for x in struct.unpack("<8I", g.p.read(hdr[1], 32))])
    finally:
        g.close()

if __name__ == "__main__":
    main()
