"""Headless test: guards hunting 47 inside a building do not run through its walls (playtest 042, C1_4 lobby;
tasks/notes/walls-water-1224.md).

Owner, 042 (12:22:37, C1_4, 47 in the passage between lobby and restaurant): "these dudes are just straight up running
through walls". The session log has the hunt AI's flank / snap moves just before it (RRHUNT flank 1 path 1, snap path 1), after
which Guard.sdl RRHuntGo runs with the pathfinder OFF, straight at the spot (made for the C4_1 jungle).

Set-up: a private copy of the built C1_4, c47menu with the owner's [Hunt] + [Npc] values, god mode, 47 armed (Uzi drawn).
47 shows up at four spots in turn (SPOTS: 4 s) and then waits in the garden (HIDE: 22 s) while they hunt. Every frame every
living character is read; a frame's step is checked against the level's solid scenery with the hero's own scene query
(c47menu_npc_probe, class 0x200000): a 6 cm box swept along the step 1.1 m above the feet. A step whose sweep hits is a WALL
CROSSING, except within DOOR_CM of a door's hinge (the guards walk through a door leaf while it swings, in the original too)
and within 80 cm of 47 (his own body is solid to the query).
Pass: at least 3 guards hunted, no fighting / hunting guard went through a wall, and the plugin put the held guards right BEFORE the
frame was drawn (c47menu_npc[11] against [12]).
Changed 2026-12-24 (tasks/notes/npc-collision.md): (1) every frame's step instead of the straight line over 0.1 s: a guard who went round a
post in 3 frames, each clear, counted as through it (the line cut 3 cm off its corner). That count is still printed. Real crossings
cannot hide in this: the frames' steps join up. (2) new: drawn in the right place. The old plugin corrected a guard only after the frame was
drawn, so the player saw him inside / behind the wall while this test read the corrected place: red with that plugin.
Numbers (12-24): original game 0; 042's code 13 (all but one jumps of 1.4-4.5 m: npc_collide held a guard at a corner, the engine
then put him back on his path point, through the wall); 042's hunt AI without npc_collide 44 (its straight runs, made for the jungle).
--stock: the clean GOG level, plugin only for the wall check (hunt and collision off): what the original game does. --nocollide: [Npc] Collide=0.
No guard stands longer than STAND_MS within 40 cm while his path point goes on more than 1 m ahead (c47menu_npc[13]; the chef stood 1.5 s boxed
in between two tables, 2026-12-24).
The guards are drawn where they are held here (NpcDrawnWhereHeld=1, off by default since 12-24): these rules are about that work. The default is
test_guard_drawn's. KNOWN FAULT: the stand rule is red (1434 ms at start 0), so this test stands in QUARANTINE.txt; do not raise STAND_MS.
--level=C1_3: another level: 47 shows up beside four of its armed men in turn, far apart; the same rules, but "3 hunted" becomes 1000 moves.
--delay=0.37: a later start (another run: the game is lockstep). --asi=<file>: another plugin build.
--direct: ChaseDirect=2 (straight runs in every level, as up to 042). --track prints each crossing.
"""
import json, math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path[:0] = [HERE, TOOLS, os.path.join(TOOLS, "re")]
import headless, levelnav
import rr_hunt_ai as H
import test_hunt_ai as T

STOCK = "--stock" in sys.argv; TRACK = "--track" in sys.argv
DUMP = next((a[7:] for a in sys.argv if a.startswith("--dump=")), None)
UNFIX = False                                  # mutate.py: straight runs in every level and no collision: expected FAIL
MUTATE = [("const", "UNFIX", True)]
COLLIDE = 0 if "--nocollide" in sys.argv or STOCK or UNFIX else 1
DIRECT = 2 if "--direct" in sys.argv or UNFIX else 1
PLUG = os.path.join(TOOLS, "test-results", "hunt_walls_plugins_%d" % os.getpid())   # per process: two runs at once
opt = lambda k, d: next((a[len(k) + 3:] for a in sys.argv if a.startswith("--%s=" % k)), d)
LEVEL = opt("level", "C1_4"); ASI = opt("asi", T.ASI)
INI = ("[Hunt]\nEnabled=%d\nAllies=3\nAsk=10\nJoinCm=4000\nFlankCm=1200\nSearchS=30\nMaxS=90\nSenseCm=800\nRunSenseCm=2000\n"
       "LoseCm=5000\nRadiusCm=600\nChaseDirect=%d\nLevel=%s\n[Npc]\nCollide=%d\nNpcDrawnWhereHeld=1\n" % (0 if STOCK else 1, DIRECT, LEVEL, COLLIDE))
