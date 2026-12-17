"""Probe (FIXES 020: "HUD zoom: right element (inventory) drifts inward when zoomed. Keep the edge margins fixed,
elements grow inwards"). C1_4 at 1280x720 with c47hud Scale=1, 1.5, then 2 (720/480 caps at 1.5, so 2 is also 1.5),
a shot each; prints the HUD's bright-pixel bounding boxes in the four screen corners. Shots in
test-results/hud_margin_<scale>.png. Read only: the plugin is a copy of mod/assets/plugins/c47hud.asi in a run dir."""
import os, shutil, sys, time, uuid
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
OUT = os.path.join(TOOLS, "test-results")
ASI = os.environ.get("C47HUD_ASI") or os.path.join(C47, "mod", "assets", "plugins", "c47hud.asi")

def corners(img):
    a = np.asarray(img.convert("RGB"), dtype=int); H, W = a.shape[:2]
    m = a.sum(axis=2) > 600                      # bright HUD text / frames
    out = {}
    for name, ys, xs in (("TL", slice(0, H // 3), slice(0, W // 3)), ("TR", slice(0, H // 3), slice(2 * W // 3, W)),
                         ("BL", slice(2 * H // 3, H), slice(0, W // 3)), ("BR", slice(2 * H // 3, H), slice(2 * W // 3, W))):
        yy, xx = np.nonzero(m[ys, xs])
        if len(xx) < 20: out[name] = None; continue
        x0, y0 = xs.start + xx.min(), ys.start + yy.min(); x1, y1 = xs.start + xx.max(), ys.start + yy.max()
        out[name] = "x %d..%d y %d..%d (margins L %d R %d T %d B %d)" % (x0, x1, y0, y1, x0, W - 1 - x1, y0, H - 1 - y1)
    return out

for scale in sys.argv[1:] or ("1", "1.5"):
    d = os.path.join(headless.RUNS, "plug_" + uuid.uuid4().hex[:6]); os.makedirs(d)
    shutil.copy2(ASI, os.path.join(d, "c47hud.asi"))
    open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=%s\n" % scale)
    try:
        g = headless.Game("C1_4", cmds=["god 1"], res="1280x720", plugins=[os.path.join(d, "c47hud.asi")], lock=True)
        try:
            g.advance(3)
            img = g.shot(os.path.join(OUT, "hud_margin_%s.png" % scale))
            print("scale", scale, img.size)
            for k, v in corners(img).items(): print("  ", k, v)
        finally:
            g.close()
    finally:
        shutil.rmtree(d, ignore_errors=True)
