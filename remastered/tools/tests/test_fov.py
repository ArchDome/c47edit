"""Automated headless test: field of view, separate for third and first person (owner, playtest 015 and 2026-12-20;
c47menu fov.rs, [Menu] FieldOfView and FirstPersonFov, 80..140 %).

Part 1 - the rows (main menu -> Options -> Graphics, a private c47menu.ini): a native ZBUTTON "RRFov" in the page's
  StateDisplay ("FOV, third person" + the value "100%"), shown, inside the page, over no stock button / slider, drawn;
  clicks with the game's own pointer step +5 % (100 -> 105 ... 140 -> 80 -> 85), the value text follows and
  c47menu.ini gets FieldOfView. A second row "RRFpFov" ("FOV, first person") one row lower: a click steps it
  alone (100 -> 105, FirstPersonFov=105 in the ini) and leaves the third-person value alone.
Part 2 - the camera (C1_4 direct): Camera01's angle (+0x16e) in third and first person = the level's own (67.4 deg) x
  FieldOfView in third person and x FirstPersonFov in first person: 100/100 stock, 120/100 and 100/125 (the owner's).
Screenshots: tools/test-results/fov_{graphics,graphics_120,cam100,cam120}.png.   exit 0 = pass
"""
import os, sys, struct, math, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_hold_context import wall

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "FieldOfView", "100"), ("ini", "c47menu", "Menu", "FirstPersonFov", "100")]   # tests/mutate.py: each must FAIL
OUT = os.path.join(TOOLS, "test-results")
PREF = 0x0fcc0000
headless.Game.KEYS.setdefault("f", (0x46, 0x21))

def plugin(tag, ini):
    d = os.path.join(OUT, "fov_plugin_" + tag); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    open(os.path.join(d, "c47menu.ini"), "w").write(ini)
    return os.path.join(d, "c47menu.asi"), os.path.join(d, "c47menu.ini")

def state(g, asi, set_=0):
    buf = g.remote.alloc(b"\0" * 32)
    g.plugin_call(asi, "c47menu_fov_state", (set_ | 0x10000000, buf))
    return struct.unpack("<8I", g.p.read(buf, 32))

def objs(g):
    return [v for v in struct.unpack("<%dI" % 0x40000, g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4))
            if v and v != 0xffffffff]

def name(g, o):
    try: return g.p.read(g.p.u32(o + 0x34), 24).split(b"\0")[0]
    except OSError: return b""

