"""Scratch probe (owner 12-22: "when you look too far down and then look left and right, the world distorts and the
camera zooms in"). C1_2, first person (F1), FirstPersonFov 125 (the owner's), optionally the Silverballer drawn.
Pitch the view down to the limit, then sweep the mouse left / right. Every 2 frames: c47menu_fpview (rows 0 forward,
1 up, 2 right; eye), its orthonormality (row lengths, pairwise dots, det), yaw / pitch, eye relative to 47, Camera01's
view angle (+0x16e). Screenshots at the start and at the worst frame.
usage: python fp_lookdown_probe.py [--armed] [--fov N] [--tag T]
"""
import math, os, struct, sys, shutil, uuid, json
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from headless import u32, wintypes, ctypes
from pe_util import Bin
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results"); os.makedirs(OUT, exist_ok=True)

def arg(k, d):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d

def main():
    armed = "--armed" in sys.argv; fov = int(arg("--fov", "125")); tag = arg("--tag", "a" if armed else "u")
    d = os.path.join(headless.RUNS, "fplook_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    owner = "--owner" in sys.argv          # the owner's playtest 041 inis (read only, copied) + c47gfx (screen sway)
    names = ("c47turn", "c47menu") + (("c47gfx",) if owner else ())
    for n in names: shutil.copy2(os.path.join(PL, n + ".asi"), d)
    extra = arg("--ini", "").replace("|", "\n")
    if owner:
        src = os.path.join(os.path.dirname(TOOLS), "..", "..", "C47", "playtests", "041 2026-12-22 Bug hunt fixes - saves movement menus", "scripts")
        for n in names: shutil.copy2(os.path.join(src, n + ".ini"), d)
        t = open(os.path.join(d, "c47menu.ini")).read().replace("[Menu]\n", "[Menu]\n" + (extra + "\n" if extra else ""), 1)
        open(os.path.join(d, "c47menu.ini"), "w").write(t)
    else:
        open(os.path.join(d, "c47menu.ini"), "w").write("[Menu]\nFirstPersonFov=%d\n" % fov + extra)
    asi = os.path.join(d, "c47menu.asi")
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "giveall", "invisible 1"],
                      plugins=[os.path.join(d, n + ".asi") for n in names if n != "c47menu"] + [asi])
    rows = []
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        if armed:
            c = (cy << 16) | cx
            for _ in range(3): g.press("pagedown"); g.step(3)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        g.press("f1"); g.advance(2)
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        b = Bin(asi); base = g.p.modules()["c47menu.asi"] - b.base; va = base + b.exports["c47menu_fpview"]
        objs = [v for v in struct.unpack("<%dI" % 0x40000, g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4)) if v and v != 0xffffffff]
        def name(o):
            try: return g.p.read(g.p.u32(o + 0x34), 12).split(b"\0")[0]
            except Exception: return b""
        cam = [o for o in objs if name(o) == b"Camera01"]
        camfov = lambda: math.degrees(struct.unpack("<d", g.p.read(cam[0] + 0x16e, 8))[0]) if cam else -1
        def sample(ph):
            v = struct.unpack("<16f", g.p.read(va, 64)); h = g.hero_pos()
            R = [v[0:3], v[3:6], v[6:9]]
            ln = [math.sqrt(sum(x * x for x in q)) for q in R]
            dot = lambda a, b: sum(x * y for x, y in zip(a, b))
            f, u, rr = R
            det = (f[0] * (u[1] * rr[2] - u[2] * rr[1]) - f[1] * (u[0] * rr[2] - u[2] * rr[0]) + f[2] * (u[0] * rr[1] - u[1] * rr[0]))
            row = dict(ph=ph, n=v[12], yaw=math.degrees(math.atan2(f[2], f[0])), pitch=math.degrees(math.asin(max(-1, min(1, f[1] / (ln[0] or 1))))),
                       lf=ln[0], lu=ln[1], lr=ln[2], fu=dot(f, u), fr=dot(f, rr), ur=dot(u, rr), det=det,
                       ex=v[9] - h[0], ey=v[10] - h[1], ez=v[11] - h[2], fov=camfov(), hy=g.hero_yaw(), R=[list(q) for q in R])
            row["skew"] = max(abs(row["fu"]), abs(row["fr"]), abs(row["ur"]), abs(row["lf"] - 1), abs(row["lu"] - 1), abs(row["lr"] - 1))
            rows.append(row); return row
        def mouse(dx, dy, n, ph):
            for _ in range(n):
                u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(2); sample(ph)
        sample("level"); g.shot(os.path.join(OUT, "fplook_%s_level.png" % tag))
        mouse(0, 30, 60, "down")                    # 1800 counts down: well past the limit
        g.shot(os.path.join(OUT, "fplook_%s_down.png" % tag))
        mouse(-40, 0, 30, "left"); g.shot(os.path.join(OUT, "fplook_%s_left.png" % tag))
        mouse(0, 0, 30, "rest"); g.shot(os.path.join(OUT, "fplook_%s_rest.png" % tag))
        mouse(40, 0, 60, "right"); g.shot(os.path.join(OUT, "fplook_%s_right.png" % tag))
        mouse(-40, 0, 30, "back")
        mouse(0, -30, 30, "up"); g.shot(os.path.join(OUT, "fplook_%s_up.png" % tag))
    finally:
        g.close()
    json.dump(rows, open(os.path.join(OUT, "fplook_%s.json" % tag), "w"))
    for ph in ("level", "down", "left", "rest", "right", "back", "up"):
        rs = [x for x in rows if x["ph"] == ph]
        if not rs: continue
        w = max(rs, key=lambda x: x["skew"])
        print("%-5s n=%2d pitch %+6.1f..%+6.1f yaw %+7.1f..%+7.1f fov %.2f..%.2f eye y %.1f..%.1f fwd-dist %.1f..%.1f | worst skew %.4f (fu %+.3f fr %+.3f ur %+.3f |f| %.3f |u| %.3f |r| %.3f det %+.3f)" % (
            ph, len(rs), min(x["pitch"] for x in rs), max(x["pitch"] for x in rs), min(x["yaw"] for x in rs), max(x["yaw"] for x in rs),
            min(x["fov"] for x in rs), max(x["fov"] for x in rs), min(x["ey"] for x in rs), max(x["ey"] for x in rs),
            min(math.hypot(x["ex"], x["ez"]) for x in rs), max(math.hypot(x["ex"], x["ez"]) for x in rs),
            w["skew"], w["fu"], w["fr"], w["ur"], w["lf"], w["lu"], w["lr"], w["det"]))

if __name__ == "__main__":
    main()
