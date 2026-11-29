"""Scratch: run tests/test_menu_click.py N times while `smoke.py --jobs J` loads the machine; print pass count."""
import subprocess, sys, os, time
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
n = int(sys.argv[1]); jobs = sys.argv[2]
load = subprocess.Popen([sys.executable, "re/smoke.py", "all", "--secs", "60", "--lock", "--jobs", jobs, "--cmd", "god 1"],
                        cwd=TOOLS, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(4)
ok = 0
for i in range(n):
    r = subprocess.run([sys.executable, "tests/test_menu_click.py"], cwd=TOOLS, capture_output=True, text=True)
    ok += r.returncode == 0
load.wait()
print("RR_MENU_WALL=%s jobs=%s: %d/%d passed" % (os.environ.get("RR_MENU_WALL", "0"), jobs, ok, n))
