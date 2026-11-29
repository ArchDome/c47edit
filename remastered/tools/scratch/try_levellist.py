"""Scratch: level list (ZListBox2) in the main menu, headless lockstep.
Boot to the menu, Enter to the level list, find the ZListBox2 helper objects (vtable HitmanDlc 0xfeb3b08) on the
heap, then post mouse moves one frame at a time and diff the helper/owner memory to find the hovered/selected index.
Screens -> test-results/levellist_*.png"""
import os, sys, struct, ctypes, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
from mem import Proc

OUT = os.path.join(TOOLS, "test-results")
HELPER_VT = 0xfeb3b08 - 0xfcc0000
k32 = ctypes.windll.kernel32

class MBI(ctypes.Structure):
    _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p), ("AllocationProtect", wintypes.DWORD),
                ("PartitionId", wintypes.WORD), ("RegionSize", ctypes.c_size_t), ("State", wintypes.DWORD),
                ("Protect", wintypes.DWORD), ("Type", wintypes.DWORD)]

def scan(p, hproc, value):
    hits = []; addr = 0x10000; key = struct.pack("<I", value)
    k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    while addr < 0x7fff0000:
        m = MBI()
        if not k32.VirtualQueryEx(hproc, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)): break
        size = m.RegionSize or 0x1000
        if m.State == 0x1000 and m.Type == 0x20000 and m.Protect in (0x04, 0x40):     # committed private RW
            try:
                d = p.read(addr, size); j = d.find(key)
                while j >= 0:
                    if j % 4 == 0: hits.append(addr + j)
                    j = d.find(key, j + 1)
            except OSError: pass
        addr += size
    return hits

