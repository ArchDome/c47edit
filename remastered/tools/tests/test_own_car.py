"""Automated headless test: 47's own car stands beside him in C1_4 and he can leave with it (feature own_car_exit, tools/rr_own_car.py;
owner, 2026-12-25). Needs a TEST install built with the feature.

static (always, alone with `--static`): on the built C1_4 (or, before a build has it, a copy of it with the feature put in): the car is C1_2's, with its
  textures, on the road, clear of trees, fence, walls and Smith's way; 47's start is outside the exit box and inside the box round the
  start; both boxes watch and tell only 47; nothing else in the level moved or changed; the script asks the four objectives for car and
  boat alike and leaves out only the boat's cut scene for the car.
game: the real route into C1_4, 47 god + invisible, no key but the walking ones.
  1. mission start: standing there 20 s, then walking straight up to the car and standing at it 5 s: no laptop, the mission runs.
  2. five times 12 m away and back to the car with something open (the fifth: three of four done): no laptop, the mission runs, he walks on.
     (The status page closed a second time crashes the game, an old fault: so the car never brings it up. A build from before
     2026-12-26 must FAIL here.)
  3. F5 and F9 beside the car, after the third visit: he is back at the car, no laptop; the next visits as before.
  4. all four done: the mission ends as a success at the car, without the boat's cut scene.
boat (a second game; alone with `--boat`): the car with nothing done (nothing), the boat with nothing done (page), all four done, then from the
  dock into the boat's box: the mission ends as a success, WITH the boat's cut scene (the visit at the car must not be remembered).
`--stock`: the level without the feature in the built one: must FAIL at the static part and at 2.
"""
import math, os, re, shutil, struct, sys, tempfile, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import numpy as np
import c47lvl as L, rr_own_car as R

STATIC = "--static" in sys.argv; STOCK = "--stock" in sys.argv
RUN_ALONE = True
MUTATE = [("feature_off", "own_car_exit")]
ROOT = os.path.dirname(TOOLS)
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")
BUILD = os.environ.get("C47_GAME") or os.path.join(ROOT, "build", "Hitman Codename 47 TEST")
FLAGS = ("StatusJade", "StatusSafeCombination", "StatusSafeLocation", "StatusHong")


def worlds(lv):
    """{object id: 4 x 4 row matrix}"""
    out = {}
    def get(o):
        if o.id not in out:
            m = np.eye(4); m[:3, :3] = L.get_rot(lv, o); m[3, :3] = L.get_pos(lv, o); p = L.parent_of(lv, o)
            out[o.id] = m @ get(p) if p is not None else m
        return out[o.id]
    for o in lv.objects: get(o)
    return out


def corners(lv, o, w):
    import c47mesh as M
    v = np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").reshape(-1, 3).astype(float); return v @ w[:3, :3] + w[3, :3]


def inside(p, w, half): return bool((abs((np.asarray(p, float) - w[3, :3]) @ np.linalg.inv(w[:3, :3])) <= np.asarray(half)).all())


