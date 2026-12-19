"""Scratch: where is a gun's clip capacity? Dual wield as test_dual_reload, dump hand items (+0x4c0 data struct too) at full,
print dwords equal to the clip. No arguments. Run alone (no other Hitman process)."""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_quick_items as Q
import test_dual_quickkeys as D

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[Q.ASI])
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        def to(want):
            for _ in range(40):
                g.press("pagedown"); g.step(3)
                try: got = Q.bar_row(g)[1]
                except Exception: got = None
                if got and got.lower().replace("_", "") == want.lower().replace("_", ""): return True
            return False
        to("SubUzi"); Q.click(g); g.advance(0.8)
        g.press("holster"); Q.settle(g, 1.0)
        g.key_down("map"); g.step(3)
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        R, L = call(0x78c), call(0x788)
        print("hands", D.hands(g, hero), "R %#x L %#x" % (R, L))
        for nm, it in (("R", R), ("L", L)):
            raw = g.p.read(it, 0x200)
            clip = struct.unpack_from("<i", raw, 0xed)[0]
            print(nm, "clip", clip, "id", g.p.u32(it - 4), "type-struct", hex(call(0x4c0, ) if False else 0))
            for o in range(0, 0x1fc):
                v = struct.unpack_from("<i", raw, o)[0]
                if v == clip and o != 0xed: print("  item +%#x == clip" % o)
            vt2 = g.p.u32(it)
            ds = g.remote.call(g.p.u32(vt2 + 0x4c0), (), this=it)
            dr = g.p.read(ds, 0x200)
            print("  data struct %#x" % ds, [(hex(o), struct.unpack_from("<i", dr, o)[0]) for o in range(0xd0, 0x100, 1) if struct.unpack_from("<i", dr, o)[0] == clip])
            print("  type@0xd9 =", struct.unpack_from("<i", dr, 0xd9)[0])
    finally:
        g.close()
if __name__ == "__main__":
    main()
