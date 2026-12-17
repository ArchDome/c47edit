"""Remastered and Restored: the silenced pistol (Beretta 92 SD / Silverballer SD = the GunBeretta92_Silenced slot) gets
the owner's own sounds: shot, clip in, chamber, empty click (source-art/HiRes/Hardballer/Silenced Hardballer/sounds;
copies in mod/assets/sounds/sd, gitignored with every *.wav: game data stays local).

How a gun's sounds are chosen (tasks/notes/re-weapons.md, item 4): each state of the gun is a ZGEOM_ItemState whose
members after the class end are [bIsMain, sItemID, lDestination, fActivateDelay, fDeactivateTime, bReuseStateGeom,
bAutoRemove, pAnimName, rUseGeom, Sound, SoundEvent, KeepSoundInItem, bOnlyVisible]: the fire sound is
PosBox_MuzzleExit's Sound (SoundEvent stays SILENT_SHOT, what guards hear), reload = <gun>_ReloadClipIn /
_ReloadChamber, empty = <gun>_Empty. Stock, the SD shares the loud Beretta's reload sounds and every gun's Gun_Empty.

A level's sounds (format from c47edit by AdrienTD / archdome, AudioManager.cpp + gameobj.cpp):
  Pack.SPK  ANDS ("SDNA") subchunks WAVC (waves) / SNDC (sounds) / ...: multidata [1, count, then per object: id, name,
            members]; a sound's members = waveRef, 3 floats (range-like, e.g. Gun_Silenced 72 / 4 / 0), u32.
            SNDR ("RDNS"): multidata pairs (id, name) of every audio object. Ids are one space for all types.
  Pack.WAV  chunk "WAV" with one "WPCM" subchunk (a whole RIFF file) per wave, in wave-id order.
            A fresh level has PackRepeat.WAV instead (an index into the global Repeat.WAV): expanded here the way
            c47edit's Chunk::reconstructPackFromRepeat does (PackRepeat = u32 ?, u32 header length, the full pack's
            chunk headers, then records (Repeat.WAV offset, offset in the full pack, size, first u32)).
New objects get the next free ids (printed by the build log note); waves are IMA ADPCM 22050 Hz mono, 512-byte blocks
like the game's (the owner's 16-bit PCM files are encoded with rr_voice's encoder).
"""
import os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import c47spk as S

SRC_DIRS = [os.path.join(C47, "mod", "assets", "sounds", "sd"),
            os.path.join(C47, "source-art", "HiRes", "Hardballer", "Silenced Hardballer", "sounds"),
            r"J:\GameDev\C47\mod\assets\sounds\sd",
            r"J:\GameDev\C47\source-art\HiRes\Hardballer\Silenced Hardballer\sounds"]
GUN = "GunBeretta92_Silenced"
# (new wave/sound base name, owner file, the SD state(s) it replaces, stock sound whose params it copies)
SOUNDS = [("RR_SD_Shot", "Silenced Shot.wav", ("PosBox_MuzzleExit",), "Gun_Silenced"),
          ("RR_SD_ClipIn", "Clip in.wav", ("Beretta92_Silenced_ReloadClipIn",), "Beretta - Clip-In"),
          ("RR_SD_Chamber", "chamber.wav", ("Beretta92_Silenced_ReloadChamber",), "Beretta - Chambering"),
          ("RR_SD_Empty", "empty click.wav", ("Beretta92_Silenced_Empty",), "Gun_Empty")]
# feature loud_shot_sound: the loud Hardballer / Silverballer slot gets the owner's "unsilenced shot.wav" (like = None:
# copy the params of the sound the state uses now - its name differs per level, e.g. "AMT_Shot")
LOUD_GUN = "GunHardBaller"
LOUD_SOUNDS = [("RR_SB_Shot", "unsilenced shot.wav", ("PosBox_MuzzleExit",), None)]
WAVE_DIR = "Sound\\AllLevels\\Waves\\Shots\\RR\\"
# a `like` sound the level has only in SNDR (the global name list), with no SNDC object: C0_1 / C1_1 / C4_1 / C4_2 /
# C5_1 / C5_2 have no Gun_Silenced (no stock silenced gun; the armory's imported Beretta SD points at the name), so the
# Silverballer SD there kept the stock shot (playtest 030 audit). The params every clean mission that has it uses
# (members after the wave ref: 3 floats + u32).
LIKE_DEFAULTS = {"Gun_Silenced": (72.0, 4.0, 0.0, 0), "Beretta - Clip-In": (85.0, 2.5, 0.0, 0),
                 "Beretta - Chambering": (65.0, 2.5, 0.0, 0), "Gun_Empty": (50.0, 2.5, 0.0, 0)}
