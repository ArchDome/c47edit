"""Automated headless test: [Menu] CameraHooks=0 = the stock camera, no camera hooks at all (the safety switch FirstPerson=0
used to be; a3-camkeys made that one mean "no first person" only).

C1_2 (command line, lockstep) three times: without plugins, with c47menu + c47turn and CameraHooks=0, and with CameraHooks=1:
  1. HitmanDlc's camera code (0xfce4000 .. 0xfcef000: the follow camera, the camera set call, the scopes), the animation-start
     and bullet-direction sites and Camera01's SetFov slot are byte for byte the stock game's with 0, and differ with 1.
  2. The camera sits where the stock one does (within 3 cm, behind / right / up of 47), and V, H, F2 leave it there; with 1
     V moves it (> 50 cm).
  3. The mouse turns 47 himself, by the stock angle (within 2 deg); F1 never gives first person.
  4. Not camera: F4 still hides the HUD, I is still the laptop key (c47menu_inv_redirects counts it).
exit 0 = pass
"""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
from pe_util import Bin

SRC = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
PLUGS = os.path.join(TOOLS, "test-results", "camera_hooks_off_plugins")
PREF = 0x0fcc0000
# 0xfd9b030 has two owners: first_person.rs FPQ_SITE (camera) and c47turn's NoActionBreak (the fibre wire, no camera hook, on by
# default whatever CameraHooks says). NoActionBreak=0 below, so a patch there can only be the camera's.
CODE = [(0x0fce4000, 0xb000), (0x0fd9b030, 16), (0x0fdd6fc1, 16), (0x0febd728 + 0x37c, 4)]
headless.Game.KEYS.setdefault("f4", (0x73, 0x3E))

def wrap(a): return (a + 180) % 360 - 180

def run(tag):
    plugins = []
    if tag != "stock":
        PLUG = os.path.join(PLUGS, tag)                          # one folder per run: Windows still had the last run's copies mapped
        os.makedirs(PLUG, exist_ok=True)
        for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(SRC, n), os.path.join(PLUG, n))
        with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nCameraHooks=%d\n[Keyhole]\nEnabled=1\n" % (tag == "on"))
        with open(os.path.join(PLUG, "c47turn.ini"), "w") as f: f.write("[Camera]\nHeadFollow=1\n[Garrote]\nNoActionBreak=0\n")
        plugins = [os.path.join(PLUG, "c47turn.asi"), os.path.join(PLUG, "c47menu.asi")]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins); r = {}
    try:
        g.advance(2)
        dlc = g.p.modules()["hitmandlc.dlc"]; r["base"] = dlc
        r["code"] = [g.p.read(dlc + va - PREF, n) for va, n in CODE]
        raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4"); cam = None
        for p in raw[(raw != 0) & (raw != 0xffffffff)]:
            try:
                if g.p.cstr(g.p.u32(int(p) + 0x34), 16) == "MouseConCam": cam = int(p); break
            except OSError: pass
        def where():                                             # behind / right / up of 47, by his own heading
            g.advance(1.5)
            c = np.array(struct.unpack("<3f", g.p.read(cam + 8, 12))); h = np.array(g.hero_pos()); a = math.radians(g.hero_yaw())
            o = c - h; f = np.array([math.cos(a), math.sin(a)]); v = o[[0, 2]]
            return np.array([v @ f, v @ np.array([f[1], -f[0]]), o[1]])
        r["start"] = where()
        for k in ("v", "h", "f2"): g.press(k); r[k] = where()
        rc = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(rc)); cx, cy = rc.right // 2, rc.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        y0 = g.hero_yaw()
        for _ in range(20): headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | ((cx + 40) & 0xffff)); g.step(1)
        g.step(5); r["turn"] = wrap(g.hero_yaw() - y0)
        if plugins:
            menu = plugins[1]; b = Bin(menu); mc = g.p.modules()["c47menu.asi"] + b.exports["c47menu_cam"] - b.base
            i0 = g.plugin_call(menu, "c47menu_inv_redirects") & 0xffff; g.press("i"); g.advance(0.3); r["inv"] = (g.plugin_call(menu, "c47menu_inv_redirects") & 0xffff) - i0
            g.press("f4"); g.advance(2.0); r["hud"] = g.plugin_call(menu, "c47menu_hud_off", (9,)); g.press("f4"); g.advance(1.0)
            g.press("f1"); g.advance(1.0); r["view"] = g.p.u32(mc + 4)
        r["alive"] = g.alive()
    finally:
        g.close()
    print("%-5s base %#x; camera (along 47's heading, right, up) %s; mouse turned 47 %+.1f deg; %s" % (tag, r["base"],
          ", ".join("%s %s" % (k, np.round(r[k]).astype(int)) for k in ("start", "v", "h", "f2")), r["turn"],
          {k: r[k] for k in ("inv", "hud", "view") if k in r}))
    return r

def diffs(a, b):
    out = []
    for (va, n), x, y in zip(CODE, a["code"], b["code"]):
        run_ = [i for i in range(n) if x[i] != y[i]]
        out += [va + i for j, i in enumerate(run_) if j == 0 or i > run_[j - 1] + 8]
    return out

def main():
    s, off, on = run("stock"), run("off"), run("on"); res = {}
    assert s["base"] == off["base"] == on["base"], "HitmanDlc loaded at different addresses: the bytes cannot be compared"
    d0, d1 = diffs(s, off), diffs(s, on)
    print("patched places against stock: CameraHooks=0 %s; 1 %s" % (["%#x" % v for v in d0], ["%#x" % v for v in d1]))
    far = lambda k: float(np.linalg.norm(off[k] - s[k]))
    print("0 against stock: %s cm" % {k: round(far(k), 1) for k in ("start", "v", "h", "f2")})
    res["0: camera code is the stock game's"] = d0 == []
    res["1: camera code is patched (the check sees it)"] = len(d1) >= 5
    res["0: camera where the stock one is"] = far("start") < 3
    res["0: V / H / F2 leave it there"] = max(far("v"), far("h"), far("f2")) < 3
    res["1: V moves it"] = float(np.linalg.norm(on["v"] - on["start"])) > 50
    res["0: the mouse turns 47 as in the stock game"] = abs(s["turn"]) > 5 and abs(wrap(off["turn"] - s["turn"])) < 2
    res["0: F1 gives no first person (1 does)"] = off["view"] != 2 and on["view"] == 2
    res["0: F4 hides the HUD"] = off["hud"] == 3
    res["0: I is the laptop key"] = off["inv"] == 1
    res["alive"] = s["alive"] and off["alive"] and on["alive"]
    for k, v in res.items(): print("%-48s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
