"""Automated test: hunting AI (feature hunt_ai; tools/rr_hunt_ai.py + c47menu hunt.rs; tasks/notes/hunt-ai.md).

Static (no game):
  - the patch finds its anchors in all 13 clean Guard.sdl (and C4_1_ColumbianGuard.sdl's BackOff), applies once, keeps
    CRLF, is idempotent; build/release C4_1.zip carries it when the switch is on.
Live (headless, muted, god 1; a private copy of the built C4_1 (jungle_suit_hostile makes unarmed 47 a target); with
  --stock the same with the hunt AI taken out again = the stock hunt):
  1. 47 is put 6 m from a soldier of a patrol group (Patrol_03_*, 4 soldiers) on each side in turn: he attacks (RRJUNGLE / OV bad guy).
  2. 47 goes 45 m away (S, beyond the soldiers' 35 m sight): they lose him there - S is the last known spot. 47 then
     waits up to 60 m from S towards the level start (out of sight; the test's plugin copy has LoseCm 80 m: no slip-away).
     - a guard reaches S (<= 3 m);
     - at least 2 guards come within 6 m of S, at least one by a hunt call (RRHUNT join);
     - their arrival directions (from where each first came within 9 m): >= 60 deg apart for two guards = a flank (with the
       walkable flank points; --nocells = the old free points, reported only);
     - the search lasts: a guard is still within 10 m of S 25 s after losing 47 (stock stands down after ~5 s).
  3. 47 goes to the U'wa village (~500 m, > LoseCm): every hunter gives up (RRHUNT give up) within 40 s.
Prints the numbers both ways; `--stock` = expected FAIL. GIF-free; numbers only.
"""
import glob, math, os, re, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
import rr_hunt_ai as H

STOCK = "--stock" in sys.argv
VERBOSE = "--verbose" in sys.argv
REFRESH = "--refresh" in sys.argv     # use the current rr_hunt_ai on the built level (no build_mod run needed)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(C47, "build", "release")
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
if not os.path.isfile(ASI):                                           # a worktree that has not run build_plugins.py: the cargo output
    ASI = os.path.join(C47, "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")
NOCELLS = "--nocells" in sys.argv    # the old free flank points (no [Hunt_C4_1] walkable points in c47hunt.ini): the "before" numbers
PLUG = os.path.join(TOOLS, "test-results", "hunt_plugins")
INI = ("[Hunt]\nEnabled=1\nAllies=3\nAsk=10\nJoinCm=4000\nFlankCm=1200\nSearchS=30\nMaxS=90\nSenseCm=800\n"
       "RunSenseCm=2000\nLoseCm=8000\nRadiusCm=600\nLevel=C4_1\n"
       + ("[Npc]\nCollide=1\n" if os.environ.get("NPC_COLLIDE") else ""))     # NPC_COLLIDE=1: run with guard collision on (playtests 039/040)      # LoseCm 80 m: 47 waits 67 m away in phase 2
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def fresh_zip(tag):
    return glob.glob(os.path.join(FRESH, "C*", tag + ".zip"))[0]

def static():
    for tag in ("C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_2", "C4_3", "C5_1", "C5_2"):
        zf = zipfile.ZipFile(fresh_zip(tag))
        out = H.patch(tag, zf.read, zf.namelist())
        g = [m for m in out if os.path.basename(m).lower() == "guard.sdl"]
        good = len(g) == 1
        for m, b in out.items():
            t = b.decode("latin-1"); orig = zf.read(m).decode("latin-1")
            good &= ("\r\n" in orig) == ("\r\n" in t) and H.patch(tag, lambda n: b, [m]) == {}
            if m in g: good &= t.count("case 31:") == 1 and t.count("RRHUNT lost") == 1 and t.count("RRHUNT give up") == 1
        if tag == "C4_1": good &= len(out) == 5      # Guard, ColumbianGuard BackOff, 3 patrol / pair order files
        check("%s: patched once, CRLF kept, idempotent" % tag, good, str(sorted(os.path.basename(m) for m in out)))
    built = glob.glob(os.path.join(REL, "C4_*", "C4_1.zip"))
    if built:
        zb = zipfile.ZipFile(built[0])
        gm = [n for n in zb.namelist() if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl"]
        check("build/release C4_1.zip has the hunt AI", bool(gm) and H.MARK in zb.read(gm[0]).decode("latin-1"))

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def place(g, pos):
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def hdist(a, b): return math.hypot(a[0] - b[0], a[2] - b[2])

def angle(u, v):
    lu, lv = math.hypot(*u), math.hypot(*v)
    if lu < 1 or lv < 1: return 0.0
    c = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (lu * lv)))
    return math.degrees(math.acos(c))

