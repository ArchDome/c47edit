"""Build a laptop with rr_laptop_hires using a chosen donor order (probe for the broken Loud Silverballer preview).
usage: python tools/scratch/hires_donor_variant.py <rel target laptop> <out.zip> <donor name first, e.g. C2_1> [...]
"""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_laptop_hires as R

FRESH = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
first = sys.argv[3:]
orig = glob.glob
def ordered(pat, *a, **k):
    out = sorted(orig(pat, *a, **k))
    key = lambda z: next((i for i, f in enumerate(first) if os.path.basename(z).startswith(f)), len(first))
    return sorted(out, key=key)
R.glob.glob = ordered
_sorted = sorted
R.sorted = lambda it, *a, **k: list(it) if isinstance(it, list) and it and isinstance(it[0], str) and it[0].endswith(".zip") else _sorted(it, *a, **k)
print(R.add_hires(os.path.join(FRESH, sys.argv[1]), sys.argv[2], FRESH))
