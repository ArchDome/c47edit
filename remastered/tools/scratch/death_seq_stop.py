"""Scratch (playtest 004: checkpoint load must skip the death screen): can the death sequence be cut short?
C1_2 real route, F5, F8 (c47menu kills 47 2.5 s later -> "DeathSequence" runs ~16 s -> briefing laptop). With
`stop`, 1 s after the kill the sequence manager [sysi+0x37b1] gets vfunc <slot>("DeathSequence") (0x48 = what the
LevelControl 0xfd05ae0 calls when the sequence has run; 0x44 = start, 0x24 = still running?). Prints the time from
F8 to the laptop push.
usage: python death_seq_stop.py [stop [slot=0x48]]"""
import os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_checkpoint as tc
ASI = tc.ASI
STOP = len(sys.argv) > 1 and sys.argv[1] == "stop"
SLOT = int(sys.argv[2], 0) if len(sys.argv) > 2 else 0x48
DEATHSEQ = 0x0fee5468

ck = os.path.join(headless.GAME, "c47_checkpoint.bin")
if os.path.exists(ck): os.remove(ck)
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=[ASI])
try:
    tc.to_mission(g)
    g.press("f5"); tc.run(g, 1.0); g.take_log()
    g.press("f8"); t0 = time.time(); stopped = False
    while time.time() - t0 < 60:
        tc.run(g, 0.2)
        if STOP and not stopped and time.time() - t0 > 3.5:
            sq = g.p.u32(g.sysinterface() + 0x37b1)
            rb = g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
            r = g.remote.call(g.p.u32(g.p.u32(sq) + SLOT), (DEATHSEQ + rb,), this=sq)
            print("  %.1f stop -> %#x" % (time.time() - t0, r)); stopped = True
        for l in g.take_log():
            if "cene" in l or "eath" in l: print("  %5.1f %s" % (time.time() - t0, l.rstrip()[-90:]))
        if not g.alive(): print("DIED"); break
        if g.plugin_call(ASI, "c47menu_rs") & 0x100: print("  %.1f power button seen" % (time.time() - t0)); break
finally:
    g.close()
    if os.path.exists(ck): os.remove(ck)
