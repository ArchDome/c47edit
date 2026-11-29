"""Scratch: syscom+0xef0 around opening the console and pressing V (c47menu loaded)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
ASI = os.path.join(TOOLS, "..", "mod", "assets", "plugins", "c47menu.asi")
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"], plugins=[ASI])
try:
    g.advance(2)
    sc = g.syscom(); f = lambda: g.p.read(sc + 0xef0, 1)[0]
    print("closed", f())
    g.press("tilde"); print("after tilde press", f()); g.advance(0.3); print("0.3 s later", f())
    g.key_down("v"); print("V down posted", f()); g.step(1); print("1 frame", f()); g.step(4); g.key_up("v"); g.step(1)
    print("after V", f())
    g.press("tilde"); g.advance(0.3); print("closed again", f())
finally:
    g.close()
