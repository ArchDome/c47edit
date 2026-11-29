"""Scratch: run test_shop_buy alongside a given set of other jobs; print its result."""
import subprocess, sys, os
from concurrent.futures import ThreadPoolExecutor
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
others = [a for a in sys.argv[1:]]
jobs = [[os.environ.get("RR_TARGET", "tests/test_shop_buy.py")]] + [a.split(" ") for a in others]
def run(cmd): r = subprocess.run([sys.executable] + cmd, cwd=TOOLS, capture_output=True, text=True); return cmd, (r.stdout + r.stderr).strip().splitlines()[-1:]
with ThreadPoolExecutor(len(jobs)) as ex: res = list(ex.map(run, jobs))
print(res[0][1])
