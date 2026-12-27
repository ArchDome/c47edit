"""Scratch (J22, playtest 042 crash HitmanDlc+0x1c1238): does the CCOM field prefix table (HitmanDlc 0x0fefc440,
21 rows of 20 bytes: b c l f d r p 3v ...) change at run time, and when?

The crash: item SetState (0x0fdad3e0) -> item handler (0x0fdad5c0) -> params.SetVal("rItem") -> the prefix lookup
0x0fe81760 found no row for "r" -> NULL. The clean table has the "r" row, the shipped HitmanDlc is GOG's, so something
wrote over it. C1_4, "giveall", real time (not lockstep: the in-mission laptop needs it). Steps, the table compared
with the clean bytes after each: start; laptop key held (B = the test install's ShowLaptop) -> visible State* objects
and buttons listed; every visible button whose name has "Info" / "Detail" / "Eye" / "Item" clicked in turn; Esc out;
47 walks 5 s. --watch: a write breakpoint on the "r" row (tools/re/watch.py) during the clicks.
python scratch/probe_jade_crash.py [--watch]
"""
import os, sys, struct, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
TAB_RVA, TAB_LEN = 0x0fefc440 - 0x0fcc0000, 21 * 20
R_ROW = 5 * 20
VT_BUTTON = 0x0feb8be8
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")

def clean_table():
    d = open(FRESH, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3c)[0]; ns = struct.unpack_from("<H", d, pe + 6)[0]
    so = struct.unpack_from("<H", d, pe + 20)[0]; base = struct.unpack_from("<I", d, pe + 52)[0]; sec = pe + 24 + so
    rva = TAB_RVA
    for k in range(ns):
        vs, va, rs, ra = struct.unpack_from("<4I", d, sec + 40 * k + 8)
        if va <= rva < va + vs: return d[ra + rva - va: ra + rva - va + TAB_LEN]

def objects(g):
    import numpy as np
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        try: yield int(p), g.p.cstr(g.p.u32(int(p) + 0x34), 64)
        except OSError: pass

def main():
    clean = clean_table()
    g = headless.Game("C1_HongKong/C1_4.zip", lock=False, timeout=150, cmds=["god 1", "invisible 1", "giveall"], plugins=[ASI])
    dlc = g.p.modules()["hitmandlc.dlc"]; tab = dlc + TAB_RVA
    def cmp(tag):
        cur = g.p.read(tab, TAB_LEN)
        diff = [i for i in range(TAB_LEN) if cur[i] != clean[i]]
        print("%-28s table %s" % (tag, "CLEAN" if not diff else "CHANGED at %s: %s" % (diff[:12], cur[diff[0] // 20 * 20: diff[0] // 20 * 20 + 20].hex())), flush=True)
        return not diff
    try:
        time.sleep(6.0); cmp("start (giveall)")
        up = lambda: g.plugin_call(ASI, "c47menu_laptop_up")
        for key in ("laptop", "i"):
            g.key_down(key); time.sleep(0.3); g.key_up(key); time.sleep(3.0)
            print("after %s: laptop_up %s" % (key, up()), flush=True)
            if up() & 1: break
        cmp("laptop open?")
        vt = dlc + (VT_BUTTON - 0x0fcc0000)
        states = sorted({nm for p, nm in objects(g) if nm.startswith("State") and g.p.u32(p + 0x3c) & 0x100000})
        print("shown states:", states, flush=True)
        btns = [(p, nm) for p, nm in objects(g) if g.p.u32(p) == vt and g.p.u32(p + 0x3c) & 0x100000]
        print("shown buttons:", sorted({nm for _, nm in btns}), flush=True)
        g.shot(os.path.join(TOOLS, "test-results", "jade_laptop.png"))
        cmp("laptop listed")
    finally:
        g.close()

if __name__ == "__main__":
    main()