SOUND_IDX = 9                                      # Sound = the 10th member after "<end ZGEOM_ItemState>"

def tag(s): return S.tag(s)
def find(name):
    for d in SRC_DIRS:
        p = os.path.join(d, name)
        if os.path.isfile(p): return p
    return None
def sources(sounds=SOUNDS): return [find(f) for _, f, _, _ in sounds]
def available(sounds=SOUNDS): return all(sources(sounds))

def game_wav(path):
    """The owner's file as the game's wave: IMA ADPCM files as they are, 16-bit PCM encoded (rr_voice)."""
    d = open(path, "rb").read()
    if d[:4] != b"RIFF" or d[8:12] != b"WAVE": raise ValueError("%s: not a wav" % path)
    fmt = struct.unpack_from("<H", d, 20)[0]
    if fmt == 17: return d
    if fmt == 1:
        import rr_voice
        return rr_voice.speech_wav(path)
    raise ValueError("%s: wav format %d" % (path, fmt))

def expand_wav(index, repeat):
    """PackRepeat.WAV + Repeat.WAV -> the full Pack.WAV chunk (c47edit's reconstructPackFromRepeat)."""
    hlen = struct.unpack_from("<I", index, 4)[0]
    hdr = index[8:8 + hlen]
    # walk the chunk headers, noting where each data block starts in the full pack
    slots = {}
    def walk(p, cur):
        t, info = struct.unpack_from("<II", hdr, p); size = info & 0x3FFFFFFF
        sub, multi = bool(info & 0x80000000), bool(info & 0x40000000)
        c = S.Chunk(); c.tag = t; c.has_sub = sub; c.has_multi = multi; c.subchunks = []; c.multidata = []; c.maindata = b""
        q = p + 8; odat = 8
        if sub or multi: odat = struct.unpack_from("<I", hdr, q)[0]; q += 4
        n = 0
        if sub: n = struct.unpack_from("<I", hdr, q)[0]; q += 4
        lens = []
        if multi:
            m = struct.unpack_from("<I", hdr, q)[0]; q += 4
            lens = list(struct.unpack_from("<%dI" % m, hdr, q)); q += 4 * m
            o = cur + odat
            for k, l in enumerate(lens): slots[o] = (c, k); c.multidata.append(b"\0" * l); o += l
        else:
            slots[cur + odat] = (c, -1)
        if sub:
            sp = cur + 16 + (4 + 4 * len(lens) if multi else 0)
            for _ in range(n):
                sc, q, sp = walk(q, sp); c.subchunks.append(sc)
        return c, q, cur + size
    root, end, _ = walk(0, 0)
    p = 8 + hlen
    while p + 16 <= len(index):
        roff, doff, size, first = struct.unpack_from("<4I", index, p); p += 16
        c, k = slots[doff]
        data = struct.pack("<I", first) + repeat[roff + 4:roff + size]
        if k < 0: c.maindata = data
        else: c.multidata[k] = data
    return root

def audio(lv):
    """{type tag string: (chunk, [(id, name, members)])} of the SPK's ANDS, the SNDR chunk, and per-type member counts."""
    ands = lv.root.find("SDNA")
    out = {}
    for c in ands.subchunks:
        t = struct.pack(">I", c.tag).decode("latin-1")[::-1]          # 'CVAW' -> 'WAVC'
        out[t] = c
    return ands, out, lv.root.find("RDNS")

def parse(c, per):
    m = c.multidata; n = struct.unpack("<I", m[1])[0]; i = 2; objs = []
    for _ in range(n):
        objs.append((struct.unpack("<I", m[i])[0], m[i + 1].split(b"\0")[0].decode("latin-1"), m[i + 2:i + 2 + per])); i += 2 + per
    if i != len(m): raise ValueError("audio type %x: %d of %d entries parsed" % (c.tag, i, len(m)))
    return objs

