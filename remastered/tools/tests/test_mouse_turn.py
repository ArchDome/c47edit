"""Automated headless test: Mouse 5 turns 47 right, Mouse 4 left (c47menu mouse_turn.rs; playtest 004).

Lockstep, C1_2, c47menu injected. Each button is held 30 frames (WM_XBUTTONDOWN ... WM_XBUTTONUP, the way Windows
sends side buttons); 47's facing must change like holding the game's own TurnRight / TurnLeft key for the same time
(reference: the key "turnright" = '2' in the test install's Hitman.cfg), in opposite directions, and he must stop
turning after the release. `--stock`: no plugin (expected to FAIL: the side buttons do nothing).
"""
import ctypes, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Menu", "MouseTurn", "0")]   # lib.rs:652 mt_init
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
u32 = ctypes.windll.user32

def d(a, b): return (b - a + 180) % 360 - 180

def button(g, which, frames=30):
    """which 1 = Mouse 4 (XBUTTON1), 2 = Mouse 5 (XBUTTON2). Returns (turn while held, turn in the 15 frames after)."""
    y0 = g.hero_yaw()
    u32.PostMessageW(g.hwnd, 0x020B, (which << 16) | (0x20 << (which - 1)), 0); g.step(frames)
    y1 = g.hero_yaw()
    u32.PostMessageW(g.hwnd, 0x020C, which << 16, 0); g.step(3)
    y2 = g.hero_yaw(); g.step(15); y3 = g.hero_yaw()
    return d(y0, y1), d(y2, y3)

def main():
    stock = "--stock" in sys.argv
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[] if stock else [ASI])
    ok = False
    try:
        g.step(10)
        # reference: the TurnRight scan code itself (key '2' in this Hitman.cfg - which is now the pistols quick key, so
        # it is posted with virtual key 0, as the plugin does)
        y0 = g.hero_yaw()
        u32.PostMessageW(g.hwnd, 0x0100, 0, 1 | (0x03 << 16)); g.step(30); y1 = g.hero_yaw()
        u32.PostMessageW(g.hwnd, 0x0101, 0, 1 | (0x03 << 16) | (3 << 30)); g.step(5)
        ref = d(y0, y1)
        r5, after5 = button(g, 2)
        r4, after4 = button(g, 1)
        st = g.plugin_call(ASI, "c47menu_mouse_turn") if not stock else 0
        print("turn key held 30 frames: %+.1f deg (reference)" % ref)
        print("Mouse 5 held 30 frames: %+.1f deg, after release %+.1f" % (r5, after5))
        print("Mouse 4 held 30 frames: %+.1f deg, after release %+.1f" % (r4, after4))
        if not stock: print("plugin: TurnLeft scan %d, TurnRight scan %d, keys posted %d" % ((st >> 20) & 0x1ff, (st >> 8) & 0x1ff, st & 0xff))
        ok = (abs(ref) > 5 and abs(r5 - ref) < abs(ref) * 0.3 and abs(r4 + ref) < abs(ref) * 0.3
              and abs(after5) < 1 and abs(after4) < 1 and g.alive())
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
