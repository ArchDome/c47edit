"""Ragdoll experiment: the upward-push case at (fps, scale) for several c47turn [Physics] RagdollMinStepUs values
(the ini next to the test plugin). python tools/scratch/mv_rd_minstep.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "re"))
os.environ["SAMPLE"] = "0.25"
import test_ragdoll_slowmo as T
ini = os.path.join(T.PL, "c47turn.ini")
try:
    for us in [int(x) for x in os.environ.get("US", "8333,25000").split(",")]:
        open(ini, "w").write("[Physics]\nRagdollMinStepUs=%d\n" % us)
        for fps, sc in ((165, 0.1), (300, 1.0)):
            t, s, b = T.run(False, fps, sc, 3.0)
            print(us, fps, sc, "peak %.0f" % max(x[1] for x in t), " ".join("%.2f:%.0f%s" % (x, y, "z" if z else "") for x, y, z in t))
finally:
    os.remove(ini)
