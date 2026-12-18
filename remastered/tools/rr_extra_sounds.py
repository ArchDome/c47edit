"""Remastered and Restored: borrowed sounds for two features (branch audio-009).

  derringer_sounds   the Derringer (GunDerringer, C1_4 / C3_1 ...) is mute in stock C47: its PosBox_MuzzleExit state has
                     Sound 0 and it has no Empty / Reload states at all. Here (like rr_sd_sounds.py, same wave / sound
                     object layout): its muzzle gets a shot (Hitman 2's Colt Python shot), and the Deagle's
                     _Empty / _ReloadClipIn / _ReloadChamber ItemStates are cloned into it (an ItemState's
                     `<end ZGEOM_ItemState>` value is a state mask: 256 empty, 512 reload) with the Python's cylinder
                     "open" / "close" clicks for the break-open reload and the stock Gun_Empty click for a dry fire.
                     Equip / holster / drop already have sounds in stock (PullGun / HolsterGun / DefaultDropSoundGun).
  sleep_sounds       RR_Snore: one snoring sound (Hitman: Contracts' Snorring_E_M2_03) added to every level's sound
                     bank; being.sdl's RRSedated state (rr_sleep.py, feature syringe) plays it with
                     TrackLinkObj.PlaySound("RR_Snore") every few seconds while the victim sleeps.

The sources are the owner's own exports (HitmanAudioTool v1.0.1, editors/HitmanAudioTool_v1.0.1/Hitman Games Audio):
game data, never committed. They are converted once (22050 Hz mono IMA ADPCM via rr_voice) and cached in
mod/assets/sounds/extra (gitignored with every *.wav), which the installer's assets copy carries.
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S
import rr_sd_sounds as R

EXPORTS = [os.path.join(C47, "editors", "HitmanAudioTool_v1.0.1", "Hitman Games Audio"),
           r"J:\GameDev\C47\editors\HitmanAudioTool_v1.0.1\Hitman Games Audio"]
PY = "H2SA/Scenes/C1-1/C1-1__MAIN.WHD/SoundFX/Weapons/Guns/"
CACHE = [os.path.join(C47, "mod", "assets", "sounds", "extra")]
# (cache/file name, export path)
SRC = {"Derringer_Shot.wav": PY + "GunColtPython_Shot.wav",
       "Derringer_Open.wav": PY + "GunColtPython_Open.wav",
       "Derringer_Close.wav": PY + "GunColtPython_Close.wav",
       "Snore.wav": "HCon/Streams/Snorring_E_M2_03.wav"}
WAVE_DIR = "Sound\\AllLevels\\Waves\\RR\\"

def source(name):
    """Path of the (cached) wav `name`, or None."""
    for d in CACHE + [os.path.join(os.environ.get("C47_ASSETS", ""), "sounds", "extra")]:
        p = os.path.join(d, name)
        if os.path.isfile(p): return p
    for e in EXPORTS:
        p = os.path.join(e, SRC[name])
        if os.path.isfile(p): return p
    return None

def have(names): return all(source(n) for n in names)

def add_sound(lv, types, sndr, wav, nid, base, wavname, params):
    """New wave + sound objects; returns (next free id, sound id)."""
    wid, sid = nid, nid + 1
    R.add(types["WAVC"], wid, WAVE_DIR + base + ".wav", [])
    w = S.Chunk(); w.tag = S.tag("WPCM"); w.has_sub = w.has_multi = False; w.subchunks = []; w.multidata = []
    w.maindata = wavname if isinstance(wavname, bytes) else R.game_wav(source(wavname)); wav.subchunks.append(w)
    R.add(types["SNDC"], sid, base, [struct.pack("<I", wid)] + list(params))
    sndr.multidata += [struct.pack("<I", wid), (WAVE_DIR + base + ".wav").encode("latin-1") + b"\0",
                       struct.pack("<I", sid), base.encode("latin-1") + b"\0"]
    return nid + 2, sid

def _open(zpath, repeat_dir):
    lv = S.Level(zpath)
    ands, types, sndr = R.audio(lv)
    waves = R.parse(types["WAVC"], 0); snds = R.parse(types["SNDC"], 5)
    zr = zipfile.ZipFile(zpath); names = zr.namelist()
    if "Pack.WAV" in names: wav = S.read_chunk(zr.read("Pack.WAV"))
    elif "PackRepeat.WAV" in names:
        wav = R.expand_wav(zr.read("PackRepeat.WAV"), open(os.path.join(repeat_dir, "Repeat.WAV"), "rb").read())
    else: wav = None
    zr.close()
    if wav is not None:
        if len(wav.subchunks) != len(waves): raise ValueError("%s: %d waves, Pack.WAV has %d" % (zpath, len(waves), len(wav.subchunks)))
        if waves != sorted(waves): raise ValueError("%s: waves not in id order" % zpath)
    ids = [struct.unpack("<I", sndr.multidata[k])[0] for k in range(0, len(sndr.multidata), 2)]
    return lv, types, sndr, wav, snds, max(ids) + 1, names

def _write(zpath, lv, wav, names):
    tmp = zpath + ".xs.tmp"
    spk = lv.build_spk()
    zin = zipfile.ZipFile(zpath)
    with zipfile.ZipFile(tmp, "w") as zout:
        for info in zin.infolist():
            if info.filename == "PackRepeat.WAV": continue
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zi.external_attr = info.external_attr
            data = spk if info.filename == lv.spkname else bytes(S.write_chunk(wav, bytearray())) if info.filename == "Pack.WAV" else zin.read(info.filename)
            zout.writestr(zi, data)
        if "Pack.WAV" not in names:
            zout.writestr(zipfile.ZipInfo("Pack.WAV", (2000, 1, 1, 0, 0, 0)), bytes(S.write_chunk(wav, bytearray())),
                          compress_type=zipfile.ZIP_DEFLATED)
    zin.close()
    os.replace(tmp, zpath)

# ---------------------------------------------------------------- Derringer
DR_FILES = ["Derringer_Shot.wav", "Derringer_Open.wav", "Derringer_Close.wav"]
# (new state name, Deagle template state, sound base / wav or None = keep the template's stock sound)
DR_STATES = [("Derringer_Empty", "DesertEagle_Empty", None, None),
             ("Derringer_ReloadClipIn", "DesertEagle_ReloadClipIn", "RR_DR_Open", "Derringer_Open.wav"),
             ("Derringer_ReloadChamber", "DesertEagle_ReloadChamber", "RR_DR_Close", "Derringer_Close.wav")]

def _gun(lv, name):
    return next((o for o in lv.objects if o.name == name and o.path and o.path[-1] == "Items"), None)

def children_of(lv, g):
    return [x for x in lv.objects if any(x.chunk is sc for sc in g.chunk.subchunks)]

# The shot (owner playtest 035: "Derringer audio should be a gun that sounds weaker. Maybe a slightly pitched up beretta
# shot?"): shot = "beretta" takes the stock loud Beretta's shot wave ("Beretta - Shot", Beretta_Shot2.wav, from the first
# clean mission that has it), plays it DR_SEMITONES higher (resampled: shorter too), at DR_GAIN, with a short fade-out.
# shot = "python" = Hitman 2's Colt Python shot (the owner's HitmanAudioTool export; 009 - 035).
DR_SEMITONES = 3.0
DR_GAIN = 0.7
DR_FADE_S = 0.08

def _wav_data(riff):
    """(fmt tuple, data bytes) of a RIFF wave."""
    p = 12; fmt = None; data = b""
    while p + 8 <= len(riff):
        cid, n = riff[p:p + 4], struct.unpack_from("<I", riff, p + 4)[0]
        if cid == b"fmt ": fmt = struct.unpack_from("<HHIIHHHH", riff, p + 8) if n >= 20 else struct.unpack_from("<HHIIHH", riff, p + 8)
        elif cid == b"data": data = riff[p + 8:p + 8 + n]
        p += 8 + n + (n & 1)
    return fmt, data

def beretta_shot(fresh, repeat_dir, semitones=DR_SEMITONES, gain=DR_GAIN):
    """The Derringer's shot: the stock Beretta shot pitched up (game wave bytes, 22050 Hz mono IMA ADPCM), or None."""
    import rr_weapon_sounds as W, rr_voice as V
    d = W.find_sound("Beretta - Shot", fresh, repeat_dir)
    if d is None: return None
    fmt, data = _wav_data(d[2])
    if not fmt or fmt[0] != 17 or fmt[1] != 1 or fmt[4] != V.BLOCK: return None
    x = V.adpcm_decode(data)
    r = 2.0 ** (semitones / 12.0); n = int(len(x) / r)                 # read r samples per output sample: higher + shorter
    out = []
    fade = int(DR_FADE_S * 22050)
    for i in range(n):
        t = i * r; k = int(t); f = t - k
        v = x[k] * (1 - f) + (x[k + 1] if k + 1 < len(x) else x[k]) * f
        g = gain * (min(1.0, (n - i) / fade) if fade else 1.0)
        out.append(int(max(-32768, min(32767, round(v * g)))))
    enc, ns = V.adpcm_encode(out)
    f2 = struct.pack("<HHIIHHHH", 17, 1, 22050, 11100, V.BLOCK, 4, 2, V.PER_BLOCK)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 20) + f2 + b"fact" + struct.pack("<II", 4, ns) + b"data" + struct.pack("<I", len(enc)) + enc
    return b"RIFF" + struct.pack("<I", len(body)) + body

