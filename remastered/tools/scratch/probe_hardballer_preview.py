"""Probe: render the laptop (i) previews of one laptop zip (playtest 003: Loud Silverballer texture broken).
usage: python tools/scratch/probe_hardballer_preview.py <rel laptop zip> [stock|<path to a zip to test>]
Screenshots land in tools/test-results/laptop_previews/ (prefix = laptop name).
"""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, TOOLS)
import headless, test_laptop_previews as T

rel = sys.argv[1]; src = sys.argv[2] if len(sys.argv) > 2 else "stock"   # "test" = the test install as it is
os.makedirs(T.OUT, exist_ok=True)
if src in ("stock", "test"):
    rows, page = T.check(rel, src == "stock")
else:
    real = os.path.join(headless.GAME, rel); keep = real + ".probe_keep"
    shutil.copy2(real, keep)
    try:
        shutil.copy2(src, real); rows, page = T.check(rel, False)
    finally:
        shutil.move(keep, real)
for r in rows: print(r)
