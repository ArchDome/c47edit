"""Game test (needs a game slot; RUN_ALONE; makes real sound): a guard's footsteps are heard and are accurate (owner
12-23, Q56; build switches step_even / step_reach, tools/rr_steps.py).

1. Built data: in the test install's C2_2 every step sound has p2 (near distance) >= rr_steps.REACH_M and every surface's
   variants are evened (spread in dB smaller than stock, or equal where stock is already even).
2. Live, C2_2 harbour: DSOAL is installed into the test install for the run (as the eax_reverb switch does for
   players; uninstalled after, even on failure), music off for the run (Hitman.cfg MusicVol, put back after). 47 in a
   harbour guard's clothes (god 1) stands LATERAL_M beside PatrolL2's path, AHEAD_M ahead of him; the game's own
   output is recorded (tools/procloop.py: this process only) for SECS while the patroller walks past. Steps are found
   with a matched filter of the level's own step waves (tools/step_waves.py). His surface is read from the level: the
   floor texture under his logged path -> its material (MATL) -> the shoe map (MMPS) -> the sound set's waves (SETC);
   C2_2: stone, with some wooden sleepers and rails. Only hits of that surface that fit a walk count (gait()): he is
   moving, and another hit lies one step before / after on the other foot or two steps on the same foot. Then, against his
   distance from 47 and side:
   - the recording has no holes (digital silence). Without this the test blamed the footsteps for its own harness on
     12-24: headless's muter and the recorder's un-mute took turns, 0.3 s of every 0.5 s was silent, and each edge is
     a click that matches Steps_Wood_R2 (61 "wood steps" on stone).
   - found near (< 4.5 m), mid (4.5-7 m) and far (7-10.5 m): >= MIN_HITS each
   - level falls with distance: median near > median mid > median far
   - left / right: where he is > 1.5 m to one side, >= 75 % of steps are louder on that side
   - far steps are loud enough: median far level >= FAR_MIN_DB (dB re the stored wave; stock p2 1.7 is ~6 dB lower)
--stock: a private copy of the test install's C2_2 with the stock step volumes / p2 (expected FAIL at 1 and at the far
level; measured 12-23: p2 / evened / far level red, the rest green). A 1.5 s harbour sound to his right (about t 13.6
and 20.6 s) matches Steps_Concrete_R3 three times, always the right foot: gait() drops it. Recording + hits: tools/test-results/footstep_audibility/<mod|stock>.wav / .json (local only).
"""
import collections, json, math, os, re, shutil, struct, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(TOOLS, "installer"))
import headless, walklib, procloop, step_waves, rr_steps, levelmap, c47spk as S
import rr_sd_sounds as R, rr_extra_sounds as X
import c47rr_install as I
from test_suspicion_disguise import dress

RUN_ALONE = True        # swaps dsound.dll (DSOAL) and Hitman.cfg's MusicVol in the shared test install for the run
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]     # tests/mutate.py: stock step volumes / p2 must fail
OUT = os.path.join(TOOLS, "test-results", "footstep_audibility")
CH = "C2_RotterdamHarbor"; LEVEL = CH + "/C2_2.zip"; WHO = "PatrolL2"
LATERAL_M = 2.5; AHEAD_M = 10.0; SECS = 24.0
NEAR, MID, FAR = (0.0, 4.5), (4.5, 7.0), (7.0, 10.5)
MIN_HITS = 2
FAR_MIN_DB = -33.5      # between the measured far medians (12-23): mod -31.1 dB, stock -36.1 dB (paired: +6.0 dB)
SIDE_SHARE = 0.75
STEP_S = (0.35, 0.80)   # a walk's time from one foot to the other lies in here (PatrolL2: 0.57 s)
STEP_TOL = 0.08         # how far one step may be off the recording's own step time (measured 0.53-0.60)
WALKS_MPS = 0.4         # slower than this he stands

class Sw:
    def on(self, k): return True

def spread_db(vols):
    v = [x for x in vols if x > 0]
    return 20 * math.log10(max(v) / min(v)) if v else 0.0

def built_check(zpath, checks):
    mod = rr_steps.table(S.Level(zpath))
    stock = rr_steps.table(S.Level(os.path.join(C47, "Hitman Codename 47 GOG FRESH", CH, "C2_2.zip")))
    p2s = sorted(set(round(p, 2) for v, p in mod.values()))
    by = {}
    for n, (v, p) in mod.items(): by.setdefault(rr_steps.surface(n), [[], []])[0].append(v)
    for n, (v, p) in stock.items(): by.setdefault(rr_steps.surface(n), [[], []])[1].append(v)
    worse = [s for s, (m, st) in by.items() if spread_db(st) > 1.0 and spread_db(m) >= spread_db(st) - 0.5]
    print("1. built C2_2: %d step sounds, p2 %s; spread dB (mod / stock): %s" % (len(mod), p2s,
          ", ".join("%s %.1f/%.1f" % (s, spread_db(m), spread_db(st)) for s, (m, st) in sorted(by.items()))))
    checks["1 step p2 >= %.1f m" % rr_steps.REACH_M] = bool(mod) and min(p for v, p in mod.values()) >= rr_steps.REACH_M - 0.01
    checks["1 variants evened"] = bool(mod) and not worse

