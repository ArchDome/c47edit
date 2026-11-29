"""Scratch: screenshot while paused in lockstep - hang, crash or fine?"""
import os, sys, time, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless
g = headless.Game("C1_4", cmds=["god 1"], lock=True)
try:
    g.step(30); print("stepped, alive", g.alive())
    res = {}
    t = threading.Thread(target=lambda: res.setdefault("img", g.shot()), daemon=True); t.start(); t.join(10)
    print("shot returned:", "img" in res, "alive", g.alive())
    g.step(30); print("stepped again, alive", g.alive())
finally:
    g.close()