SPOTS = [(-365, 125, 2790), (300, 125, 3500), (-500, 125, 1500), (1571, 125, 3500)]
HIDE = (-2700, 40, 4300)
DOOR_CM = 180.0
STAND_MS = 900
INFO = {}             # moves, longest stand, plugin cost
LATE = [0, 0]         # frames corrected before / after the drawing
DELAY = float(opt("delay", "0"))          # s added before the start: the game is lockstep, the same start gives the same run (scratch/hunt_lat/walls_run.py varies it)

def level(path):
    shutil.copy2(os.path.join(T.FRESH if STOCK else headless.GAME, "C1_HongKong", LEVEL + ".zip"), path)

def main():
    path, rel = headless.private_level("C1_HongKong"); level(path)
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    with open(os.path.join(PLUG, "c47hunt.ini"), "w") as f: f.write(H.ini_text(True, T.FRESH, (LEVEL,)))
    g = None
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "giveall"], lock=True, timeout=180, plugins=[asi])
        g.capture_log(); g.advance(3.0 + DELAY); g.press("esc"); g.advance(1.0)
        headless.Game.KEYS.setdefault("three", (0x33, 0x04))          # test_disarm's way: the Uzi out
        g.press("three"); g.advance(3.0)
        headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
        headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(2.0)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        fn = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_npc_probe\0")))
        nd = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_npc\0")))
        MAXB = 4000; boxes = g.remote.alloc(bytes(24 * MAXB)); outb = g.remote.alloc(bytes(MAXB)); res4 = g.remote.alloc(bytes(4))
        def hits(bs):
            """many boxes (x y z hx hy hz) in one remote call (one call each took ~10 ms: 10 minutes for a run)"""
            r = b""
            for i in range(0, len(bs), MAXB):
                part = bs[i:i + MAXB]; g.p.write(boxes, b"".join(struct.pack("<6f", *x) for x in part))
                code = (b"\x56\x57\x53\xbe" + struct.pack("<I", boxes) + b"\xbf" + struct.pack("<I", outb) + b"\xbb" + struct.pack("<I", len(part))
                        + b"\x56\xb8" + struct.pack("<I", fn) + b"\xff\xd0\x88\x07\x83\xc6\x18\x47\x4b\x75\xef"
                        + b"\x5b\x5f\x5e\xa3" + struct.pack("<I", res4) + b"\xc2\x04\x00")
                g.remote._run(code, res4, 60); r += g.p.read(outb, len(part))
            return r
        def sweeps(steps):
            """for each step (a, b): the first solid point on it (6 cm box, 1.1 m above the feet, every 5 cm) or None"""
            bs = []; idx = []
            for a, b in steps:
                n = int(math.dist(a, b) / 5) + 1; idx.append((len(bs), n + 1))
                for i in range(n + 1): bs.append([u + (v - u) * i / n + (110 if k == 1 else 0) for k, (u, v) in enumerate(zip(a, b))] + [3, 3, 3])
            r = hits(bs) if bs else b""
            return [next((bs[s0 + i][:3] for i in range(n) if r[s0 + i] == 1), None) for s0, n in idx]
        logs = []; crossed = []; last = {}; chords = 0; hunted = set(); nsamp = 0; tracks = []; atdoor = 0
        doors = [tuple(d[1]) for d in levelnav.load(os.path.join(headless.GAME, 'C1_HongKong', LEVEL + '.zip')).door_objs]
        chars = [t for t in g.characters() if t != g.hero()]; names = {t: T.name_of(g, t) or "?" for t in chars}
        spots, hide = SPOTS, HIDE
        if LEVEL != "C1_4":                                             # armed men far apart, each 3 m off; then back to the start
            hide = g.hero_pos(); spots = []
            men = sorted((names[t], g.char_pos(t)) for t in chars if any(w in names[t] for w in ("Guard", "guard", "Police", "Cop", "Swat", "SWAT", "Member", "Soldier")) and any(g.char_pos(t)))
            for n, p in men:
                if len(spots) < 4 and all(math.dist(p, q) > 1500 for q in spots): spots.append((p[0] + 200, p[1] + 5, p[2] + 200))
            print("level %s: %d characters, %d armed men, 47 at %s" % (LEVEL, len(chars), len(men), [[round(v) for v in q] for q in spots]))
        nf = max(1, int(round(0.1 / struct.unpack('<d', g.p.read(g._vdt, 8))[0])))
        for i, S in enumerate(spots):
            for where, secs in ((S, 4.0), (hide, 22.0)):
                T.place(g, where); g.advance(0.1); t1 = g.time() + secs
                while g.time() < t1:
                    sub = {t: [] for t in chars}
                    for _ in range(nf):
                        g.step(1)
                        for t in chars:
                            try:
                                if not g.p.read(t + 0x76e, 1)[0]: sub[t].append(g.char_pos(t))
                            except OSError: pass
                    hp = g.hero_pos()
                    for l in g.take_log():
                        logs.append((g.time(), l.strip()))
                        if TRACK and "RRHUNT" in l: print("   %6.1f %s" % (g.time(), l.strip()[-60:]))
                    now = g.time(); mv = []
                    for t in chars:
                        try:
                            if g.p.read(t + 0x76e, 1)[0]: continue
                            p = g.char_pos(t); st = T_state(g, t)
                        except OSError: continue
                        q = last.get(t); last[t] = p
                        if "Hunt" in st: hunted.add(names[t])
                        if q is None: continue
                        way = [q] + (sub[t] or [p])
                        for a, b in zip(way, way[1:]):
                            d = math.dist(a, b)
                            if d > 0.5: mv.append((t, st, a, b, d, 0))
                        d = math.dist(p, q)
                        if 4 < d < 600: mv.append((t, st, q, p, d, 1))
                    nsamp += sum(1 for m in mv if not m[5])
                    for (t, st, q, p, d, line), w in zip(mv, sweeps([(m[2], m[3]) if m[4] < 600 else (m[3], m[3]) for m in mv])):
                        if not line: tracks.append((round(now, 2), names[t], st, q, p, w))
                        if not w or math.dist(w, hp) < 180 and math.dist(w[::2], hp[::2]) < 80: continue
                        if min(math.dist(w, c) for c in doors) < DOOR_CM: atdoor += not line; continue
                        if line: chords += 1; continue
                        crossed.append((now, names[t], st, q, p, w, math.dist(q, hp)))
                        if TRACK: print("   WALL %6.1f %-34s %-28s %s -> %s (%.0f cm) at %s" % (now, names[t], st, [round(v) for v in q], [round(v) for v in p], d, [round(v) for v in w]), flush=True)
        print("spots done; %d scripts; steps %d, through a door leaf %d; npc dbg %s" % (getattr(g, "scripts", 0), nsamp, atdoor, struct.unpack("<8i", g.p.read(nd, 32))))
        LATE[:] = struct.unpack("<2i", g.p.read(nd + 44, 8))
        print("frames put right before they were drawn: %d, after: %d; straight lines over 0.1 s that touch solid scenery (information): %d" % (*LATE, chords))
        d16 = struct.unpack("<16i", g.p.read(nd, 64)); INFO.update(moves=nsamp, stand=d16[13], cycles=d16[5], most=d16[14] * 1000, frames=d16[6])
        print("longest stand with the path point > 1 m on: %d ms; plugin work per frame: %d cycles on average, %d at most" % (d16[13], d16[5], d16[14] * 1000))
        cnt = lambda s: sum(1 for _, l in logs if s in l)
        print("log: bad guy %d, LOST TARGET %d, RRHUNT lost %d join %d flank %d snap %d at lkp %d give up %d, Unresolvable path %d" % tuple(cnt(s) for s in (
            "bad guy detected", "LOST TARGET", "RRHUNT lost", "RRHUNT join", "RRHUNT flank", "RRHUNT snap", "RRHUNT at lkp", "RRHUNT give up", "Unresolvable path")))
        print("hunting guards:", sorted(n or "?" for n in hunted))
        by = {}
        for c in crossed: by.setdefault((c[1], c[2]), []).append(c)
        for (n, s), cs in sorted(by.items(), key=lambda kv: -len(kv[1])): print("  through solid: %-36s %-26s %d steps, first at %s, %.0f m from 47" % (n, s, len(cs), [round(v) for v in cs[0][5]], min(c[6] for c in cs) / 100))
        if DUMP: json.dump(tracks, open(DUMP, 'w'))
        return hunted, crossed
    finally:
        if g: g.close()
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass
        shutil.rmtree(PLUG, ignore_errors=True)

def T_state(g, t):
    import test_jungle_chase as J
    return J.state(g, t)

if __name__ == "__main__":
    hunted, crossed = main()
    bad = [c for c in crossed if any(w in c[2] for w in ("Hunt", "Dist", "NoPath", "Attack"))]
    drawn = not COLLIDE or LATE[0] > 1000 and LATE[1] < LATE[0] / 20
    stood = COLLIDE and INFO["stand"] > STAND_MS
    ok = (len(hunted) >= 3 if LEVEL == "C1_4" else INFO["moves"] >= 1000) and not bad and drawn and not stood
    if stood: print("a held guard stood still for %d ms while his way went on" % INFO["stand"])
    if not drawn: print("held guards are put right only AFTER the frame is drawn: the player sees them in the wall")
    print("%d guards hunted; steps of fighting / hunting guards through solid scenery: %d (all characters: %d)" % (len(hunted), len(bad), len(crossed)))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