def play(level_rel, tag):
    """Records the patroller's pass; returns (pcm, log)."""
    g = headless.Game(level_rel, cmds=["god 1"], lock=True, sound=True, timeout=600)
    try:
        g.advance(3.0)
        w = walklib.Walk(g, lambda *a: 0, os.path.join(headless.GAME, LEVEL), log=lambda *a: None)
        dress(g, "HarbourGuard"); g.advance(0.5)
        chars = w.chars(); t = chars[WHO]
        p0 = np.array(g.char_pos(t)); g.advance(2.0); p1 = np.array(g.char_pos(t)); v = (p1 - p0) / 2.0
        sp = float(np.linalg.norm(v[[0, 2]]))
        print("  %s at %s moving %.0f cm/s" % (WHO, np.round(p1), sp), flush=True)
        u = v / sp if sp > 1 else np.array([1.0, 0, 0]); side = np.array([-u[2], 0.0, u[0]])
        spot = p1 + u * AHEAD_M * 100 + side * LATERAL_M * 100; spot[1] = p1[1] + 10
        w.place(spot); g.advance(0.5)
        print("  47 at %s, %.1f m from %s" % (np.round(w.pos()), w.dist(g.char_pos(t)) / 100, WHO), flush=True)
        dt = struct.unpack("<d", g.p.read(g._vdt, 8))[0]
        rec = procloop.ProcLoop(g.p.pid).start(); time.sleep(0.3)
        log = []; wall0 = time.time()
        for i in range(int(SECS / dt)):
            g.step(1)
            if i % 3 == 0:
                log.append({"a": rec.now(), "hero": list(map(float, w.pos())), "yaw": float(g.hero_yaw()),
                            "who": list(map(float, g.char_pos(t)))})
            lag = (i + 1) * dt - (time.time() - wall0)
            if lag > 0: time.sleep(lag)
        time.sleep(0.3); pcm = rec.stop()
        print("  recorded %.1f s, peak %.3f, sessions unmuted %d" % (len(pcm) / procloop.RATE, float(np.abs(pcm).max()) if len(pcm) else 0, rec.unmuted), flush=True)
        return pcm, log
    finally:
        g.close()

def floor_surface(zpath, log):
    """(surface his steps play, {(texture, material): log points}) from the level's data at his logged path: the topmost
    textured face within 80 cm of his feet, its texture's material, and the sounds of the Shoe_L / Shoe_R sets for it."""
    u = lambda b: struct.unpack("<I", b)[0]; st = lambda b: b.split(b"\0")[0].decode("latin-1")
    lev = levelmap.Level(zpath); T = levelmap.triangles(lev)[0].astype(np.float64)
    m = lev.lv.root.find("LTAM").multidata; mat = {st(m[i]).lower(): st(m[i + 1]) for i in range(0, len(m) - 2, 3)}
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; under = collections.Counter()
    for r in log[::3]:
        x, y, z = r["who"]
        edge = lambda p, q: (q[:, 0] - p[:, 0]) * (z - p[:, 2]) - (q[:, 2] - p[:, 2]) * (x - p[:, 0])
        s = np.stack([edge(A, B), edge(B, C), edge(C, A)]); area = s.sum(0)
        i = np.where(((s >= 0).all(0) | (s <= 0).all(0)) & (np.abs(area) > 1e-3) & (lev.tri_tex >= 0))[0]
        h = (s[1, i] * A[i, 1] + s[2, i] * B[i, 1] + s[0, i] * C[i, 1]) / area[i]; ok = np.abs(h - y) < 80
        if ok.any():
            n = lev.texn.get(int(lev.tri_tex[i[ok][np.argmax(h[ok])]]), "?"); under[(n, mat.get(n.lower(), "Undefined"))] += 1
    by = collections.Counter()
    for (n, mt), k in under.items(): by[mt] += k
    if not by: return None, {}
    material = by.most_common(1)[0][0]
    _, types, sndr = R.audio(lev.lv); sm = sndr.multidata; name = {u(sm[i]): st(sm[i + 1]) for i in range(1 if len(sm) % 2 else 0, len(sm) - 1, 2)}
    sets = {i: types["SETC"].subchunks[o] for o, i, n, p in X.sets_of(types["SETC"])}
    mm = types["MMPS"].multidata; found = collections.Counter()
    for i in range(2, len(mm) - 4, 5):
        a, b = name.get(u(mm[i + 3])), name.get(u(mm[i + 4]))
        if a in ("Shoe_L", "Shoe_R") and b == material:
            for k in X._set_members(sets[u(mm[i + 2])]):
                if name.get(k, "").startswith(rr_steps.PREFIX): found[rr_steps.surface(name[k])] += 1
    return (found.most_common(1)[0][0] if found else None), dict(under)

