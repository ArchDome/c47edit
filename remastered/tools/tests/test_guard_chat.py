"""Automated headless test: the C4_1 soldiers' cut two-man banter (feature guard_chat, tools/rr_guard_chat.py).

Static: C4_1's Guard.sdl has RRChatPoll (before RRBarkPoll's definition) and state RRChat, every RRBarkPoll() call
site calls RRChatPoll() first; no other level has it.
Live: C4_1 test copy with the distance limits opened up (47 "within 15 m" and partner "within 5 m" -> 1000 m), so the
first two relaxed soldiers that poll pair up. Expected: RRSAY C4_1/Dialog/Guard/1/1GA then .../1/2GB (>= 1 s later),
no script errors. Not covered: the real distances in normal play (playtest).
"""
import glob, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

STOCK = "--stock" in sys.argv   # the clean install's levels (feature guard_chat off): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
LVL = os.path.join(REL, "C4_ColombianRainForest", "C4_1.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def guard(z):
    return [n for n in z.namelist() if n.lower().endswith("/guard.sdl")][0]

def static():
    for p in sorted(glob.glob(os.path.join(REL, "C*", "C?_?.zip"))):
        z = zipfile.ZipFile(p); t = z.read(guard(z)).decode("latin-1")
        if os.path.basename(p).startswith("C4_1"):
            check("C4_1 Guard.sdl has the banter", "function RRChatPoll()" in t and "state RRChat()" in t
                  and t.index("function RRChatPoll()") < t.index("function RRBarkPoll()")
                  and t.count("RRBarkPoll();") == t.count("RRChatPoll(); RRBarkPoll();"))
        else:
            check("%s has no banter" % os.path.basename(p), "RRChatPoll" not in t)

def build(p):
    import testcopy
    z = zipfile.ZipFile(LVL); n = guard(z); t = z.read(n).decode("latin-1")
    for a in ("GetDistanceToObject(iRefHitman) > 15.0", "GetDistanceToObject(iRRSeek) > 5.0"):
        if STOCK and a not in t: continue          # (the clean script has no banter to open up)
        assert t.count(a) == 1, a
        t = t.replace(a, a.split(" > ")[0] + " > 100000.0")
    testcopy.make(LVL, p, scripts={n: t.encode("latin-1")})

def pair(said):
    """First (n/1GA, n/2GB) that follow each other in `said` [(time, resource)], or None."""
    for x, y in zip(said, said[1:]):
        if x[1].endswith("/1GA") and y[1] == x[1][:-3] + "2GB": return x, y
    return None

def live():
    path, rel = headless.cached_level("C4_ColombianRainForest", build, key=("guard_chat", 1, STOCK),
                                      depends=[LVL, os.path.join(TOOLS, "rr_guard_chat.py"), __file__])
    said = []; errs = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(1200):                                 # up to 600 s (random timers: the first exchange came at 16 s .. 176 s in alone runs, and later than 220 s in a batch run)
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("CHAT_DEBUG"): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (C4_1/Dialog/Guard/\d/\w+)", l)
                    if m: said.append((float(m.group(1)), m.group(2)))
                    if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
                if pair(said): break
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("said:", said)
    # the test copy opens the distances, so the first exchange can start before the log is attached: judge the first
    # complete one (n/1GA, then n/2GB)
    p = pair(said)
    check("an exchange: n/1GA then n/2GB", p is not None, str(p))
    check("reply after the line (>= 1 s)", p is not None and p[1][0] - p[0][0] >= 1.0)
    dup = [s for i, s in enumerate(said) if s in said[:i] and s[1].endswith("1GA")]
    check("each exchange started once (no two soldiers saying line 1)", not dup, str(dup))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