def apply_derringer(zpath, repeat_dir, log=print, fresh=None, shot="beretta"):
    """Shot + empty + reload states for the Derringer of level `zpath` (rewritten in place). Returns a note or ''."""
    shot_wav = beretta_shot(fresh or repeat_dir, repeat_dir) if shot == "beretta" else None
    if shot_wav is None: shot_wav = "Derringer_Shot.wav"
    if not have([f for f in DR_FILES if f != shot_wav]): return ""
    lv, types, sndr, wav, snds, nid, names = _open(zpath, repeat_dir)
    gun = _gun(lv, "GunDerringer"); deag = _gun(lv, "GunDeserteagle")
    if gun is None or deag is None or wav is None: return ""
    if any(n.startswith("RR_DR_") for _, n, _ in snds): return ""               # already done
    def children(g):
        return [x for x in lv.objects if any(x.chunk is sc for sc in g.chunk.subchunks)]
    muzzle = next((c for c in children(gun) if c.name == "PosBox_MuzzleExit"), None)
    if muzzle is None: return ""
    by_name = {n: m for i, n, m in snds}
    # the Deagle's states (templates), cloned in
    tmpl = {c.name: c for c in children(deag)}
    if not all(t in tmpl for _, t, _, _ in DR_STATES): return ""
    cloned = {}
    for new, t, base, f in DR_STATES:
        cloned[new] = lv.clone_subtree(tmpl[t], new, gun)
    shot_params = by_name["Gun_Empty"][1:]                                       # range 50 / 2.5 like the stock pistols
    nid, shot = add_sound(lv, types, sndr, wav, nid, "RR_DR_Shot", shot_wav, [struct.pack("<f", 75.0), struct.pack("<f", 4.0)] + list(shot_params[2:]))
    made = ["Shot=%d" % shot]
    lv.unshare(muzzle); muzzle.dbl.entries[_sound_idx(muzzle)][2] = shot; lv.dirty.add(muzzle)
    for new, t, base, f in DR_STATES:
        o = cloned[new]
        if base is not None:
            nid, sid = add_sound(lv, types, sndr, wav, nid, base, f, list(shot_params))
            lv.unshare(o); o.dbl.entries[_sound_idx(o)][2] = sid; lv.dirty.add(o)
            made.append("%s=%d" % (base[6:], sid))
    _write(zpath, lv, wav, names)
    return "Derringer sounds (%s)" % ", ".join(made)

