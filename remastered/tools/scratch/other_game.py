"""Is the owner playing ANY game (not only our playtest)? A program from a ...\\steamapps\\common\\ folder that was the front window in the
last 10 min counts. While it does, all our builds and helper jobs sit at BELOW NORMAL priority (which jobs: owner_first.py's rules; nothing is ever ended).
Not idle: at idle one test game ran into its 900 s limit beside the owner's game (night run, 2026-12-28).
python other_game.py          one line: playing or not          python -u other_game.py watch [hours]     lowers and restores
other_game.json (written by watch) = {"playing": name or "", "since", "at"}"""
import ctypes, json, os, sys, time
sys.path[:0] = ["J:/GameDev/C47/tools/re", "J:/GameDev/C47-wt/owner-first/tools"]
import owner_first as F, ownergame as O
IDLE, F.IDLE = F.IDLE, 0x4000                 # F.lower / F.restore now work with BELOW_NORMAL
from ctypes import wintypes as w
u = ctypes.WinDLL("user32"); u.GetForegroundWindow.restype = w.HWND
u.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "other_game.json")
def front():
    p = w.DWORD(0); u.GetWindowThreadProcessId(u.GetForegroundWindow(), ctypes.byref(p)); q = O._path(p.value).lower()
    return (p.value, os.path.basename(q)) if "\\steamapps\\common\\" in q and "\\c47" not in q else (0, "")
def lift():
    """Ours still at idle (children keep the priority they were born with): up to below normal."""
    procs = F.snapshot(); n = 0
    for pid in F.ours(procs, 0) | {p for p, _ in F.test_games(procs, 0)}:
        h = F.k.OpenProcess(0x1200, False, pid)
        if h:
            if F.k.GetPriorityClass(h) == IDLE: n += bool(F.k.SetPriorityClass(h, 0x4000))
            F.k.CloseHandle(h)
    return n
def main(a):
    if a[:1] != ["watch"]:
        p, n = front(); s = json.load(open(OUT)) if os.path.exists(OUT) else {}
        if not n and time.time() - s.get("at", 0) < 90: n = s.get("playing", "")
        print("the owner plays " + n if n else "no other game in front"); return
    end = time.time() + float(a[1] if len(a) > 1 else 24) * 3600; pid = 0; name = ""; seen = since = 0.0; wrote = 0
    F.say(lift(), "jobs up from idle")
    try:
        while time.time() < end:
            p, n = front(); now = time.time()
            if p:
                if not name: since = now; F.say("the owner plays", n)
                pid, name, seen = p, n, now
            elif name and (not O._path(pid) or now - seen > 600):
                F.say(name, "over,", F.restore(True), "back to their priority"); pid = 0; name = ""
            if name:
                k = F.lower(F.snapshot(), pid, True)
                if k: F.say(k, "jobs now below normal priority")
            if now - wrote > 20: json.dump({"playing": name, "since": since, "at": now}, open(OUT, "w")); wrote = now
            time.sleep(3)
    finally: F.restore(True); json.dump({"playing": "", "since": 0, "at": 0}, open(OUT, "w"))
main(sys.argv[1:])
