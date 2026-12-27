"""Automated headless test: the zoomed-out third-person camera stays above the ground (playtest 020: "peeks through the
floor on some surfaces", C1_4 sidewalk; tasks/notes/camera-1224.md).

C1_4, 47 on the pavement at the start, at its kerb and on the road beside it, widest zoom (V, V), in both framed views
(classic centred, over the shoulder: that one sits 60 cm lower). Looking level, half up and fully up he is turned 360
degrees; then he runs along the pavement looking up. For every view the camera (c47menu_fpview, what the game's camera
set call gets) is checked with the game's own scene ray, called from here (scene vfunc 0x3c0, mask 5 = solid scenery):
  - a camera lower than 47's chest has no ground between it and his chest (under the pavement: the pavement). Only hits at
    ground height count (y <= 0.5): two of 368 views have a street object 42 / 91 cm up in between, with a free camera;
  - the ground, looked for from his chest height down (from the camera when that is higher), is 3+ cm below the camera.
  - no ground or kerb between the camera and the edge of its near plane (the renderer draws from 5 cm on, RenderOpenGL 0xfb98a40
    raises the level's 0.1; a surface closer than that is cut open and the view goes through it: the kerb's face).
The three looks are steered to: about level, 35 deg up, and as far up as the view goes (60+ deg).
--old: CameraGround=0 = only the one clamp ray of first_person.rs, as before 2026-12-24 (expected FAIL: beside the kerb).
--red: FirstPersonWallMask=0 = our rays never hit, nothing holds the lowered camera up (expected FAIL nearly everywhere).
exit 0 = pass
"""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from headless import u32, wintypes, ctypes
from pe_util import Bin
from test_syringe import place_live

MUTATE = [("ini", "c47menu", "Menu", "CameraGround", "0")]   # tests/mutate.py
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
SPOTS = [("pavement", (-589.0, 15.0, -4993.0)), ("kerb", (-589.0, 15.0, -4960.0)), ("road", (-589.0, 15.0, -4900.0))]
MIN_CM = 3.0
NEAR = 5.0; TX = math.tan(math.radians(67.4 / 2)); TY = TX * 0.75        # C1_4's view angle

def plugins(red):
    d = os.path.join(headless.RUNS, "camfloor_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn", "c47menu"):
        shutil.copy2(os.path.join(PL, n + ".asi"), d)
        src = os.path.join(headless.GAME, "scripts", n + ".ini")
        t = open(src, encoding="latin-1").read().splitlines() if os.path.exists(src) else []
        if n == "c47menu":
            over = {"ThirdPersonMode": "1", "CameraDistance": "0"}
            if red: over["FirstPersonWallMask"] = "0"
            if "--old" in sys.argv: over["CameraGround"] = "0"
            t = [l for l in t if l.split("=", 1)[0] not in over]
            if "[Menu]" not in t: t.insert(0, "[Menu]")
            for k, v in over.items(): t.insert(t.index("[Menu]") + 1, "%s=%s" % (k, v))
        open(os.path.join(d, n + ".ini"), "w", encoding="latin-1").write("\n".join(t) + "\n")
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def over_kerb(c, h):
    """The camera out over the road (y -20) with 47 on the pavement (y 0): the kerb's edge hides his legs, that is no fault."""
    return c[2] > -4900 + (c[0] + 300) * 200 / 1200.0 and c[1] < 0 < h[1]

