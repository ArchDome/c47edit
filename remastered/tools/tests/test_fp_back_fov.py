"""Test: first-person eye pull-back and wider view (c47menu FirstPersonBack / FirstPersonFov, owner 2026-12-03:
"reload animation visible up close").  C1_2, F1 = first person, c47menu with FirstPersonBack=10 and FirstPersonFov=120
(a private copy of the TEST install's c47menu.ini).  Standing, the eye must sit FirstPersonForward - 2.7 - 10 cm ahead of 47
(within 2 cm; 27.3 cm stock with Forward 30) and the first 3D glFrustum of the frame must be 1.20 x the stock width / height
(export c47menu_fov: applied right, top, near, stock right).   `--stock`: Back 0 / Fov 100 (expected FAIL).   exit 0 = pass
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
os.environ["C47_CRASHLOG"] = "0"
from headless import u32, wintypes, ctypes
from pe_util import Bin

RUN_ALONE = True
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")

def plugin_dir(kv):
    root = os.path.join(TOOLS, "test-results", "fpbackfov"); d = os.path.join(root, "scripts"); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    shutil.copy2(os.path.join(headless.GAME, "Hitman.cfg"), root)
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().splitlines()
    out = [l for l in src if l.split("=")[0].strip().lower() not in [k.lower() for k in kv]]
    fwd = 30.0
    for l in out:
        if l.split("=")[0].strip().lower() == "firstpersonforward": fwd = float(l.split("=")[1])
    i = next(k for k, l in enumerate(out) if l.strip() == "[Menu]")
    for k, v in kv.items(): out.insert(i + 1, "%s=%d" % (k, v))
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="\r\n").write("\n".join(out) + "\n")
    return os.path.join(d, "c47menu.asi"), fwd

def main():
    stock = "--stock" in sys.argv
    back, fov = (0, 100) if stock else (10, 120)
    asi, fwd = plugin_dir({"FirstPersonBack": back, "FirstPersonFov": fov})
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"], plugins=[asi])
    ok = False
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        for _ in range(3): g.press("pagedown"); g.step(3)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(3)
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        v = struct.unpack("<16f", g.p.read(base + b.exports["c47menu_fpview"], 64)); f = g.hero_pos()
        L = math.hypot(v[0], v[2]) or 1.0
        ahead = (v[9] - f[0]) * v[0] / L + (v[11] - f[2]) * v[2] / L
        fr = struct.unpack("<4f", g.p.read(base + b.exports["c47menu_fov"], 16))
        want = fwd - 2.7 - back
        ratio = fr[0] / fr[3] if fr[3] > 0 else 0.0
        print("eye %.1f cm ahead of 47 (want %.1f); frustum right %.4f top %.4f near %.2f, stock right %.4f -> x%.3f (want %.2f)"
              % (ahead, want, fr[0], fr[1], fr[2], fr[3], ratio, fov / 100.0))
        ok = abs(ahead - want) < 2.0 and abs(ratio - fov / 100.0) < 0.01 and fr[2] > 0 and not stock
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