def dump(p, a, n=0x60):
    try: return list(struct.unpack("<%dI" % (n // 4), p.read(a, n)))
    except OSError: return None

def snapshot(p, hproc):
    import numpy as np
    out = {}; addr = 0x10000
    k32.VirtualQueryEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.POINTER(MBI), ctypes.c_size_t]
    while addr < 0x7fff0000:
        m = MBI()
        if not k32.VirtualQueryEx(hproc, ctypes.c_void_p(addr), ctypes.byref(m), ctypes.sizeof(m)): break
        size = m.RegionSize or 0x1000
        if m.State == 0x1000 and m.Protect in (0x04, 0x08, 0x40) and size <= 64 << 20:
            try: out[addr] = np.frombuffer(p.read(addr, size), dtype="<i4").copy()
            except OSError: pass
        addr += size
    return out

def find_cursor(g, p):
    """Moves of known size; report int32 cells whose changes track them (x and y separately)."""
    import numpy as np
    r = wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
    def move(dx, dy, k):
        for _ in range(k):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); g.step(2)
        g.step(2)
    move(30, 30, 6)                                  # away from the corner first
    s0 = snapshot(p, g.hproc); move(20, 0, 4); s1 = snapshot(p, g.hproc); move(0, 20, 4); s2 = snapshot(p, g.hproc)
    move(-20, 0, 2); s3 = snapshot(p, g.hproc)
    cands = []
    for a in s0:
        if a not in s1 or a not in s2 or a not in s3: continue
        x0, x1, x2, x3 = s0[a], s1[a], s2[a], s3[a]
        n = min(len(x0), len(x1), len(x2), len(x3))
        x0, x1, x2, x3 = x0[:n], x1[:n], x2[:n], x3[:n]
        for kind in ("i", "f"):
            if kind == "f":
                y0, y1, y2, y3 = (v.view("<f4").astype("f8") for v in (x0, x1, x2, x3))
                ok = np.isfinite(y0) & np.isfinite(y1) & np.isfinite(y2) & np.isfinite(y3) & (np.abs(y0) < 1e5)
            else:
                y0, y1, y2, y3 = (v.astype("i8") for v in (x0, x1, x2, x3)); ok = np.ones(n, bool)
            d1 = y1 - y0; d2 = y2 - y1; d3 = y3 - y2
            mx = ok & (d1 > 0) & (d2 == 0) & (np.abs(2 * d3 + d1) <= np.maximum(1e-3 * np.abs(d1), 1 if kind == "i" else 1e-4)) & (d1 < 2000)
            my = ok & (d1 == 0) & (d2 > 0) & (d3 == 0) & (d2 < 2000)
            for i in np.nonzero(mx)[0][:20]: cands.append(("x" + kind, hex(a + 4 * i), float(y0[i]), float(y1[i]), float(y2[i]), float(y3[i])))
            for i in np.nonzero(my)[0][:20]:
                if kind == "f" or True: cands.append(("y" + kind, hex(a + 4 * i), float(y0[i]), float(y1[i]), float(y2[i]), float(y3[i])))
    for c in [c for c in cands if c[0][0] == 'x'][:30] + [c for c in cands if c[0][0] == 'y' and c[0][1] == 'f'][:30]: print(c)
    print(len(cands), "candidates; modules:", {k: hex(v) for k, v in p.modules().items() if k in ("system.dll", "hitmandlc.dlc", "globals.dll")})
    g.shot(os.path.join(OUT, "levellist_cursor.png"))

LOG = []; MARKS = []
def on_list_msg(pid, ctx):
    from mem import Proc as _P
    pp = _P(pid); msg = pp.u32(ctx.Esp + 8)
    w = struct.unpack("<12I", pp.read(msg, 48))
    LOG.append((time.time(), w[5], w[6:12]))
    return None

def main():
    import time as _t
    bp = "--bp" in sys.argv
    crash = []
    g = headless.Game(None, lock=True, timeout=120, crash=crash if bp else None,
                      crash_bp=(0xfd17410, on_list_msg) if bp else None)
    try:
        seq = [a.split("=")[1] for a in sys.argv if a.startswith("--seq=")]
        seq = (seq[0] if seq else "w4,esc,w6,shot,enter,w4,shot,enter,w4,shot").split(",")
        n = 0
        for s_ in seq:
            if s_.startswith("w"): g.advance(float(s_[1:]))
            elif s_ == "shot": g.shot(os.path.join(OUT, "levellist_%d.png" % n)); n += 1
            elif s_ == "dump":
                import collections
                MARKS.append((time.time(), "dump"))
            elif s_.startswith("k"):                     # kNAME: mark, then press
                MARKS.append((time.time(), s_[1:])); g.press(s_[1:])
            elif s_.startswith("m"):                      # mDX:DY:N = N posted moves of (DX, DY) from the centre
                dx, dy, k = (int(v) for v in s_[1:].split(":"))
                r = wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
                for _ in range(k):
                    headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xFFFF) << 16) | ((cx + dx) & 0xFFFF)); g.step(2)
            else: g.press(s_)
        p = Proc(g.pid); mods = p.modules(); dlc = mods["hitmandlc.dlc"]
        if bp:
            import collections
            print("hitmandlc at", hex(dlc), "(bp assumes the preferred base 0xfcc0000)")
            marks = MARKS + [(time.time(), "end")]
            t_prev = 0
            for t, name in marks:
                seg = [x for x in LOG if t_prev <= x[0] < t]
                c = collections.Counter(x[1] for x in seg)
                print("before", name, ":", dict(c), [x for x in seg if x[1] not in (16,)][:6])
                t_prev = t
            return
        if "--cursor" in sys.argv: return find_cursor(g, p)
        hits = scan(p, g.hproc, dlc + HELPER_VT)
        print("helpers:", [hex(h) for h in hits])
        snaps = {}
        for h in hits:
            owner = p.u32(h + 4)
            snaps[h] = (dump(p, h), owner, dump(p, owner, 0x200))
            print(hex(h), "helper", [hex(x) for x in snaps[h][0][:12]], "owner", hex(owner))
        r = wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        for k in range(6):
            headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + 12) & 0xFFFF) << 16) | (cx & 0xFFFF)); g.step(2)
            g.step(4); g.shot(os.path.join(OUT, "levellist_move%d.png" % k))
            for h, (hd, owner, od) in snaps.items():
                nh, no = dump(p, h), dump(p, owner, 0x200)
                dh = [(4 * i, a, b) for i, (a, b) in enumerate(zip(hd, nh)) if a != b]
                do = [(hex(4 * i), a, b) for i, (a, b) in enumerate(zip(od or [], no or [])) if a != b]
                if dh or do: print(" move", k, hex(h), "helper diff", dh[:6], "owner diff", do[:10])
                snaps[h] = (nh, owner, no)
    finally:
        g.close()

if __name__ == "__main__":
    main()
