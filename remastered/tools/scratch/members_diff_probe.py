"""Probe (saves v6 members): which member words would a load write? Real route into C1_2, Easy: the fresh blocks
3 s in (= what a load finds), 20 s later F6 save; the .sav is copied to tools/test-results/members_probe.sav and the
words that differ (and are not strings / pointers, saves.rs mem_restore's rule) are listed per offset over all
characters, with their saved values - to spot handles / indices that must not be copied.
"""
import glob, os, shutil, struct, sys, collections
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
import test_saves as ts

def blocks(g):
    out = {}
    for nm, t in tc.chars(g).items():
        try:
            vm = g.p.u32(t + 0xa43); b, e = g.p.u32(vm + 0xe0), g.p.u32(vm + 0xe4)
            sl, sn = g.p.u32(vm + 0xc2), g.p.u32(vm + 0xca)
            out[nm] = (g.p.read(b, e - b), {g.p.u32(sl + 4 * i) for i in range(min(sn, 256))})
        except OSError: pass
    return out

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, lock=True, timeout=200, own_profile=True, plugins=[tc.ASI])
    try:
        tc.to_mission(g); g.plugin_call(tc.ASI, "c47menu_sv_set_difficulty", (0,))
        fresh = blocks(g)
        tc.run(g, 20.0)
        later = blocks(g)
        g.press("f6"); tc.run(g, 1.2); g.press("enter"); tc.run(g, 0.8); g.press("esc"); tc.run(g, 0.8)
        sav = glob.glob(os.path.join(ts.SAVES, "*_01.sav"))
        if sav: shutil.copy2(sav[0], os.path.join(TOOLS, "test-results", "members_probe.sav"))
    finally:
        g.close(); shutil.rmtree(ts.SAVES, ignore_errors=True)
    per = collections.defaultdict(list)
    for nm, (fb, strs) in fresh.items():
        if nm not in later: continue
        lb = later[nm][0]
        keep = set()
        for o in strs: keep |= {o, o + 4, o + 8, o + 12}
        for o in range(0, min(len(fb), len(lb)), 4):
            if o in keep: continue
            c, s = struct.unpack_from("<I", fb, o)[0], struct.unpack_from("<I", lb, o)[0]
            if c == s: continue
            def ptrish(v):
                if v < 0x400000 or v >= 0x80000000: return False
                f = abs(struct.unpack("<f", struct.pack("<I", v))[0]); return not (1e-6 <= f <= 1e7) or 0x10000000 <= v < 0x20000000
            if ptrish(c) or ptrish(s): continue
            per[o].append((nm.split("#")[0][:14] + ("#" + nm.split("#")[1] if "#" in nm else ""), c, s))
    for o in sorted(per):
        vs = per[o]
        fl = lambda v: struct.unpack("<f", struct.pack("<I", v))[0]
        print("%#05x x%-2d %s" % (o, len(vs), "  ".join("%s %08x->%08x(%.4g)" % (n, c, s, fl(s)) for n, c, s in vs[:3])))

if __name__ == "__main__":
    main()
