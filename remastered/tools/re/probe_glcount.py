"""RE probe (needs a game slot): what does RenderOpenGL send to OpenGL per frame, and how are lit characters drawn?

python tools/re/probe_glcount.py [level]     default C1_HongKong/C1_2.zip (guards + 47 in view)
Runs the level lockstep with c47gfx and env C47GFX_GLCOUNT=1 (glcount.rs: counting wrappers on RenderOpenGL's GL imports), steps
60 frames and prints the last frame's counters: glDrawElements calls / indices / triangle vs quad calls, glBegin calls,
glVertexPointer / glColorPointer / glTexCoordPointer calls, whether the colour array is enabled, distinct textures and
glColor4ub values. Answers: is ALL 3D drawn by the one glDrawElements path (DrawGeom 0xfb76590)? Is there any glBegin in 3D? Do
characters pass per-object glColor4ub colours (lit characters = one colour per object) or a colour array?
Then `god 0` + `shot` with and without the characters in view could be compared (not done here).
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from gfx_common import GFX

NAMES = ["glDrawElements calls", "indices", "triangle calls", "quad calls", "other-mode calls", "glBegin calls", "glVertexPointer",
         "glColorPointer", "glTexCoordPointer", "colour array enabled", "colour array disabled", "glColor4ub calls", "glBindTexture calls",
         "distinct textures", "frames counted", "last colour size", "last colour stride", "last vertex stride", "enable 0x8075 (normal array)",
         "last glColor4ub rgba", "distinct glColor4ub", "max indices in one call"]

def main():
    level = sys.argv[1] if len(sys.argv) > 1 else "C1_HongKong/C1_2.zip"
    os.environ["C47GFX_GLCOUNT"] = "1"
    try: g = headless.Game(level, lock=True, cmds=["god 1"], plugins=[GFX], timeout=200)
    finally: os.environ.pop("C47GFX_GLCOUNT", None)
    try:
        g.step(60)
        for i, n in enumerate(NAMES):
            v = g.plugin_call(GFX, "c47gfx_glcount", (i,)); print("%2d %-30s %d%s" % (i, n, v, ("  (0x%08x)" % v) if i == 19 else ""))
    finally:
        g.close()

if __name__ == "__main__":
    main()
