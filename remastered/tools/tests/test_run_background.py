"""Automated headless test: the game keeps running and drawing while it is not the focused window
(scripts\\c47gfx.asi, [Window] RunInBackground=1, BackgroundFps=30; plugins/c47gfx/src/focus.rs).

Stock: System.dll's frame function 0xffae110 runs a frame only while sysinterface+0x3991 (focus count) is non-zero,
else it waits for a message and returns - an unfocused game shows its last frame. c47gfx turns that wait into
Sleep(1000 / BackgroundFps) + the frame. The harness's own patch (FOCUS_PATCH, jne -> jmp) is switched off here
(RR_NO_FOCUS_PATCH=1), so only the plugin can keep the game going. The game sits on the hidden test desktop, never
focused (the test checks the focus count is 0).
Measured with a fixed 1/30 s per frame (lockstep budget unlimited): frames = game time x 30.
  pass = the game advances in the background at 12..40 frames a second (measured 2026-11-30: 21.5 frames/s, CPU 7 % of one core;
  unthrottled, the harness's jump: 643 frames/s, 133 %).
`--cost`: also the unthrottled rate (the harness's plain jump, i.e. RunInBackground without the sleep) and the CPU
time of both, for the report. `--stock`: no c47gfx - expected to FAIL (0 frames).
"""
import ctypes, os, sys, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from gfx_common import GFX

RUN_ALONE = "timing"                             # wall-clock rates
# mutate.py: [Window] RunInBackground=0 (c47gfx focus.rs:306, read before install_system patches the frame wait) -> no
# frame runs while unfocused -> red (0 frames/s). no_plugin c47gfx: the same (step(3) times out before any plugin_call)
MUTATE = [("ini", "c47gfx", "Window", "RunInBackground", "0"), ("no_plugin", "c47gfx")]
k32 = ctypes.windll.kernel32

def cpu(h):
    c, e, k, u = (wintypes.FILETIME() for _ in range(4))
    k32.GetProcessTimes(wintypes.HANDLE(h), ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u))
    f = lambda t: (t.dwHighDateTime << 32 | t.dwLowDateTime) / 1e7
    return f(k) + f(u)

def run(plugin, harness_jump, secs=4.0):
    os.environ.pop("C47GFX_ASSUME_FOCUS", None)
    if harness_jump: os.environ.pop("RR_NO_FOCUS_PATCH", None)
    else: os.environ["RR_NO_FOCUS_PATCH"] = "1"
    try:
        g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[GFX] if plugin else [], timeout=60)
    except Exception as e:
        print("  game did not start running: %s" % e); return None
    try:
        # the game is the active window of its own (hidden) desktop, so it counts itself focused (count 1):
        # deactivate it the way Windows does when another program comes to the front
        u32 = ctypes.windll.user32
        u32.PostMessageW(g.hwnd, 0x0006, 0, 0); u32.PostMessageW(g.hwnd, 0x001C, 0, 0); u32.PostMessageW(g.hwnd, 0x0008, 0, 0)
        try: g.step(3, timeout=10)
        except TimeoutError:                        # stock: no frame runs while unfocused
            print("  no frame ran in 10 s after the game was deactivated")
            return {"focus": g.p.u32(g.sysinterface() + 0x3991), "state": 0, "fps": 0.0, "cpu": 0.0, "gt": 0.0}
        focus = g.p.u32(g.sysinterface() + 0x3991)
        st = g.plugin_call(GFX, "c47gfx_focus_state") if plugin else 0
        g.lockstep(False, 1.0 / 30)                # free running, exactly 1/30 s game time per frame
        t0, c0, w0 = g.time(), cpu(g.hproc), time.time()
        time.sleep(secs)
        t1, c1, w1 = g.time(), cpu(g.hproc), time.time()
        frames = (t1 - t0) * 30; wall = w1 - w0
        return {"focus": focus, "state": st, "fps": frames / wall, "cpu": 100 * (c1 - c0) / wall, "gt": t1 - t0}
    finally:
        g.close()

def main():
    stock = "--stock" in sys.argv
    r = run(not stock, False)
    if r: print("background, %s: focus count %d, c47gfx state 0x%x; game time +%.2f s in 4 s -> %.1f frames/s, CPU %.0f %% of one core"
                % ("stock" if stock else "RunInBackground", r["focus"], r["state"], r["gt"], r["fps"], r["cpu"]))
    ok = bool(r) and r["focus"] == 0 and 12 <= r["fps"] <= 40     # Sleep(33) rounds up to the 15.6 ms timer: ~21 a second
    if "--cost" in sys.argv and not stock:
        u = run(True, True)
        if u: print("background, unthrottled (harness jump): %.1f frames/s, CPU %.0f %% of one core" % (u["fps"], u["cpu"]))
    os.environ.pop("RR_NO_FOCUS_PATCH", None)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