def strip_any(text):
    """--refresh: take an older hunt patch (any version) out of a built Guard.sdl / C4_1_ColumbianGuard.sdl by its
    markers, so the current rr_hunt_ai can be tried on the built level without a full build_mod run."""
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    t = "".join(l for l in t.splitlines(True) if "R&R hunt AI:" not in l or "case 31" in l)
    i = t.find(H.FUNC_ANCHOR)
    if i >= 0 and "R&R hunt AI" in t[i:i + 300]:
        j = t.find("\n\tfunction PatrolGuardPointLong", i); t = t[:i + len(H.FUNC_ANCHOR)] + t[j:]
    i = t.find(H.HUNT_HEAD)
    if i >= 0 and "RRHUNT" in t[i:i + 3000]:
        k = t.find("RRHUNT give up", i); j = t.find(H.HUNT_TAIL, k); t = t[:i] + H.STOCK_HUNT + t[j + len(H.HUNT_TAIL):]
    i = t.find("\t\tstate AttackTargetNoPath() {\n")
    if i >= 0 and "RRHUNT" in t[i:i + 2000]:
        j = t.find("\n\t\t}\n", t.find("RRHUNT nopath", i))
        t = t[:i] + H.STOCK_NOPATH + t[j + 5:]
    i = t.find("case 31: { // R&R hunt AI")
    if i >= 0:
        i = t.rfind("\n", 0, i) + 1
        m = re.compile(r"\n[ \t]*case \d+:").search(t, i + 10); t = t[:i] + t[m.start() + 1:]
    return t.replace("\n", nl)

def make_level(path):
    """A private copy of the TEST install's C4_1 (the full build); --stock: the same with the hunt AI taken out again
    (rr_hunt_ai.unpatch: Guard.sdl's stock HuntTarget, no call case; the other guard patches stay)."""
    src = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    if not STOCK and not REFRESH: shutil.copy2(src, path); return
    zf = zipfile.ZipFile(src); cur = {}
    for n in zf.namelist():
        b = os.path.basename(n.replace("\\", "/")).lower()
        if b in ("guard.sdl", "c4_1_columbianguard.sdl") or b in H.C41_ORDERS:
            if REFRESH:
                t = zf.read(n).decode("latin-1")
                t = strip_any(t) if b == "guard.sdl" else (H.unpatch(t) or t)
                r = t if STOCK else H.patch("C4_1", lambda m, t=t: t.encode("latin-1"), [n])[n].decode("latin-1")
            else:
                r = H.unpatch(zf.read(n).decode("latin-1"))
            check(("hunt AI re-applied to " if REFRESH and not STOCK else "hunt AI taken out of ") + os.path.basename(n), r is not None)
            if r: cur[n] = r.encode("latin-1")
    zf.close()
    testcopy.make(src, path, scripts=cur)        # their PSCR entries are already dropped (build_mod recompiles them)

