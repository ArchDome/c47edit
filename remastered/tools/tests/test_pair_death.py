"""Automated test: a C4_1 soldier stops waiting for his talking partner when that one is killed (tools/rr_pair_death.py;
feature pair_death; tasks/notes/guards-1224.md).

Owner, playtest 038 (18:08): "I just shot their friends and they're looking at nothing right now". Stock: the survivor
stays in Listen / WaitingToTalk, facing the dead man (all 4 of 4 survivors who were in one of the two: still there after 45 s).

Static: the patch fits the clean C4_1 script once, keeps CRLF, comes out again byte for byte; the TEST install has it.
Live (headless, muted, "invisible 1", 47 at the mission start = far away): a private copy of the TEST install's C4_1 whose
  only other change is that idle pairs start a chat more often (25 % per look instead of 5 %, to keep the run short).
  Five pairs, one case each: the victim is talking / listening / waiting to talk / listening / waiting to talk, his partner in
  the other half of the chat. He gets one deadly bullet hit (the engine's own hit message; c47menu_disarm_test_hit).
  Pass: every survivor has left Talk / Listen / WaitingToTalk within 5 s, and comes to look: within 20 s he has been in one
  of the stock reactions to a death (ApproachDeadBody, ApproachCrimeScene, or fighting); and an untouched pair still chats.
  A sixth case: an U'wa pair near the village; the talker is killed while the other one listens. Same demands.
`--stock`: the same copy with rr_pair_death taken out - expected FAIL.
`--gog`: the unmodified game's C4_1 instead (chats more often, as above) - expected FAIL.
"""
import os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, testcopy
import detection_rig as R
import rr_pair_death as PD

STOCK = "--stock" in sys.argv; GOG = "--gog" in sys.argv
MUTATE = [("const", "STOCK", True)]
CHAPTER = "C4_ColombianRainForest"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", CHAPTER, "C4_1.zip")
SRC = FRESH if GOG else os.path.join(headless.GAME, CHAPTER, "C4_1.zip")
CHAT = ("Talk", "Listen", "WaitingToTalk", "Listening")
CASES = ["Talk", "Listen", "WaitingToTalk", "Listen", "WaitingToTalk"]
LEAVE_S, REACT_S, WATCH_S = 5.0, 20.0, 25.0
REACTIONS = ("ApproachDeadBody", "ApproachCrimeScene", "AttackTarget", "HuntTarget")
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra), flush=True)

def member(z, f=PD.MEMBER_FILE): return [n for n in z.namelist() if n.lower().endswith(f)][0]

def static():
    z = zipfile.ZipFile(FRESH)
    for f in PD.EDITS:
        t = z.read(member(z, f)).decode("latin-1"); r = PD.patch_paired(t, f)
        check("%s: fits the clean script once, comes out again" % f, r is not None and PD.patch_paired(r, f) is None and PD.unpatch(r, f) == t
              and ("\r\n" not in t or "\n" not in r.replace("\r\n", "")))
    check("other levels are left alone", PD.patch("C4_2", z.read, z.namelist()) == {})

def make_level(path):
    z = zipfile.ZipFile(SRC); scr = {}
    for f in PD.EDITS:
        n = member(z, f); t = z.read(n).decode("latin-1")
        if not GOG: check("the TEST install's %s has the patch" % f, PD.MARK in t)
        if STOCK:
            t = PD.unpatch(t, f)
            assert t is not None, "the patch does not come out of the TEST install's script"
        scr[n] = t
    n = member(z); t = scr[n]; z.close()
    i = t.index("function RelaxedLookout"); u = t[i:]
    assert u.count("upto 0.9:") >= 1 and u.count("upto 0.95:") == 1
    t = t[:i] + u.replace("upto 0.9:", "upto 0.7:", 1).replace("upto 0.95:", "upto 0.75:", 1)
    scr[n] = t
    testcopy.make(SRC, path, drop=("",) if GOG else (), scripts={k: v.encode("latin-1") for k, v in scr.items()})

