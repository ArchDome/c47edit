"""Automated headless test: Q53 / playtest 041 "my screenshots aren't capturing any of the new HUD" - an F12 snapshot
(c47menu playtest.rs, [Menu] PlaytestDebug=1) is the picture the player sees, the mod's HUD included.

The grab used to run first thing in the SwapBuffers hook (overlay.rs ov_swap -> pt_swap), before the suspicion meter,
arrows, SA circle etc. were drawn. Now pt_grab runs after them (before pt_draw's "Snapshot N saved" toast).

C1_2 started the real way (test_checkpoint.to_mission, as test_hud_bars), c47menu with PlaytestDebug=1, Rating=1
RatingCircle=1, Suspicion=1 SuspicionMeter=1. The suspicion bar is forced to 60 % (c47menu_sus_preview) and its
rectangle read from c47menu_hud_bar_rects. Then:
  ON   window shot with the bar up            (test-results/snapshot_hud/screen_on.png)
  SNAP F12 (c47menu_pt_snap) -> <game>\\Feedback\\NNN_*.png, the bar still up (copied to snapshot.png)
  OFF  bar preview off, window shot           (screen_off.png: the same spot without the HUD)
Checks, all inside the suspicion bar's rectangle (mean |difference| per pixel, 0-255):
  1. the bar is visible on screen there: |ON - OFF| > 12
  2. the snapshot has it: |SNAP - ON| < 0.4 x |ON - OFF|, i.e. much closer to the picture with the bar than without
  3. the snapshot is the same scene (whole frame |SNAP - ON| < 25) and the same size as the window
Printed, not judged: the SA circle's spot the same way, and c47menu_pt_hud (the SnapshotHud switch).
`--stock`: no plugin -> FAIL.  MUTATE: SnapshotHud=0 (the old grab before the overlays) must go red.  exit 0 = pass
"""
import os, glob, shutil, struct, sys, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import numpy as np

MUTATE = [("ini", "c47menu", "Menu", "SnapshotHud", "0")]      # tests/mutate.py: the old order (grab before the HUD)
RUN_ALONE = True                                                # wall-clock grab timing, a real menu route
OUT = os.path.join(TOOLS, "test-results", "snapshot_hud")
PLUG = os.path.join(TOOLS, "test-results", "snapshot_hud_plugin")

def make_plugin():
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(tc.ASI, os.path.join(PLUG, "c47menu.asi"))
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    text = open(src, encoding="latin-1").read() if os.path.exists(src) else ""
    over = {"[Menu]": "PlaytestDebug=1\nRating=1\nRatingCircle=1\nSuspicion=1\nSuspicionMeter=1\nDifficulty=1\nDifficultyFromProfile=0\n"}
    for sect, keys in over.items():                  # first occurrence wins in GetPrivateProfile*: put ours first
        text = text.replace(sect + "\n", sect + "\n" + keys, 1) if sect + "\n" in text else text + "\n" + sect + "\n" + keys
    open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1").write(text)
    return os.path.join(PLUG, "c47menu.asi")

def read_png(path):
    """RGB array (h, w, 3) of a PNG the plugin wrote (stored deflate, truecolour, filter 0), CRCs checked; None if bad."""
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n": return None
    pos = 8; idat = b""; w = h = 0
    while pos < len(d):
        n = struct.unpack(">I", d[pos:pos + 4])[0]; t = d[pos + 4:pos + 8]; body = d[pos + 8:pos + 8 + n]
        if zlib.crc32(t + body) & 0xffffffff != struct.unpack(">I", d[pos + 8 + n:pos + 12 + n])[0]: return None
        if t == b"IHDR": w, h = struct.unpack(">II", body[:8])
        if t == b"IDAT": idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    if len(raw) != h * (1 + 3 * w): return None
    return np.frombuffer(raw, dtype=np.uint8).reshape(h, 1 + 3 * w)[:, 1:].reshape(h, w, 3)

