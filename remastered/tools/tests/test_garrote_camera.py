"""Automated headless test: free camera during the fibre-wire strangle (c47turn Garrote section, c47turn.ini
[Garrote] FreeCamera=1).

The real kill of garrote_setup.py (C1_4, 47 right behind the stairs guard, Fibre wire picked from the item menu, fire
held 4 s and released -> the strangle starts ~5 frames later and runs ~120 frames). Two lockstep runs, identical but
for the mouse: run B posts +60 px mouse X every 2nd frame from 10 to 90 frames into the strangle (2400 px; 47's own
mouse turn would be 0.032 deg/px = 77 deg). Lockstep makes both runs frame-exact, so the difference between them is
what the mouse did. The final camera view (what the camera set call 0xfce7eb1 got) is copied every frame by a
test-only stub at 0xfce7eb7.
Pass = camera yaw differs by > 40 deg between the runs at the end of the mouse moves while 47's facing differs by
< 1 deg, the strangle still runs its full length and ends in the drag (RRDRAGGING 1, garrote_setup's test-only drag), and afterwards (c47turn.ini
[Camera] FreeLook=1, the default since playtest 004) the camera STAYS where the mouse left it (1.5 s after the
strangle within 3 deg of run B's frame 90) and 47 turns to face that way (at the last frame his turn B - A is within
3 deg of the camera's). Before FreeLook the camera swung back behind 47. Stock: the mouse does nothing during the
strangle.
--stock: without c47turn (expected FAIL).   exit 0 = pass
"""
import math, os, struct, sys, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import garrote_setup as T

PL = os.path.join(C47, "mod", "assets", "plugins")
# tests/mutate.py: each must FAIL - c47turn not loaded (no free camera at all); FreeLook off (the camera swings back,
# 47 doesn't turn). Not [Garrote] FreeCamera=0: with FreeLook on (the default) garrote_cam never uses that path (free
# look already turns the camera, camera::following()), so it still passes - checked 2026-12-21.
MUTATE = [("no_plugin", "c47turn"), ("ini", "c47turn", "Camera", "FreeLook", "0")]
PB = 0x0fcc0000
CAM_SITE = 0x0fce7eb7                     # lea ecx,[ebp-0x1c0] - just after the camera set call
CAM_ORIG = bytes([0x8d, 0x8d, 0x40, 0xfe, 0xff, 0xff])

def plugins(stock):
    return [os.path.join(PL, "c47menu.asi")] if stock else [os.path.join(PL, "c47turn.asi"), os.path.join(PL, "c47menu.asi")]

def level():
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        shutil.copy2(src, p); T.place_behind(p, 60.0, True); T.add_check(p)
    path, rel = headless.cached_level("C1_HongKong", build, key=("garrote_real", 60.0, True, False, T.CHECK),
        depends=[src, os.path.abspath(T.__file__), os.path.join(TOOLS, "re", "testcopy.py"), os.path.join(TOOLS, "c47spk.py")])
    return path, rel.replace("\\", "/")

def wrap(a): return (a + 180) % 360 - 180

