"""Build one laptop with rr_laptop_hires under switched options (isolating a crash / render difference).
usage: python tools/scratch/hires_variants.py <rel laptop> <out.zip> reuse=0|1 greedy=0|1
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_laptop_hires as R
FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
opt = dict(a.split("=") for a in sys.argv[3:])
if opt.get("reuse") == "0":
    orig = R.transplant
    R.transplant = lambda *a, **k: orig(*a, **{**k, "reuse_identical": False})
if opt.get("greedy") == "0":
    class NoSortList(list):
        def sort(self, *a, **k): pass
    import builtins
    _orig_list_append = None
    src = open(R.__file__, encoding="utf-8").read()
    src = src.replace("    donors.sort(key=lambda d: (-len(paths & set(d[3])), d[0]))", "    pass")
    exec(compile(src, R.__file__, "exec"), R.__dict__)
    if opt.get("reuse") == "0":
        orig2 = R.transplant
        R.transplant = lambda *a, **k: orig2(*a, **{**k, "reuse_identical": False})
print(R.add_hires(os.path.join(FRESH, sys.argv[1]), sys.argv[2], FRESH, log=lambda m: None))