def _sound_idx(o):
    pr = o.props()
    i = next(k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>")
    k = i + 1 + R.SOUND_IDX
    assert pr[k][1] == S.T_SND, o.name
    return k

# ---------------------------------------------------------------- 47's own sounds (hero_voice)
# 47's hit handler (HitmanDlc 0xfddf9f0 and two more, 0xfddfa40...) calls the character PlaySound slot (vtable +0x908)
# with "*Pain*"; the call searches the sound SET named by the Hero object's string property ("Hitman"): that set holds
# Body_Drag, Clothes_1, Clothes_2 and the sub-sets Hitman_Die (HitmanDie1/2/5) and Hitman_Pain (HitmanPain3/5/6).
# The stock levels C1_1, C1_4, C2_1, C4_3 and C5_1 have NO "Hitman" set in their SETC chunk, so 47 is mute there when
# shot (and drags bodies / changes clothes silently). Fix: copy the set tree (sets, sounds, waves) from a level that
# has it (C1_2), keeping ids unique.
HERO_SET = "Hitman"
HERO_SRC = os.path.join("C1_HongKong", "C1_2.zip")

def _printable(x):
    return len(x) >= 2 and x.endswith(b"\0") and all(32 <= c < 127 for c in x[:-1])

def sets_of(setc):
    """SETC multidata -> [(ordinal, id, name, params)] (params = the raw entries between the name and the next id)."""
    m = setc.multidata
    idx = [j for j in range(2, len(m)) if _printable(m[j]) and len(m[j - 1]) == 4]
    out = []
    for n, j in enumerate(idx):
        end = (idx[n + 1] - 1) if n + 1 < len(idx) else len(m)
        out.append((n, struct.unpack("<I", m[j - 1])[0], m[j].split(b"\0")[0].decode("latin-1"), list(m[j + 1:end])))
    return out

def _set_members(chunk):
    d = chunk.maindata if not chunk.multidata else b"".join(chunk.multidata)
    n = struct.unpack_from("<I", d, 0)[0]
    return list(struct.unpack_from("<%dI" % n, d, 4)) if n else []

def apply_hero(zpath, repeat_dir, fresh_root, log=print):
    """Give a level without the "Hitman" sound set the one from C1_2. Returns a note or ''."""
    src_z = os.path.join(fresh_root, HERO_SRC)
    if not os.path.isfile(src_z): return ""
    lv, types, sndr, wav, snds, nid, names = _open(zpath, repeat_dir)
    tsets = sets_of(types["SETC"])
    if wav is None or any(n == HERO_SET for _, _, n, _ in tsets): return ""
    sl, stypes, ssndr, swav, ssnds, _, _ = _open(src_z, repeat_dir)
    sname = {struct.unpack("<I", ssndr.multidata[k])[0]: ssndr.multidata[k + 1].split(b"\0")[0].decode("latin-1")
             for k in range(0, len(ssndr.multidata), 2)}
    sset = {i: (n, p, stypes["SETC"].subchunks[o]) for o, i, n, p in sets_of(stypes["SETC"])}
    ssnd = {i: m for i, n, m in ssnds}
    swaves = [i for i, n, m in R.parse(stypes["WAVC"], 0)]                      # id order = Pack.WAV order
    # target name -> id maps (reuse what the level has)
    tname = {n: i for i, n, m in R.parse(types["WAVC"], 0)}                      # live objects only: the stock level's SNDR
    tname.update({n: i for i, n, m in snds}); tname.update({n: i for o, i, n, p in tsets})  # still names 47's removed sets
    def row(i, n):                                      # SNDR row for a new object; drop the stale row of that name
        q = sndr.multidata; keep = []
        for k in range(0, len(q), 2):
            if q[k + 1].split(b"\0")[0].decode("latin-1") != n: keep += [q[k], q[k + 1]]
        sndr.multidata[:] = keep + [struct.pack("<I", i), n.encode("latin-1") + b"\0"]; tname[n] = i
    tsndn = {n for i, n, m in snds}
    state = {"nid": nid, "n": 0}
    def new_id(): state["nid"] += 1; return state["nid"] - 1
    def copy_wave(wid):
        wn = sname[wid]
        if wn in tname: return tname[wn]
        i = new_id(); R.add(types["WAVC"], i, wn, [])
        w = S.Chunk(); w.tag = S.tag("WPCM"); w.has_sub = w.has_multi = False; w.subchunks = []; w.multidata = []
        w.maindata = swav.subchunks[swaves.index(wid)].maindata; wav.subchunks.append(w)
        row(i, wn); return i
    def copy_sound(sid):
        n = sname[sid]
        if n in tname: return tname[n]
        m = ssnd[sid]; w = copy_wave(struct.unpack("<I", m[0])[0])
        i = new_id(); R.add(types["SNDC"], i, n, [struct.pack("<I", w)] + list(m[1:]))
        row(i, n); state["n"] += 1; return i
    template = next(c for c in types["SETC"].subchunks if c.has_multi and c.multidata)
    def copy_set(sid):
        n, params, sub = sset[sid]
        if n in tname: return tname[n]
        kids = [copy_set(x) if x in sset else copy_sound(x) for x in _set_members(sub)]
        i = new_id()
        R.add(types["SETC"], i, n, params)
        c = S.Chunk(); c.tag = template.tag; c.has_sub = False; c.subchunks = []
        if kids:
            c.has_multi = True; c.maindata = b""; c.multidata = [struct.pack("<I", len(kids))] + [struct.pack("<I", k) for k in kids]
        else:
            c.has_multi = False; c.maindata = struct.pack("<I", 0); c.multidata = []
        types["SETC"].subchunks.append(c)
        row(i, n); return i
    hid = next(i for i, (n, p, s) in sset.items() if n == HERO_SET)
    copy_set(hid)
    _write(zpath, lv, wav, names)
    return "47 voice set (%d sounds)" % state["n"]

# ---------------------------------------------------------------- snoring
SNORE_FILES = ["Snore.wav"]
SNORE_NAME = "RR_Snore"
SNORE_SECONDS = 6.3                                                              # length of the sample (rr_sleep's loop)

def apply_snore(zpath, repeat_dir, log=print):
    """Add the sound RR_Snore (quiet, short range) to level `zpath`'s sound bank. Returns a note or ''."""
    if not have(SNORE_FILES): return ""
    lv, types, sndr, wav, snds, nid, names = _open(zpath, repeat_dir)
    if wav is None or any(n == SNORE_NAME for _, n, _ in snds): return ""
    # params = the "Male_DieStrangled" sound's (a character voice), with a lower first value: a quiet sleeper
    like = next((m for i, n, m in snds if n == "Male_DieStrangled"), None) or snds[0][2]
    params = [struct.pack("<f", 38.0)] + list(like[2:])
    nid, sid = add_sound(lv, types, sndr, wav, nid, SNORE_NAME, "Snore.wav", params)
    _write(zpath, lv, wav, names)
    return "snore sound (%d)" % sid

if __name__ == "__main__":                       # python rr_extra_sounds.py derringer|snore LEVEL.zip [REPEAT_DIR]
    fresh = sys.argv[3] if len(sys.argv) > 3 else os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    if sys.argv[1] == "hero": print(apply_hero(sys.argv[2], fresh, fresh))
    else: print({"derringer": apply_derringer, "snore": apply_snore}[sys.argv[1]](sys.argv[2], fresh))