def gait(rows, log):
    """The hits that fit a walk: (rows kept, step time). One wave per 0.2 s (the strongest), he is moving, and a second
    hit lies one step away on the other foot or two steps away on the same foot. The step time is the recording's own
    (median gap between neighbours on different feet), so a changed walking pace does not break it."""
    ts = np.array([r["a"] for r in log]); p = np.array([r["who"] for r in log])[:, [0, 2]] / 100
    def speed(t):
        i, j = np.searchsorted(ts, [t - 0.4, t + 0.4]); i = min(i, len(ts) - 2); j = max(min(j, len(ts) - 1), i + 1)
        return float(np.linalg.norm(p[j] - p[i])) / max(ts[j] - ts[i], 1e-3)
    foot = lambda r: r["name"].rsplit("_", 1)[1][0]
    one = [r for r in rows if speed(r["t"]) >= WALKS_MPS and not any(q["z"] > r["z"] and abs(q["t"] - r["t"]) < 0.2 for q in rows)]
    gaps = [b["t"] - a["t"] for a, b in zip(one, one[1:]) if foot(a) != foot(b) and STEP_S[0] <= b["t"] - a["t"] <= STEP_S[1]]
    if len(gaps) < 3: return [], None
    step = float(np.median(gaps))
    fits = lambda a, b: abs(abs(a["t"] - b["t"]) - (step if foot(a) != foot(b) else 2 * step)) <= STEP_TOL * (1 if foot(a) != foot(b) else 1.5)
    return [r for r in one if any(q is not r and fits(r, q) for q in one)], step

def analyse(pcm, log, waves, surf):
    """(the patroller's steps, hits on his surface, all hits, step time)"""
    hits = step_waves.find_steps(pcm, procloop.RATE, waves)
    ts = np.array([r["a"] for r in log]); rows = []
    for t, name, lv, lr, z in hits:
        r = log[int(np.clip(np.searchsorted(ts, t), 0, len(log) - 1))]
        rel = (np.array(r["who"]) - np.array(r["hero"]))[[0, 2]] / 100; y = math.radians(r["yaw"])
        # 47's yaw = atan2 of his matrix's first row (headless.obj_yaw), which points where he faces; (-sin, cos) is
        # his right side: calibrated on the Q56 probe (steps louder on the right while lat > 0)
        lat = float(rel @ np.array([-math.sin(y), math.cos(y)]))
        rows.append({"t": t, "name": name, "db": lv, "lr": lr, "z": z, "d": float(np.linalg.norm(rel)), "lat": lat})
    his = [r for r in rows if rr_steps.surface(r["name"]) == surf]; kept, step = gait(his, log)
    return kept, len(his), len(rows), step

def dsound_holders():
    """Processes with a dsound.dll loaded (any folder), as tasklist /m prints them."""
    import subprocess
    try: out = subprocess.run(["tasklist", "/m", "dsound.dll", "/fo", "csv", "/nh"], capture_output=True, text=True, timeout=30).stdout
    except Exception as e: return "tasklist failed: %s" % e
    return "; ".join(l.split(",")[0].strip('"') + " " + l.split(",")[1].strip('"') for l in out.splitlines() if l.count(",") >= 1) or "none"

def uninstall_dsoal(game, failing):
    """The game folder's dsound.dll back to the widescreen loader. Mutate 12-23: twice it stayed locked for the whole
    60 s after the game had closed (holder unknown), and that PermissionError hid the run's own outcome. Now: up to 3
    minutes, the processes holding a dsound.dll are printed, and while another error is already on its way out this
    one is only printed (the test fails anyway)."""
    for attempt in range(90):
        try: I.eax_reverb(game, None, uninstall=True); return
        except PermissionError as e:
            if attempt in (0, 89): print("  dsound.dll locked (try %d): %s; holders: %s" % (attempt + 1, e, dsound_holders()), flush=True)
            if attempt == 89:
                print("  DSOAL STILL INSTALLED in %s: run the eax_reverb uninstall by hand" % game, flush=True)
                if failing: return
                raise
            time.sleep(2)