def region_diff(a, b, box):
    x0, y0, x1, y1 = [int(round(v)) for v in box]
    x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, a.shape[1]), min(y1, a.shape[0])
    if x1 <= x0 or y1 <= y0: return -1.0
    return float(np.abs(a[y0:y1, x0:x1].astype(np.int32) - b[y0:y1, x0:x1].astype(np.int32)).mean())

def main():
    stock = "--stock" in sys.argv
    asi = make_plugin()
    os.makedirs(OUT, exist_ok=True)
    feed = os.path.join(headless.GAME, "Feedback")
    before = set(glob.glob(os.path.join(feed, "*.png")))
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[] if stock else [asi])
    call = (lambda name, *a: -1) if stock else (lambda name, *a: g.plugin_call(asi, name, a))
    res = {}
    try:
        if stock: raise SystemExit("stock run: no plugin - FAIL")
        tc.to_mission(g); tc.run(g, 3.0)
        tc.wait_limo(g)
        tc.run(g, 3.0)
        print("c47menu_pt_hud (SnapshotHud) = %d" % call("c47menu_pt_hud"))
        call("c47menu_sus_preview", 1); tc.run(g, 1.0)
        buf = g.remote.alloc(bytes(80)); call("c47menu_hud_bar_rects", buf)
        sus = list(struct.unpack("<4f", g.p.read(buf, 16)))
        on = np.asarray(g.shot(os.path.join(OUT, "screen_on.png")).convert("RGB"))
        call("c47menu_pt_snap"); tc.run(g, 1.0)
        new = sorted(set(glob.glob(os.path.join(feed, "*.png"))) - before, key=os.path.getmtime)
        snap = read_png(new[-1]) if new else None
        if new: shutil.copy2(new[-1], os.path.join(OUT, "snapshot.png"))
        call("c47menu_sus_preview", 0); tc.run(g, 1.0)
        off = np.asarray(g.shot(os.path.join(OUT, "screen_off.png")).convert("RGB"))
        ch, cw = on.shape[:2]
        print("window %dx%d; suspicion bar (%.0f, %.0f)-(%.0f, %.0f); snapshot %s %s" % (
            cw, ch, sus[0], sus[1], sus[2], sus[3], os.path.basename(new[-1]) if new else None,
            None if snap is None else "%dx%d" % (snap.shape[1], snap.shape[0])))
        res["snapshot PNG written and readable"] = snap is not None
        if snap is None: raise SystemExit("no snapshot")
        res["snapshot same size as the window"] = snap.shape == on.shape
        if snap.shape != on.shape: raise SystemExit("sizes differ")
        box = (sus[0] - 2, sus[1] - 2, sus[2] + 2, sus[3] + 2)
        hud = region_diff(on, off, box); got = region_diff(snap, on, box); miss = region_diff(snap, off, box)
        whole = float(np.abs(snap.astype(np.int32) - on.astype(np.int32)).mean())
        print("suspicion bar spot: |ON-OFF| %.1f, |SNAP-ON| %.1f, |SNAP-OFF| %.1f; whole frame |SNAP-ON| %.1f" % (hud, got, miss, whole))
        c = (ch / 14.0, ch - ch / 14.0, ch / 48.0)                         # rating.rs rt_circle (y down here)
        cb = (c[0] - c[2] - 2, c[1] - c[2] - 2, c[0] + c[2] + 2, c[1] + c[2] + 2)
        print("SA circle spot (info): |SNAP-ON| %.1f, |SNAP-OFF| %.1f" % (region_diff(snap, on, cb), region_diff(snap, off, cb)))
        res["the bar is visible on screen (|ON-OFF| > 12)"] = hud > 12
        res["the snapshot has the bar (|SNAP-ON| < 0.4 x |ON-OFF|)"] = 0 <= got < 0.4 * hud
        res["the snapshot is the same scene (whole |SNAP-ON| < 25)"] = whole < 25
    except SystemExit as e:
        print(e)
    finally:
        g.close()
    for k_, v in res.items(): print("%-56s %s" % (k_, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
