"""Probe (water splash): which fields of the engine's bullet-impact pool objects (AllLevels/Items.zip > Impacts > BulletHit_*) change when a shot hits something?
C1_2, giveall, silenced Silverballer in hand (as test_first_shot), snapshot every pool object (object index = c47spk index = slot in the object table), fire at what is ahead,
snapshot again, print the changed dwords per object. Output tells how the engine 'spawns' an impact (moves + activates a pooled object?)."""
import os, sys, struct, ctypes, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, c47spk as S
from headless import u32, wintypes

LEVEL = os.environ.get("LV", "C1_HongKong/C1_2.zip")
def main():
    lv = S.Level(os.path.join(headless.GAME, LEVEL))
    pool = [(i, o) for i, o in enumerate(lv.objects) if "Impacts" in o.path and o.classname == "ZSTDOBJ"]
    print(len(pool), "pool objects; groups:", sorted(set(o.path[-1] for _, o in pool))[:20])
    g = headless.Game(LEVEL, lock=True, cmds=["god 1", "invisible 1", "giveall"])
    try:
        g.advance(2)
        sm = g._sysmem(); tab = g.p.u32(sm + 0xd)
        ptrs = {i: g.p.u32(tab + 4 * i) for i, _ in pool}
        print("live pointers:", sum(1 for v in ptrs.values() if v), "of", len(ptrs))
        def snap(): return {i: g.p.read(p, 0x400) for i, p in ptrs.items() if p}
        import numpy as np
        def occ(): return int((np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4") != 0).sum())
        print("vtables:", sorted(set(hex(g.p.u32(p) - g.p.modules()["hitmandlc.dlc"]) for p in ptrs.values())), "table occupancy", occ())
        before = snap()
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        before = snap(); tb = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4").copy()
        for k in range(3):
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(6): g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            g.step(4)
        after = snap()
        print("table occupancy after", occ())
        ta = np.frombuffer(g.p.read(tab, 0x40000 * 4), dtype="<u4")
        new = [int(i) for i in np.nonzero((tb == 0) & (ta != 0))[0]]
        gone = [int(i) for i in np.nonzero((tb != 0) & (ta == 0))[0]]
        print("new slots", len(new), "gone", len(gone))
        hm = g.p.modules()["hitmandlc.dlc"]
        for i in new[:60]:
            p = int(ta[i]); vt = g.p.u32(p)
            try: pos = struct.unpack("<3f", g.p.read(p + 0x8, 12)); pos2 = struct.unpack("<3f", g.p.read(p + 0x8e8, 12))
            except OSError: pos = pos2 = None
            print(" slot", i, hex(p), "vt", hex(vt - hm) if hm < vt < hm + 0x400000 else hex(vt), "pos+8", pos, "flags+3c", hex(g.p.u32(p + 0x3c)))
        names = dict(pool)
        n = 0
        for i in before:
            a, b = struct.unpack("<256I", before[i]), struct.unpack("<256I", after[i])
            ch = [(hex(4 * k), a[k], b[k], struct.unpack("<f", struct.pack("<I", b[k]))[0]) for k in range(256) if a[k] != b[k]]
            if ch:
                n += 1; print(names[i].path[-1], names[i].name, hex(ptrs[i]), ch[:14])
        print(n, "pool objects changed")
    finally:
        g.close()

if __name__ == "__main__":
    main()