def part1(res):
    asi, ini = plugin("menu", "[Menu]\nFieldOfView=100\n")
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, text=True, plugins=[asi])
    try:
        p = g.p
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            if s.startswith("w"): g.advance(float(s[1:]))
            else: g.press(s)
        for k in ("arrowright", "arrowright", "arrowright", "enter"): g.press(k); g.advance(0.4)
        g.advance(2); g.menu_click(165, 213); g.advance(2)
        img = g.shot(os.path.join(OUT, "fov_graphics.png"))
        st = state(g, asi)
        print("state: pct %d activations %d | rows made %d clicks %d | button %#x value %#x" % (
            st[0] & 0xff, st[0] >> 16, st[1] & 0xff, st[1] >> 8, st[3], st[4]))
        b, val = st[3], st[4]
        if not b: res["row made"] = False; return
        dlc = p.modules()["hitmandlc.dlc"]; R = lambda v: v - dlc + PREF
        par = p.u32(b + 0x44)
        x, y = struct.unpack("<2f", p.read(b + 8, 8)); hx, hy = struct.unpack("<2f", p.read(b + 0x20, 8))
        vtext = lambda: p.read(p.u32(val + 0x10b), 16).split(b"\0")[0]
        print("button vt %#x name %r id %#x parent %r flags %#x box (%.0f,%.0f)-(%.0f,%.0f) value %r" % (
            R(p.u32(b)), name(g, b), p.u32(b + 0xb4), name(g, par), p.u32(b + 0x3c), x, y, x + 2 * hx, y + 2 * hy, vtext()))
        over = []
        for o in objs(g):
            try:
                if o == b or p.u32(o + 0x44) != par or R(p.u32(o)) not in (0x0feb8be8, 0x0febbab0): continue
                ox, oy = struct.unpack("<2f", p.read(o + 8, 8)); ohx, ohy = struct.unpack("<2f", p.read(o + 0x20, 8))
                if ox < x + 2 * hx and x < ox + 2 * ohx and oy < y + 2 * hy and y < oy + 2 * ohy: over.append(name(g, o))
            except OSError: pass
        a = np.asarray(img.convert("L"), dtype=int)
        x0, y0 = g.menu_px(30, 387, img.size); x1, y1 = g.menu_px(232, 411, img.size)
        c = a[y0:y1, x0:x1]; lit = int(((c > 60) & (c < 235)).sum())
        print("overlapping stock buttons / sliders: %s; pixels in the row: %d" % (over, lit))
        res["row made"] = (R(p.u32(b)) == 0x0feb8be8 and name(g, b) == b"RRFov" and name(g, par) == b"StateDisplay"
                           and bool(p.u32(b + 0x3c) & 0x100000) and vtext() == b"100%")
        res["inside, no overlap"] = 0 <= x and x + 2 * hx <= 640 and y + 2 * hy <= 440 and not over
        res["row drawn"] = lit > 200
        # clicks (the game's own pointer and hit test): +5 % each; 10 clicks 100 -> 140 -> 80 -> 85 (wraps)
        seen = []
        for i in range(10):
            g.menu_click(x + 40, y + hy); g.advance(0.6)
            seen.append((state(g, asi)[0] & 0xff, vtext()))
            if i == 3: g.shot(os.path.join(OUT, "fov_graphics_120.png"))
        inis = open(ini).read()
        print("clicks:", seen, [l for l in inis.split("\n") if "FieldOfView" in l])
        res["click: +5 %, text"] = seen[0] == (105, b"105%") and seen[3] == (120, b"120%")
        res["wraps 140 -> 80"] = seen[7] == (140, b"140%") and seen[8] == (80, b"80%") and seen[9] == (85, b"85%")
        res["saved in the ini"] = "FieldOfView=85" in inis
        # the first-person row: one row lower, its own value and key
        b2, val2 = st[6], st[7]
        if not b2: res["first-person row made"] = False; return
        x2, y2 = struct.unpack("<2f", p.read(b2 + 8, 8)); hx2, hy2 = struct.unpack("<2f", p.read(b2 + 0x20, 8))
        print("first-person button box (%.0f,%.0f)-(%.0f,%.0f) flags %#x; third-person box (%.0f,%.0f)-(%.0f,%.0f)" % (
            x2, y2, x2 + 2 * hx2, y2 + 2 * hy2, p.u32(b2 + 0x3c), x, y, x + 2 * hx, y + 2 * hy))
        vtext2 = lambda: p.read(p.u32(val2 + 0x10b), 16).split(b"\0")[0]
        res["first-person row made"] = (name(g, b2) == b"RRFpFov" and p.u32(b2 + 0x44) == par and abs(y2 - y - 25) < 1
                                        and vtext2() == b"100%")
        g.menu_click(x2 + 40, y2 + hy2); g.advance(0.6)
        s2 = state(g, asi)
        g.shot(os.path.join(OUT, "fov_graphics_rows.png"))
        inis = open(ini).read()
        print("first-person row: y %.0f value %r; after a click fp %d third %d; ini %s" % (
            y2, vtext2(), s2[5], s2[0] & 0xff, [l for l in inis.split("\n") if "Fov" in l or "FieldOf" in l]))
        res["first-person click: own value"] = s2[5] == 105 and vtext2() == b"105%" and (s2[0] & 0xff) == 85
        res["first-person saved"] = "FirstPersonFov=105" in inis and "FieldOfView=85" in inis
    finally:
        g.close()

def part2(res):
    angles = {}
    for pct in ((100, 100), (120, 100), (100, 125)):
        asi, _ = plugin("cam%d_%d" % pct, "[Menu]\nFieldOfView=%d\nFirstPersonFov=%d\n" % pct)
        g = headless.Game("C1_HongKong/C1_4.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=[asi])
        try:
            wall(g, 2.0)
            cam = [o for o in objs(g) if name(g, o) == b"Camera01"]
            rd = lambda: math.degrees(struct.unpack("<d", g.p.read(cam[0] + 0x16e, 8))[0]) if cam else -1
            third = rd(); g.shot(os.path.join(OUT, "fov_cam%d_%d_third.png" % pct))
            g.press("f1"); g.advance(3); first = rd(); g.shot(os.path.join(OUT, "fov_cam%d_%d_first.png" % pct))
            st = state(g, asi)
            angles[pct] = (third, first)
            print("FieldOfView=%d FirstPersonFov=%d: Camera01 %.2f deg third person, %.2f first person; last SetFov in %.2f out %.2f" % (
                pct + (third, first, (st[2] & 0xffff) / 100, (st[2] >> 16) / 100)))
        finally:
            g.close()
    for (tp, fp), (third, first) in angles.items():
        res["%d / %d: third x%.2f, first x%.2f" % (tp, fp, tp / 100, fp / 100)] = \
            abs(third - 67.4 * tp / 100) < 0.2 and abs(first - 67.4 * fp / 100) < 0.2

def main():
    res = {}
    part1(res)
    if "--menu-only" not in sys.argv: part2(res)
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
