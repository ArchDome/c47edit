"""Self-test for headless.py: background simulation, no focus stealing, parallel instances.
python headless_selftest.py
"""
import ctypes, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from headless import Game
u32 = ctypes.windll.user32

def diff(a, b):
    a = np.asarray(a, dtype=np.int16); b = np.asarray(b, dtype=np.int16)
    return float(np.abs(a - b).mean())

def main():
    fg0 = u32.GetForegroundWindow()
    t0 = time.time()
    games = [Game("C1_4"), Game("C1_2")]
    print("2 instances up in %.1f s, pids %s, scripts %s" % (time.time() - t0, [g.pid for g in games], [g.scripts for g in games]))
    stole = any(u32.GetForegroundWindow() == g.hwnd for g in games)
    print("foreground window unchanged:", u32.GetForegroundWindow() == fg0, "| a game window is foreground:", stole)
    for g in games:
        a = g.shot(None); time.sleep(3.0); b = g.shot(None)
        print("pid %d: frame change over 3 s = %.2f (0 = frozen)" % (g.pid, diff(a, b)))
    for g in games:
        g.cmd("god 1"); g.cmd("ip_timemultiplier 4")
    print("console commands sent")
    for g in games:
        a = g.shot(None); time.sleep(1.0); b = g.shot(None)
        print("pid %d after timemultiplier 4: frame change over 1 s = %.2f" % (g.pid, diff(a, b)))
    for g in games: g.close()
    print("closed; total %.1f s" % (time.time() - t0))

if __name__ == "__main__":
    main()
