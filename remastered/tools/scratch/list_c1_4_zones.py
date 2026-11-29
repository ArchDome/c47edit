"""Scratch: C1_4 NoGo / restaurant boxes (the guard leader's rNoGoList children) and 47's start, world positions."""
import os, sys, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import c47spk as S, testcopy
lv = S.Level(os.path.join(TOOLS, "..", "build", "release", "C1_HongKong", "C1_4.zip"))
W = testcopy.world_positions(lv)
for o in lv.objects:
    n = o.name.lower()
    if (("nogo" in n or "restaurant" in n or n == "hero") and "enemypose" not in "/".join(o.path).lower()
            and "cutscene" not in "/".join(o.path).lower()):
        print("%5d %-12s %-40s %-40s %s" % (o.id, o.classname, o.name, "/".join(o.path[-2:]), np.round(W[o.id][3, :3]) if o.id in W else "-"))
