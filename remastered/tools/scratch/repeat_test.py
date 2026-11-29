"""Scratch: run one test N times, P at a time; count PASS / FAIL / crash lines."""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
test, n, par = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
def run(i):
    r = subprocess.run([sys.executable, test], capture_output=True, text=True, timeout=600)
    tail = (r.stdout + r.stderr).strip().splitlines()[-3:]
    return i, r.returncode, " | ".join(tail)[:200]
with ThreadPoolExecutor(par) as ex:
    for i, rc, t in ex.map(run, range(n)): print(i, rc, t, flush=True)
