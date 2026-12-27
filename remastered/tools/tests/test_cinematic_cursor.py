"""Test: cinematic camera mode with a free mouse cursor - shots go where the cursor points, 47 keeps facing
(feature cursor_aim, plugins/c47menu/src/cursor_aim.rs; option CinematicCursor in [Menu]; owner request 2026-12-02).

C1_2, Silverballer drawn, F2 -> cinematic mode, c47menu with CinematicCursor=1 (a private copy of the TEST install's
c47menu.ini). The mouse must not turn 47 (byte hero+0x900 = 0). A left click at the window centre shoots straight ahead;
a click 200 px to the right and one 120 px above the centre shoot elsewhere: the bullet's direction (the projectile's first
scene raycast, HitmanDlc 0xfdd7123 - as test_first_person_aim traces it) must follow the cursor ray's hit point (export
c47menu_ca: cursor ray, hit point, redirected direction, muzzle) within 1.5 deg, differ from the straight shot by > 4 deg,
and 47's own heading must not change.   `--stock`: CinematicCursor=0 (expected FAIL: no redirect).   exit 0 = pass
"""
import math, os, shutil, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless, watch
from test_quick_items import to_row
os.environ["C47_CRASHLOG"] = "0"
from headless import u32, wintypes, ctypes
from pe_util import Bin
import numpy as np

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "CinematicCursor", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def plugin_dir(on):
    root = os.path.join(TOOLS, "test-results", "cinecursor"); d = os.path.join(root, "scripts"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    shutil.copy2(os.path.join(headless.GAME, "Hitman.cfg"), root)
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().splitlines()
    out = [l for l in src if not l.strip().lower().startswith("cinematiccursor=")]
    i = next(k for k, l in enumerate(out) if l.strip() == "[Menu]")
    out.insert(i + 1, "CinematicCursor=%d" % on)
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="\r\n").write("\n".join(out) + "\n")
    return os.path.join(d, "c47menu.asi")

def main():
    stock = "--stock" in sys.argv
    asi = plugin_dir(0 if stock else 1)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[asi])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); W, H = r.right, r.bottom; cx, cy = W // 2, H // 2
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, (cy << 16) | cx); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, (cy << 16) | cx); g.advance(2)
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        cam = lambda: struct.unpack("<12I", g.p.read(base + b.exports["c47menu_cam"], 48))
        ca = lambda: struct.unpack("<16f", g.p.read(base + b.exports["c47menu_ca"], 64))
        for _ in range(4):                                             # F2 until cinematic (mode 2)
            if cam()[9] & 0xff == 2: break
            g.press("f2"); g.advance(0.5)
        g.advance(1.5)
        h = g.hero()
        print("mode %d; mouse-control byte %d; active/frustum flags %d" % (cam()[9] & 0xff, g.p.read(h + 0x900, 1)[0], int(ca()[15])))
        si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
        shot_ret = g.p.modules()["hitmandlc.dlc"] + (0xfdd7123 - 0xfcc0000)
        yaw0 = g.hero_yaw()
        def shoot(px, py):
            lp = (py << 16) | px
            u32.PostMessageW(g.hwnd, 0x0200, 0, lp); g.step(2)
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=2.5, deref=(0, 24))))
            t.start(); time.sleep(0.6)
            n0 = ca()[6]
            u32.PostMessageW(g.hwnd, 0x0201, 1, lp)
            for _ in range(10): g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, lp)
            t.join()
            rays = [np.array(struct.unpack("<6f", ray)[3:]) for ret, a, e, ray in res if ret == shot_ret]
            e = ca()
            d = rays[0] / np.linalg.norm(rays[0]) if rays else None
            return d, e, e[6] - n0
        def ang(a, b2): return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(a, b2))))))
        d0, e0, n0 = shoot(cx, cy)
        d1, e1, n1 = shoot(cx + 200, cy)
        d2, e2, n2 = shoot(cx, cy - 120)
        yaw1 = g.hero_yaw()
        print("shots redirected %d / %d / %d; bullets %s" % (n0, n1, n2, [None if d is None else [round(float(x), 3) for x in d] for d in (d0, d1, d2)]))
        res = [stock]
        for tag, d, e, n in (("centre", d0, e0, n0), ("right 200px", d1, e1, n1), ("up 120px", d2, e2, n2)):
            if d is None or n < 1: print("%-12s no bullet traced / no redirect" % tag); res.append(False); continue
            w = np.array(e[7:10]); hit = np.array(e[3:6]); mz = np.array(e[10:13])
            want = hit - mz; want /= np.linalg.norm(want)
            e_cur = ang(d, want)
            print("%-12s bullet vs (hit - muzzle): %.2f deg; vs redirected dir %.2f deg; hit %s" % (tag, e_cur, ang(d, w), [round(float(x)) for x in hit]))
            res.append(e_cur < 1.5)
        if d0 is not None and d1 is not None and d2 is not None:
            a1, a2 = ang(d0, d1), ang(d0, d2)
            print("bullet vs straight shot: right %.1f deg, up %.1f deg; 47's yaw %.4f -> %.4f" % (a1, a2, yaw0, yaw1))
            res += [a1 > 4.0, a2 > 4.0, abs(yaw1 - yaw0) < 0.02]
        ok = all(res[1:]) and not stock
        print("mouse-control byte after: %d" % g.p.read(h + 0x900, 1)[0])
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
