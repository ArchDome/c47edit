r"""Automated headless test: borderless window geometry + the cursor clip comes back after an alt-tab (c47gfx borderless.rs /
focus.rs; playtest 010 "can't mouse back in after alt-tab").

C1_2, c47gfx copied next to a c47gfx.ini with [Window] DisplayMode=1 (`--stock`: DisplayMode=0 and no clip re-apply check).
  1. the pure placement rule (c47gfx_bl_rect): a 1600x1200 window on 1920x1080 / 2560x1440 / 1600x1200 monitors
     goes to (0,0) / (480,120) / (0,0) - centred, never off the monitor's top left
  2. c47gfx_bl_state reports borderless on
  3. in front, the renderer's activation (SetFocus + ClipCursor) makes the engine's clip wanted; behind another program
     (forced) it is held back; coming back to the front the plugin re-applies the clip the engine still wants
     (c47gfx_clip_state: count of re-applications >= 1) - nothing else did (the clip was released on the way out)
The game runs on the harness's hidden desktop: nothing touches the real cursor.   exit 0 = pass
"""
import ctypes, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

MUTATE = [("ini", "c47gfx", "Window", "DisplayMode", "0"), ("ini", "c47gfx", "Window", "FocusFix", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
u32 = ctypes.windll.user32
PLUG = os.path.join(TOOLS, "test-results", "borderless_plugin")

def main():
    stock = "--stock" in sys.argv
    os.makedirs(PLUG, exist_ok=True)
    pa = os.path.join(PLUG, "c47gfx.asi"); shutil.copy2(GFX, pa)
    open(os.path.join(PLUG, "c47gfx.ini"), "w").write("[Window]\nFocusFix=1\nDisplayMode=%d\n" % (0 if stock else 1))
    os.environ.pop("C47GFX_ASSUME_FOCUS", None)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[pa])
    ok = False
    try:
        g.step(5)
        def rect(mw, mh, w, h):
            v = g.plugin_call(pa, "c47gfx_bl_rect", (mw, mh, w, h)); return (v & 0xffff, v >> 16)
        cases = [((1920, 1080, 1600, 1200), (160, 0)), ((2560, 1440, 1600, 1200), (480, 120)), ((1600, 1200, 1600, 1200), (0, 0)),
                 ((1920, 1080, 800, 600), (560, 240))]
        geo = [(c, rect(*c), want) for c, want in cases]
        geo_ok = all(got == want for _, got, want in geo)
        for c, got, want in geo: print("monitor %dx%d, window %dx%d -> %s (want %s)" % (*c, got, want))
        st = g.plugin_call(pa, "c47gfx_bl_state")
        print("borderless state %#x (bit 0 = on)" % st)
        mode_ok = bool(st & 1) == (not stock)
        clip_ok = True
        if not stock:
            g.plugin_call(pa, "c47gfx_focus_force", (1,)); g.step(3)
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(4)   # the renderer clips
            wanted = g.plugin_call(pa, "c47gfx_clip_state") >> 8
            g.plugin_call(pa, "c47gfx_focus_force", (2,)); g.step(4)                                    # away: clip released
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); g.step(3)   # (held back)
            n0 = g.plugin_call(pa, "c47gfx_clip_state") & 0xff
            g.plugin_call(pa, "c47gfx_focus_force", (1,)); g.step(6)                                    # back in front
            n1 = g.plugin_call(pa, "c47gfx_clip_state") & 0xff
            print("engine wanted a clip: %s; re-applications before coming back %d, after %d" % (wanted, n0, n1))
            clip_ok = wanted == 1 and n1 > n0
        ok = geo_ok and mode_ok and clip_ok and g.alive()
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
