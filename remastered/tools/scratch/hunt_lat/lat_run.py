"""Job 7 measurement: one hunt per direction, every guard sampled each 0.1 s (speed, animation, script state) next to the RRDBG lines.
python lat_run.py [dirs, e.g. 0,90] [script folder with rr_hunt_ai.py: default tools; before 12-24: git show 23094458:tools/rr_hunt_ai.py]  (LAT_FPS, default 60)"""
import importlib.util, math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
DIRS = tuple(int(v) for v in sys.argv[1].split(",")) if len(sys.argv) > 1 else (0, 90)
src = sys.argv[2] if len(sys.argv) > 2 else T0
if not os.path.isabs(src): src = os.path.join(HERE, src)
sp = importlib.util.spec_from_file_location("rr_hunt_ai", os.path.join(src, "rr_hunt_ai.py"))
sys.modules["rr_hunt_ai"] = importlib.util.module_from_spec(sp); sp.loader.exec_module(sys.modules["rr_hunt_ai"])
sys.argv = sys.argv[:1]
import headless, test_hunt_ai as T, test_jungle_chase as J
from test_garrote_full import anim_name
import test_hunt_move as M
M.stamp(sys.modules["rr_hunt_ai"]); ALL = []
PLUG = os.path.join(T0, "test-results", "hunt_lat_%d" % os.getpid())
path, rel = headless.private_level("C4_ColombianRainForest"); J.make_level(path)
os.makedirs(PLUG, exist_ok=True); asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(T.ASI, asi)
open(os.path.join(PLUG, "c47menu.ini"), "w").write(T.INI + ("[Npc]\nCollide=1\n" if "[Npc]" not in T.INI else ""))
open(os.path.join(PLUG, "c47hunt.ini"), "w").write(T.H.ini_text(True, T.FRESH, ("C4_1",)))
try:
    for k in DIRS:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=240, plugins=[asi])
        try:
            g.advance(8.0); g._hero = 0; ch = {}
            g.p.write(g._vdt, struct.pack('<d', 1.0 / float(os.environ.get('LAT_FPS', '60'))))
            for t in g.characters():
                if t != g.hero(): ch.setdefault(T.name_of(g, t), t)
            A, B = ch["ColumbianSoldier_01"], ch["ColumbianSoldier_02"]
            g.capture_log(); g.take_log(); a0 = g.char_pos(A)
            alert = lambda: any(w in J.state(g, X) for X in (A, B) for w in ("Attack", "Dist", "Hunt"))
            for j in range(32):
                if j % 4 == 0:
                    aj = math.radians(90 * (j // 4)); T.place(g, (a0[0] + 1000 * math.cos(aj), a0[1] + 150, a0[2] + 1000 * math.sin(aj)))
                g.advance(0.75)
                if alert(): break
            print("== dir %d alerted %s" % (k, alert())); h = g.hero_pos(); a = math.radians(k)
            lat = M.Lat(g, (A, B)); goal = (a0[0] + J.OFF_CM * math.cos(a), a0[2] + J.OFF_CM * math.sin(a)); prev = {}
            for s in range(400):
                if s < 50:
                    f = (s + 1) / 50.0; T.place(g, (h[0] + (goal[0] - h[0]) * f, h[1] + 150, h[2] + (goal[1] - h[2]) * f))
                g.advance(0.1); now = g.time()
                ls = g.take_log(); lat.feed(ls)
                for l in ls:
                    l = l.strip().split(" : ")[-1]
                    if "RRDBG" in l or "RRHUNT" in l or "Unresolv" in l or "OV " in l: print("  %7.2f LOG %s" % (now, l))
                for t in (A, B):
                    p = g.char_pos(t); st = J.state(g, t)
                    if t in prev and any(w in st for w in ("Hunt", "NoPath", "Dist", "Attack")):
                        print("  %7.2f %s %4d cm/s %-34s %s" % (now, "AB"[t == B], T.hdist(p, prev[t]) * 10, anim_name(g, t), st.split(".")[-1]))
                    prev[t] = p
            print("LAT dir %d: %s" % (k, lat.when)); ALL += lat.out
        finally: g.close()
    ALL.sort(); print("LAT %d running orders, median %.2f s, %s" % (len(ALL), ALL[len(ALL) // 2] if ALL else -1, [round(v, 2) for v in ALL]))
finally:
    try: os.remove(path)
    except OSError: pass
    shutil.rmtree(PLUG, ignore_errors=True)
print("LATDONE")