def main():
    os.makedirs(OUT, exist_ok=True); checks = {}; tag = "stock" if STOCK else "mod"
    game = headless.GAME; zpath = os.path.join(game, LEVEL); rel = LEVEL; private = None
    if STOCK:
        stock = rr_steps.table(S.Level(os.path.join(C47, "Hitman Codename 47 GOG FRESH", CH, "C2_2.zip")))
        def build(p):
            lv = S.Level(zpath); n = rr_steps.restore(lv, stock); lv.save(p); print("  stock copy: %d step sounds put back" % n)
        private, rel = headless.cached_level(CH, build, key=("footstep_audibility", 1), depends=[zpath, os.path.join(TOOLS, "rr_steps.py")])
        built_check(private, checks)
    else:
        built_check(zpath, checks)
    waves = step_waves.step_waves(zpath, game)
    cfg = os.path.join(game, "Hitman.cfg"); cfg_keep = open(cfg, "rb").read()
    ini = os.path.join(game, "alsoft.ini"); ini_keep = open(ini, "rb").read() if os.path.exists(ini) else None
    pcm = log = None
    try:
        I.DATA = os.path.join(C47, "mod")
        I.eax_reverb(game, Sw())
        if os.path.exists(ini): os.remove(ini)                 # OpenAL Soft defaults (plain stereo)
        open(cfg, "wb").write(re.sub(rb'MusicVol="\d+"', b'MusicVol="0"', cfg_keep))
        print("2. live %s (%s), DSOAL installed, music off" % (LEVEL, tag), flush=True)
        pcm, log = play(rel, tag)
    finally:
        open(cfg, "wb").write(cfg_keep)
        uninstall_dsoal(game, failing=sys.exc_info()[0] is not None)
        if os.path.exists(ini) and ini_keep is None: os.remove(ini)
        elif ini_keep is not None: open(ini, "wb").write(ini_keep)
        if private:
            try: os.remove(private)
            except OSError: pass
        print("  DSOAL removed, Hitman.cfg put back", flush=True)
    procloop.write_wav(os.path.join(OUT, tag + ".wav"), pcm)
    gone = procloop.holes(pcm); checks["2 recording without holes"] = len(pcm) > 0 and not gone
    if gone: print("  RECORDING BROKEN: %d silent holes, %.1f s in all, first at %.2f s: the sound was muted or broke off, the step checks mean nothing" % (
        len(gone), sum(b for a, b in gone), gone[0][0]))
    surf, under = floor_surface(zpath, log)
    print("  floor under %s: %s -> %s steps" % (WHO, ", ".join("%s (%s) x%d" % (n, mt, k) for (n, mt), k in sorted(under.items(), key=lambda e: -e[1])), surf))
    checks["2 his floor's steps known"] = surf is not None
    rows, nsurf, nall, step = analyse(pcm, log, waves, surf)
    json.dump({"surface": surf, "hits": rows, "log": log}, open(os.path.join(OUT, tag + ".json"), "w"))
    print("  %d step hits, %d on %s (his surface), %d fit his walk (a step every %s s)" % (nall, nsurf, surf, len(rows), "%.2f" % step if step else "?"))
    for r in rows: print("   t %5.2f %-20s %6.1f dB  L-R %+5.1f  d %4.1f m  lat %+4.1f  z %.0f" % (r["t"], r["name"], r["db"], r["lr"], r["d"], r["lat"], r["z"]))
    med = {}
    for nm, (a, b) in (("near", NEAR), ("mid", MID), ("far", FAR)):
        sel = [r["db"] for r in rows if a <= r["d"] < b]
        med[nm] = float(np.median(sel)) if sel else None
        print("  %-4s %4.1f-%4.1f m: %2d steps, median %s dB" % (nm, a, b, len(sel), "%.1f" % med[nm] if sel else "-"))
        checks["2 found %s" % nm] = len(sel) >= MIN_HITS
    m = [med[k] for k in ("near", "mid", "far")]
    checks["2 level falls with distance"] = None not in m and m[0] > m[1] > m[2]
    sided = [r for r in rows if abs(r["lat"]) > 1.5 and abs(r["lr"]) > 0.5]
    right = sum((r["lr"] < 0) == (r["lat"] > 0) for r in sided)
    print("  side: %d of %d steps louder on his side" % (right, len(sided)))
    checks["2 left / right matches his side"] = len(sided) >= 4 and right >= SIDE_SHARE * len(sided)
    checks["2 far steps >= %.0f dB" % FAR_MIN_DB] = med["far"] is not None and med["far"] >= FAR_MIN_DB
    for k, v in checks.items(): print("  %-40s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
