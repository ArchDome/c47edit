"""Static test (no game): test_shop_dual's own overlap check (clashes) on the shop page's numbers (0x0fd31e30 and a
640x480 screenshot): clean with the box in its column, red with the place it had up to playtest 043 (392 on 4:3,
less the page's shift) on wide layouts, red for [FILL] left at screen x 500, and blind to neighbouring rows' line boxes.  exit 0 = pass"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import test_shop_dual as T
NAMES = [("AMT 1911 'Hardballer'", 140), ("Beretta 92", 67), ("Beretta 92, silenced", 126), ("Desert Eagle Mark XIX", 139)]
MUTATE = [("const", "OLD", True)]
OLD = False              # True: the "clean" page gets the old place too

def rows(box_x, fill_x):
    out = []; n = [0]
    def add(kind, x0, y0, w, h, text, par=1):
        n[0] += 1; out.append(dict(o=n[0], kind=kind, x0=x0, y0=y0, x1=x0 + w, y1=y0 + h, text=text, cmd=0, par=par, align=1))
    add(1, 466, 101, 34, 16, "Ammo", 2); add(4, fill_x, 104, 28, 16, "[FILL]", 2)
    for i, (name, w) in enumerate(NAMES):
        y = 124 + 15 * i
        add(2, 57 + 81, y + 2, 12, 12, "box"); add(2, 57 + 113, y + 2, 12, 12, "i"); add(1, 57 + 52, y, 28, 16, "450"); add(1, 57 + 129, y, w, 16, name); add(1, 57 + 387, y, 20, 16, "x24"); add(1, 57 + 458, y, 28, 16, "450")
        add(2, 57 + 370, y + 2, 12, 12, "-"); add(2, 57 + 428, y + 2, 12, 12, "+"); add(3, box_x, y, 26, 16, "[2x]")
    return out

def main():
    good, off = 57 + 370 - 6 - 26, []
    ok = not T.clashes(rows(392 - 106.5 if OLD else good, 502)); print("in its column, clean: %s" % ok); off.append(ok)
    for lw in (853, 1120):
        bad = T.clashes(rows(392 - (lw - 640) / 2, 502)); print("old place, %d units wide: %d overlaps" % (lw, len(bad))); off.append(len(bad) > 0)
    bad = T.clashes(rows(good, 500 - 20)); print("[FILL] on its heading: %d" % len(bad)); off.append(len(bad) > 0)
    rs = rows(good, 502); off.append(all(T.count_of(rs, r) for r in rs if r["kind"] == 3))
    print("PASS" if all(off) else "FAIL %s" % off); sys.exit(0 if all(off) else 1)

if __name__ == "__main__": main()
