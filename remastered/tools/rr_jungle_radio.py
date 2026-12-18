"""Remastered and Restored: jungle radio (switch `jungle_radio`, needs `hunt_ai`; c47menu radio.rs; tasks/notes/jungle-radio.md).

Owner, 2026-12-17: "how cool would it be if the guards in the jungle communicated with eachother over the radio and you
could hear that ... hey intruder last spotted moving east in zone 4 ... another patrol would say ok moving to intercept
... multiple patrols trying to secure a zone they think you're located in and then they search for you. Ofc not all
patrols should commit to the search, some should stay out and about." Voices: the game's own barks (owner's choice),
subtitles carry the details.

Three parts, the three jungle levels C4_1 / C4_2 / C4_3 (LEVELS):
  - Scripts (Guard.sdl, on top of rr_hunt_ai's patch):
      AttackTarget start      scene int RR_RadioSpot = his ref (contact: radio.rs reports it, rate-limited) and
                              iRRRadio = 0 (a fight ends a radio sweep).
      HuntTarget give up      scene int RR_RadioGiveUp = his ref (radio.rs: "lost him" once the incident is quiet).
      case 33 (Msg_Sound)     a patrol member sent by radio.rs: not fighting, can't see 47, not already hunting (or
                              already on a radio sweep: a re-report redirects him) -> 47 becomes his target in the
                              outfit he wears now (NewTarget), tLastSuspectPos = the point, HuntTarget with
                              iRRRadio = 1: run up to RR_RadioGoS s (default 90; hunt's own run is 25 s), search
                              RR_RadioSearchS s (60) in RR_RadioRadiusCm (15 m, growing), no "he got far away" cut-off.
                              The rest is rr_hunt_ai's search (sense / outfit / give up = stock StandDown).
  - Sounds (the level's sound bank; tools/rr_extra_sounds.py's object layout): radio versions of the Colombian
    soldiers' own barks - each decoded, band-passed to a walkie-talkie band, slightly clipped, with a made squelch
    (key-up click + noise burst) before and a noise tail after, re-encoded (22050 Hz IMA ADPCM), range RANGE_M (heard
    far across the jungle, positional at the speaker):
      RR_RadioReport  (random of 4)  Into Alarm 5G "We have a situation here!", 7G "Back up! I need back up!",
                                     3G "This guy is loaded!", 1G "He's packing!"
      RR_RadioCopy                   ColumbianSHey2 (a short "Heh!")         - "copy, moving to intercept"
      RR_RadioHold                   ColumbianSHey1 (a short "Hey!")         - "copy, holding our route"
      RR_RadioLost                   ColumbianSCaramba ("Caramba!")          - "lost him"
    added to the "ColumbianSoldier" sound set, so the soldiers' own sound list finds them (c47menu plays them through
    the scripts' PlaySound native on the speaker, knives.rs's call).
  - c47menu.ini [Radio] + [Radio_C4_1] (ini_text): the zones (tools/levelmap_zones/C4_1.json polygons), the grid, and
    the radio units: Patrol 1-3 (mobile), the paired posts, the bridge and the escort (fixed), each with its men's
    character names and start positions (name@x,z).
"""
import json, math, os, random, re, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)

MARK = "R&R jungle radio"
LEVELS = ("C4_1", "C4_2", "C4_3")
SOUND_TYPE = 33                      # c47menu radio.rs RADIO_TYPE
RANGE_M = 500.0                      # default range of the radio sounds (features.ini jungle_radio_range)
ZONES_DIR = os.path.join(HERE, "levelmap_zones")

# ------------------------------------------------------------------ scripts (Guard.sdl, after rr_hunt_ai)
HUNT_MEMBER = "\tPosition   tRRHeroPos;        // R&R hunt AI: where 47 is (distance checks)\n"
MEMBER = ("\tint        iRRRadio = 0;      // R&R jungle radio: 1 = this hunt is a radio sweep of a zone (rr_jungle_radio.py)\n"
          "\tint        iRRRadioOk = 0;    // R&R jungle radio: case 33 scratch\n")