def add(c, oid, name, members):
    c.multidata += [struct.pack("<I", oid), name.encode("latin-1") + b"\0"] + list(members)
    c.multidata[1] = struct.pack("<I", struct.unpack("<I", c.multidata[1])[0] + 1)

def apply_zip(zpath, repeat_dir, log=print, gun=GUN, sounds=SOUNDS):
    """Add `sounds` to `gun` in level zip `zpath` (rewritten in place). Returns a short note, or '' if nothing to do.
    Default: the SD's four; apply_zip(..., gun=LOUD_GUN, sounds=LOUD_SOUNDS) = the loud pistol's shot."""
    if not available(sounds): return ""
    prefix = sounds[0][0][:6]
    lv = S.Level(zpath)
    states = {}
    for o in lv.objects:
        if gun in o.path and any(o.name in s for _, _, s, _ in sounds):
            try: pr = o.props()
            except Exception: continue
            i = next((k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>"), None)
            if i is not None and len(pr) > i + 1 + SOUND_IDX and pr[i + 1 + SOUND_IDX][1] == S.T_SND:
                states.setdefault(o.name, []).append((o, i + 1 + SOUND_IDX))
    if not states: return ""
    ands, types, sndr = audio(lv)
    waves = parse(types["WAVC"], 0); snds = parse(types["SNDC"], 5)
    by_name = {n: (i, m) for i, n, m in snds}
    if any(n.startswith(prefix) for _, n, _ in snds): return ""             # already done
    zr = zipfile.ZipFile(zpath); names = zr.namelist()
    if "Pack.WAV" in names: wav = S.read_chunk(zr.read("Pack.WAV"))
    elif "PackRepeat.WAV" in names:
        wav = expand_wav(zr.read("PackRepeat.WAV"), open(os.path.join(repeat_dir, "Repeat.WAV"), "rb").read())
    else: return ""
    zr.close()
    if len(wav.subchunks) != len(waves): raise ValueError("%s: %d waves, Pack.WAV has %d" % (zpath, len(waves), len(wav.subchunks)))
    if waves != sorted(waves): raise ValueError("%s: waves not in id order" % zpath)
    ids = [struct.unpack("<I", sndr.multidata[k])[0] for k in range(0, len(sndr.multidata), 2)]
    nid = max(ids) + 1; made = []
    by_id = {i: m for i, n, m in snds}
    for base, f, st, like in sounds:
        if like is None:                                            # the params of the sound the state plays now
            cur = [o.dbl.entries[k][2] for s in st for o, k in states.get(s, [])]
            params = by_id.get(cur[0]) if cur else None
        else:
            params = by_name[like][1] if like in by_name else None
            if params is None and like in LIKE_DEFAULTS:
                params = [b""] + [struct.pack("<f", x) for x in LIKE_DEFAULTS[like][:3]] + [struct.pack("<I", LIKE_DEFAULTS[like][3])]
        if params is None: continue
        wid, sid = nid, nid + 1; nid += 2
        add(types["WAVC"], wid, WAVE_DIR + base + ".wav", [])
        w = S.Chunk(); w.tag = tag("WPCM"); w.has_sub = w.has_multi = False; w.subchunks = []; w.multidata = []
        w.maindata = game_wav(find(f)); wav.subchunks.append(w)
        add(types["SNDC"], sid, base, [struct.pack("<I", wid)] + list(params[1:]))
        sndr.multidata += [struct.pack("<I", wid), (WAVE_DIR + base + ".wav").encode("latin-1") + b"\0",
                           struct.pack("<I", sid), base.encode("latin-1") + b"\0"]
        for s in st:
            for o, k in states.get(s, []):
                lv.unshare(o)                                       # shared with the loud Beretta / every gun's _Empty
                o.dbl.entries[k][2] = sid; lv.dirty.add(o)
        made.append("%s=%d" % (base[6:], sid))
    if not made: return ""
    tmp = zpath + ".sd.tmp"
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
    return "SD sounds (%s)" % ", ".join(made)

if __name__ == "__main__":           # python rr_sd_sounds.py LEVEL.zip [REPEAT_DIR]   (rewrites the zip in place)
    print(apply_zip(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else os.path.join(C47, "Hitman Codename 47 GOG FRESH")))
