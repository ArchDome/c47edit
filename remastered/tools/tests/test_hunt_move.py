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
Prints numbers only (no pass/fail on them); --stock = the stock Guard.sdl. --dirs=0,90 picks directions.
Facing: the character's vfunc 0x190 matrix as levelmap._live_yaw reads it.
"""
import math, os, shutil, struct, sys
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

TRACE = '--trace' in sys.argv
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
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=240, plugins=[os.path.join(T.PLUG, "c47menu.asi")])
    try:
        g.advance(8.0); g._hero = 0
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
        steps = 20 + 100
        for s in range(steps):
            if s < 20:
                f = (s + 1) / 20.0
                T.place(g, (h[0] + (goal[0] - h[0]) * f, h[1] + 150, h[2] + (goal[1] - h[2]) * f))
            g.advance(0.25)
            P = g.hero_pos(); now = g.time(); act = []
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
                if hunting: act.append(pos)
            if act: samples += 1
            if any(T.hdist(act[i], act[j]) < 100 for i in range(len(act)) for j in range(i + 1, len(act))): pairs += 1
        logs = g.take_log() if hasattr(g, "take_log") else []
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
        return tot, tmin, pairs, samples
    finally:
        g.close()

def main():
    path, rel = headless.private_level("C4_ColombianRainForest")
    J.make_level(path)
    TR = trunks(); print("trunk objects:", len(TR))
    try:
        os.makedirs(T.PLUG, exist_ok=True)
        shutil.copy2(T.ASI, os.path.join(T.PLUG, "c47menu.asi"))
        with open(os.path.join(T.PLUG, "c47menu.ini"), "w") as f: f.write(T.INI)
        with open(os.path.join(T.PLUG, "c47hunt.ini"), "w") as f: f.write("" if J.STOCK else T.H.ini_text(True, T.FRESH, ("C4_1",)))   # the walkable points
        res = [r for r in (one(rel, k, TR) for k in DIRS) if r]
        if res:
            S = lambda x: sum(r[0][x] for r in res)
            print("TOTAL %d dirs: still %.0f s, stops %d (%.1f per dir, %d in HuntTarget), backwards %d of %d moving (%.1f%%), moving %d of %d hunting samples, trunk min %.0f cm, <60cm samples %d, "
                  "pair<1m samples %d of %d" % (len(res), S("still") * 0.25, S("stops"), S("stops") / len(res), S("hstops"), S("back"), S("mov"),
                  100.0 * S("back") / max(1, S("mov")), S("mov"), S("hunt"), min(r[1] for r in res), S("tin"), sum(r[2] for r in res), sum(r[3] for r in res)))
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

if __name__ == "__main__":
    main()
