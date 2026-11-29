"""Scratch: find the level list's selected-index cell. Two deterministic lockstep runs that differ only in the clicked
row (2 vs 3); snapshot private memory at the same frame; report int32 cells with A == k and B == k + 1 (small k),
also at the same address in a third run clicking row 5 (== k + 3)."""
import os, sys, pickle
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
sys.path.insert(0, HERE)
import headless
from mem import Proc
from test_menu_click import TO_LEVEL_LIST, ROW_Y
from try_levellist import snapshot

def run(row):
    g = headless.Game(None, lock=True, timeout=120)
    try:
        for s in TO_LEVEL_LIST.split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        g.menu_click(120, ROW_Y(row)); g.step(10); g.menu_point(600, 470); g.step(4)
        snap = snapshot(Proc(g.pid), g.hproc)
        mods = {k: v for k, v in Proc(g.pid).modules().items() if k in ("hitmandlc.dlc", "system.dll", "enginedata.dll")}
    finally:
        g.close()
    return snap, mods

def main():
    run(2)                                            # warm-up: the first run of a series differs
    A, ma = run(2); B, mb = run(3); C, mc = run(5)
    print("modules", ma == mb == mc, ma)
    hits = []
    for a in A:
        if a not in B or a not in C: continue
        n = min(len(A[a]), len(B[a]), len(C[a]))
        x, y, z = A[a][:n].astype(np.int64), B[a][:n].astype(np.int64), C[a][:n].astype(np.int64)
        d = y - x
        m = (d != 0) & (z - x == 3 * d) & (np.abs(d) < 0x1000)
        for i in np.nonzero(m)[0]: hits.append((hex(a + 4 * i), int(x[i]), int(y[i]), int(z[i]), int(d[i])))
        xf, yf, zf = (v.view("<f4").astype("f8") for v in (A[a][:n], B[a][:n], C[a][:n]))
        with np.errstate(all="ignore"):
            df = yf - xf
            mf = np.isfinite(df) & (np.abs(df) > 1e-3) & (np.abs(df) < 1e4) & (np.abs((zf - xf) - 3 * df) < 1e-3 * np.abs(df))
        for i in np.nonzero(mf)[0]: hits.append(("f", hex(a + 4 * i), float(xf[i]), float(yf[i]), float(zf[i])))
    print(len(hits), "cells:", hits[:10])
    flags = {"A": [], "B": [], "C": []}
    for a in A:
        if a not in B or a not in C: continue
        n = min(len(A[a]), len(B[a]), len(C[a]))
        x, y, z = A[a][:n], B[a][:n], C[a][:n]
        for key, (p_, q_, r_) in {"A": (x, y, z), "B": (y, x, z), "C": (z, x, y)}.items():
            diff = (p_ != q_) & (q_ == r_)
            vals = p_ ^ q_
            m = diff & ((vals & (vals - 1)) == 0)                 # a single bit differs
            for i in np.nonzero(m)[0]: flags[key].append((a + 4 * i, int(p_[i]), int(q_[i])))
    for k, v in flags.items(): print(k, len(v), [(hex(a), hex(p), hex(q)) for a, p, q in v[:12]])
    # pairs: same bit at addresses with a constant stride between A, B, C
    for a, p_, q_ in flags["A"]:
        for b, p2, q2 in flags["B"]:
            if 0 < b - a < 0x4000 and (p_ ^ q_) == (p2 ^ q2):
                st = b - a
                for c, p3, q3 in flags["C"]:
                    if c - a == 3 * st and (p3 ^ q3) == (p_ ^ q_): print("ITEM FLAG stride", hex(st), hex(a), hex(b), hex(c), hex(p_ ^ q_))

if __name__ == "__main__":
    main()
