"""Scratch: a level at 1280x720 with and without the widescreen fix: screenshots to compare the aspect."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys
OUT = os.path.join(TOOLS, "test-results", "gfx_exp")
for wide in (False, True):
    g = headless.Game("C1_2", lock=True, res="1280x720", cmds=["god 1"], plugins=test_menu_keys.wide_plugins() if wide else [])
    try:
        g.advance(3); g.shot(os.path.join(OUT, "aspect_%s.png" % ("h1w" if wide else "own")))
        si = g.sysinterface(); print(wide, g.p.u32(si + 0x21), g.p.u32(si + 0x25))
    finally: g.close()
