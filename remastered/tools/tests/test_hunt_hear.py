"""Automated test: what takes a searching guard off his search (tools/rr_hunt_ai.py own_shots; tasks/notes/hunt-hear.md).

Static: in all 13 levels' Guard.sdl the rule is in once (a word left in HuntTarget's own sound handler, read in the main handler's
shot case); without its seven lines the script is what it was before (so an alarm, a radio call, a body or a cry can't be touched by it).
Live (C4_1, headless, muted, 47 stays far off at his start, unseen): a soldier is sent searching by a radio call (sound 33), then he is told ONE
sound the way the game tells it (Msg_Sound through the message manager, his script's handler runs at once), a new search for each:
  - his own side: three shots in a row, steps, a bullet impact: he goes on searching;
  - 47: a shot, and the second one within 8 s: he leaves the search as in the stock script (his own
    side's shots count for it too); a running step near him: he goes after 47;
  - somebody dies / screams twice (a body), is strangled beside him: he goes there / is attacked, as in the stock script;
  - a radio call while he searches is taken;
  - his own shot does nothing, then or later.
Then the same man out of the search hears his own side's shot: he reacts (the rule is for searching men only).
--unfix: the rule taken out of the level = the script before it: must FAIL (own shots). The live part does not need --sound: the
sounds are the test's own. (test_hunt_ai --sound is the fight with real sounds.)
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
for _p in (os.path.join(TOOLS, "re"), TOOLS, HERE): sys.path.insert(0, _p)
import headless, testcopy
import rr_hunt_ai as H, test_hunt_ai as T

UNFIX = "--unfix" in sys.argv
MUTATE = [("const", "UNFIX", True)]
SND_NAME = 0x0fef2d90 - 0x0fcc0000                # "Msg_Sound" in HitmanDlc, the string the game itself sends with (0xfdfda59)
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def rule(text, on):
    """Guard.sdl with / without the rule, whatever the text had."""
    nl = "\r\n" if "\r\n" in text else "\n"; t = H.own_shots("".join(l for l in text.replace("\r\n", "\n").splitlines(True) if "a shot of his own side" not in l), on)
    return t and t.replace("\n", nl)

def static():
    for tag in H.CELL_LEVELS:
        zf = zipfile.ZipFile(T.fresh_zip(tag)); n = next(n for n in zf.namelist() if os.path.basename(n).lower() == "guard.sdl")
        t = H.patch_guard(zf.read(n).decode("latin-1")); good = t is not None
        if good:
            u = t.replace("\r\n", "\n"); i = u.find(H.HUNT_HEAD); j = u.find("\n\t\t}\n", i); off = rule(t, False)
            good = u.count(H.OWN_NOTE) == 7 and u.count(H.OWN_NOTE, i, j) == 1 and rule(off, True) == t and H.OWN_NOTE not in (H.unpatch(t) or H.OWN_NOTE)
            good &= t.count("{") - off.count("{") == t.count("}") - off.count("}") == 3
        check("%s: the rule is in once, comes out clean" % tag, good)

def make_level(path):
    src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip"); zf = zipfile.ZipFile(src)
    n = next(n for n in zf.namelist() if os.path.basename(n).lower() == "guard.sdl")
    t = rule(zf.read(n).decode("latin-1"), not UNFIX); zf.close()
    check("the level's Guard.sdl %s the rule" % ("without" if UNFIX else "with"), t is not None)
    testcopy.make(src, path, scripts={n: t.encode("latin-1")})

def ref_of(g, obj):
    """The script ref of an object (the reverse of headless.Game.obj)."""
    sm = g._sysmem(); gens, objs = g.p.u32(sm + 0x9), g.p.u32(sm + 0xd); n = 0x8000
    i = struct.unpack("<%dI" % n, g.p.read(objs, 4 * n)).index(obj); r = i | g.p.u32(gens + 4 * i) << 18
    assert g.obj(r) == obj; return r

def tell_sound(g, man, pos, kind, dist, who):
    """Tell `man` a sound the way the game does: Msg_Sound through the message manager (HitmanDlc 0xfdfda44)."""
    dlc = g.p.modules()["hitmandlc.dlc"]; m = g.p.u32(g.p.u32(g.p.u32(dlc + 0x0feb000c - 0x0fcc0000)) + 0x38fd)     # g_pSysInterface -> +0x38fd
    ev = struct.pack("<3fIfIII", *pos, kind, dist, who, 0, 0)
    g.remote.call(g.p.u32(g.p.u32(m) + 0x64), (g.p.u32(man + 0xa43), dlc + SND_NAME, g.remote.alloc(ev)), this=m)

def live():
    import test_jungle_chase as J
    path, rel = headless.private_level("C4_ColombianRainForest"); make_level(path)
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=180)
        try:
            g.advance(8.0); g._hero = 0; g.capture_log(); g.take_log(); logs = []
            check("all 16 C4_1 scripts compiled", getattr(g, "scripts", 0) >= 16, getattr(g, "scripts", "?"))
            men = {}
            for t in g.characters():
                n = T.name_of(g, t) if t != g.hero() else None
                if n: men.setdefault(n, t)
            M, pal = men["Patrol_03_Solder_01"], men["Patrol_03_Solder_02"]
            R47, RPAL = ref_of(g, g.hero()), ref_of(g, pal)
            st = lambda: J.state(g, M)
            def tell(kind, who, dist):
                """Tell M a sound `dist` m away, made by the ref `who`."""
                p = g.char_pos(M); tell_sound(g, M, (p[0] + dist * 100, p[1], p[2]), kind, dist, who)
            def after(secs=0.3):
                """The states he goes through in the next `secs`, in order."""
                out = [st()]
                for _ in range(int(secs * 30)):
                    g.step(1); s = st()
                    if s != out[-1]: out.append(s)
                logs.extend(g.take_log()); return [s.replace("Guard.", "", 1) for s in out]
            def hunt():
                """Send him searching again."""
                for _ in range(12):
                    if "HuntTarget" in st(): return True
                    tell(33, 0, 25.0); g.advance(0.5)
                return "HuntTarget" in st()
            def one(what, sounds, want, gap=0.3):
                if not hunt(): check("he searches again before: " + what, False, st()); return
                seen = []
                for s in sounds: tell(*s); seen += after(gap)
                good = all("HuntTarget" in s for s in seen) if want is None else any(want in s for s in seen)
                check(what, good, " > ".join(dict.fromkeys(seen)))
            tell(33, 0, 25.0); g.advance(0.5)
            check("a radio call sends him searching", "HuntTarget" in st(), st())
            one("his own side: three shots in a row, he goes on searching", [(1, RPAL, 20.0)] * 3, None)
            one("his own side: steps beside him, he goes on searching", [(4, RPAL, 3.0)] * 3, None)
            one("his own side: a bullet impact, he goes on searching", [(6, RPAL, 8.0)], None)
            g.advance(9.0)                                               # (the stock script counts shots within 8 s of each other)
            one("47: a shot takes him off the search", [(1, R47, 20.0)], "HeardCreepySound")
            one("47: the second shot within 8 s, he goes to look", [(1, R47, 20.0)], "ApproachCrimeScene")
            one("somebody dies 10 m off: he goes there", [(7, RPAL, 10.0)], "ApproachCrimeScene")
            g.advance(10.0)
            one("somebody screams twice: he goes there", [(3, RPAL, 15.0)] * 2, "ApproachCrimeScene")
            one("somebody is strangled 3 m off: he is attacked", [(8, RPAL, 3.0)], "Attacked")
            g.advance(9.0)
            if hunt():                                                   # his own side's shots still count for the 8 s, as in the stock script
                for _ in range(3): tell(1, RPAL, 20.0); g.advance(0.1)
            one("47's first shot right after his own side's: he goes to look", [(1, R47, 20.0)], "ApproachCrimeScene")
            if hunt():
                logs.extend(g.take_log()); k = sum("RRRADIO commit" in l for l in logs); tell(33, 0, 25.0); after(); g.advance(0.2); logs.extend(g.take_log())
                check("a radio call while he searches is taken", sum("RRRADIO commit" in l for l in logs) > k and "HuntTarget" in st())
            hunt(); tell(1, ref_of(g, M), 0.5); s = after()              # (no word may be left of it: the last check, at his post)
            check("his own shot: he goes on searching", all("HuntTarget" in x for x in s), " > ".join(s))
            hunt(); g.key_down("run"); g.key_down("forward"); g.advance(0.7)
            tell(4, R47, 5.0); s = after(0.2); g.key_up("forward"); g.key_up("run")
            check("47: a running step 5 m off, he goes after him", any("PersueRunningSuspect" in x for x in s), " > ".join(s))
            end = g.time() + 60
            while g.time() < end and "Alert" in st(): g.advance(1.0)
            check("he is back at his post", "Alert" not in st(), st())
            g.advance(9.0); tell(1, RPAL, 20.0); s = after()
            check("not searching: his own side's shot alerts him as before", any("HeardCreepySound" in x for x in s), " > ".join(s))
            check("no script error in the log", not [l for l in logs if "rror" in l and "Guard" in l], [l for l in logs if "rror" in l][:3])
            check("game alive", g.alive())
        finally: g.close()
    finally:
        try: os.remove(path)
        except OSError: pass

if __name__ == "__main__":
    static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
