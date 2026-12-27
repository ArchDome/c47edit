"""Automated headless test: the waiters' cut gossip (feature waiter_chat, tools/rr_waiter_chat.py).

Static: the release's C1_4_Waiter.sdl has the poll, the partner's RRWaiterListen state + the 5 lines, no precompiled
PSCR entry left.
Live: C1_4 test copy with the distance limits opened up (other waiter "within 4 m" -> 8 m, 47 "within 10 m" ->
anywhere), so a waiter finishing a job near the other starts the chat. Expected: RRSAY .../WaiterWaiter/1A, 2B, 3A, 4B, 5A in
that order, each after the previous one's audio (>= 1 s apart), played once; no script errors.
Both waiters stand still facing each other for the whole chat (playtest 018: the second one walked away): from line 1
until the starter prints "RRWAIT done" each moves < 0.3 m (track-link -> geometry +0x8, cm, sampled every 0.5 s) and
they are 0.8-2.0 m apart, and both walk on (> 0.5 m) in the 15 s after it; facing: the script prints the engine's own TrackLinkObj.IsFacingObject(other) - the starter
("RRFACE S n") before each line, the partner ("RRFACE L n") once a second - and every one after line 1 must be 1.
(NPC facing is not in memory where 47's is: track-link +0x8c4 stays at -180 deg while they walk; scratch probe.)
Not covered: that the real distances make it happen in normal play (playtest: stand in the restaurant).
`--static`: only the static checks.
"""
import math, os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, pscr, rr_waiter_chat as W, c47spk as S

STOCK = "--stock" in sys.argv   # the clean install's C1_4 (feature waiter_chat off): expected FAIL
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)
REL = os.path.join(C47, "Hitman Codename 47 GOG FRESH") if STOCK else os.path.join(C47, "build", "release")
LVL = os.path.join(REL, "C1_HongKong", "C1_4.zip")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def member(z):
    return [n for n in z.namelist() if n.lower().endswith("/c1_4_waiter.sdl")][0]

def static():
    z = zipfile.ZipFile(LVL); t = z.read(member(z)).decode("latin-1")
    check("waiter script patched", "RRWaiterPoll();" in t and "state RRWaiterListen()" in t and "InEvent RRWaiterJoin;" in t
          and all(W.PFX + l in t for l in W.LINES))
    ver, ents = pscr.split(S.Level(LVL).root.find("RCSP").maindata)
    check("no precompiled entry for C1_4_Waiter", not any(e[0].replace(chr(92), "/").lower().endswith("/c1_4_waiter.sdl") for e in ents))

def build(p):
    import testcopy
    z = zipfile.ZipFile(LVL); n = member(z); t = z.read(n).decode("latin-1")
    # 47 anywhere; the other waiter within 8 m instead of 4 (sooner, and the starter still has to walk up to him)
    for a, v in (("GetDistanceToObject(iRRWaiterOther) > 4.0", "8.0"), ("GetDistanceToObject(iRefHitman) > 10.0", "100000.0")):
        if STOCK and a not in t: continue          # (the clean script has no chat to open up)
        assert t.count(a) == 1, a
        t = t.replace(a, a.split(" > ")[0] + " > " + v)
    testcopy.make(LVL, p, scripts={n: t.encode("latin-1")})

def waiters(g):
    """{name: track-link object} of the two waiters (AsianWaiter_Yellow / _Green)."""
    out = {}
    for t in g.characters():
        try: n = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
        except OSError: continue
        if "waiter" in n.lower(): out[n] = t
    return out

def positions(g, ws):
    r = {}
    for n, t in ws.items():
        try: r[n] = g.char_pos(t)
        except OSError: pass
    return r

def live():
    path, rel = headless.cached_level("C1_HongKong", build, key=("waiter_chat", 3, STOCK),
                                      depends=[LVL, os.path.join(TOOLS, "rr_waiter_chat.py"), __file__])
    said = []; errs = []; faces = []; chat = []; st = {"done": False}
    def take(g):
        for l in g.take_log():
            if os.environ.get("WAITER_DEBUG"): print(l)
            m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+/WaiterWaiter/\w+)", l)
            if m: said.append((float(m.group(1)), m.group(2).rsplit("/", 1)[-1]))
            m = re.search(r": RRFACE ([SL]) (\d)", l)
            if m and said and not st["done"]: faces.append((m.group(1), int(m.group(2))))
            if "RRWAIT done" in l: st["done"] = True
            if "rror" in l and "Unable to locate actor" not in l: errs.append(l)   # SetActorX(0) on our one-actor lines (harmless, by design)
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            ws = waiters(g); print("waiters:", sorted(ws))
            for _ in range(360):                                  # up to 180 s of game time
                g.advance(0.5); take(g)
                if st["done"]: break
                if said and len(ws) == 2: chat.append(positions(g, ws))
            check("the chat ends (RRWAIT done)", st["done"])
            g.advance(15.0); take(g)                              # must not start again
            after = positions(g, ws)                              # ... and both went back to work
            alive = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("said:", said)
    chat = [c for c in chat if len(c) == 2]
    moved = {}; dists = []
    if chat:
        names = sorted(chat[0])
        for n in names:
            p0 = chat[0][n]
            moved[n] = max(math.hypot(c[n][0] - p0[0], c[n][2] - p0[2]) for c in chat) / 100.0
        for c in chat:
            pa, pb = c[names[0]], c[names[1]]
            dists.append(math.hypot(pb[0] - pa[0], pb[2] - pa[2]) / 100.0)
    print("chat samples %d  moved (m) %s  distance %.2f-%.2f m" % (
        len(chat), {n: round(v, 2) for n, v in moved.items()}, min(dists or [0]), max(dists or [0])))
    print("facing reports (S = starter, L = partner):", "".join("%s%d " % f for f in faces))
    check("both waiters stand still for the whole chat (< 0.3 m)", len(moved) == 2 and max(moved.values()) < 0.3)
    check("they stand 0.8-2.0 m apart", dists and 0.8 <= min(dists) and max(dists) <= 2.0)
    check("they face each other (IsFacingObject, both, every report)",
          any(f[0] == "S" for f in faces) and any(f[0] == "L" for f in faces) and all(f[1] == 1 for f in faces))
    back = {n: round(math.hypot(after[n][0] - chat[-1][n][0], after[n][2] - chat[-1][n][2]) / 100.0, 2)
            for n in after if chat and n in chat[-1]}
    print("moved in the 15 s after the chat (m):", back)
    check("both walk on after the chat (> 0.5 m)", len(back) == 2 and min(back.values()) > 0.5)
    check("all five lines in order, once", [s for _, s in said] == W.LINES)
    check("each after the previous line's audio (>= 1 s)", all(b[0] - a[0] >= 1.0 for a, b in zip(said, said[1:])))
    check("no script errors", not errs, "; ".join(errs[:3]))
    check("the game is still running", alive)

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
