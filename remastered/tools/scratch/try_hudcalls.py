"""Scratch: when are the HUD layout methods called during play? (weapon box 0xfd163b0, 0xfd16510, 0xfd142b0)"""
import os, sys, time, threading, collections
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, watch
g = headless.Game("C1_4", cmds=["god 1", "invisible 1", "giveall"])
try:
    dlc = g.p.modules()["hitmandlc.dlc"]
    for name, f in (("weaponbox 0x19c", 0xfd163b0), ("slot 0x1e4", 0xfd16510), ("0xfd142b0", 0xfd142b0)):
        def act():
            time.sleep(0.3); g.press("holster"); time.sleep(0.5); g.press("pagedown"); time.sleep(0.3); g.press("esc")
        t = threading.Thread(target=act); t.start()
        calls = watch.trace_calls(g.pid, dlc + (f - 0xfcc0000), nargs=1, secs=2.0)
        t.join()
        c = collections.Counter((hex(r - dlc + 0xfcc0000), hex(ecx)) for r, a, ecx in calls)
        print(name, len(calls), "calls:", c.most_common(5))
finally:
    g.close()
