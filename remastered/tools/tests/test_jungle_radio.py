"""Automated test: jungle radio (feature jungle_radio; tools/rr_jungle_radio.py + c47menu radio.rs; tasks/notes/jungle-radio.md).
Usage: test_jungle_radio.py [C4_1] [C4_2] [C4_3] [--static] [--stock] [--sound] [--gif] [--verbose]   (default: C4_1)
C4_2 / C4_3 are built here from the clean install with this checkout's build_mod.patch_level into
tools/test-results/jungle_radio/build/ (the shared TEST install may predate them); C4_1 uses the TEST install's level.

Static (no game):
  - the Guard.sdl patch applies once on top of the hunt AI (the TEST install's built C4_1 carries it), keeps CRLF, is
    idempotent; c47menu.ini text: 12 C4_1 zones, Patrol 1-3 mobile with 4 refs each;
  - the built C4_1 sound bank: RR_RadioReport (4) / Copy / Hold / Lost, in the "ColumbianSoldier" set.
Live (headless, god 1, a private copy of the built level; plugin copy with [Hunt] + [Radio] + [Radio_<level>]):
  1. 47 next to the speaker patrol's officer (C4_1 Patrol 1, C4_2 Patrol A, C4_3 Outer patrol 3) on each side in turn until
     the patrol attacks (C4_1: jungle_suit_hostile);
  2. 47 jumps 45 m off (out of sight): they lose him at S -> a radio report names the zone S is in (RADIO line text and
     c47menu_radio[5] == levelmap.zone_at(S));
  3. 47 waits (C4_1: in the U'wa village; C4_2 / C4_3: where he is, invisible); >= 1 other patrol answers ("moving to intercept") and its men get the radio event
     (RRRADIO commit in the log); within 75 s they come >= 40 m closer to S (or within 30 m of it);
  4. >= 1 patrol stays on route: never committed, and still walking (moved >= 5 m).
  --sound: run with the game's sound on (the radio bark's PlaySound counts as played only with a sound device?).
  --gif:   tools/test-results/jungle_radio/<level>_radio.png / .gif (levelmap render of the patrols converging).
Prints the numbers; `--stock` (plugin without [Radio]) = expected FAIL.
"""
import glob, math, os, re, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import rr_jungle_radio as J

TAGS = [a for a in sys.argv[1:] if re.match(r"^C4_[123]$", a)] or ["C4_1"]
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 6 notes: tasks/notes/test-audit-antigravity.md)
GIF = "--gif" in sys.argv
SOUND = "--sound" in sys.argv
VERBOSE = "--verbose" in sys.argv
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
ASI = os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "radio_plugins")
OUT = os.path.join(TOOLS, "test-results", "jungle_radio")
HUNT = ("[Hunt]\nEnabled=1\nAllies=3\nAsk=10\nJoinCm=4000\nFlankCm=1200\nSearchS=30\nMaxS=90\nSenseCm=800\n"
        "RunSenseCm=2000\nLoseCm=5000\nRadiusCm=600\nChaseDirect=1\n")
# per level: the unit that spots 47, and where 47 waits after the loss (None = stays at S, invisible)
CFG = {"C4_1": {"speaker": "Patrol 1", "wait": (48000, 100, 25000)},
       "C4_2": {"speaker": "Patrol A", "wait": None, "prep": (51900, 300, 14500)},   # Box_HMLeavesBridge (CheckInsideLeave starts the patrols)
       "C4_3": {"speaker": "Outer patrol 3", "wait": None}}
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

_BUILT = {}
def built_zip(tag="C4_1"):
    """C4_1: the TEST install's level. C4_2 / C4_3: built now from the clean install by this checkout's build_mod."""
    if tag == "C4_1": return os.path.join(headless.GAME, "C4_ColombianRainForest", "C4_1.zip")
    if tag in _BUILT: return _BUILT[tag]
    import tempfile
    tmp = os.path.join(C47, "build", "tmp")
    os.makedirs(tmp, exist_ok=True); tempfile.tempdir = tmp               # patch_level's scratch zips: never C:
    for up in (3, 4):                                                    # c47_pics imports the mind palace tools (a sibling of the main checkout)
        cand = os.path.abspath(os.path.join(C47, *([".."] * up), "mind palace", "tools"))
        if os.path.isdir(cand) and cand not in sys.path: sys.path.append(cand)
    import build_mod as bm
    bm.F = bm.load_features(bm.FEATURES); bm.BIG_SCRIPTS = bm.on("script_size_limit")
    rel = "C4_ColombianRainForest/%s.zip" % tag
    src, notes = bm.split_base(rel, os.path.join(bm.FRESH, rel), set())
    os.makedirs(os.path.join(OUT, "build"), exist_ok=True)
    dst = os.path.join(OUT, "build", tag + ".zip")
    notes = notes + bm.patch_level(src, dst, tag, False)
    if os.path.exists(src) and os.path.abspath(src) != os.path.abspath(os.path.join(bm.FRESH, rel)): os.remove(src)
    print("built %s: %s" % (tag, ", ".join(n for n in notes if "radio" in n or "hunt" in n)))
    _BUILT[tag] = dst
    return dst

