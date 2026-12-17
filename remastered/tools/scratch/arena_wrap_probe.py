"""Probe (soak lane): does filling inject.Remote's scratch block break headless's lockstep frame hook?
`python scratch/arena_wrap_probe.py [--old]`: --old = the old allocator (wraps back to mem+0x1000).
Lockstep game, 300 KB of junk allocated in 1 KB pieces, 120 frames stepped, a game_thread_call; alive? Muted."""
import os, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re"))
import headless, inject

if "--old" in sys.argv:
    def old_alloc(self, data):
        if self.cur + len(data) > self.mem + 0x10000: self.cur = self.mem + 0x1000
        a = self.cur; self.p.write(a, data); self.cur += (len(data) + 15) & ~15; return a
    inject.Remote.alloc = old_alloc

g = headless.Game(None, lock=True, timeout=120, own_profile=True)
try:
    g.advance(3.0)
    print("arena %#x, gt_call slot %#x" % (g.remote.mem, g._gt_call))
    for i in range(300): g.remote.alloc(bytes([0xCC]) * 1024)      # int3 bytes: a stale call into them traps at once
    try:
        g.advance(4.0)
        ret = g.remote.alloc(bytes([0xC2, 0x04, 0x00]))              # ret 4: a harmless stdcall
        g.game_thread_call(ret, 0); g.advance(1.0)
    except Exception as e: print("stepping failed:", repr(e)[:160])
    print("RESULT", "ALIVE" if g.alive() else "DEAD")
finally:
    try: g.close()
    except Exception: pass
