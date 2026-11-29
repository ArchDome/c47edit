"""Scratch: which of 47's cached animation slots are READ while he stands still vs sneaks still? (hardware read
watch on hero + slot offset, a few slots per run since there is one watch at a time)."""
import os, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
SLOTS = {"Std_Pose": 0xae1, "Stand_Rel*": 0xe15, "Stand_Rel*Sta*": 0xeb9, "Sneak_Ambient": 0x1001, "Drag_Ambient": 0xf5d,
         "Stand_Do_Nothing_R*": 0xd71}
g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1"])
try:
    g.advance(2)
    hero = g.hero()
    for phase in ("stand", "sneak_still"):
        if phase == "sneak_still": g.key_down("sneak"); g.advance(1.0)
        for name, off in SLOTS.items():
            res = {}
            t = threading.Thread(target=lambda: res.update(watch.watch(g.pid, hero + off, size=4, kind="r", secs=1.0)))
            t.start(); time.sleep(0.3); g.advance(1.0); t.join()
            print("%-12s %-20s reads %d" % (phase, name, sum(res.values())))
    g.key_up("sneak")
finally:
    g.close()
