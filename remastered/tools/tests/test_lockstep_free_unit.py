"""Unit test, no game (~2 s): after lockstep(False) the harness runs the game freely - press / advance / step no longer
hand out a few frames and freeze it again (headless.py lockstep, step, _free_frames; 12-26).

The fault: lockstep(False) set the stub's budget to 2^30 but left Game.lock True, so the next press() did step(5): the
budget became 5, then 0, and the game stood still again. test_laptop_space step 3 (the mission laptop, "in real time")
waited 90 s for game time that never came.

A fake process (memory = a dict, one thread playing the game's stub: each "frame" counts the budget down):
1. lockstep(False): Game.lock is False, the budget is the free one (2^30).
2. press("esc"): no step() call (a real key press), the budget is still free.
3. advance(1.0) at dt 1/30: returns once 30 frames have run; the budget never drops to a small number (not frozen).
4. step(5): returns after 5 frames, budget still free.
5. lockstep(True) again: Game.lock is True, budget 0, the call to the stub written back at the clock site.
exit 0 = all hold."""
import os, sys, struct, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

class FakeP:
    def __init__(self): self.m = {}; self.lk = threading.Lock()
    def read(self, a, n):
        with self.lk: return bytes(self.m.get(a + i, 0) for i in range(n))
    def write(self, a, data):
        with self.lk:
            for i, b in enumerate(data): self.m[a + i] = b
    def modules(self): return {"system.dll": 0x10000000}

class FakeRemote:
    def __init__(self, p): self.p = p; self.next = 0x20000000
    def alloc(self, data):
        a = self.next; self.next += 0x1000; self.p.write(a, data); return a

def main():
    G = headless.Game
    g = G.__new__(G)
    g.p = FakeP(); g.remote = FakeRemote(g.p); g.hwnd = 0
    g._vdt = g.remote.alloc(struct.pack("<d", 1.0 / 30)); g._budget = g.remote.alloc(struct.pack("<i", 0))
    g._waits = g.remote.alloc(struct.pack("<i", 0)); g._lock_stub = g.remote.alloc(b"\xc3")
    g.lock = True; g.alive = lambda: True
    site = g.p.modules()["system.dll"] + G.VCLOCK_AT
    g.p.write(site, b"\xE8" + struct.pack("<i", g._lock_stub - (site + 5)) + b"\x90" * 5)
    budget = lambda: struct.unpack("<i", g.p.read(g._budget, 4))[0]
    lows = []; stop = threading.Event()
    def game():                                   # the stub: a frame runs while the budget is not 0 and counts it down
        while not stop.is_set():
            b = budget()
            if b > 0:
                g.p.write(g._budget, struct.pack("<i", b - 1)); lows.append(b - 1)
            else:
                w = struct.unpack("<i", g.p.read(g._waits, 4))[0]
                g.p.write(g._waits, struct.pack("<i", w + 1))
            time.sleep(0.0005)
    keys = []; g.key_down = lambda n: keys.append(("down", n)); g.key_up = lambda n: keys.append(("up", n))
    th = threading.Thread(target=game, daemon=True); th.start()
    res = {}
    try:
        g.lockstep(False, 1.0 / 30)
        res["1. lockstep(False): lock False, budget free (%#x)" % budget()] = g.lock is False and budget() > 1 << 29
        real_step = g.step; steps = []
        g.step = lambda *a, **k: (steps.append(a), real_step(*a, **k))[1]
        g.press("esc")
        res["2. press: a real key press, no step() (%d steps), budget free" % len(steps)] = (
            not steps and keys == [("down", "esc"), ("up", "esc")] and budget() > 1 << 29)
        g.step = real_step
        lows.clear(); b0 = budget(); t0 = time.time(); g.advance(1.0); ran = b0 - budget()
        res["3. advance(1.0): >= 30 frames ran (%d, %.2f s), never frozen (lowest budget %#x)" % (ran, time.time() - t0, min(lows or [0]))] = (
            ran >= 30 and min(lows or [0]) > 1 << 29)
        b0 = budget(); g.step(5); ran = b0 - budget()
        res["4. step(5): >= 5 frames ran (%d), budget free" % ran] = ran >= 5 and budget() > 1 << 29
        stop.set(); th.join(1)
        g.lockstep(True, 1.0 / 30)
        call = g.p.read(site, 5)
        res["5. lockstep(True): lock True, budget 0, the stub call back at the clock site"] = (
            g.lock is True and budget() == 0 and call == b"\xE8" + struct.pack("<i", g._lock_stub - (site + 5)))
    finally:
        stop.set()
    for k, v in res.items(): print("  %-86s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(res) and all(res.values())
    print("PASS" if ok else "FAIL"); return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
