"""Automated headless test: the mouse keeps turning 47 (playtest 003 "after a fall the mouse can't turn 47" /
"first person: can't look left / right"; c47menu camera.rs KeepMouseControl, FirstPersonTurnSpeed).

C1_2 with c47menu loaded (no ini = defaults).
  classic view: mouse control switched off as the game's ToggleMouseControl key leaves it (byte hero+0x900 = 0; the
    owner's Hitman.cfg binds that key to F1, next to ShowLaptop) -> on again within 3 frames, and +600 px turns 47.
  first person (V twice): left / right as fast as up / down - FirstPersonTurnSpeed 8 and PitchSpeed 8 (deg per
    100 mouse counts; a posted pixel reaches the game as 0.8 counts here), so +1000 px across and +250 px down turn
    the view by the same angle per pixel (64 / 16 deg), 2x the game's own turn rate here. The view is c47menu's exported
    c47menu_fpview (the matrix the camera set call gets, row 0 = forward), read from memory.
`--stock`: without the plugin (expected to FAIL: mouse control stays off, no first person).
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
# camera.rs:74-75; no_plugin would crash (modules()["c47menu.asi"]) (batch 7: tasks/notes/test-audit-antigravity.md)
MUTATE = [("ini", "c47menu", "Menu", "KeepMouseControl", "0"), ("ini", "c47menu", "Menu", "FirstPersonTurnSpeed", "0")]

def wrap(a): return (a + 180) % 360 - 180

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.advance(2)
        r = headless.wintypes.RECT(); headless.u32.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        headless.u32.PostMessageW(g.hwnd, 0x001C, 1, 0); headless.u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(2)
        def mouse(dx, dy, frames):
            for _ in range(frames):
                headless.u32.PostMessageW(g.hwnd, 0x0200, 0, (((cy + dy) & 0xffff) << 16) | ((cx + dx) & 0xffff)); g.step(1)
            g.step(5)
        hero = g.hero()
        g.p.write(hero + 0x900, b"\0"); g.step(3)
        ctl = g.p.read(hero + 0x900, 1)[0]
        y0 = g.hero_yaw(); mouse(20, 0, 30); c_turn = wrap(g.hero_yaw() - y0)
        fp_yaw = fp_hero = fp_pitch = float("nan")
        if not stock:
            b = Bin(ASI); va = g.p.modules()["c47menu.asi"] + b.exports["c47menu_fpview"] - b.base
            view = lambda: struct.unpack("<16f", g.p.read(va, 64))
            vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(view())
            vpitch = lambda: (lambda v: math.degrees(math.asin(max(-1.0, min(1.0, v[1])))))(view())
            g.press("f1"); g.advance(2.0)
            v0, h0 = vyaw(), g.hero_yaw(); mouse(40, 0, 25)
            fp_yaw, fp_hero = wrap(vyaw() - v0), wrap(g.hero_yaw() - h0)
            p0 = vpitch(); mouse(0, 10, 25); fp_pitch = vpitch() - p0
            g.press("f1"); g.advance(1.0)
        print("classic: mouse control switched off -> %s 3 frames later; +600 px turned 47 %+.1f deg" % (
            "on again" if ctl else "still off", c_turn))
        print("first person: +1000 counts across -> view %+.1f deg, 47 %+.1f deg; +250 counts down -> view pitch %+.1f deg"
              % (fp_yaw, fp_hero, fp_pitch))
        # per posted pixel: left / right must equal up / down (within 10 %) and beat the game's own rate (600 px
        # turned 47 c_turn in the classic view -> 1000 px would be c_turn x 10 / 6) by at least 1.9x
        yaw_px, pitch_px = abs(fp_yaw) / 1000, abs(fp_pitch) / 250
        print("first person: %.4f deg/px across, %.4f deg/px up/down, game's own %.4f" % (yaw_px, pitch_px, abs(c_turn) / 600))
        ok = (ctl == 1 and abs(c_turn) > 10 and abs(fp_yaw - fp_hero) < 3 and pitch_px > 0
              and abs(yaw_px / pitch_px - 1) < 0.1 and yaw_px > 1.9 * abs(c_turn) / 600)
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