DECL_ANCHOR = "\t\t\tint iRRRes = 0;\n"
DECL = "\t\t\tfloat fRRGoMax = 25.0;   // R&R jungle radio: how long the run to the spot may take\n"
UNTIL_ANCHOR = "\t\t\tfRRHuntUntil = fRRNow + fRRMax + 30.0;\n"
SWEEP = """			if (iRRRadio == 1) {
				// R&R jungle radio (rr_jungle_radio.py): sent by radio to secure a zone - a longer run, a longer and wider search, no "far" cut-off
				fRRGoMax = RRHuntCfg("RR_RadioGoS", 90.0);
				fRRSearch = RRHuntCfg("RR_RadioSearchS", 60.0);
				fRRMax = fRRSearch + 30.0;
				fRRRad0 = RRHuntCfg("RR_RadioRadiusCm", 1500.0);
				fRRLose = 100000.0;
				fRRHuntUntil = fRRNow + fRRGoMax + fRRMax + 30.0;
				System.print("RRRADIO sweep" # " @" # iRefThis);
			}
"""
GO_OLD = "RRHuntGo(fRRCx, fRRCy, fRRCz, true, 25.0);"
GO_NEW = "RRHuntGo(fRRCx, fRRCy, fRRCz, true, fRRGoMax);"
GIVEUP_ANCHOR = "\t\t\tSystem.print(\"RRHUNT give up\""
GIVEUP = ("\t\t\tCom.SetSceneInt(\"RR_RadioGiveUp\", iRefThis);   // R&R jungle radio: c47menu radio.rs may say \"lost him\"\n"
          "\t\t\tiRRRadio = 0;\n")
ATTACK_ANCHOR = "\n\t\tTrackLinkObj.EnablePathFinder(1);   // R&R hunt AI: on again after a straight leg (rr_hunt_ai.py)\n"
ATTACK = ("\t\tiRRRadio = 0;\n"
          "\t\tCom.SetSceneInt(\"RR_RadioSpot\", iRefThis);   // R&R jungle radio: contact - c47menu radio.rs reports it\n")
CASE_ANCHOR = "case 31: { // R&R hunt AI"
CASE = """case 33: { // R&R jungle radio: sent to secure a zone - run to the point and search there (c47menu radio.rs)
							if (iStatus != 1) {
								if (!bHitmanVisible) {
									iRRRadioOk = 0;
									if (System.GetTime() > fRRHuntUntil) {
										iRRRadioOk = 1;
									}
									if (iRRRadio == 1) {
										iRRRadioOk = 1;
									}
									if (iRRRadioOk == 1) {
										if (!IsTarget(iRefHitman)) {
											NewTarget(iRefHitman);
										}
										tLastSuspectPos.fx = ev.fx;
										tLastSuspectPos.fy = ev.fy;
										tLastSuspectPos.fz = ev.fz;
										iRRHuntJoin = 1;
										iRRHuntSlot = 0;
										iRRRadio = 1;
										System.print("RRRADIO commit" # " @" # iRefThis);
										TrackLinkObj.RemovePath();
										switchAbsDerivedState(Alert.HuntTarget);
										musthandle = true;
									}
								}
							}
						}
						"""


def patch_guard(text):
    """Guard.sdl (already carrying rr_hunt_ai's patch) with the radio parts; None if an anchor is missing / patched."""
    if MARK in text: return None
    nl = "\r\n" if "\r\n" in text else "\n"
    t = text.replace("\r\n", "\n")
    for a in (HUNT_MEMBER, DECL_ANCHOR, UNTIL_ANCHOR, GO_OLD, GIVEUP_ANCHOR, ATTACK_ANCHOR, CASE_ANCHOR):
        if t.count(a) != 1: return None
    t = t.replace(HUNT_MEMBER, HUNT_MEMBER + MEMBER)
    t = t.replace(DECL_ANCHOR, DECL_ANCHOR + DECL)
    t = t.replace(UNTIL_ANCHOR, UNTIL_ANCHOR + SWEEP)
    t = t.replace(GO_OLD, GO_NEW)
    t = t.replace(GIVEUP_ANCHOR, GIVEUP + GIVEUP_ANCHOR)
    t = t.replace(ATTACK_ANCHOR, ATTACK_ANCHOR + ATTACK)
    t = t.replace(CASE_ANCHOR, CASE + CASE_ANCHOR)
    return t.replace("\n", nl)


