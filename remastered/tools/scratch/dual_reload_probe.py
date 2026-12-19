"""Scratch (FIXES "Dual pistols: reloading must reload both"): dual wield with the quick key 2 twice (Tab held), then
fire, reload, and diff the two hand items' memory + reserve ammo (hero vfunc 0x7d8) + hero state words at each step.
No arguments. Run alone (no other Hitman process)."""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_quick_items as Q
import test_dual_quickkeys as D
u32 = headless.u32

def dump(g, it, n=0x400):
    try: return g.p.read(it, n)
    except Exception: return b""

def diff(a, b, tag):
    out = []
    for o in range(0, min(len(a), len(b)) - 3, 4):
        x, y = struct.unpack_from("<I", a, o)[0], struct.unpack_from("<I", b, o)[0]
        if x != y: out.append("%#x:%d->%d" % (o, struct.unpack_from("<i", a, o)[0], struct.unpack_from("<i", b, o)[0]))
    print("  %s diff: %s" % (tag, " ".join(out[:40])))

def main():
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[Q.ASI])
    try:
        g.advance(1.5)
        hero = g.hero(); vt = g.p.u32(hero)
        Q.click  # noqa
        g.press("4") if False else None
        # Uzi first (clears dual mode), holster, Tab held + quick key 2 twice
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
        names = []
        for _ in range(2):
            g.press("2"); Q.settle(g, 2.0); names.append(Q.bar_row(g)[1]); Q.click(g); g.advance(0.4)
        g.key_up("map"); g.step(3); g.advance(1.5)
        call = lambda vf, *a: g.remote.call(g.p.u32(vt + vf), a, this=hero)
        R, L = call(0x78c), call(0x788)
        print("picked", names, "right %#x left %#x" % (R, L), D.hands(g, hero))
        def state(tag):
            print(tag, "reserve R %d L %d" % (call(0x7d8, R), call(0x7d8, L)), "hero+0x75e %#x +0x3034 %#x" % (g.p.u32(hero + 0x75e), g.p.u32(hero + 0x3034)))
        state("start")
        c = (240 << 16) | 320
        snaps = {}
        def snap(tag): snaps[tag] = (dump(g, R, 0x800), dump(g, L, 0x800))
        snap("s0")
        for k in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
        snap("s1"); state("after 3 clicks")
        for k in range(3):
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
        snap("s2"); state("after 6 clicks")
        g.press("reload"); g.advance(5.0); snap("s3"); state("after reload")
        clipv = lambda it: struct.unpack_from("<i", dump(g, it, 0x100), 0xed)[0]
        print("clips before manual left reload: R", clipv(R), "L", clipv(L))
        call(0x624, L); g.advance(1.0); state("after 0x624(L)")
        print("clips after: R", clipv(R), "L", clipv(L))
        # candidates: offsets whose dword is a small int in all stages, decreasing s0>s1>s2 and growing after reload
        for hand, nm in ((0, "R"), (1, "L")):
            for o in range(0, 0x7f0):
                v = [struct.unpack_from("<i", snaps[t][hand], o)[0] for t in ("s0", "s1", "s2", "s3")]
                if all(0 <= x < 100 for x in v) and len(set(v)) > 1: print(nm, hex(o), v)
    finally:
        g.close()

if __name__ == "__main__":
    main()
