"""Scratch: where does the game keep the MENU cursor position? Main menu, park the cursor at three known screenshot
points (menu_point), snapshot all writable memory each time, keep float pairs (x, y adjacent) whose values move
1:1 with the cursor. Then dump the owning object's header (cursor x is at object+8)."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, mem

def find(g, pts=((100, 120), (300, 200), (500, 360))):
    regs = [(b, n) for b, n, t in mem.regions(g.p) if n <= 0x4000000]
    snaps = []
    for x, y in pts:
        g.menu_point(x, y); g.step(3)
        snap = {}
        for b, n in regs:
            try: snap[b] = g.p.read(b, n)
            except OSError: pass
        snaps.append(snap)
    out = []
    for b in snaps[0]:
        if not all(b in s for s in snaps): continue
        for sh in range(4):                                # unaligned too (packed engine structs, e.g. +0x106)
            n = (len(snaps[0][b]) - sh) // 4 * 4
            v = [np.frombuffer(s[b][sh: sh + n], dtype="<f4").astype(np.float64) for s in snaps]
            with np.errstate(all="ignore"):
                okx = np.ones(len(v[0]), bool); oky = np.ones(len(v[0]), bool)
                for k in range(3):
                    okx &= np.abs(v[k] - pts[k][0]) < 2.0
                    oky &= np.abs(v[k] - pts[k][1]) < 2.0
            for i in np.nonzero(okx[:-1] & oky[1:])[0]:
                out.append(b + sh + 4 * int(i))
    return out

def find_linear(g, pts=((100, 120), (300, 200), (500, 360), (200, 400))):
    """Adjacent (x, y) values, float or int, that follow the cursor linearly at ANY scale/offset."""
    regs = [(b, n) for b, n, t in mem.regions(g.p) if n <= 0x4000000]
    snaps = []
    for x, y in pts:
        g.menu_point(x, y); g.step(3)
        snap = {}
        for b, n in regs:
            try: snap[b] = g.p.read(b, n)
            except OSError: pass
        snaps.append(snap)
    P = np.array(pts, dtype=np.float64)
    out = []
    for b in snaps[0]:
        if not all(b in s for s in snaps): continue
        for kind in ("<f4", "<i4"):
            v = np.array([np.frombuffer(s[b][: len(s[b]) // 4 * 4], dtype=kind).astype(np.float64) for s in snaps])
            with np.errstate(all="ignore"):
                def lin(col):
                    k = (v[1] - v[0]) / (P[1, col] - P[0, col]); c = v[0] - k * P[0, col]
                    pred = k[None, :] * P[:, col][:, None] + c[None, :]
                    moved = np.abs(v[1] - v[0]) > 1e-3 * (np.abs(v[0]) + 1e-3)
                    return (np.isfinite(k) & (np.abs(k) > 1e-5) & moved
                            & np.all(np.abs(pred - v) <= 0.02 * np.abs(v[1] - v[0]) + 1e-6, axis=0)), k
                okx, kx = lin(0); oky, ky = lin(1)
            for i in np.nonzero(okx[:-1] & oky[1:])[0]:
                out.append((b + 4 * int(i), kind, kx[i], ky[i + 1], v[:, i], v[:, i + 1]))
    return out

if __name__ == "__main__" and "--linear" in sys.argv:
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True)
    try:
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
        for a, kind, kx, ky, vx, vy in find_linear(g):
            print("%08x %s kx=%.5f ky=%.5f  x %s  y %s" % (a, kind, kx, ky, np.round(vx, 3), np.round(vy, 3)))
    finally:
        g.close()
    sys.exit(0)

if __name__ == "__main__":
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True)
    try:
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
        mods = g.p.modules()
        def owner(a):
            best = None
            for name, base in mods.items():
                if base <= a < base + 0x400000 and (best is None or base > best[1]): best = (name, base)
            return "%s+%x" % (best[0], a - best[1]) if best else "heap"
        for a in find(g):
            o = a - 8; raw = g.p.read(o, 0x80)
            print("cursor x at %08x; object %08x vtable %08x (%s)" % (a, o, g.p.u32(o), owner(g.p.u32(o))))
            for off in range(0, 0x80, 4):
                val = struct.unpack_from("<I", raw, off)[0]; txt = ""
                try:
                    st = g.p.read(val, 32)
                    if all(32 <= c < 127 for c in st[:4]): txt = st.split(bytes(1))[0].decode("latin-1")
                except Exception: pass
                fl = struct.unpack_from("<f", raw, off)[0]
                print("   +%02x %08x  %-12s %s" % (off, val, ("%.2f" % fl) if abs(fl) < 1e5 and fl != 0 else "", txt))
    finally:
        g.close()