def patch(tag, read, names):
    """read(member) -> bytes (after the other guard patches, rr_hunt_ai included). Returns {member: bytes}."""
    out = {}
    if tag not in LEVELS: return out
    for n in names:
        if os.path.basename(n.replace("\\", "/")).lower() == "guard.sdl":
            r = patch_guard(read(n).decode("latin-1"))
            if r: out[n] = r.encode("latin-1")
    return out

# ------------------------------------------------------------------ sounds
SR = 22050
# (new sound, source sound in the level, its line)
VOICES = [("RR_RadioReport1", "ColumbianSAttack4", "We have a situation here!"),
          ("RR_RadioReport2", "ColumbianSAttack5", "Back up! I need back up!"),
          ("RR_RadioReport3", "ColumbianSAttack3", "This guy is loaded!"),
          ("RR_RadioReport4", "ColumbianSAttack8", "He's packing!"),
          ("RR_RadioCopy", "ColumbianSHey2", "Heh!"),
          ("RR_RadioHold", "ColumbianSHey1", "Hey!"),
          ("RR_RadioLost", "ColumbianSCaramba", "Caramba!")]
SETS = [("RR_RadioReport", ["RR_RadioReport1", "RR_RadioReport2", "RR_RadioReport3", "RR_RadioReport4"])]
SINGLE = ["RR_RadioCopy", "RR_RadioHold", "RR_RadioLost"]       # straight into the soldiers' set
SOLDIER_SET = "ColumbianSoldier"
RANDOM_SET_LIKE = "ColumbianSoldier_Attack"                    # a random-pick set (third param 1)


def _biquad(x, b0, b1, b2, a1, a2):
    y = [0.0] * len(x); x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        o = b0 * v + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, v, y1, o; y[i] = o
    return y


def _hp(x, f, q=0.707):
    w = 2 * math.pi * f / SR; c = math.cos(w); al = math.sin(w) / (2 * q); a0 = 1 + al
    return _biquad(x, (1 + c) / 2 / a0, -(1 + c) / a0, (1 + c) / 2 / a0, -2 * c / a0, (1 - al) / a0)


def _lp(x, f, q=0.707):
    w = 2 * math.pi * f / SR; c = math.cos(w); al = math.sin(w) / (2 * q); a0 = 1 + al
    return _biquad(x, (1 - c) / 2 / a0, (1 - c) / a0, (1 - c) / 2 / a0, -2 * c / a0, (1 - al) / a0)


def _band(x): return _lp(_lp(_hp(_hp(x, 420), 420), 2900), 2900)


