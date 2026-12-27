"""Holds the ship lock until the file QUIET_DONE appears or 45 minutes pass; prints when no test game runs any more."""
import sys, time, os, datetime, subprocess
sys.path.insert(0, "J:/GameDev/C47/tools")
import shiplock
L = "J:/GameDev/C47/tools/test-results/ship.lock"; D = "J:/GameDev/C47/tools/scratch/QUIET_DONE"
def say(*x): print(datetime.datetime.now().strftime("%H:%M:%S"), *x, flush=True)
if os.path.exists(D): os.remove(D)
for _ in range(30):
    if shiplock.acquire(L): break
    time.sleep(2)
else: say("lock held by", shiplock.live_pid(L)); sys.exit(1)
say("lock held"); t = time.time()
try:
    while time.time() - t < 45 * 60 and not os.path.exists(D): time.sleep(3)
finally: shiplock.release(L); say("lock let go")