def static_checks():
    import c47mesh as M
    out = []; ck = lambda n, ok: out.append((n, bool(ok)))
    built = os.path.join(BUILD, "C1_HongKong", "C1_4.zip"); base, rep = (built, BUILD) if os.path.exists(built) else (os.path.join(FRESH, "C1_HongKong", "C1_4.zip"), FRESH)
    have = zipfile.ZipFile(base).read(R.SCRIPT).find(R.BOX.encode()) >= 0; before = None; tmp = None
    if not have and not STOCK:
        tmp = tempfile.mkdtemp(dir=os.path.join(ROOT, "build")); z = os.path.join(tmp, "C1_4.zip"); shutil.copy2(base, z)
        before = L.open_level(base, rep); R.apply_zip(z, FRESH, rep); script = R.patch(zipfile.ZipFile(base).read)[R.SCRIPT]
    else: z = base; script = zipfile.ZipFile(z).read(R.SCRIPT)
    print("static: %s" % ("the built level" if have or STOCK else "the feature put into a copy of %s (this build has it not yet)" % os.path.relpath(base, ROOT)))
    lv = L.open_level(z, rep); W = worlds(lv); by = {L.path_of(o): o for o in lv.objects}
    car, box, near = by.get(R.ROOM + "/" + R.NAME), by.get("CheckInsideBoxes/" + R.BOX), by.get("CheckInsideBoxes/" + R.NEAR)
    ck("car, exit box and start box are in the level", car and box and near)
    if car and box and near:
        hero = by[R.START]; h = W[hero.id][3, :3]; parts = [o for o in lv.objects if o.path == car.path + [car.name]]
        src = L.open_level(os.path.join(FRESH, *R.DONOR.split("/")), FRESH); sc = [o for o in src.objects if o.path[-1:] == [R.CAR]]
        same = all(M.mesh_raw(lv, a)["verts"] == M.mesh_raw(src, b)["verts"] for a, b in zip(parts, sc))
        ck("the car is C1_2's: body and four wheels", [o.name for o in parts] == [o.name for o in sc] and len(parts) == 5 and same)
        ids = set(L._texmap(L.packs(lv)["PAL"])); used = {struct.unpack_from("<6H", f, i)[2] for o in parts for f in [M.mesh_raw(lv, o)["ftx"]] for i in range(0, len(f), 12)}
        ck("its textures are in the level's pack", used and used <= ids)
        v = np.concatenate([corners(lv, o, W[o.id]) for o in parts]); road = -20.0
        ck("its wheels stand on the road (%.0f, road %.0f)" % (v[:, 1].min(), road), abs(v[:, 1].min() - road) < 4)
        w = W[car.id]; loc = (h - w[3, :3]) @ np.linalg.inv(w[:3, :3]); gap = math.hypot(max(abs(loc[0]) - R.HALF[0], 0), max(abs(loc[2]) - R.HALF[1], 0))
        ck("47 starts beside it (%.1f m from its side, C1_3 1.5)" % (gap / 100), 100 < gap < 200)
        # everything solid between 5 and 140 cm above the road, sampled along the edges of its faces
        hit = set()
        for o in lv.objects:
            if o.path[:1] in (["<clip>"], ["Characters"]) or o in parts or o.classname != "ZSTDOBJ" or not M.has_mesh(lv, o): continue
            c = W[o.id][3, :3]; m = M.mesh_raw(lv, o)
            if not m["verts"]: continue
            p = corners(lv, o, W[o.id]); lo, hi = p.min(0), p.max(0)
            if hi[0] < v[:, 0].min() or lo[0] > v[:, 0].max() or hi[2] < v[:, 2].min() or lo[2] > v[:, 2].max() or hi[1] < road + 5 or lo[1] > road + 160: continue
            idx = [np.frombuffer(m[k], "<u2").reshape(-1, n) // 2 for k, n in (("quads", 4), ("tris", 3)) if m[k]]
            for face in (f for a in idx for f in a):
                a = p[face]; b = np.roll(a, -1, 0); e = np.concatenate([a + (b - a) * t for t in np.linspace(0, 1, 60)])
                e = (e[(e[:, 1] > road + 5) & (e[:, 1] < road + 160)] - w[3, :3]) @ np.linalg.inv(w[:3, :3])
                if len(e) and ((abs(e[:, 0]) < R.HALF[0]) & (abs(e[:, 2]) < R.HALF[1])).any(): hit.add(o.name)
        ck("no tree, kerb, fence or wall in it %s" % sorted(hit), not hit)
        ck("47's start is outside the exit box", not inside(h, W[box.id], R.BOX_HALF)); ck("... and inside the box round the start", inside(h, W[near.id], R.NEAR_HALF))
        ck("the exit box lies all round the car", all(inside(p, W[box.id], R.BOX_HALF) for p in v))
        ck("both boxes send their own name (the boat's box sends 'Ground')", all(o.dbl.entries[R.BY_NAME][2] == 1 for o in (box, near)))
        ck("both boxes watch 47 and tell 47", all([e[2] for e in o.dbl.entries if e[0] == 8] == [hero.id] * 2 for o in (box, near)))
        import rr_smith_escape as SM
        far = min(math.hypot(x - w[3, 0], zz - w[3, 2]) for x, _, zz, *_ in SM.ROUTE)
        ck("Smith's way stays %.0f m off" % (far / 100), far > 2000)
        if before is not None:
            wb = worlds(before); pb = {}; pa = {}
            for d, l, ww in ((pb, before, wb), (pa, lv, W)):
                for o in l.objects: d.setdefault(L.path_of(o), []).append((o.classname, tuple(ww[o.id].round(2).ravel()), [str(e[2]) for e in o.dbl.entries if e[0] in (2, 3, 4)]))
            new = set(pa) - set(pb); ck("nothing else in the level moved or changed", len(new) == 8 and all("RR_OwnCar" in n for n in new) and all(pa.get(k) == x for k, x in pb.items()))
    t = re.sub(r"//[^\n]*", "", script.decode("latin-1").replace("\r\n", "\n")); st = re.search(r"state PlayCutSeq_Boat\(\).*?\n\t}\n", t, re.S).group(0)
    i = [st.find(s) for s in ("if ( b1 && b2 && b3 && b4 )", '"SetMissionStatus", 1', "if (!bRRCar)", '"CutSequence_Start"', '"ExitBoxActivated"')]
    ck("one set of conditions for car and boat, only the boat's cut scene depends on which", -1 not in i and i == sorted(i) and st.count("bRRCar") == 1)
    ck("something open: the status page, and the next visit counts again", re.search(r'"ExitBoxActivated" \);\n\s*bDone = false;', st))
    ck("the car does not count before he has been away", re.search(r'== "%s"\)\s*{\s*bRRAtCar = true;\s*if \(Com.GetSceneInt\("RR_CarLeft"\) == 0\)\s*{\s*bRRSkip = true;' % R.BOX, t) and "!bDone && !bRRSkip" in t)
    car_part = t[t.find('== "%s")' % R.BOX):t.find("if ( !bDone && !bRRSkip )")]
    ck("the car does nothing while one of the four objectives is open", all('GetSceneInt("%s") == 0' % n in car_part for n in FLAGS))
    if tmp: shutil.rmtree(tmp, ignore_errors=True)
    return out


def main():
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    checks = dict(static_checks())
    if not STATIC and (STOCK or all(checks.values())):
        if "--boat" not in sys.argv: game(checks)
        if not STOCK: boat(checks)
    for k, v in checks.items(): print("  %-85s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()) and (STATIC or len(checks) >= (12 if "--boat" in sys.argv else 25)); print("PASS" if ok else "FAIL"); return 0 if ok else 1


def shut(g, laptop):
    """Esc on the status page. Not in its first 3 s: while it still builds up the key is kept and the page closes much later."""
    g.advance(3.0); g.press("esc"); end = g.time() + 12
    while laptop() and g.time() < end: g.advance(0.5)
    g.advance(1.5)


def game(checks):
    import headless, test_checkpoint as tc, test_saves as ts, test_saves_c1_4 as t4, test_saves_scene as tss
    from test_suspicion import place
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    lv = L.open_level(os.path.join(BUILD, "C1_HongKong", "C1_4.zip"), BUILD); start = np.array(L.get_pos(lv, L.parent_of(lv, L.find_path(lv, R.START))))
    (cx, cz), rows = R.place((start[0], start[2])); f, s = np.array(rows[0]), np.array(rows[2]); mid = np.array([cx, start[1], cz])
    front = mid + f * 420.0; away = start + np.array([-600.0, 0.0, 1100.0])     # before the car's front; in the side street, 12 m off
    deg = lambda a, b: math.degrees(math.atan2(b[2] - a[2], b[0] - a[0]))
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI])
    call = lambda name, *a: g.plugin_call(tc.ASI, name, a)
    laptop = lambda: bool(call("c47menu_laptop_up") & 1)
    done = lambda: bool(call("c47menu_rating_screen") & 1)        # the end screen, up only for a mission ended as a success
    def ghost(): g.cmd("god 1"); g.cmd("invisible 1")             # again after every laptop page: the page switches both off

    def walk_up(secs=4.0):
        """From where he stands straight to the car, then he stands there."""
        p = np.array(g.hero_pos()); place(g, p, deg(p, mid)); end = g.time() + secs; up = False
        while g.time() < end and not up: g.hold("forward", 0.2); g.advance(0.1); up = laptop()
        t = g.time() + 5
        while not up and g.time() < t: g.advance(0.5); up = laptop()
        return up

    def visit(name):
        """12 m away, back to the car, 5 s there: no laptop, the mission runs, and he can walk away again."""
        place(g, away); g.advance(1.5); place(g, front, deg(front, mid)); g.advance(0.3); up = walk_up(); st = done(); a = np.array(g.hero_pos())
        at = inside((a[0], mid[1], a[2]), np.vstack([np.c_[np.array(rows), [0, 0, 0]], [*mid, 1]]), R.BOX_HALF)
        g.shot(os.path.join(TOOLS, "test-results", "own_car_%s.png" % name.split()[0]), blank_ok=True); print("  %s: at the car %s, laptop %s, mission over %s" % (name, at, up, st), flush=True); checks[name + ": he is at the car, nothing opens"] = at and not up and not st
        if up: shut(g, laptop); ghost()
        a = np.array(g.hero_pos()); place(g, a, deg(mid, front)); end = g.time() + 2.5
        while g.time() < end: g.hold("forward", 0.2); g.advance(0.1)
        b = np.array(g.hero_pos()); print("     then he walks %.0f cm" % np.linalg.norm(b - a), flush=True); checks[name + ": 47 walks on"] = g.alive() and not laptop() and float(np.linalg.norm(b - a)) > 100
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.cmd("god 1"); g.cmd("invisible 1"); g.advance(20.0)
        g.shot(os.path.join(TOOLS, "test-results", "own_car_start.png"))
        checks["1 standing at the start: nothing happens"] = not laptop() and not done()
        checks["1 straight to the car at the start: nothing happens"] = not walk_up() and not done()
        p = np.array(g.hero_pos()); checks["1 he did reach it"] = inside((p[0], mid[1], p[2]), np.vstack([np.c_[np.array(rows), [0, 0, 0]], [*mid, 1]]), R.BOX_HALF)
        for n in ("2a", "2b", "2c"): visit(n + " nothing done")
        place(g, front, deg(front, mid)); walk_up(); q = np.array(g.hero_pos()); g.press("f5"); tc.run(g, 4.0); loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.take_log(); g.press("f9")
        ok = t4.wait_load(g, call, loads0, "3 saved and loaded"); checks["3 F5 and F9 beside the car: loaded"] = ok
        if not ok: return
        g._hero = 0; g.advance(2.0); ghost(); g.advance(5.0); checks["3 he is back at the car, nothing opens"] = float(np.linalg.norm(np.array(g.hero_pos()) - q)) < 60 and not laptop() and not done()
        visit("3d nothing done, after the load")
        for n in FLAGS[:3]: tss.set_(g, n, 1)
        visit("4a three of four done")
        tss.set_(g, FLAGS[3], 1); g.take_log(); place(g, front, deg(front, mid)); st = False; t0 = g.time(); lines = []
        while g.time() < t0 + 12 and not st and g.alive(): g.hold("forward", 0.2); g.advance(0.1); lines += g.take_log(); st = done()
        g.shot(os.path.join(TOOLS, "test-results", "own_car_end.png"), blank_ok=True)
        cut = [l for l in lines if re.search("cut.?seq.*boat|boat.*cut.?seq", l, re.I)]; print("  4b success %s after %.1f s, cut scene lines %s" % (st, g.time() - t0, cut[:2]))
        checks["4b all done: the mission ends as a success"] = st; checks["4b without the boat's cut scene"] = not cut and g.time() - t0 < 6
    finally: g.close()