def static(tag):
    zf = zipfile.ZipFile(built_zip(tag))
    gm = [n for n in zf.namelist() if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl"][0]
    t = zf.read(gm).decode("latin-1")
    check("built %s Guard.sdl has the radio patch" % tag, J.MARK in t and t.count("case 33:") == 1 and "RR_RadioSpot" in t)
    # on a hunt-AI-only text: once, CRLF kept, idempotent
    import rr_hunt_ai as H
    zc = zipfile.ZipFile(glob.glob(os.path.join(FRESH, "C*", tag + ".zip"))[0])
    g0 = [n for n in zc.namelist() if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl"][0]
    h = H.patch(tag, zc.read, [g0])[g0].decode("latin-1")
    r = J.patch_guard(h)
    check("patch on the hunt-AI Guard.sdl: once, CRLF kept, idempotent", r is not None and ("\r\n" in r) == ("\r\n" in h)
          and J.patch_guard(r) is None and r.count("RRRADIO commit") == 1)
    check("non-jungle levels untouched", J.patch("C1_1", lambda n: b"", ["Scripts/AllLevels/std/Guard.sdl"]) == {})
    ini = J.ini_text(True, FRESH)
    sec = ini.split("[Radio_%s]" % tag)[1].split("\n[")[0]
    zones = re.findall(r"^Z\d+=", sec, re.M); us = re.findall(r"^U\d+=([^|]+)\|(\d)\|(.+)$", sec, re.M)
    mob = [u for u in us if u[1] == "1"]
    check("ini [Radio_%s]: 8-16 zones, units, >= 3 mobile, lines under the 600-byte read limit" % tag,
          8 <= len(zones) <= 16 and len(us) <= 48 and len(mob) >= 3 and all(len(u[2]) < 560 and len(u[2].split(";")) <= 8 for u in us),
          "%d zones, %d units (%d mobile: %s)" % (len(zones), len(us), len(mob), [u[0] for u in mob]))
    if tag == "C4_1":
        pats = [u for u in us if u[0].startswith("Patrol ")]
        check("C4_1 ini: 12 zones, Patrol 1-3 mobile with 4 men", len(zones) == 12 and len(pats) == 3 and all(len(p[2].split(";")) == 4 for p in pats))
    import rr_extra_sounds as X
    lv, types, sndr, wav, snds, nid, names = X._open(built_zip(tag), FRESH)
    sn = {i: n for i, n, m in snds}; sets = {n: (o, i) for o, i, n, p in X.sets_of(types["SETC"])}
    mem = [sn.get(x, next((n for n, (o, i) in sets.items() if i == x), x)) for x in X._set_members(types["SETC"].subchunks[sets["ColumbianSoldier"][0]])]
    rep = [sn.get(x) for x in X._set_members(types["SETC"].subchunks[sets["RR_RadioReport"][0]])] if "RR_RadioReport" in sets else []
    check("sound bank: RR_RadioReport (4), Copy, Hold, Lost in the soldiers' set",
          len(rep) == 4 and all(n in mem for n in ("RR_RadioReport", "RR_RadioCopy", "RR_RadioHold", "RR_RadioLost")), str(mem))

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def place(g, pos):
    h = g.hero(); m = g.p.read(h + 0x8c4, 36)
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def hdist(a, b): return math.hypot(a[0] - b[0], a[2] - b[2])

def live(tag):
    import levelmap as LM
    cfg = CFG[tag]; SP = cfg["speaker"]
    zones = LM.load_zones(tag)
    ini = J.ini_text(True, FRESH)
    ini_sec = ini.split("[Radio_%s]" % tag)[1].split("\n[")[0]
    units = [(m.group(1), m.group(2) == "1", [(a.split("@")[0], [float(v) for v in a.split("@")[1].split(",")]) for a in m.group(3).split(";")])
             for m in re.finditer(r"^U\d+=([^|]+)\|(\d)\|(.+)$", ini_sec, re.M)]
    total_men = sum(len(u[2]) for u in units)
    patrols = [u for u in units if u[1]]
    path, rel = headless.private_level("C4_ColombianRainForest")
    shutil.copy2(built_zip(tag), path)
    try:
        os.makedirs(PLUG, exist_ok=True)
        shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
        with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(HUNT + "Level=%s\n" % tag + ("" if STOCK else ini.replace("[Radio]\n", "[Radio]\nLevel=%s\n" % tag, 1)))
        asi = os.path.join(PLUG, "c47menu.asi")
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=240, plugins=[asi], sound=SOUND)
        def radio():
            k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
            b = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_radio\x00")))
            tb = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_radio_text\x00")))
            v = struct.unpack("<16i", g.p.read(b, 64)) if b else (0,) * 16
            txt = g.p.read(tb, 160).split(b"\0")[0].decode("latin-1") if tb else ""
            return v, txt
        try:
            g.advance(5.0); g._hero = 0
            g.capture_log(); g.take_log()
            logs = []
            def pump():
                for l in g.take_log(): logs.append((g.time(), l.strip()))
            tl = {}; cs = []
            for t in g.characters():
                if t != g.hero():
                    tl[t] = t; tl[g.p.u32(t + 0x44)] = t; cs.append((t, name_of(g, t), g.char_pos(t)))
            def ref_tlo(ref):
                try: o = g.obj(ref)
                except OSError: return 0
                return tl.get(o, 0)
            taken = set()
            def man(nm, at):                                 # as radio.rs: by name, then the nearest start (each man once)
                c = [x for x in cs if x[1] == nm and x[0] not in taken]
                if not c: return 0
                b = min(c, key=lambda x: math.hypot(x[2][0] - at[0], x[2][2] - at[1]))
                taken.add(b[0]); return b[0]
            members = {u[0]: [man(nm, at) for nm, at in u[2]] for u in patrols}
            print("patrol men found:", {k: sum(1 for t in v if t) for k, v in members.items()})
            texts = []
            def step(dt):
                g.advance(dt); pump()
                v, txt = radio()
                if txt and (not texts or texts[-1][1] != txt): texts.append((g.time(), txt)); print("  %6.1f RADIO %s" % (g.time(), txt))
                return v
            frames = []
            def sample():
                fr = {"t": round(g.time(), 1), "chars": [], "hero": {"pos": g.hero_pos(), "yaw": 0.0}}
                for u, ts in members.items():
                    for k, t in enumerate(ts):
                        if not t: continue
                        try: p = g.char_pos(t)
                        except OSError: continue
                        nm = name_of(g, t) or ("%s %d" % (u, k))
                        fr["chars"].append({"name": "%s/%d" % (u, k), "pos": p, "yaw": None, "dead": g.p.read(t + 0x76e, 1) != b"\0"})
                frames.append(fr)
            if cfg.get("prep"):                              # C4_2: the patrols wait until 47 has been in (and left) the landing box
                g.cmd("invisible 1")                         # nobody reacts to him meanwhile
                place(g, cfg["prep"]); step(2.0)
                a0 = g.char_pos(members[SP][0]); place(g, (a0[0] - 2500, a0[1] + 150, a0[2])); step(8.0)
                g.cmd("invisible 0"); step(0.2)
                if VERBOSE: print("  prep logs:", [(round(t_, 1), l.split(" : ")[-1][:60]) for t_, l in logs if any(k in l for k in ("RRRADIO", "RRHUNT", "bad guy"))][:12])
            off = members[SP][0]
            check("%s's officer found" % SP, off != 0)
            if not off: return
            t0 = g.time(); seen = None
            for k in range(8):                              # 47 6 m off him on each side in turn until they attack
                a = g.char_pos(off); ang = math.radians(90 * k)
                place(g, (a[0] + 600 * math.cos(ang), a[1] + 120, a[2] + 600 * math.sin(ang)))
                end = g.time() + 3.0
                while g.time() < end and seen is None:
                    step(0.2)
                    seen = next((t for t, l in logs if "OV bad guy detected" in l and t >= t0), None)
                if seen is not None: break
            check("%s attacks 47" % SP, seen is not None)
            if seen is None: return
            step(1.5)
            a = g.char_pos(off)
            l = max(1.0, math.hypot(a[0], a[2])); ux, uz = -a[0] / l, -a[2] / l      # 45 m down the trail, towards the level start
            tp = g.time(); lost = None
            if tag == "C4_1":
                for k in range(6):
                    S = (a[0] + ux * 4500, a[1] + 150, a[2] + uz * 4500)
                    place(g, S); step(0.3)
                    if abs(g.hero_pos()[1] - a[1]) < 600: break          # on the ground, not down a ravine
                    ux, uz = uz, -ux
                tl0 = g.time()
                while g.time() - tl0 < 8 and lost is None:
                    step(0.1)
                    lost = next((t for t, l in logs if "RRHUNT lost" in l and t >= tl0), None)
            else:                                                        # walkable pathfinder cells 35-55 m from him, level with him,
                import numpy as np                                       # farthest from the other patrols first; next one if he does not lose 47
                cells, _ = LM.pf_cells(LM.Level(built_zip(tag)))
                d = np.hypot(cells[:, 0] - a[0], cells[:, 2] - a[2])
                ok_ = np.where((d > 3500) & (d < 5500) & (abs(cells[:, 1] - a[1]) < 150))[0]
                others = [g.char_pos(x) for u in patrols if u[0] != SP for x in members[u[0]] if x]
                far = [min(math.hypot(cells[i][0] - o[0], cells[i][2] - o[2]) for o in others) for i in ok_]
                ok_ = ok_[np.argsort([-f for f in far])]
                tried = []; tl0 = tp
                for i in ok_:
                    c = cells[i]
                    if any(math.hypot(c[0] - q[0], c[2] - q[2]) < 1500 for q in tried): continue
                    tried.append(c)
                    place(g, (float(c[0]), float(c[1]) + 150, float(c[2]))); step(1.0)
                    if abs(g.hero_pos()[1] - a[1]) >= 600: continue          # fell / not on the ground
                    tl0 = g.time() - 1.0
                    while g.time() - tl0 < 12 and lost is None:
                        step(0.1)
                        lost = next((t for t, l in logs if "RRHUNT lost" in l and t >= tl0), None)
                    if lost is not None or len(tried) >= 6: break
            S = g.hero_pos()
            zs = LM.zone_at(zones, S[0], S[2])
            check("the patrol loses 47 (hunt call)", lost is not None, "S %s in zone %s" % ([round(v) for v in S], zs and zs["id"]))
            if lost is None:
                if VERBOSE:
                    for t_, l in logs:
                        if t_ >= t0 - 12 and ("GSCDll" in l): print("    %6.1f %s" % (t_ - t0, l.split(" : ")[-1][:110]))
                return
            step(0.6)
            if cfg["wait"]: place(g, cfg["wait"])            # C4_1: the U'wa village (friends), far from every patrol
            else: g.cmd("invisible 1")                        # C4_2 / C4_3: he stays at S, the guards can't see him
            sample()
            dist0 = {u: [hdist(g.char_pos(t), S) if t else None for t in ts] for u, ts in members.items()}
            pos0 = {u: [g.char_pos(t) if t else None for t in ts] for u, ts in members.items()}
            tw = g.time(); v = None; lost_line = None
            while g.time() - tw < 75:
                v = step(0.5)
                if int((g.time() - tw) * 2) % 4 == 0: sample()
            v, txt = radio()
            print("c47menu_radio [reports, replies, commit events, holds, lost lines, last zone, last speaker, voices ok, "
                  "voices none, units resolved, frames, last committed, -, units]:", v[:14])
            reports = [x for x in texts if "zone" in x[1] and ("Lost visual" in x[1] or "Contact" in x[1] or "now in" in x[1])]
            zid = zs["id"] if zs else 0
            lostrep = [x for x in texts if "Lost visual" in x[1]]
            check("a radio report", v[0] >= 1 and bool(reports), "%d reports" % v[0])
            check("the 'lost visual' report names S's zone (zone %d)" % zid, bool(lostrep) and ("zone %d," % zid) in lostrep[0][1],
                  lostrep[0][1] if lostrep else "-")
            check("units resolved (refs -> characters)", v[9] >= 0.75 * total_men, "%d of %d men" % (v[9], total_men))
            print("info radio voices played %d, no sound %d (sound %s)" % (v[7], v[8], "on" if SOUND else "off"))
            commits = set(ref_tlo(int(m.group(1))) for _, l in logs for m in [re.search(r"RRRADIO commit @ ?(\d+)", l)] if m)
            cu = [u for u in patrols if any(t in commits for t in members[u[0]] if t)]
            check(">= 1 other patrol answers and is sent (RRRADIO commit)", v[1] >= 1 and bool(cu) and SP not in [u[0] for u in cu],
                  "replies %d, committed %s" % (v[1], [u[0] for u in cu]))
            best = None
            for u in cu:
                for k, t in enumerate(members[u[0]]):
                    if not t or dist0[u[0]][k] is None: continue
                    trk = [hdist(fr_c["pos"], S) for fr in frames for fr_c in fr["chars"] if fr_c["name"] == "%s/%d" % (u[0], k)]
                    gain = dist0[u[0]][k] - min(trk)
                    print("  %s man %d: %.0f m from S at the call, closest %.0f m (closer by %.0f m)" % (u[0], k, dist0[u[0]][k] / 100, min(trk) / 100, gain / 100))
                    if best is None or (gain >= 4000 or min(trk) <= 3000, gain) > (best[0] >= 4000 or best[1] <= 3000, best[0]): best = (gain, min(trk))
            check("a committed patrol moves toward that zone (>= 40 m closer or within 30 m)", best is not None and (best[0] >= 4000 or best[1] <= 3000),
                  "best: %.0f m closer, closest %.0f m" % ((best[0] / 100, best[1] / 100) if best else (0, 0)))
            hold = [u for u in patrols if u[0] != SP and u not in cu]
            moved = {}
            for u in hold:
                mv = [hdist(g.char_pos(t), pos0[u[0]][k]) for k, t in enumerate(members[u[0]]) if t and pos0[u[0]][k]]
                moved[u[0]] = max(mv) / 100 if mv else 0
            check(">= 1 patrol stays on its route (not sent, still walking)", any(m >= 5 for m in moved.values()),
                  "%s" % {k: "%.0f m" % x for k, x in moved.items()})
            print("info hold line: %s" % [x[1] for x in texts if "Holding" in x[1]])
            if VERBOSE:
                for t, l in logs:
                    if "RRRADIO" in l or "RRHUNT" in l: print("    %6.1f %s" % (t - tl0, l.split(" : ")[-1]))
            check("game alive", g.alive())
            if GIF: render(tag, frames, S, texts)
        finally:
            g.close()
    finally:
        if os.path.exists(path):
            try: os.remove(path)
            except OSError: pass

def render(tag, frames, S, texts):
    import levelmap as LM
    from PIL import Image, ImageDraw
    os.makedirs(OUT, exist_ok=True)
    xs = [c["pos"][0] for f in frames for c in f["chars"]] + [S[0]]; zs = [c["pos"][2] for f in frames for c in f["chars"]] + [S[2]]
    crop = (min(xs) - 6000, min(zs) - 6000, max(xs) + 6000, max(zs) + 6000)
    m = LM.Map(tag, zpath=built_zip(tag), crop=crop, mpp=0.5)
    trails = {}; ims = []
    for i, fr in enumerate(frames):
        for c in fr["chars"]: trails.setdefault(c["name"], []).append(c["pos"])
        fr2 = dict(fr, hero=None)
        im = m.render(live=fr2, trails={k: v[:] for k, v in trails.items()}, t_label="%.0f s" % fr["t"], routes_on=True, cones_on=False)
        d = ImageDraw.Draw(im)
        px = m.view.pxa([[S[0], S[2]]])[0]
        d.ellipse((px[0] - 9, px[1] - 9, px[0] + 9, px[1] + 9), outline=(255, 255, 0), width=3)
        LM.draw_text(d, (px[0] + 12, px[1] - 8), "last seen", LM.font(16, True), fill=(255, 255, 0))
        said = [t for t in texts if t[0] <= fr["t"]][-3:]
        for k, (t, s) in enumerate(said):
            LM.draw_text(d, (10, 44 + 20 * k), "RADIO %s" % s, LM.font(15, True), fill=(160, 255, 160))
        ims.append(im.convert("RGB"))
    ims[-1].save(os.path.join(OUT, tag + "_radio.png"))
    small = []
    for im in ims:
        s = 1100.0 / max(im.size)
        if s < 1: im = im.resize((int(im.size[0] * s), int(im.size[1] * s)), Image.LANCZOS)
        small.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    small[0].save(os.path.join(OUT, tag + "_radio.gif"), save_all=True, append_images=small[1:], duration=350, loop=0)
    print("map:", os.path.join(OUT, tag + "_radio.png"), "gif:", os.path.join(OUT, tag + "_radio.gif"), len(small), "frames")

if __name__ == "__main__":
    for tag in TAGS:
        print("=== %s ===" % tag)
        if not STOCK: static(tag)
        if "--static" not in sys.argv: live(tag)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
