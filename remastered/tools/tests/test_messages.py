"""Automated headless test: on-screen messages (c47menu Messages; OpenGL renderer, part of quick_items' plugin).

C1_2 with c47menu. The plugin draws its own text in the SwapBuffers hook (RenderOpenGL's import): a band across the
upper middle of the screen changes far more than the rest of the picture when a message appears, and no more than the rest once it is gone:
  1. a quick key with nothing of its kind ("Nothing of that kind"; shown through c47menu_toast(1), wall-clock 1.5 s)
  2. holding T ("Fast forward x4") - gone again after the key-up
  3. V (camera view names; counted as frames drawn, since the camera moves too)
`--wide`: with the widescreen fix at 1280x720. `--stock`: without the plugin (expected to FAIL).
"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # screenshot diffs: under the full parallel suite captures come back stale / mixed
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS["t"] = (0x54, 0x14)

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
        p0 = g.shot(); g.key_down("t"); g.step(4); ff = g.shot()
        g.key_up("t"); g.step(4); a0 = g.shot(); g.step(2); a1 = g.shot()
        p1 = g.shot()
        if not stock: g.plugin_call(ASI, "c47menu_toast", (1,))
        g.step(3); toast = g.shot()
        time.sleep(1.7); g.step(3); c0 = g.shot(); g.step(2); c1 = g.shot()
        r = {"fast forward": diff(p0, ff), "T released": diff(ff, a0), "after T up": diff(a0, a1),
             "toast": diff(p1, toast), "toast gone": diff(c0, c1)}
        for k, v in r.items(): print("%-13s text-band px %5d, elsewhere %5d" % (k, v[0], v[1]))
        dens = lambda v: (v[0] / 0.07, v[1] / 0.93)        # changed px per share of the picture
        shown = all(r[k][0] > 150 and dens(r[k])[0] > 10 * dens(r[k])[1] for k in ("fast forward", "T released", "toast"))
        gone = all(r[k][0] < 40 or dens(r[k])[0] < 3 * dens(r[k])[1] for k in ("after T up", "toast gone"))
        print("shown (band changes >10x the rest) %s, gone again (band changes like the rest) %s" % (shown, gone))
        # 3. V names the view it picked: the camera moves too, so count the overlay's drawn frames instead
        n0 = g.plugin_call(ASI, "c47menu_toast", (0,)) if not stock else 0
        g.step(5)
        for _ in range(3): g.press("v"); g.step(4)
        vshot = g.shot()
        n1 = g.plugin_call(ASI, "c47menu_toast", (0,)) if not stock else 0
        print("V x3: message frames drawn %d" % (n1 - n0))
        ok = shown and gone and n1 - n0 >= 6
        vshot.save(os.path.join(TOOLS, "test-results", "messages_view%s.png" % ("_wide" if wide else "")))
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
        ff.save(os.path.join(TOOLS, "test-results", "messages_ff%s.png" % ("_wide" if wide else "")))
    finally:
        g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