def boat(checks):
    """The stock way out still works beside the car's."""
    import headless, test_checkpoint as tc, test_saves_c1_4 as t4, test_saves_scene as tss
    from test_suspicion import place
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[tc.ASI]); call = lambda name, *a: g.plugin_call(tc.ASI, name, a)
    laptop = lambda: bool(call("c47menu_laptop_up") & 1); done = lambda: bool(call("c47menu_rating_screen") & 1)
    dock = np.array([-1130.0, -578.0, 11610.0]); box = np.array([-1602.8, -578.0, 11597.6]); lines = []

    def go(at, to, secs, stop):
        """From at straight to to; True when stop() came true. He walks in short steps, so nothing after it is a key of his."""
        place(g, at, math.degrees(math.atan2(to[2] - at[2], to[0] - at[0]))); g.advance(0.3); end = g.time() + secs
        while g.time() < end:
            g.hold("forward", 0.2); g.advance(0.1); lines.extend(g.take_log())
            if stop(): return True
        end = g.time() + 5
        while g.time() < end:
            g.advance(0.25)
            if stop(): return True
        return False
    try:
        t4.to_level(g); call("c47menu_sv_set_difficulty", 0); tc.run(g, 3.0); g.cmd("god 1"); g.cmd("invisible 1"); start = np.array(g.hero_pos())
        car = np.array([-231.7, start[1], -4761.9]); place(g, start + np.array([-600.0, 0.0, 1100.0])); g.advance(1.5)
        checks["5 boat: first the car with nothing done, nothing opens"] = not go(car + np.array([-420.0, 0.0, 0.0]), car, 4.0, laptop)
        checks["5 boat: nothing done, the page at the boat"] = go(dock, box, 5.0, laptop) and not done(); p = g.hero_pos(); print("  5 at the boat 47 stood at %s" % [round(x) for x in p]); shut(g, laptop); g.cmd("god 1"); g.cmd("invisible 1")
        place(g, dock); g.advance(1.5)
        for n in FLAGS: tss.set_(g, n, 1)
        g.take_log(); lines.clear(); t0 = g.time(); went = go(dock, box, 5.0, lambda: any("CheckInsideEnter active" in l for l in lines)); t1 = g.time(); g.take_log()
        while went and not done() and g.time() < t1 + 40: g.advance(0.5)
        secs = g.time() - t1; end = done(); g.shot(os.path.join(TOOLS, "test-results", "own_car_boat.png"), blank_ok=True); print("  5 in the box after %.1f s, the end screen %.1f s later" % (t1 - t0, secs))
        checks["5 boat: all done, the mission ends as a success"] = end; checks["5 boat: with its cut scene (over 6 s)"] = end and secs > 6
        g.advance(20.0); hp = struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]; died = [l for l in g.take_log() if "Hitman died" in l]; g.press("enter"); up = False; t = time.time() + 150       # guards stand on the dock: who reads the end screen for 20 s must not be shot meanwhile
        while not up and time.time() < t: g.advance(0.5); time.sleep(0.5); up = laptop() or any("C1_4_Laptop" in l for l in g.take_log())     # by the wall clock: the flashback scene plays first, 30 to 45 s
        print("  5 after 20 s health %d, died %s; after Enter the laptop %s" % (hp, bool(died), up)); g.advance(8.0); g.shot(os.path.join(TOOLS, "test-results", "own_car_boat_after.png"), blank_ok=True)
        checks["5 boat: 47 lives while the end screen is read"] = hp > 0 and not died; checks["5 boat: Enter leads to the laptop"] = up
    finally: g.close()


if __name__ == "__main__": sys.exit(main())
