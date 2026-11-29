"""Scratch: switch levels inside one running game.
The engine's reload path (sysinterface+0x3bca = 1, 'reloadengine') shuts the engine down and starts it again with
the saved command line (@run.ini), so DefaultScene in the run ini decides the next level.
python scratch/try_startscene2.py [LEVEL_REL]"""
import os, sys, time, ctypes
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless, gsc
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "test-results")

def nscripts(g):
    try:
        c = g.p.u32(gsc.COMP); return g.p.u32(c + 0x5bd) if c else 0
    except OSError: return -1

def main():
    target = sys.argv[1] if len(sys.argv) > 1 else "C2_RotterdamHarbor\\C2_1.zip"
    g = headless.Game("C1_4", cmds=["god 1"])
    try:
        print("C1_4 scripts", nscripts(g)); g.capture_log(); g.take_log()
        lines = open(g.ini, encoding="latin-1").read().splitlines()
        lines = [l for l in lines if not l.lower().startswith("defaultscene")] + ["DefaultScene " + target]
        open(g.ini, "w", encoding="latin-1", newline="\r\n").write("\n".join(lines) + "\n")
        t = time.time()
        g.p.write(g.sysinterface() + 0x3bca, bytes([1]))           # reloadengine
        last = None; stable = 0
        import struct
        while time.time() - t < 3 and g.alive():                     # keep the log hookup through the restart
            g._si = None; g._sc = None
            try:
                g.capture_log()
            except Exception: pass
            time.sleep(0.005)
        while time.time() - t < 40 and g.alive():
            n = nscripts(g); stable = stable + 1 if n == last and n > 0 else 0; last = n
            if stable > 15 and time.time() - t > 4: break
            time.sleep(0.2)
        print("alive %s, scripts %s after %.1f s" % (g.alive(), last, time.time() - t))
        if not g.alive():
            code = ctypes.c_ulong(); ctypes.windll.kernel32.GetExitCodeProcess(int(g.hproc), ctypes.byref(code))
            print("exit code %#x" % code.value)
        else:
            g.shot(os.path.join(OUT, "startscene2.png"))
        time.sleep(0.3)
        for l in g.log[-25:]: print("  log:", l[:160])
    finally:
        if g.alive(): g.close()

if __name__ == "__main__":
    main()
