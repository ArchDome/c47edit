"""RE probe (needs a game slot): which of the renderer's 79 polygon rasterisers draw what? (tasks/notes/re-lighting.md, plan P0)

python tools/re/probe_rast.py [level]     default C1_HongKong/C1_1.zip
Runs the level lockstep with c47gfx and env C47GFX_RASTPROBE=1 (rast.rs: counting wrappers in the rasteriser lookup array), steps 120
frames and prints, per key (the face-flag byte: 0x20 textured, 0x80 lightmapped, 0x100 per-vertex colour ...): polygons, vertices,
and for the colour keys the min / mean / max vertex colour (0..1), for the flat keys 0x6 / 0x800 the alpha min / mean / max (0..255).
Also the status bits (1 table matches, 2 device seen, 4 lookup array verified, 8 wrappers in): 15 = working.
Answers: which keys carry the characters (colour keys without lightmap bits), whether the world is 0xa0 / lightmapped, which flat key draws
the shadows (a key with few polygons and a mid alpha), and the range of the CPU vertex colours.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from gfx_common import GFX

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_1.zip"
    os.environ["C47GFX_RASTPROBE"] = "1"
    try: g = headless.Game(level, lock=True, cmds=["god 1"], plugins=[GFX], timeout=240)
    finally: os.environ.pop("C47GFX_RASTPROBE", None)
    try:
        g.step(120)
        call = lambda i: g.plugin_call(GFX, "c47gfx_rast", (i,))
        print("status bits %d (15 = working), lookup array 0x%08x, re-installs %d" % (call(904), call(900), call(901)))
        rows = []
        for k in range(79):
            n = call(k)
            if n: rows.append((n, call(500 + k), call(100 + k), call(200 + k), call(400 + k), call(300 + k)))
        print("%8s %8s %10s   %s" % ("key", "polygons", "vertices", "min / mean / max (colour x1000; flat keys: alpha x1000)"))
        for n, key, v, lo, mean, hi in sorted(rows, reverse=True):
            print("0x%06x %8d %10d   %d / %d / %d" % (key, n, v, lo, mean, hi))
    finally:
        g.close()

if __name__ == "__main__":
    main()
