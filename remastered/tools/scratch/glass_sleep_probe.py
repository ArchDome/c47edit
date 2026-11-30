"""Probe: who puts the skylight's glass pieces to sleep (writes body+0xe0)? C1_4 glass test level, 165 fps lockstep.
usage: glass_sleep_probe.py [--stock] [--fps N]   (hardware write watch on the first new piece's awake byte)"""
import os, sys, threading
os.environ["C47_CRASHLOG"] = "0"                 # one debugger per process: the watch needs it
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T); sys.path.insert(0, os.path.join(T, "tests"))
import headless, watch, test_glass_gravity as G

def main():
    stock = "--stock" in sys.argv
    fps = float(sys.argv[sys.argv.index("--fps") + 1]) if "--fps" in sys.argv else 165.0
    path, rel = headless.cached_level("C1_HongKong", G.build, key=("glass_gravity", G.state_text(), "hero in Restaurant1"),
        depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")])
    g = headless.Game(rel.replace("\\", "/"), lock=True, deterministic=1.0 / fps, cmds=["god 1", "invisible 1"],
                      plugins=[] if stock else [G.ASI])
    try:
        g.capture_log(); dlc = g.p.modules()["hitmandlc.dlc"]
        g.advance(1.0)
        if not stock: print("c47menu state %#x" % (g.plugin_call(G.ASI, "c47menu_state") & 0xffffffff))
        old = set(G.find_bodies(g, dlc)); fire = None; t = 0.0
        while t < 40:
            g.advance(0.1); t += 0.1
            if fire is None and any("RRGLASS fire" in l for l in g.take_log()): fire = t
            if fire is not None:
                new = [b for b in G.find_bodies(g, dlc) if b not in old]
                if new: break
        b = new[0]; print("piece %08x awake %d counter %d a4 %.1f a8 %.1f" % (b, g.p.read(b + 0xe0, 1)[0], g.p.u32(b + 0xa0),
              *__import__("struct").unpack("<2f", g.p.read(b + 0xa4, 8))))
        res = {}
        th = threading.Thread(target=lambda: res.update(watch.watch(g.pid, b + 0xe0, 1, "w", secs=15.0)))
        th.start(); __import__("time").sleep(1.0)
        for i in range(30):
            g.advance(0.1)
            if i % 5 == 0:
                print("  +%.1f s awake %d counter %d a4 %.1f a8 %.1f" % ((i + 1) * 0.1, g.p.read(b + 0xe0, 1)[0], g.p.u32(b + 0xa0),
                      *__import__("struct").unpack("<2f", g.p.read(b + 0xa4, 8))))
        th.join()
        for eip, n in sorted(res.items(), key=lambda kv: -kv[1]):
            e = eip if isinstance(eip, int) else eip[0]
            print("  write at HitmanDlc %08x x%d" % (e - dlc + 0x0fcc0000, n) if dlc <= e < dlc + 0x300000 else "  write at %08x x%d" % (e, n))
    finally:
        g.close()
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