def main():
    red = "--red" in sys.argv
    pl = plugins(red); asi = pl[1]; rows = []; cuts = []
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=pl, timeout=200)
    try:
        g.advance(3)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base
        va, mc = base + b.exports["c47menu_fpview"], base + b.exports["c47menu_cam"]
        si = g.sysinterface()
        blk = g.remote.alloc(bytes(0x100 * 12)); res = g.remote.alloc(bytes(4 * 12))
        def rays(ls):
            """[(p, d)] -> where each ray from p along d first hits something solid (or 47: he blocks sight), or None.
            All in one remote call (up to 12): thousands of single calls ran out of remote threads."""
            scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0); code = b""; data = b""
            for i, (p, d) in enumerate(ls):
                b = bytearray(0x100); struct.pack_into("<6f", b, 0, *p, *d); struct.pack_into("<d", b, 0x38, 1.0); b[0x44] = 1; data += bytes(b)
                code += (b"\x6a\xff\x6a\x05\x68" + struct.pack("<I", blk + 0x100 * i) + b"\xb9" + struct.pack("<I", scene) + b"\xb8" + struct.pack("<I", fn)
                         + b"\xff\xd0\xa3" + struct.pack("<I", res + 4 * i))        # push -1 ; push 5 ; push ray ; mov ecx,scene ; call ; mov [res],eax
            g.p.write(blk, data); g.remote._run(code + b"\xc2\x04\x00", res, 60)
            return [struct.unpack("<3f", g.p.read(blk + 0x100 * i + 0x2c, 12)) if g.p.u32(res + 4 * i) & 0xff else None for i in range(len(ls))]
        def ray(p, d): return rays([(p, d)])[0]
        def mouse(dx, dy, n):
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(1)
        def pitch(): return math.degrees(math.asin(max(-1.0, min(1.0, struct.unpack("<16f", g.p.read(va, 64))[1]))))
        def tilt(want):
            """Mouse up / down until the view looks `want` degrees up (within 4)."""
            for _ in range(150):
                e = want - pitch()
                if abs(e) < 4: return
                mouse(0, (-1 if e > 0 else 1) * (40 if abs(e) > 25 else 8), 2); g.step(4)
            print("   could not look %d deg up: %.0f" % (want, pitch()))
        def look(label):
            v = struct.unpack("<16f", g.p.read(va, 64)); c = v[9:12]; h = g.hero_pos()
            chest = (h[0], h[1] + 100.0, h[2])
            f, u, rt = v[0:3], v[3:6], v[6:9]
            near = [(c, [NEAR * (f[i] + a * TX * rt[i] + b * TY * u[i]) for i in range(3)]) for a in (-1, 0, 1) for b in (-1, 0, 1)]
            # (the ground ray from 47's chest height, or from the camera when it is higher: leaves over a high camera are not ground)
            hc, hf, *hn = rays([(chest, [c[i] - chest[i] for i in range(3)]), ((c[0], max(c[1], chest[1]), c[2]), (0, -600.0, 0))] + near)
            hidden = c[1] < chest[1] and hc is not None and hc[1] <= 0.5; clear = c[1] - hf[1] if hf else None
            cut = [h1 for h1 in hn if h1 and h1[1] <= 0.5]              # the ground / the kerb (y <= 0), not 47's trousers
            hidden = hidden and not over_kerb(c, h)
            if (hidden or cut or (clear is not None and clear < MIN_CM)) and len(cuts) < 6 and not red:
                cuts.append(label); g.shot(os.path.join(TOOLS, "test-results", "camera_floor_%d.png" % len(cuts)))
                print("   view %d, %s: camera (%.1f, %.1f, %.1f), 47 (%.0f, %.0f, %.0f); chest-to-camera ray stops at %s, near plane cuts %s" % (
                    len(cuts), label, *c, *h, hc and [round(x, 1) for x in hc], [[round(x, 1) for x in q] for q in cut]))
            rows.append((label, hidden or bool(cut), clear, math.degrees(math.asin(max(-1.0, min(1.0, v[1])))), c))
        assert abs(ray((-589.0, 100.0, -4993.0), (0, -200.0, 0))[1]) < 1.0, "the check's ray does not see the pavement (y 0)"
        g.press("v"); g.advance(0.5); g.press("v"); g.advance(0.5)
        for view in ("classic", "shoulder"):
            if view == "shoulder": g.press("h"); g.advance(1.0)
            print("%s: mode %d, distance %.0f" % (view, g.p.u32(mc + 36) & 0xff, struct.unpack("<f", g.p.read(mc + 12, 4))[0]))
            for name, sp in SPOTS:
                place_live(g, sp, 0.0); g.advance(1.0)
                for level, want in (("level", 0), ("half up", 35), ("fully up", 60)):
                    tilt(want)
                    if want == 60: mouse(0, -40, 12); g.step(20)              # ... and on to the limit
                    for _ in range(16): mouse(70, 0, 10); g.step(8); look("%s, %s, %s" % (view, name, level))
            place_live(g, SPOTS[0][1], 10.0); tilt(45); g.advance(0.5); g.key_down("forward")
            for _ in range(40): g.step(4); look(view + ", running, looking up")
            g.key_up("forward"); g.step(5)
    finally:
        g.close()
    ok = len(rows) >= 300 and all(r[3] > 60 for r in rows if "fully up" in r[0])   # it did look up
    for lab in dict.fromkeys(r[0] for r in rows):
        rs = [r for r in rows if r[0] == lab]; cl = [r[2] for r in rs if r[2] is not None]
        bad = sum(1 for r in rs if r[1] or (r[2] is not None and r[2] < MIN_CM))
        print("%-32s %2d views, pitch %4.0f..%3.0f, camera over the ground %s cm, behind / cutting the ground %d -> %s" % (lab, len(rs),
              min(r[3] for r in rs), max(r[3] for r in rs), "%.1f..%.1f" % (min(cl), max(cl)) if cl else "-", sum(r[1] for r in rs), "ok" if not bad else "%d BAD" % bad))
        ok = ok and not bad and len(cl) == len(rs)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