def squelch(rng, secs, level, click=True):
    """A made squelch: band-limited noise with a fast attack and a decay (+ a key-up click), floats."""
    n = int(secs * SR)
    x = [rng.uniform(-1, 1) for _ in range(n)]
    x = _band(x)
    out = []
    for i, v in enumerate(x):
        t = i / SR
        env = min(1.0, t / 0.004) * math.exp(-t / (secs * 0.45))
        out.append(v * env * level * 2.2)
    if click:
        for i in range(min(n, 60)):
            out[i] += level * 1.6 * (1 if (i // 6) % 2 == 0 else -1) * math.exp(-i / 18.0)
    return out


def radio_wave(samples, seed):
    """Walkie-talkie version of a bark (ints, 22050 Hz): squelch + band-passed, clipped voice with hiss + squelch tail.
    Returns RIFF bytes in the game's format (IMA ADPCM mono, rr_voice blocks)."""
    import rr_voice as V
    rng = random.Random(seed)
    peak = max(1, max(abs(s) for s in samples))
    x = [s / peak for s in samples]
    x = _band(x)
    pk = max(1e-6, max(abs(v) for v in x))
    voice = [math.tanh(2.2 * v / pk) * 0.62 + rng.uniform(-1, 1) * 0.035 for v in x]   # clip a little + hiss
    gap = [rng.uniform(-1, 1) * 0.03 for _ in range(int(0.05 * SR))]
    sig = squelch(rng, 0.16, 0.55) + gap + voice + gap + squelch(rng, 0.22, 0.45, click=False)
    ints = [int(max(-32767, min(32767, round(v * 30000)))) for v in sig]
    enc, ns = V.adpcm_encode(ints)
    f2 = struct.pack("<HHIIHHHH", 17, 1, SR, 11100, V.BLOCK, 4, 2, V.PER_BLOCK)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 20) + f2 + b"fact" + struct.pack("<II", 4, ns) + b"data" + struct.pack("<I", len(enc)) + enc
    return b"RIFF" + struct.pack("<I", len(body)) + body


def apply_sounds(zpath, repeat_dir, range_m=RANGE_M, log=print):
    """Add the radio barks to level `zpath`'s sound bank and the soldiers' sound set (rewritten in place). Note or ''."""
    import c47spk as S, rr_sd_sounds as R, rr_extra_sounds as X, rr_voice as V
    lv, types, sndr, wav, snds, nid, names = X._open(zpath, repeat_dir)
    if wav is None or "SETC" not in types: return ""
    if any(n.startswith("RR_Radio") for _, n, _ in snds): return ""
    by_name = {n: (i, m) for i, n, m in snds}
    waves = R.parse(types["WAVC"], 0); widx = {i: k for k, (i, n, m) in enumerate(waves)}
    sets = X.sets_of(types["SETC"]); set_by = {n: (o, i, p) for o, i, n, p in sets}
    if SOLDIER_SET not in set_by or RANDOM_SET_LIKE not in set_by: return ""
    if any(src not in by_name for _, src, _ in VOICES): return ""
    ids = {}
    for k, (new, src, _) in enumerate(VOICES):
        sid0, m = by_name[src]
        w = struct.unpack("<I", m[0])[0]
        fmt, data = X._wav_data(wav.subchunks[widx[w]].maindata)
        if not fmt or fmt[0] != 17 or fmt[1] != 1 or fmt[2] != SR or fmt[4] != V.BLOCK: return ""
        riff = radio_wave(V.adpcm_decode(data), 4700 + k)
        params = [struct.pack("<f", float(range_m))] + list(m[2:])
        nid, sid = X.add_sound(lv, types, sndr, wav, nid, new, riff, params)
        ids[new] = sid
    template = set_by[RANDOM_SET_LIKE]
    tchunk = types["SETC"].subchunks[template[0]]
    for sname, members in SETS:
        i = nid; nid += 1
        R.add(types["SETC"], i, sname, [struct.pack("<f", float(range_m))] + list(template[2][1:]))
        c = S.Chunk(); c.tag = tchunk.tag; c.has_sub = False; c.subchunks = []
        c.has_multi = True; c.maindata = b""; c.multidata = [struct.pack("<I", len(members))] + [struct.pack("<I", ids[x]) for x in members]
        types["SETC"].subchunks.append(c)
        sndr.multidata += [struct.pack("<I", i), sname.encode("latin-1") + b"\0"]
        ids[sname] = i
    # the soldiers' own set: + the radio set and the single lines
    sc = types["SETC"].subchunks[set_by[SOLDIER_SET][0]]
    cur = X._set_members(sc)
    add = [ids[n] for n, _ in SETS] + [ids[n] for n in SINGLE]
    allm = cur + add
    sc.has_multi = True; sc.maindata = b""; sc.multidata = [struct.pack("<I", len(allm))] + [struct.pack("<I", x) for x in allm]
    X._write(zpath, lv, wav, names)
    return "jungle radio sounds (%d, range %g m)" % (len(VOICES), range_m)

# ------------------------------------------------------------------ c47menu.ini: zones + units
def load_zones(tag):
    p = os.path.join(ZONES_DIR, tag + ".json")
    if not os.path.isfile(p): return None
    with open(p, encoding="utf-8") as f: return json.load(f)


def _world_pos(lv):
    """{object id: world (x, y, z)} (row-vector matrices, parents first; tools/levelmap.py Level, without numpy)."""
    import c47lvl as L
    byc = {id(o.chunk): o for o in lv.objects}
    out = {}
    def mul(a, b):                                   # 4x4 row-vector matrices as lists
        return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
    def walk(ch, pm):
        for sc in ch.subchunks:
            o = byc.get(id(sc))
            if o is None: continue
            r = L.get_rot(lv, o); p = L.get_pos(lv, o)
            m = [r[0] + [0.0], r[1] + [0.0], r[2] + [0.0], list(p) + [1.0]]
            w = m if pm is None else mul(m, pm)
            out[o.id] = tuple(w[3][:3]); walk(sc, w)
    for tg in ("PLCP", "TORP"):
        c = lv.root.find(tg)
        if c is not None: walk(c, None)
    return out


def _chars(zpath):
    """[(engine name, path tuple, world (x, y, z), {script variable: value})] of the level's scripted characters."""
    import c47lvl as L, c47spk as S
    lv = L.open_level(zpath)
    wp = _world_pos(lv)
    out = []
    for o in lv.objects:
        if o.classname != "ZTRACKLNKOBJ" or not o.path or o.path[0] == "<clip>": continue
        try: d, names = L.script_vars(o)
        except ValueError: continue
        vals = {n: d.entries[2 + i][2] for i, n in enumerate(names) if 2 + i < len(d.entries) and d.entries[2 + i][0] in (S.T_REF, S.T_INT, S.T_FLOAT)}
        out.append((o.path[-1], tuple(o.path), wp.get(o.id, (0.0, 0.0, 0.0)), vals))
    return lv, wp, out


def _man(name, p): return (name, int(round(p[0])), int(round(p[2])))


def units_c42(zpath):
    """C4_2 (the temple): the two patrols, the talking pair and the two square guards walk (mobile), the 180-degree guard
    and the pig watcher stand. Engine names = the object names (PatrolGuardA ...); starts = the level positions."""
    lv, wp, cs = _chars(zpath)
    pos = {c[0]: c[2] for c in cs}
    spec = [("Patrol A", 1, ["PatrolGuardA"]), ("Patrol B", 1, ["PatrolGuardB", "PatrolGuardB_Follower"]),
            ("Talking guards", 1, ["TalkingGuard1", "TalkingGuard2"]), ("Square guard 2", 1, ["SquareGuard2"]),
            ("Square guard 3", 1, ["SquareGuard3"]), ("Square guard 1", 0, ["SquareGuard1"]), ("Pig guard", 0, ["PigWatchingGuard"])]
    return [(n, m, [_man(x, pos[x]) for x in men if x in pos]) for n, m, men in spec if any(x in pos for x in men)]


# C4_3 post groups (the character's parent group in the level) -> unit name; every tower guard is a unit of his own
C43_POSTS = [("MansionGuards_outside", "Mansion yard"), ("MansionGuards", "Mansion"), ("LabGuards", "Lab"),
             ("OuterEntranceGuards", "South gate"), ("InnerEntranceGuards", "West gate"), ("PlaneGuards", "Plane")]


def units_c43(zpath):
    """C4_3 (the drug lord's compound): the 12 patrol teams (officer + 2 soldiers; PatrolPath_Outer and
    PatrolPath_Perimeter, 6 teams each, all parked at one point in the level - their start is the path point number
    StartPathPos, as PatrolGuard.sdl's constructor places them) are the mobile units; the mansion, lab, gates, plane,
    jungle groups and each tower guard stand. A man whose engine name is not unique (the patrols' ColumbianSoldier_01
    ...) is only listed with a trusted start position (a patrol's path point, or a level position nobody else shares)."""
    import c47lvl as L, c47spk as S
    lv, wp, cs = _chars(zpath)
    byid = lv.byid
    count = {}
    shared = {}
    for n, path, p, v in cs:
        count[n] = count.get(n, 0) + 1
        k = (round(p[0]), round(p[2])); shared[k] = shared.get(k, 0) + 1
    def pts(lid):
        for x in byid[lid].dbl.entries:
            if x[0] == S.T_REFTAB: return x[2]
        return []
    teams = {}
    for o in lv.objects:
        if o.classname != "ZTRACKLNKOBJ" or not o.path or o.path[0] == "<clip>" or o.path[-2:-1] == []: continue
        if not (len(o.path) > 1 and re.match(r"Team\d+$", o.path[-2])): continue
        try: d, names = L.script_vars(o)
        except ValueError: continue
        v = {n: d.entries[2 + i][2] for i, n in enumerate(names) if 2 + i < len(d.entries)}
        lid = v.get("WayPoints"); spp = v.get("StartPathPos", 0)
        if lid not in byid: continue
        ids = pts(lid)
        if not ids or spp >= len(ids): continue
        route = byid[lid].path[-1] if byid[lid].path else "Path"      # PatrolPath_Outer / PatrolPath_Perimeter
        kind = "Outer patrol" if "outer" in route.lower() else "Perimeter patrol"
        teams.setdefault((kind, int(o.path[-2][4:])), []).append((0 if "Officer" in o.path[-1] else 1, _man(o.path[-1], wp[ids[spp]])))
    out = [("%s %d" % k, 1, [m for _, m in sorted(v)]) for k, v in sorted(teams.items())]
    posts = {}
    for n, path, p, v in cs:
        grp = path[-2] if len(path) > 1 else ""
        if grp == "TowerGuards": key = "Tower"
        else: key = next((u for g, u in C43_POSTS if g == grp), None)
        if key is None: continue
        if count[n] > 1 and shared[(round(p[0]), round(p[2]))] > 1: continue          # no trusted start position
        posts.setdefault(key, []).append((0 if "Officer" in n else 1, p[0], _man(n, p)))
    for key, u in [("Mansion yard", "Mansion yard"), ("Mansion", "Mansion"), ("Lab", "Lab"), ("South gate", "South gate"),
                   ("West gate", "West gate"), ("Plane", "Plane")]:
        men = [m for _, _, m in sorted(posts.get(key, []))]
        for i in range(0, len(men), 7):
            out.append((u if len(men) <= 7 else "%s %d" % (u, i // 7 + 1), 0, men[i:i + 7]))
    for k, (_, _, m) in enumerate(sorted(posts.get("Tower", []), key=lambda x: (x[2][1], x[2][2]))):
        out.append(("Tower %d" % (k + 1), 0, [m]))
    return out


def units(zpath, tag="C4_1"):
    """[(unit name, mobile, [(engine name, x, z)])] of a jungle level's soldiers (see the three level functions)."""
    return {"C4_1": units_c41, "C4_2": units_c42, "C4_3": units_c43}[tag](zpath)


def units_c41(zpath):
    """[(unit name, mobile, [(engine name, x, z)])] of a C4 level's soldiers: Patrol N (officer first), the paired
    posts, the bridge, the escort. Script refs differ per run (object table index | generation << 18), so c47menu finds
    each man by the name the engine gives his character ([tlo+0x44]+0x34: "Patrol_01_Officer", "ColumbianSoldier_01"
    x20) and, among same-named ones, by the start position nearest to (x, z) (cm)."""
    import c47lvl as L
    lv = L.open_level(zpath)
    wp = _world_pos(lv)
    groups = {}
    for o in lv.objects:
        if o.classname != "ZTRACKLNKOBJ" or not o.path or o.path[0] == "<clip>": continue
        nm = o.path[-1]; grp = o.path[-2] if len(o.path) > 1 else ""
        p = wp.get(o.id, (0.0, 0.0, 0.0)); man = (nm, int(round(p[0])), int(round(p[2])))
        m = re.match(r"Patrol_0?(\d+)_(Officer|Sold)", nm)
        if m:
            groups.setdefault(("Patrol %s" % m.group(1), 1, 0), []).append((0 if m.group(2) == "Officer" else 1, man)); continue
        m = re.match(r"Soldiers_0?(\d+)$", grp)
        if m and nm.startswith("ColumbianSoldier"):
            groups.setdefault(("Post %s" % m.group(1), 0, 1), []).append((1, man)); continue
        if grp.startswith("SoldiersAndOfficer") or nm.startswith(("ColumbianOfficer_", "TowerSoldier")):
            groups.setdefault(("Bridge", 0, 2), []).append((0 if "Officer" in nm else 1, man)); continue
        if nm.startswith("Delegation_"):
            groups.setdefault(("Escort", 0, 3), []).append((0 if "Officer" in nm else 1, man)); continue
    def order(k):
        num = re.search(r"\d+", k[0])
        return (k[2], int(num.group()) if num else 0)
    return [(k[0], k[1], [man for _, man in sorted(groups[k])]) for k in sorted(groups, key=order)]


def ini_text(enabled, fresh, levels=LEVELS):
    """[Radio] (settings) + one [Radio_<tag>] per level (zones, grid, units)."""
    s = ("[Radio]\n"
         "; jungle radio (c47menu radio.rs + Guard.sdl rr_jungle_radio.py; feature jungle_radio, needs hunt_ai): a soldier who\n"
         "; spots 47 (Contact) or loses him (a hunt call) radios it after DelayMs: his own bark through a walkie-talkie + a\n"
         "; RADIO line naming his unit, the zone and 47's heading. ReplyMs later up to Commit other patrols answer and move\n"
         "; in to secure that zone (spread over it, then search SearchS s in RadiusCm; the run may take GoS s); the Reserve\n"
         "; patrols farthest away keep their routes (one says so). A new zone or a new contact after GapS s is reported\n"
         "; again (and the patrols redirected); when the hunt dies down: \"lost him\". Voice=0: text only. Text=0: no RADIO\n"
         "; lines. TextS: how long a line stays up. SpreadCm: how far from the spot the patrol's men fan out.\n"
         "Enabled=%d\n" % (1 if enabled else 0)
         + "DelayMs=1200\n"
           "ReplyMs=2600\n"
           "GapS=20\n"
           "Commit=2\n"
           "Reserve=1\n"
           "SearchS=60\n"
           "GoS=90\n"
           "RadiusCm=1500\n"
           "SpreadCm=2500\n"
           "Voice=1\n"
           "Text=1\n"
           "TextS=6\n")
    import glob
    for tag in levels:
        zd = load_zones(tag)
        zs = glob.glob(os.path.join(fresh, "C*", tag + ".zip"))
        if not zd or not zs: continue
        s += "[Radio_%s]\n" % tag
        g = zd.get("grid")
        if g: s += "Grid=%d,%d,%d,%d,%d\n" % (g["origin"][0], g["origin"][1], g["cell_m"] * 100, g["cols"], g["rows"])
        zones = zd.get("zones", [])
        s += "Zones=%d\n" % len(zones)
        for k, z in enumerate(zones):
            name = re.sub(r"[|;%\r\n]", "", z["name"])
            s += "Z%d=%d|%s|%s\n" % (k + 1, z["id"], name, ";".join("%d,%d" % (p[0], p[1]) for p in z["poly"]))
        us = units(zs[0], tag)
        s += "Units=%d\n" % len(us)
        for k, (name, mob, men) in enumerate(us):
            s += "U%d=%s|%d|%s\n" % (k + 1, name, mob, ";".join("%s@%d,%d" % m for m in men))
    return s


if __name__ == "__main__":
    # python rr_jungle_radio.py ini            -> prints the c47menu.ini blocks (clean install)
    # python rr_jungle_radio.py sounds LEVEL.zip [REPEAT_DIR]   (rewrites the zip in place)
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    if len(sys.argv) > 1 and sys.argv[1] == "ini": print(ini_text(True, fresh))
    elif len(sys.argv) > 2 and sys.argv[1] == "sounds": print(apply_sounds(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else fresh))
