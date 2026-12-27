"""Automated headless test: on-screen messages (c47menu Messages; OpenGL renderer, part of quick_items' plugin).

C1_2 with c47menu. The plugin draws its own text in the SwapBuffers hook (RenderOpenGL's import): a band across the
upper middle of the screen changes far more than the rest of the picture when a message appears, and no more than the rest once it is gone:
  1. a message shown through c47menu_toast(7) ("Checkpoint saved", wall-clock 1.5 s)
  2. holding the middle mouse button ("Fast forward x4"; FastForwardKey, middle mouse since 12-23 - Left Alt is Jump) -
     gone after the button-up
  3. V (camera view): since playtest 015 it shows NO message (counted as frames drawn, since the camera moves too)
`--wide`: with the widescreen fix at 1280x720. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # screenshot diffs: under the full parallel suite captures come back stale / mixed
MUTATE = [("ini", "c47menu", "Menu", "Messages", "0")]   # lib.rs:631/747: no overlay install
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
def mmb(down):                                       # middle mouse (fast forward): WM_MBUTTONDOWN / WM_MBUTTONUP
    return (0x0207 if down else 0x0208, 0x10 if down else 0, 0)

def band(im):
    """The message band (rows 10-24 % from the top, middle half) and the rest of the picture, as int arrays."""
    a = np.asarray(im.convert("RGB")).astype(int); h, w = a.shape[:2]
    m = np.zeros((h, w), bool); m[int(h * 0.10):int(h * 0.24), w // 4: 3 * w // 4] = True
    return a, m

def diff(x, y):
    if y.size != x.size: y = y.resize(x.size)        # under the parallel suite a capture can come back 800x600 vs 640x480
    (a, m), (b, _) = band(x), band(y)
    d = np.abs(a - b).sum(axis=2) > 60
    return int(d[m].sum()), int(d[~m].sum())

def main():
    stock = "--stock" in sys.argv
    wide = "--wide" in sys.argv or os.environ.get("C47_WIDE") == "1"
    plugins = [] if stock else [ASI]
    extra = {}
    if wide:
        import test_menu_keys as T
        plugins = T.wide_plugins() + plugins; extra = {"res": "1280x720"}
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins, **extra)
    ok = False
    try:
        g.advance(2); g.press("esc"); g.advance(2)
        # compare shots only a few frames apart (people walk, time passes): appearing = the band changes much more
        # than the rest of the picture; gone = two shots a couple of frames apart agree in the band
        p0 = g.shot(); headless.u32.PostMessageW(g.hwnd, *mmb(True)); g.step(4); ff = g.shot()
        headless.u32.PostMessageW(g.hwnd, *mmb(False)); g.step(4); a0 = g.shot(); g.step(2); a1 = g.shot()
        # the toast: up to 3 tries - right after fast forward, or with people / a car passing, the rest of the picture
        # can change as much as the band in those 3 frames (merged main 2026-12-02: 1970 vs 4148); the clearest counts
        best = None
        for _ in range(3):
            p1 = g.shot()
            if not stock: g.plugin_call(ASI, "c47menu_toast", (7,))
            g.step(3); toast = g.shot()
            time.sleep(1.7); g.step(3); c0 = g.shot(); g.step(2); c1 = g.shot()
            d = diff(p1, toast)
            if best is None or d[0] - d[1] / 13.3 > best[0][0] - best[0][1] / 13.3: best = (d, diff(c0, c1))
            if d[0] > 150 and d[0] / 0.07 > 10 * d[1] / 0.93: break
        r = {"fast forward": diff(p0, ff), "released": diff(ff, a0), "after release": diff(a0, a1),
             "toast": best[0], "toast gone": best[1]}
        for k, v in r.items(): print("%-13s text-band px %5d, elsewhere %5d" % (k, v[0], v[1]))
        dens = lambda v: (v[0] / 0.07, v[1] / 0.93)        # changed px per share of the picture
        # (the release frame comes after 4 frames at x4: the whole picture moved, so the band only has to stand out 2x)
        shown = all(r[k][0] > 150 and dens(r[k])[0] > 10 * dens(r[k])[1] for k in ("fast forward", "toast")) \
            and r["released"][0] > 150 and dens(r["released"])[0] > 2 * dens(r["released"])[1]
        gone = all(r[k][0] < 40 or dens(r[k])[0] < 3 * dens(r[k])[1] for k in ("after release", "toast gone"))
        print("shown (band changes >10x the rest) %s, gone again (band changes like the rest) %s" % (shown, gone))
        # 3. V names the view it picked: the camera moves too, so count the overlay's drawn frames instead
        n0 = g.plugin_call(ASI, "c47menu_toast", (0,)) if not stock else 0
        g.step(5)
        for _ in range(3): g.press("v"); g.step(4)
        vshot = g.shot()
        n1 = g.plugin_call(ASI, "c47menu_toast", (0,)) if not stock else 0
        # owner, playtest 015: the camera keys no longer show a status text (test_camera_no_status_text), so V draws none
        print("V x3: message frames drawn %d (expected 0 since playtest 015)" % (n1 - n0))
        ok = shown and gone and n1 - n0 == 0
        vshot.save(os.path.join(TOOLS, "test-results", "messages_view%s.png" % ("_wide" if wide else "")))
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        ff.save(os.path.join(TOOLS, "test-results", "messages_ff%s.png" % ("_wide" if wide else "")))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
