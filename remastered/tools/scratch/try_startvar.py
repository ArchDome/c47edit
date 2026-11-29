"""Scratch: how many frames does a lockstep startup take, and does it vary under load? (4 at once)"""
import os, sys, struct, threading
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless

res = []
def one(k):
    g = headless.Game("C1_4", cmds=["god 1"], lock=True)
    try:
        res.append((k, round(g.time(), 4), g.scripts))
    finally:
        g.close()
for rnd in range(2):
    res.clear()
    ts = [threading.Thread(target=one, args=(k,)) for k in range(4)]
    for t in ts: t.start()
    for t in ts: t.join()
    print(sorted(res))
