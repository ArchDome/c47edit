"""Measurement test: how hunting guards MOVE in the C4_1 jungle (tools/rr_hunt_ai.py RRHuntLeg / RRHuntGo; notes
tasks/notes/hunt-ai.md "Hunter movement").

Owner, playtest 038: guards "run and then stop, run and then stop", "run backwards" / not facing the way they move,
"step right through trees", and 3-4 guards "walking into each other".

Same set-up as test_jungle_chase (paired guards triggered at 10 m, 47 runs 30 m off the trail and stands 25 s), but every
0.25 s each character within 100 m of the guards is sampled (position + facing). Per hunting guard (state contains Hunt /
NoPath / Dist / Attack, 47 farther than 8 m):
  (a) stops: speed < 0.4 m/s for > 0.3 s (counted once per stop; deliberate search pauses near the spot are included)
  (b) backwards: % of moving samples (> 1 m/s) where the facing differs from the move direction by > 120 deg
  (c) closest approach to a tree trunk centre (ZSTDOBJ named tree / rock / log ..., not "nocoli*"), cm, and samples < 60 cm
  (d) samples where two hunting guards are < 1 m apart
  (e) how long a guard told to run stands: the call of RRHuntLeg / RRHuntGo (a line this test adds to its script copy, stamp())
      until he has moved 1 m. Rule: median < MOVE_S. The test runs at 60 frames a second (--fps=30 for another rate): the engine
      runs a few script lines per FRAME, so everything the script does takes twice as long at 30.
      Before 12-24 the order came after ~60 lines of set-up: tasks/notes/hunt-ai.md "What the pause was".
Prints numbers only (no pass/fail on a-d); --stock = the stock Guard.sdl. --dirs=0,90 picks directions.
Facing: the character's vfunc 0x190 matrix as levelmap._live_yaw reads it.
"""
import math, os, re, shutil, struct, sys
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
OLD = [a[8:] for a in sys.argv if a.startswith("--oldai=")]
if OLD:                                       # a copy of an older rr_hunt_ai.py (the "before" numbers): import it first
    import importlib.util
    sp = importlib.util.spec_from_file_location("rr_hunt_ai", os.path.join(OLD[0], "rr_hunt_ai.py"))
    sys.modules["rr_hunt_ai"] = importlib.util.module_from_spec(sp); sp.loader.exec_module(sys.modules["rr_hunt_ai"])
import headless
import test_hunt_ai as T
import test_jungle_chase as J
# ~170-200 s on the PC, 280 s alone on the laptop: more than remote.py's 300 s (less 30) there (2026-12-21 nightly:
# TIMEOUT after 270 s on the laptop, then a full re-run here)
REMOTE_TIMEOUT = 600
# its own plugin folder: test_hunt_ai / test_hunt_move / test_jungle_chase shared test-results/hunt_plugins, and one
# test's copy2 of c47menu.asi failed on the asi another's game had loaded (PermissionError, 2026-12-21 on the laptop)
PLUG = os.path.join(TOOLS, "test-results", "hunt_move_plugins")

MOVE_S = 0.7
def stamp(H):
    """Script line "RRDBG go <run> @<guard>" as the first line of RRHuntLeg and RRHuntGo, for (e)."""
    if "RRDbgGo" in H.FUNC: return
    dbg = "\tfunction float RRDbgGo(bool bRun) {\n\t\tSystem.print(\"RRDBG go \" # bRun # \" @\" # iRefThis);\n\t\treturn 0.0;\n\t}\n\n"
    at = []
    for name in ("Go", "Leg"):
        m = re.search(r"\tfunction int RRHunt%s\(float x.*\{\n" % name, H.FUNC); assert m, name
        H.FUNC = H.FUNC[:m.end()] + "\t\tfloat fRRDbg0 = RRDbgGo(bRun);\n" + H.FUNC[m.end():]; at.append(m.start())
    H.FUNC = H.FUNC[:min(at)] + dbg + H.FUNC[min(at):]

class Lat:
    """(e): feed() after every short advance; .out = s from each running order to 1 m moved (4.0 = not
    within 4 s; an order given while the last one still waits does not restart the clock)."""
    def __init__(self, g, chars):
        self.g, self.open, self.out, self.when, self.last, self.stood = g, {}, [], [], {}, []
        self.ref = {}
        for t in chars: self.ref[t] = t; self.ref[g.p.u32(t + 0x44)] = t
    def feed(self, lines):
        g = self.g; now = g.time()
        for l in lines:
            m = re.search(r"RRDBG go (\d+) @ ?(\d+)", l)
            if not m or m.group(1) == "0": continue
            t = self.ref.get(g.obj(int(m.group(2))))
            if t and t not in self.open:
                p = g.char_pos(t); t1, q = self.last.get(t, (now - 1, p))          # he stood = under 1 m/s since the last feed
                self.open[t] = (now, p, T.hdist(p, q) / max(0.01, now - t1) < 100)
        for t, (t0, p, st) in list(self.open.items()):
            if T.hdist(g.char_pos(t), p) > 100: self.out.append(now - t0); self.stood += [now - t0] * st; self.when.append((round(t0, 1), T.name_of(g, t), round(now - t0, 2))); del self.open[t]
            elif now - t0 > 4: self.out.append(4.0); self.stood += [4.0] * st; self.when.append((round(t0, 1), T.name_of(g, t), "> 4")); del self.open[t]
        for t in self.ref: self.last[self.ref[t]] = (now, g.char_pos(self.ref[t]))

