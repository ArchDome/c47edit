"""Automated headless test: the waiters' cut gossip (feature waiter_chat, tools/rr_waiter_chat.py).

Static: the release's C1_4_Waiter.sdl has the poll + the 5 lines, no precompiled PSCR entry left.
Live: C1_4 test copy with the distance limits opened up (other waiter "within 4 m" -> 1000 m, 47 "within 10 m" ->
1000 m), so the first waiter to finish a job starts the chat. Expected: RRSAY .../WaiterWaiter/1A, 2B, 3A, 4B, 5A in
that order, each after the previous one's audio (>= 1 s apart), played once; no script errors.
Not covered: that the real distances make it happen in normal play (playtest: stand in the restaurant).
"""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_waiter_chat as W, c47spk as S

REL = os.path.join(C47, "build", "release")
LVL = os.path.join(REL, "C1_HongKong", "C1_4.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def member(z):
    return [n for n in z.namelist() if n.lower().endswith("/c1_4_waiter.sdl")][0]

def static():
    z = zipfile.ZipFile(LVL); t = z.read(member(z)).decode("latin-1")
    check("waiter script patched", "RRWaiterPoll();" in t and all(W.PFX + l in t for l in W.LINES))
    ver, ents = pscr.split(S.Level(LVL).root.find("RCSP").maindata)
    check("no precompiled entry for C1_4_Waiter", not any(e[0].replace(chr(92), "/").lower().endswith("/c1_4_waiter.sdl") for e in ents))

def build(p):
    import testcopy
    z = zipfile.ZipFile(LVL); n = member(z); t = z.read(n).decode("latin-1")
    for a in ("GetDistanceToObject(iRRWaiterOther) > 4.0", "GetDistanceToObject(iRefHitman) > 10.0"):
        assert t.count(a) == 1, a
        t = t.replace(a, a.split(" > ")[0] + " > 100000.0")
    testcopy.make(LVL, p, scripts={n: t.encode("latin-1")})

def live():
    path, rel = headless.cached_level("C1_HongKong", build, key=("waiter_chat", 1),
                                      depends=[LVL, os.path.join(TOOLS, "rr_waiter_chat.py"), __file__])
    said = []; errs = []
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(160):                                  # up to 80 s of game time
                g.advance(0.5)
                for l in g.take_log():
                    if os.environ.get("WAITER_DEBUG"): print(l)
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+/WaiterWaiter/\w+)", l)
                    if m: said.append((float(m.group(1)), m.group(2).rsplit("/", 1)[-1]))
                    if "rror" in l: errs.append(l)
                if len(said) >= 5: break
            g.advance(20.0)                                       # must not start again
            for l in g.take_log():
                m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+/WaiterWaiter/\w+)", l)
                if m: said.append((float(m.group(1)), m.group(2).rsplit("/", 1)[-1]))
                if "rror" in l: errs.append(l)
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("said:", said)
    check("all five lines in order, once", [s for _, s in said] == W.LINES)
    check("each after the previous line's audio (>= 1 s)", all(b[0] - a[0] >= 1.0 for a, b in zip(said, said[1:])))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
