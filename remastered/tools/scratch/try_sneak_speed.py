"""Scratch: does the posted sneak key work headless? Walk 1 s normally vs with sneak held: distance."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    p0 = np.array(g.hero_pos()); g.hold("forward", 1.0); g.advance(0.5); p1 = np.array(g.hero_pos())
    g.key_down("sneak"); g.advance(0.5)
    g.hold("forward", 1.0); g.advance(0.5); p2 = np.array(g.hero_pos()); g.key_up("sneak")
    print("walk %.0f cm, sneak-walk %.0f cm" % (np.linalg.norm(p1 - p0), np.linalg.norm(p2 - p1)))
finally:
    g.close()