def live():
    path, rel = headless.private_level("C4_ColombianRainForest")
    make_level(path)
    try:
        os.makedirs(PLUG, exist_ok=True)               # c47menu (hunt.rs) with only [Hunt] on (headless loads no scripts\*.asi)
        shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
        with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
        hunt_ini = os.path.join(PLUG, "c47hunt.ini")     # the flank points: their own file next to c47menu.ini
        with open(hunt_ini, "w") as f: f.write("" if NOCELLS or STOCK else H.ini_text(True, FRESH, ("C4_1",)))
        asi = os.path.join(PLUG, "c47menu.asi")
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=180, plugins=[asi])
        def hunt_dbg():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_hunt\x00")))
            return struct.unpack("<16i", g.p.read(base, 64)) if base else None
        try:
            g.advance(5.0); g._hero = 0
            g.capture_log(); g.take_log()
            logs = []
            def pump():
                for l in g.take_log(): logs.append((g.time(), l.strip()))
            pump()
            check("all 16 C4_1 scripts compiled", getattr(g, "scripts", 0) >= 16, "%s" % getattr(g, "scripts", "?"))
            p0 = g.hero_pos()
            chars = {}
            for t in g.characters():
                if t != g.hero():
                    n = name_of(g, t)
                    if n: chars.setdefault(n, t)
            def ring(A):
                """47 6 m from A on each side in turn (3 s each, so his facing doesn't matter); first attack time or None."""
                t0 = g.time()
                for k in range(4):
                    ga = g.char_pos(A); a_ = math.radians(90 * k)
                    place(g, (ga[0] + 600 * math.cos(a_), ga[1] + 120, ga[2] + 600 * math.sin(a_)))
                    end = g.time() + 3.0
                    while g.time() < end:
                        g.advance(0.2); pump()
                        hit = next((t for t, l in logs if "OV bad guy detected" in l and t >= t0), None)
                        if hit is not None: return hit - t0
                return None
            # a soldier of a group (several soldiers close together) who attacks 47 on sight
            seen = None; sold = []
            for pre in ("Patrol_02_", "Patrol_03_", "Delegation_", "Patrol_01_"):
                sold = sorted(n for n in chars if n.startswith(pre))
                if len(sold) < 2: continue
                seen = ring(chars[sold[0]])
                print("%s: attack %s" % (sold[0], "after %.1f s" % seen if seen is not None else "none in 12 s"))
                if seen is not None: break
            check("a group soldier attacks 47", seen is not None, str(sold))
            if seen is None:
                print("scripts compiled: %s; %d log lines, last: %s" % (getattr(g, "scripts", "?"), len(logs), [l for _, l in logs[-12:]]))
                return
            A = chars[sold[0]]; ga = g.char_pos(A)
            group = {n: t for n, t in chars.items() if hdist(g.char_pos(t), ga) < 4000}
            print("hunter %s at %s; %d characters within 40 m: %s" % (sold[0], [round(v) for v in ga], len(group), sorted(group)))
            ux, uz = p0[0] - ga[0], p0[2] - ga[2]; l = math.hypot(ux, uz); ux, uz = ux / l, uz / l
            g.advance(2.0); pump()
            # 2. lost at S
            S = (ga[0] + ux * 4500, ga[1] + 120, ga[2] + uz * 4500)
            # the call reaches the nearest characters to S too (other patrols): follow everyone within 50 m of S / the group
            for t in g.characters():
                if t != g.hero() and t not in group.values():
                    try: pp = g.char_pos(t)
                    except OSError: continue
                    nm = name_of(g, t) or "char_%x" % t
                    if nm.startswith("Tribe"): continue
                    if hdist(pp, S) < 5000 or hdist(pp, ga) < 5000: group[nm] = t
            place(g, S)
            tl = g.time(); lost = None
            while g.time() - tl < 6 and lost is None:
                g.advance(0.1); pump()
                lost = next((t for t, l in logs if "LOST TARGET" in l and t >= tl), None)
            S = g.hero_pos()
            check("the guards lose 47", lost is not None, "spot %s" % [round(v) for v in S])
            if lost is None: return
            k = min(1.0, 6000.0 / max(1.0, hdist(p0, S)))   # on the way to the level start, at most 60 m from S
            place(g, (S[0] + (p0[0] - S[0]) * k, S[1], S[2] + (p0[2] - S[2]) * k))
            g.advance(0.2)
            print("47 waits %.0f m from the spot" % (hdist(g.hero_pos(), S) / 100))
            track = {n: [] for n in group}
            def sample():
                for n, t in group.items():
                    try: track[n].append((g.time(), g.char_pos(t)))
                    except OSError: pass
            t_lost = lost
            while g.time() - t_lost < 30:
                g.advance(0.25); pump(); sample()
            # phase 3: far away - by the U'wa village (they are friends)
            t_far = g.time()
            uw = g.char_pos(chars["TribeMember1"]) if "TribeMember1" in chars else (p0[0] + 30000, p0[1], p0[2])
            place(g, (uw[0] + 300, uw[1] + 120, uw[2] + 300))
            while g.time() - t_far < 40:
                g.advance(0.5); pump(); sample()
            cnt = lambda s: sum(1 for _, l in logs if s in l)
            print("log: LOST TARGET %d, RRHUNT lost %d, join %d, flank %d, at lkp %d, sense %d, far %d, give up %d"
                  % tuple(cnt(s) for s in ("LOST TARGET", "RRHUNT lost", "RRHUNT join", "RRHUNT flank", "RRHUNT at lkp",
                                           "RRHUNT sense", "RRHUNT far", "RRHUNT give up")))
            dbg = hunt_dbg()
            if dbg: print("flank points (cm from the spot, left / right / behind):", [(dbg[8 + 2 * i] - round(S[0]), dbg[9 + 2 * i] - round(S[2])) for i in range(3)])
            print("c47menu_hunt [calls, told last, told all, last caller, frames, flank slots on walkable points, cells]:", dbg)
            if VERBOSE:
                who = {}
                for n, t in group.items():
                    who[t] = n; who[g.p.u32(t + 0x44)] = n
                def name_ref(m):
                    try: return "@" + who.get(g.obj(int(m.group(1))), m.group(1))
                    except (OSError, ValueError): return m.group(0)
                for t, l in logs:
                    if "RRHUNT" in l or "LOST TARGET" in l:
                        print("    %6.1f %s" % (t - t_lost, re.sub(r"@ ?(\d+)", name_ref, l.split(" : ")[-1])))
            arrive = {}
            for n, tr in track.items():
                ph = [(t, p) for t, p in tr if t < t_far]
                if not ph: continue
                md = min(hdist(p, S) for _, p in ph)
                first = next(((t, p) for t, p in ph if hdist(p, S) <= 400), None)
                vec = None
                if first:                                  # the arrival direction: from where he first came within 9 m
                    b = next(p for t, p in ph if hdist(p, S) <= 900); vec = (S[0] - b[0], S[2] - b[2])
                near = [t for t, p in tr if hdist(p, S) <= 1000]
                stay = (max(near) - t_lost) if near else None
                arrive[n] = (md, first[0] - t_lost if first else None, vec, stay)
                print("  %-24s closest to S %5.0f cm, first within 4 m at %s s, arrival dir %s, last within 10 m at %s s" % (
                    n, md, "%.1f" % (first[0] - t_lost) if first else "-", "%.0f deg" % math.degrees(math.atan2(vec[1], vec[0])) if vec else "-",
                    "%.1f" % stay if stay is not None else "-"))
            first_n = min(arrive, key=lambda n: arrive[n][1] if arrive[n][1] is not None else 1e9)
            a = arrive[first_n]
            check("a guard reaches the last known spot (<= 3 m)", a[0] <= 300, "%s %.0f cm" % (first_n, a[0]))
            conv = [n for n, v in arrive.items() if v[0] <= 600]
            check("at least 2 guards converge on it (<= 6 m)", len(conv) >= 2, str(conv))
            check("a guard joined by a hunt call", cnt("RRHUNT join") >= 1)
            vecs = [v[2] for v in arrive.values() if v[2] and v[0] <= 600]
            best = max((angle(u, v) for i, u in enumerate(vecs) for v in vecs[i + 1:]), default=0.0)
            # reported, not judged: on C4_1's jungle trails the flank points 12 m off the trail are mostly unreachable, so
            # the flankers come along the same trail (tasks/notes/hunt-ai.md); an urban level is the next test
            print("info two approach directions differ by up to %.0f deg (> 45 = a real flank)" % best)
            if not NOCELLS and not STOCK:
                check("flank slots took walkable points (hunt.rs, [Hunt_C4_1] cells)", dbg and dbg[6] > 0 and dbg[5] >= 1, "slots %s of 3, cells %s" % (dbg and dbg[5], dbg and dbg[6]))
                check("two guards arrive from clearly different directions (>= 60 deg)", best >= 60.0, "%.0f deg" % best)
            last = max((v[3] for v in arrive.values() if v[3] is not None), default=0.0)
            check("the search lasts: a guard within 10 m of the spot 25 s after losing 47", last >= 25.0, "last at %.1f s" % last)
            gu = [t - t_lost for t, l in logs if "RRHUNT give up" in l]
            hunters = cnt("RRHUNT at lkp")
            check("47 far away: every hunter has given up 40 s after he left", hunters > 0 and len(gu) >= hunters,
                  "%d of %d, last at %s s after losing him" % (len(gu), hunters, "%.1f" % max(gu) if gu else "-"))
            for n, tr in track.items():
                if tr: print("  %-24s %5.0f cm from the spot at the end" % (n, hdist(tr[-1][1], S)))
            check("game alive", g.alive())
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

if __name__ == "__main__":
    if not STOCK: static()
    if "--static" not in sys.argv: live()
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
