"""Cost of npc_collide in a frame, C1_4 with its 110 characters, real time: c47menu's own frame timer (c47menu_perf) with [Npc] Collide=1
and 0 in turn, and the time inside the plugin's work (c47menu_npc[5] / [14] cycles)."""
import os, shutil, struct, sys, time, winreg
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
import headless, test_hunt_ai as T
MHZ = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"), "~MHz")[0]
def one(on):
    path, rel = headless.private_level("C1_HongKong"); shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    D = os.path.join(T0, "test-results", "npc_cost_%d" % os.getpid()); os.makedirs(D, exist_ok=True); asi = os.path.join(D, "c47menu.asi"); shutil.copy2(T.ASI, asi)
    open(os.path.join(D, "c47menu.ini"), "w").write("[Npc]\nCollide=%d\n" % on); g = None
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=False, cmds=["god 1", "invisible 1"], plugins=[asi])
        time.sleep(4); g.press("esc"); time.sleep(3)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]; h = next(v for n, v in g.plugin_handles.items() if "c47menu" in n)
        ex = lambda n: g.remote.call(k, (h, g.remote.alloc(n + b"\0"))); perf, nd, buf = ex(b"c47menu_perf"), ex(b"c47menu_npc"), g.remote.alloc(bytes(72))
        g.remote.call(perf, (2, buf)); time.sleep(1); rows = []; n0 = struct.unpack("<16i", g.p.read(nd, 64))
        for _ in range(16): time.sleep(1.0); g.remote.call(perf, (0, buf)); rows.append(struct.unpack("<4f", g.p.read(buf, 16)))
        n1 = struct.unpack("<16i", g.p.read(nd, 64)); med = lambda i: sorted(r[i] for r in rows)[8]
        print("Collide=%d: frame timer, medians of 16 s: %.1f fps, %.3f ms a frame, 1 %% low %.1f, worst frame %.2f ms" % (on, med(0), med(1), med(2), med(3)), flush=True)
        if on: print("   inside the plugin: %.3f ms a frame on average since the start, %.3f ms the most (%d MHz), %d characters, %d box groups checked a frame"
                     % (n1[5] / MHZ / 1000, n1[14] / MHZ, MHZ, n1[7], (n1[0] - n0[0]) / max(1, n1[6] - n0[6])), flush=True)
    finally:
        if g: g.close()
        if os.path.exists(path): os.remove(path)
        shutil.rmtree(D, ignore_errors=True)
for on in (1, 0, 1, 0): one(on)
print("DONE")
