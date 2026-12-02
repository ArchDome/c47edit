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

REL = os.path.join(C47, "build", "release")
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
        assert t.count(a) == 1, a
        t = t.replace(a, a.split(" > ")[0] + " > 100000.0")
    testcopy.make(LVL, p, scripts={n: t.encode("latin-1")})

def live():
    path, rel = headless.cached_level("C4_ColombianRainForest", build, key=("guard_chat", 1),
                                      depends=[LVL, os.path.join(TOOLS, "rr_guard_chat.py"), __file__])
    said = []; errs = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(240):                                  # up to 120 s of game time
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("CHAT_DEBUG"): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (C4_1/Dialog/Guard/\d/\w+)", l)
                    if m: said.append((float(m.group(1)), m.group(2)))
                    if "rror" in l: errs.append(l)
                if len(said) >= 2: break
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("said:", said)
    check("first exchange: 1/1GA then 1/2GB", [s for _, s in said[:2]] == ["C4_1/Dialog/Guard/1/1GA", "C4_1/Dialog/Guard/1/2GB"])
    check("reply after the line (>= 1 s)", len(said) >= 2 and said[1][0] - said[0][0] >= 1.0)
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