TRACE = '--trace' in sys.argv
FPS = float(([a[6:] for a in sys.argv if a.startswith("--fps=")] or ["60"])[0])
DELAY = 0.0          # s added before the start: the game is lockstep, the same start gives the same run (pair_run.py varies it)
PAIRLOG = []         # (dir, s, name, state, cm/s, name, state, cm/s, cm apart, m to 47) of every pair < 1 m apart
DIRS = (0, 45, 90, 135, 180, 225, 270, 315)
for _a in sys.argv[1:]:
    if _a.startswith("--dirs="): DIRS = tuple(int(v) for v in _a[7:].split(","))
TREE_WORDS = ("tree", "rock", "log", "stump", "trunk")

def trunks():
    import levelmap
    zp = os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    lev = levelmap.Level(zp); out = []
    for oid, nm in lev.full.items():
        b = nm.split("/")[-1].lower()
        if b.startswith("nocoli") or not any(w in b for w in TREE_WORDS): continue
        p = lev.pos(oid); out.append((p[0], p[2]))
    return out

def yaw_of(g, t, bm, bp):
    g.remote.call(g.p.u32(g.p.u32(t) + 0x190), (bm, bp), this=t)
    r = struct.unpack("<9f", g.p.read(bm, 36))
    if not all(x == x for x in r[:3]) or abs(r[0]) + abs(r[2]) < 0.5: return None
    return math.degrees(math.atan2(-r[0], -r[2]))

def adiff(a, b):
    d = abs(a - b) % 360
    return 360 - d if d > 180 else d

def one(rel, k, TR):
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=240, plugins=[os.path.join(PLUG, "c47menu.asi")])
    try:
        g.advance(8.0 + DELAY); g._hero = 0
        g.p.write(g._vdt, struct.pack("<d", 1.0 / FPS))
        if getattr(g, "scripts", 0) < 16: print("scripts compiled:", getattr(g, "scripts", "?")); return None
        ch = {}
        for t in g.characters():
            if t != g.hero() and "Heli" not in J.state(g, t): ch.setdefault(T.name_of(g, t), t)
        A, B = ch.get("ColumbianSoldier_01"), ch.get("ColumbianSoldier_02")
        if not (A and B): print("no paired guards"); return None
        g.capture_log(); g.take_log()
        bm, bp = g.remote.alloc(bytes(48)), g.remote.alloc(bytes(48))
        a0 = g.char_pos(A); seen = False
        alert = lambda: any(w in J.state(g, X) for X in (A, B) for w in ("Attack", "Dist", "Hunt"))
        for j in range(8):
            aj = math.radians(90 * j)
            T.place(g, (a0[0] + 1000 * math.cos(aj), a0[1] + 150, a0[2] + 1000 * math.sin(aj)))
            for _ in range(12):
                g.advance(0.25)
                if alert(): seen = True; break
            if seen: break
        if not seen: print("dir %d: not alerted" % k); return None
        h = g.hero_pos(); a = math.radians(k)
        goal = (a0[0] + J.OFF_CM * math.cos(a), a0[2] + J.OFF_CM * math.sin(a))
        chars = [t for t in g.characters() if t != g.hero() and "Heli" not in J.state(g, t)
                 and T.hdist(g.char_pos(t), a0) < 10000]
        prev = {}; slow = {}; R = {}; TR_ = {t: [] for t in chars}
        for t in chars: R[t] = dict(stops=0, mov=0, back=0, tmin=1e9, tin=0, hunt=0, close=0, hstops=0, still=0)
        pairs = 0; samples = 0
        steps = 20 + 100; lat = Lat(g, chars); logs = []
        for s in range(steps):
            if s < 20:
                f = (s + 1) / 20.0
                T.place(g, (h[0] + (goal[0] - h[0]) * f, h[1] + 150, h[2] + (goal[1] - h[2]) * f))
            for _ in range(5): g.advance(0.05); ls = g.take_log(); logs += ls; lat.feed(ls)
            P = g.hero_pos(); now = g.time(); act = []; was = set(prev)
            for t in chars:
                try: pos = g.char_pos(t)
                except OSError: continue
                st = J.state(g, t); hunting = any(w in st for w in ("Hunt", "NoPath", "Dist", "Attack")) and T.hdist(pos, P) > 800
                if TRACE and t in prev: TR_[t].append((round(math.hypot(pos[0]-prev[t][0], pos[2]-prev[t][2])/25), st.split('.')[-1][:5], round(T.hdist(pos,P)/100), round(now,1)))
                if t in prev and hunting:
                    dx, dz = pos[0] - prev[t][0], pos[2] - prev[t][2]; sp = math.hypot(dx, dz) / 0.25   # cm/s
                    r = R[t]; r["hunt"] += 1; hs = "Hunt" in st
                    if sp < 40:
                        slow[t] = slow.get(t, 0) + 0.25
                        if slow[t] > 0.3: r["still"] += 1     # sample inside a stop (> 0.3 s)
                        if abs(slow[t] - 0.5) < 0.01:
                            r["stops"] += 1        # 2 samples = > 0.3 s
                            if hs: r["hstops"] += 1
                    else: slow[t] = 0
                    if sp > 100:
                        y = yaw_of(g, t, bm, bp)
                        if y is not None:
                            r["mov"] += 1
                            if adiff(y, math.degrees(math.atan2(dx, dz))) > 120: r["back"] += 1
                    d = min(math.hypot(pos[0] - x, pos[2] - z) for x, z in TR)
                    if d < r["tmin"]: r["tmin"] = d
                    if d < 60 and sp > 100: r["tin"] += 1
                elif not hunting: slow[t] = 0
                prev[t] = pos
                if hunting: act.append((pos, T.name_of(g, t), st.split('.')[-1], int(sp) if t in was else -1, T.hdist(pos, P) / 100))
            if act: samples += 1
            near = [(a, b, T.hdist(a[0], b[0])) for i, a in enumerate(act) for b in act[i + 1:] if T.hdist(a[0], b[0]) < 100]
            pairs += bool(near)
            PAIRLOG.extend((k, round(s * 0.25, 2)) + a[1:4] + b[1:4] + (round(d), round(a[4])) for a, b, d in near)
        print("   'unable to locate object 0' lines: %d" % sum(1 for l in logs if "unable to locate object 0" in l))
        if TRACE:
            for t in chars:
                if R[t]["hunt"]:
                    print(T.name_of(g, t), " ".join("%d%s" % (v, s[0]) for v, s, d, tt in TR_[t]))
                    if "--times" in sys.argv: print("   ", " ".join("%.1f:%d%s" % (tt, v, s[0]) for v, s, d, tt in TR_[t]))
            print("\n".join(l.strip() for l in logs if "RRHUNT" in l or "RRDBG" in l)[:3000])
            print("\n".join(l.strip() for l in logs if "RRDBG lat" in l))
        tot = {x: sum(R[t][x] for t in R) for x in ("stops", "hstops", "mov", "back", "tin", "hunt", "still")}
        tmin = min(R[t]["tmin"] for t in R if R[t]["hunt"]) if any(R[t]["hunt"] for t in R) else -1
        print("dir %3d: still %.1f s, guards hunting %d, hunting samples %d, stops %d (in HuntTarget %d), moving %d backwards %d (%.0f%%), trunk min %.0f cm, "
              "<60cm samples %d, pair<1m %d of %d" % (k, tot["still"] * 0.25, sum(1 for t in R if R[t]["hunt"]), tot["hunt"], tot["stops"], tot["hstops"], tot["mov"], tot["back"],
              100.0 * tot["back"] / max(1, tot["mov"]), tmin, tot["tin"], pairs, samples))
        print("        order to 1 m moved: %s" % lat.when)
        return tot, tmin, pairs, samples, lat.out, lat.stood
    finally:
        g.close()

