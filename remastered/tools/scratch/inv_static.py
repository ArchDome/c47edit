"""Scratch (static): where HitmanDlc fills the item menu - xrefs of "InventoryList" and of the item-related strings,
with the functions around them. python scratch/inv_static.py [string ...]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin
pe = Bin(os.path.join(headless.GAME, "HitmanDlc.dlc"))
for s in (sys.argv[1:] or ["InventoryList"]):
    a = pe.find_str(s + "\0")
    if a:
        xs = pe.xrefs(a)
        print("%r at %08x: %d xrefs" % (s, a, len(xs)))
        for x in xs[:8]:
            f = pe.func_start(x)
            print("   xref %08x in function %s" % (x, ("%08x" % f) if f else "?"))