def strangle(stock, on_frame, frames=330, pre=None, quick=False, text=False):
    """One real wire kill. on_frame(g, f, s) runs before each frame f counted from the strangle start (f < 0 = the
    frames between the fire release and the start); s = helpers. pre(g) runs before the wire is picked: from the item
    menu (PageDown x14 + click), or with quick=True by c47menu's quick key 3. Returns (start delay, samples per frame (camera yaw, 47's yaw, strangling), log lines)."""
    path, rel = level()
    g = headless.Game(rel, cmds=["god 1", "invisible 1", "giveall"], timeout=120, lock=True, plugins=plugins(stock), text=text)
    u32 = headless.u32
    try:
        dlc = g.p.modules()["hitmandlc.dlc"]
        site = CAM_SITE - PB + dlc
        assert g.p.read(site, 6) == CAM_ORIG, "camera site differs"
        buf = g.remote.alloc(bytes(64))
        # pushad ; lea esi,[ebp-0x104] ; mov edi,buf ; mov ecx,9 ; rep movsd ; lea esi,[ebp-0x68] ; mov ecx,3 ;
        # rep movsd ; popad ; (orig) ; jmp back
        code = (b"\x60\x8d\xb5\xfc\xfe\xff\xff\xbf" + struct.pack("<I", buf) + b"\xb9\x09\x00\x00\x00\xf3\xa5"
                b"\x8d\x75\x98\xb9\x03\x00\x00\x00\xf3\xa5\x61" + CAM_ORIG)
        stub = g.remote.alloc(code + bytes(5)); j = stub + len(code)
        g.patch_memory(j, b"\xe9" + struct.pack("<i", site + 6 - (j + 5)))
        g.patch_memory(site, b"\xe9" + struct.pack("<i", stub - (site + 5)) + b"\x90")
        g.capture_log(); g.advance(1.0)
        hero = g.hero()
        if pre: pre(g)
        def cam_yaw():
            m = struct.unpack("<9f", g.p.read(buf, 36)); return math.degrees(math.atan2(m[2], m[0]))
        def state(): return g.p.u32(hero + 0x3034)
        r = headless.wintypes.RECT(); u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        centre = ((r.bottom // 2) << 16) | (r.right // 2)
        if quick:                               # c47menu works the item menu in wall-clock time (~60 ms a step)
            g.press("3"); t_end = time.time() + 2.0
            while time.time() < t_end: g.step(1); time.sleep(0.015)
        else:
            T.to_wire(g)
            u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        g.advance(0.8)
        if os.environ.get("RR_DEBUG"): print("before the hold: 47 yaw %.1f pos %s" % (g.hero_yaw(), g.hero_pos()))
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)   # active (mouse is read)
        u32.PostMessageW(g.hwnd, 0x0201, 1, centre); g.step(120); u32.PostMessageW(g.hwnd, 0x0202, 0, centre)
        start = None
        for k in range(30):                     # the strangle starts a few frames after the release
            g.step(1)
            if state() & 0x8000000: start = k; break
        samples = []; lines = []
        for f in range(frames):
            on_frame(g, f, state)
            g.step(1)
            samples.append((cam_yaw(), g.hero_yaw(), bool(state() & 0x8000000)))
            lines += [l for l in g.take_log() if "strangulate" in l or "RRDRAG" in l]
        return start, samples, lines
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)

def mouse(g, f, state):
    if 10 <= f < 90 and f % 2 == 0: g.turn(60, 0, steps=1)

def main():
    stock = "--stock" in sys.argv
    sa, a, la = strangle(stock, lambda g, f, s: None)
    sb, b, lb = strangle(stock, mouse)
    length = [sum(1 for x in run if x[2]) for run in (a, b)]
    end = max(i for i, x in enumerate(b) if x[2]) if any(x[2] for x in b) else 0
    for f in (0, 10, 30, 50, 70, 90, end, min(end + 45, len(b) - 1), min(end + 100, len(b) - 1), len(b) - 1):
        print("frame %3d: camera yaw A %7.1f B %7.1f (diff %6.1f)  47 yaw A %7.1f B %7.1f  strangling %d/%d" % (
            f, a[f][0], b[f][0], wrap(b[f][0] - a[f][0]), a[f][1], b[f][1], a[f][2], b[f][2]))
    cam_d = abs(wrap(b[90][0] - a[90][0])); hero_d = max(abs(wrap(b[f][1] - a[f][1])) for f in range(0, 91))
    stay = abs(wrap(b[min(end + 45, len(b) - 1)][0] - b[90][0]))                  # camera kept its look
    follow = abs(wrap(wrap(b[-1][1] - a[-1][1]) - wrap(b[-1][0] - a[-1][0])))      # 47 turned to the camera
    print("strangle started %s / %s frames after the release, lasted %d / %d frames" % (sa, sb, length[0], length[1]))
    print("2400 px of mouse X during the strangle: camera turned %.1f deg more, 47 %.1f deg; 1.5 s after the strangle "
          "the camera moved %.1f deg (stays); at the end 47 turned %+.1f deg vs the camera's %+.1f (off by %.1f)" % (
          cam_d, hero_d, stay, wrap(b[-1][1] - a[-1][1]), wrap(b[-1][0] - a[-1][0]), follow))
    for l in lb: print("  B:", l)
    ok = (sa is not None and sb is not None and cam_d > 40 and hero_d < 1 and abs(length[0] - length[1]) <= 2
          and length[1] > 90 and any("RRDRAGGING 1" in l for l in lb) and stay < 3 and follow < 3)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
