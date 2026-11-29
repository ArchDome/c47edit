import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "test_lure.py")
s = open(p, encoding="utf-8").read()
a = s.index("def main():"); b = s.index("            print(\"47 %.0f cm from the guard")
body = s[a:b]
new_funcs = '''def build_level():
    """The C1_2 test copy (47 9 m from the door guard, lure patch applied if the build has it off): (path, rel)."""
    def build(p):
        subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                        "--dist", "900", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
        # the lure patch on this copy's Guard.sdl (the feature may be switched off in the build)
        z = zipfile.ZipFile(p); m = [n for n in z.namelist() if os.path.basename(n).lower() == "guard.sdl"][0]
        t = z.read(m).decode("latin-1"); z.close()
        if "R&R lure" not in t: t = rr_lure.patch_guard(t)
        testcopy.make(p, p, drop=("",), scripts={m: t.encode("latin-1")})
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    return headless.cached_level("C1_HongKong", build, key=("lure", POST, 900, rr_lure.LURE),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.join(TOOLS, "rr_lure.py")])

def aim(g):
    """Silenced pistol, first person, facing the guard, looking down at the street ~4.5 m ahead.
    Returns (guard, fire) - fire() shoots once."""
    r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
    act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
    for _ in range(3): g.press("pagedown"); g.step(3)          # giveall list: Silverballer (silenced)
    u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(1.5)
    g.press("v"); g.advance(1); g.press("v"); g.advance(1.5)
    # the guard = the nearest scripted character; face him by turning until aligned
    h = np.array(g.hero_pos())
    others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]   # not 47 himself
    guard = min(others, key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - h))
    def heading_err():
        h = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
        want = math.degrees(math.atan2(gp[2] - h[2], gp[0] - h[0]))
        return (want - (g.hero_yaw() + off) + 180) % 360 - 180      # 47's facing: yaw + offset measured below
    p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
    for _ in range(40):
        e = heading_err()
        if abs(e) < 3: break
        act(); g.turn(-e * 4, 0); g.step(4)
        if abs(heading_err()) > abs(e): g.turn(e * 8, 0); g.step(4)
    act(); g.turn(0, int(os.environ.get("LURE_DY", "270"))); g.step(10)   # look down ~17 deg: impact ~4.5 m ahead
    aim.heading_err = heading_err
    def fire():
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
    return guard, fire

def main():
    path, rel = build_level()
    ok = False
    try:
        cmds = ["god 1", "giveall"] + (["invisible 1"] if os.environ.get("LURE_INVISIBLE", "1") == "1" else [])
        g = headless.Game(rel.replace("\\\\", "/"), lock=True, cmds=cmds, plugins=[ASI], sound=True)   # sound events need Sound.dll
        try:
            g.capture_log(); g.advance(2)
            guard, fire = aim(g); heading_err = aim.heading_err
            gp0 = np.array(g.char_pos(guard)); h = np.array(g.hero_pos())
'''
s = s[:a] + new_funcs + s[b:]
old = '''            g.take_log()
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
'''
assert s.count(old) == 1
s = s.replace(old, '''            g.take_log()
            fire()
''')
open(p, "w", encoding="utf-8").write(s)
print("ok")
