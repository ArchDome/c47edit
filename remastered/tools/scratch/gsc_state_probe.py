"""Probe (saves, full save step 2): where a character's script VM lives and its current state.
C1_2 (direct level load, no plugins): prints the script runtime object at ZSysInterface+0x38fd (vtable, vfunc 0x64 =
the event send used by the track-link objects), each character's script handle (TLO+0xa43) and, if the handle is a
pointer, the bytes around it, so the VM fields (gsc.dll FUN_0fc1c55e: +0x51 state table, +0x59 count, +0x75 current
state, +0xb9 current state name) can be found from a character.
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
    try:
        g.advance(4)
        p = g.p; si = g.sysinterface(); m = p.modules()
        print("gsc.dll at %#x, hitmandlc at %#x" % (m["gsc.dll"], m["hitmandlc.dlc"]))
        rt = p.u32(si + 0x38fd); vt = p.u32(rt)
        print("sysi+0x38fd = %#x vtable %#x (gsc rel %#x); vfunc 0x64 = %#x (pref %#x)" % (rt, vt, vt - m["gsc.dll"], p.u32(vt + 0x64), p.u32(vt + 0x64) - m["gsc.dll"] + 0xfbf0000))
        for i in range(0, 0x80, 4): print("   vt+%#04x -> %#x" % (i, p.u32(vt + i) - m["gsc.dll"] + 0xfbf0000), end="\n" if i % 16 == 12 else "")
        n = 0
        for t in g.characters():
            if t == g.hero(): continue
            nm = p.cstr(p.u32(p.u32(t + 0x44) + 0x34), 60); hnd = p.u32(t + 0xa43)
            print("%-30s tlo %#x  script handle %#x" % (nm, t, hnd))
            try:
                nmp = p.u32(hnd + 0xb9); cur = p.u32(hnd + 0x75); ns = p.u32(hnd + 0x59); f9 = p.read(hnd + 0xf9, 1)[0]
                print("     +0xb9 name %r  +0x75 cur %#x  +0x59 states %d  +0x65 names %d  +0xf9 %d" % (p.cstr(nmp, 60) if nmp else None, cur, ns, p.u32(hnd + 0x65), f9))
                tab = p.u32(hnd + 0x5d)
                for i in range(min(p.u32(hnd + 0x65), 60)):
                    r = p.u32(tab + 4 * i); print("       name rec %2d: id %#x  name %r" % (i, p.u32(r), p.cstr(p.u32(r + 8), 50) if p.u32(r + 8) else None))
            except OSError as e: print("     (not a VM:", e, ")")
            n += 1
            if n > 1: break
        g._probe_rt = rt
        # dump the runtime object's first 0x100 bytes (pointers to containers)
        b = p.read(rt, 0x100)
        for i in range(0, 0x100, 16): print("   rt+%#04x: %s" % (i, b[i:i + 16].hex(" ")))
    finally:
        g.close()

if __name__ == "__main__":
    main()
