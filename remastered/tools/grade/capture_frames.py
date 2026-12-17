r"""Capture ungraded in-game frames for the colour-grade review (tools/grade/review/).

    python tools/grade/capture_frames.py [--out DIR] [--levels C1_2,C4_1] [--shots N]
Anything else on the command line is refused (prints this text, does nothing).

One muted lockstep headless game per level, one at a time (headless.Game: no sound, cursor calls stubbed), 1280x720
with the widescreen fix like the owner's setup (C47_WIDE=1), c47gfx loaded with every effect off (C47GFX_POST=0),
"god 1" + "invisible 1". For the spawn view and up to N characters (spread by distance from 47), 47 is placed ~3.2 m
behind the character along his own facing (hero vfunc 0x5a0, as walklib.place), a second later the frame is shot:
  <out>/cands/<level>_<k>_raw.png     the frame as the game draws it (grade off)
  <out>/cands/<level>_<k>_black.png   the same frame graded with an all-black LUT: what is left is the HUD / text drawn
                                      after the pass (grade_lib.hud_mask), so previews leave the HUD alone.
  <out>/cands/<level>.json            where each shot was taken.
Default out: J:\GameDev\C47\source-art\grades (outside git: game frames stay local).
"""
import json, math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)

LEVELS = {"C1_2": "C1_HongKong/C1_2.zip", "C1_3": "C1_HongKong/C1_3.zip", "C1_4": "C1_HongKong/C1_4.zip",
          "C2_1": "C2_RotterdamHarbor/C2_1.zip", "C2_2": "C2_RotterdamHarbor/C2_2.zip",
          "C3_1": "C3_BudapestHotel/C3_1.zip",
          "C4_1": "C4_ColombianRainForest/C4_1.zip", "C4_2": "C4_ColombianRainForest/C4_2.zip",
          "C4_3": "C4_ColombianRainForest/C4_3.zip",
          "C5_1": "C5_Sanitarium/C5_1.zip", "C5_2": "C5_Sanitarium/C5_2.zip"}
DEFAULT = ["C1_2", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_3", "C5_1", "C5_2"]

def set_lut(g, gfx, k, path):
    a = g.remote.alloc(path.encode("mbcs") + b"\0") if path else 0
    return g.plugin_call(gfx, "c47gfx_post_lut", (k, a))

def place(g, pos):
    """47 at pos keeping his facing (hero vfunc 0x5a0(&matrix, &pos), as walklib.place)."""
    h = g.hero()
    m = g.remote.alloc(g.p.read(h + 0x8c4, 36) + bytes(16)); q = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (m, q), this=h)

def capture(name, out, nshots, black_lut):
    import headless
    from gfx_common import GFX
    os.environ["C47GFX_POST"] = "0"; os.environ["C47_WIDE"] = "1"
    try: g = headless.Game(LEVELS[name], lock=True, cmds=["god 1", "invisible 1"], plugins=[GFX], timeout=240)
    finally: os.environ.pop("C47GFX_POST", None)     # C47_WIDE stays: shot() crops to the render size with it
    rows = []
    try:
        g.step(60)
        set_lut(g, GFX, 6, black_lut)
        for _ in range(40):                          # an intro cutscene (C3_1 limo, C4_1 ~30 s): until 47 walks
            g._hero = 0
            try: p0 = np.array(g.hero_pos()); g.hold("forward", 0.6); g.step(5); p1 = np.array(g.hero_pos())
            except Exception: p0 = p1 = np.zeros(3)
            if np.linalg.norm((p1 - p0)[[0, 2]]) > 5: break
            g.advance(2.0)
        fwd = (p1 - p0)[[0, 2]]; fwd = fwd / (np.linalg.norm(fwd) or 1.0)
        print("%s: 47 at %s, forward %s" % (name, p0.round(), fwd.round(2)), flush=True)
        chars = []
        for t in g.characters():
            try: chars.append(np.array(g.char_pos(t)))
            except OSError: pass
        chars.sort(key=lambda c: np.linalg.norm((c - p1)[[0, 2]]))
        if len(chars) > nshots: chars = [chars[int(i)] for i in np.linspace(0, len(chars) - 1, nshots)]
        targets = [None] + chars
        for k, c in enumerate(targets):
            if c is not None:
                pos = [c[0] - fwd[0] * 260, c[1] + 5, c[2] - fwd[1] * 260]
                try: place(g, pos)
                except Exception as e: print("  place failed: %s" % e); continue
                g.step(30)
            base = os.path.join(out, "%s_%d" % (name, k))
            g.plugin_call(GFX, "c47gfx_post_set", (0,)); g.shot(base + "_raw.png")
            g.plugin_call(GFX, "c47gfx_post_set", (1,)); g.shot(base + "_black.png")
            g.plugin_call(GFX, "c47gfx_post_set", (0,))
            rows.append({"k": k, "char": None if c is None else [float(x) for x in c], "hero": [float(x) for x in g.hero_pos()]})
            print("  shot %d" % k, flush=True)
    finally:
        g.close(); os.environ.pop("C47_WIDE", None)
    json.dump({"level": LEVELS[name], "fwd": fwd.tolist(), "shots": rows}, open(os.path.join(out, name + ".json"), "w"), indent=1)

def main():
    a = sys.argv[1:]; out = r"J:\GameDev\C47\source-art\grades"; levels = DEFAULT; n = 5
    i = 0
    while i < len(a):
        if a[i] == "--out" and i + 1 < len(a): out = a[i + 1]; i += 2
        elif a[i] == "--levels" and i + 1 < len(a) and all(x in LEVELS for x in a[i + 1].split(",")): levels = a[i + 1].split(","); i += 2
        elif a[i] == "--shots" and i + 1 < len(a) and a[i + 1].isdigit(): n = int(a[i + 1]); i += 2
        else: print(__doc__); return 2
    import grade_lib
    cands = os.path.join(out, "cands"); os.makedirs(cands, exist_ok=True)
    black = os.path.join(out, "black_lut.bmp")
    grade_lib.write_bmp(black, np.zeros((grade_lib.N, grade_lib.N * grade_lib.N, 3), np.uint8))
    for name in levels:
        try: capture(name, cands, n, black)
        except Exception as e: print("%s FAILED: %r" % (name, e), flush=True)

if __name__ == "__main__":
    sys.exit(main() or 0)
