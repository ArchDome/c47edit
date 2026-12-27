"""Guards < 1 m apart: test_hunt_move's 8 directions with one version of the move code and one start delay; prints a JSON row per direction.
python pair_run.py <file with a version of rr_hunt_ai.py, or "now"> <start delay s: 0, 0.37, 0.74>
Everything but the move code (FUNC, MEMBER) is the current script. Numbers of 12-24: tasks/notes/hunt-ai.md "What the pause was"."""
import importlib.util, json, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T0 = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(T0, "tests"), T0, os.path.join(T0, "re")]
SRC, DELAY = sys.argv[1], float(sys.argv[2]); sys.argv = sys.argv[:1]
import headless, test_hunt_ai as T, test_jungle_chase as J, test_hunt_move as M
H = T.H
if SRC != "now":
    sp = importlib.util.spec_from_file_location("hunt_other", SRC); o = importlib.util.module_from_spec(sp); sp.loader.exec_module(o)
    H.FUNC, H.MEMBER = o.FUNC, o.MEMBER
    if "RRHuntHead" not in H.FUNC: H.NEW_HUNT = H.NEW_HUNT.replace("RRHuntHead()", "tLastSuspectPos.fx")
M.stamp(H); M.PLUG = os.path.join(T0, "test-results", "hunt_pair_%d" % os.getpid()); M.DELAY = DELAY
path, rel = headless.private_level("C4_ColombianRainForest")
try:
    J.make_level(path); TR = M.trunks(); os.makedirs(M.PLUG, exist_ok=True); shutil.copy2(T.ASI, os.path.join(M.PLUG, "c47menu.asi"))
    with open(os.path.join(M.PLUG, "c47menu.ini"), "w") as f: f.write(T.INI)
    with open(os.path.join(M.PLUG, "c47hunt.ini"), "w") as f: f.write(H.ini_text(True, T.FRESH, ("C4_1",)))
    for k in M.DIRS:
        del M.PAIRLOG[:]; r = M.one(rel, k, TR)
        if r: print("ROW " + json.dumps(dict(dir=k, pairs=r[2], n=r[3], both_moving=sum(x[4] > 100 and x[7] > 100 for x in M.PAIRLOG), still=r[0]["still"] / 4, stops=r[0]["stops"], trunk=r[0]["tin"], lat=sorted(r[4]))), flush=True)
finally:
    try: os.remove(path)
    except OSError: pass
    shutil.rmtree(M.PLUG, ignore_errors=True)