def live():
    path, rel = headless.private_level(CHAPTER); make_level(path)
    d = os.path.join(TOOLS, "test-results", "pair_death_plugins"); os.makedirs(d, exist_ok=True)
    asi = os.path.join(d, "c47menu.asi"); shutil.copy2(R.ASI, asi)
    with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Disarm]\nEnabled=1\nChance=0\n")
    g = None
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["invisible 1"], lock=True, timeout=180, plugins=[asi])
        check("all scripts compiled", g.scripts >= (15 if GOG else 16), str(g.scripts))
        g.advance(3.0); g.press("esc"); g.advance(1.0); g._hero = 0
        st = lambda t: R.state(g, t).split(".")[-1]
        men = [t for t in g.characters() if t != g.hero() and "ColumbianPairedGuard" in R.state(g, t)]
        uwa = [t for t in g.characters() if (R.name_of(g, t) or "").startswith("TribeMember")]   # by name: the ones on guard are in Guard.sdl's state
        check("the U'wa pairs are there", len(uwa) >= 8, "%d men" % len(uwa))
        pairs = []
        for a in men:
            o = [t for t in men if t != a and R.hdist(g.char_pos(t), g.char_pos(a)) < 400]
            if len(o) == 1 and (o[0], a) not in pairs: pairs.append((a, o[0]))
        check("enough pairs", len(pairs) >= len(CASES) + 2, "%d pairs of %d soldiers" % (len(pairs), len(men)))
        want = list(CASES); cases = []; used = set(); chatted = set(); t0 = g.time()
        def kill(v, s, name, now):
            for k in range(6): g.p.write(v + 0x1fa + 4 * k, struct.pack("<f", 100.0))   # damage factors: one hit kills
            ref = g.plugin_call(asi, "c47menu_disarm_gunref", (v,)) or g.plugin_call(asi, "c47menu_disarm_gunref", (men[0],))
            g.plugin_call(asi, "c47menu_disarm_test_hit", (v, ref, 1))
            cases.append(dict(name=name, v=v, s=s, t=now, last=None, seq=[], left=None, react=None))
        uwa_todo = len(uwa) >= 8; uwa_seen = []; uwa_in = {}
        while g.time() - t0 < 240.0:
            g.advance(0.1); now = g.time()
            if uwa_todo:
                for t in uwa:
                    x = st(t)
                    if uwa_in.get(t, ("",))[0] != x: uwa_in[t] = (x, now); uwa_seen.append("%.1f:%s %s" % (now - t0, (R.name_of(g, t) or "?")[11:], x))
                for v in uwa:                             # partners: the talker's first act is to make the other one listen
                    for s in uwa:
                        if uwa_todo and uwa_in[v][0] == "Talking" and uwa_in[s][0] == "Listening" and abs(uwa_in[v][1] - uwa_in[s][1]) < 0.25:
                            kill(v, s, "U'wa: victim Talking, partner Listening %.1f m away" % (R.hdist(g.char_pos(v), g.char_pos(s)) / 100), now)
                            uwa_todo = False
            for i, (a, b) in enumerate(pairs):
                if i in used: continue
                if cases and {st(a), st(b)} == {"Talk", "Listen"}: chatted.add(i)
                for v, s in ((a, b), (b, a)):
                    if want and st(v) == want[0] and st(s) in CHAT:
                        kill(v, s, "victim %s, partner %s" % (want.pop(0), st(s)), now); used.add(i); break
            for w in cases:
                dt = now - w["t"]
                if dt > WATCH_S: continue
                full = R.state(g, w["s"]); s = full.split(".")[-1]
                if s != w["last"]: w["seq"].append("%.1f:%s" % (dt, s)); w["last"] = s
                if s in CHAT: w["left"] = None
                elif w["left"] is None: w["left"] = dt
                if w["react"] is None and any(r in full for r in REACTIONS): w["react"] = dt
                w["dead"] = st(w["v"]) in ("Killed", "Dead", "SleepForEver")
            if not want and not uwa_todo and all(now - w["t"] > WATCH_S for w in cases): break
        check("every case came up", not want, "missing: %s" % want if want else "")
        check("the U'wa case came up", not uwa_todo, " ".join(uwa_seen) if uwa_todo else "")
        for w in cases:
            check(w["name"], w["dead"] and w["left"] is not None and w["left"] <= LEAVE_S and w["react"] is not None
                  and w["react"] <= REACT_S, "| victim dead %s | %s" % (w["dead"], " ".join(w["seq"])))
        chatted -= used
        check("untouched pairs still chat", bool(chatted), "%d of %d" % (len(chatted), len(pairs) - len(used)))
        check("the game is still running", g.alive())
    finally:
        if g: g.close()
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
