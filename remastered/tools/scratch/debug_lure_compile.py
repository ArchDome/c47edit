"""Scratch: does the lure debug copy compile all of C1_2's scripts? (normal C1_2: 12)"""
import os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, shutil
cache = os.path.join(headless.RUNS, "cache")
newest = max(glob.glob(os.path.join(cache, "*.zip")), key=os.path.getmtime)
path, rel = headless.private_level("C1_HongKong"); shutil.copy2(newest, path)
try:
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1"])
    try:
        g.capture_log(); print("scripts compiled:", g.scripts)
        g.hold("forward", 2.0); g.advance(1)
        print("RRSND lines:", sum("RRSND" in l for l in g.take_log()))
    finally: g.close()
finally: os.remove(path)