def main():
    path, rel = headless.private_level("C4_ColombianRainForest"); bad = 0
    if not J.STOCK: stamp(T.H)
    J.make_level(path)
    TR = trunks(); print("trunk objects:", len(TR))
    try:
        os.makedirs(PLUG, exist_ok=True)
        shutil.copy2(T.ASI, os.path.join(PLUG, "c47menu.asi"))
        with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(T.INI)
        with open(os.path.join(PLUG, "c47hunt.ini"), "w") as f: f.write("" if J.STOCK else T.H.ini_text(True, T.FRESH, ("C4_1",)))   # the walkable points
        res = [r for r in (one(rel, k, TR) for k in DIRS) if r]
        if res:
            S = lambda x: sum(r[0][x] for r in res)
            print("TOTAL %d dirs: still %.0f s, stops %d (%.1f per dir, %d in HuntTarget), backwards %d of %d moving (%.1f%%), moving %d of %d hunting samples, trunk min %.0f cm, <60cm samples %d, "
                  "pair<1m samples %d of %d" % (len(res), S("still") * 0.25, S("stops"), S("stops") / len(res), S("hstops"), S("back"), S("mov"),
                  100.0 * S("back") / max(1, S("mov")), S("mov"), S("hunt"), min(r[1] for r in res), S("tin"), sum(r[2] for r in res), sum(r[3] for r in res)))
        if not J.STOCK:
            lat = sorted(v for r in res for v in r[4]); med = lat[len(lat) // 2] if lat else 99.0
            bad = med >= MOVE_S or len(lat) < 5
            print("%s order to 1 m moved: median %.2f s (rule < %.1f) of %d orders at %g fps, %d longer than 1.5 s"
                  % ("FAIL" if bad else "ok  ", med, MOVE_S, len(lat), FPS, sum(v > 1.5 for v in lat)))
            st = sorted(v for r in res for v in r[5])
            if st: print("     of these, given to a guard who stood: median %.2f s of %d" % (st[len(st) // 2], len(st)))
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
