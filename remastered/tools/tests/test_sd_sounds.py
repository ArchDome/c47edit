"""Test: the silenced pistol's own sounds (feature sd_sounds, tools/rr_sd_sounds.py).

Static part (the TEST install's levels, built by build_mod.py): in every level with GunBeretta92_Silenced, its
PosBox_MuzzleExit / _ReloadClipIn / _ReloadChamber / _Empty states point at the new sound objects RR_SD_Shot /
ClipIn / Chamber / Empty (SNDC), each sound's wave is an RR_SD_* wave (WAVC) whose Pack.WAV data is the owner's file
(IMA ADPCM, 22050 Hz mono), the shot keeps SoundEvent SILENT_SHOT, and the loud Beretta / Hardballer / UZI states keep
their stock sounds (shared property lists were copied, not changed).
Live part: C1_2 (an SD level) starts headless with the new Pack.WAV, 47 gets every weapon (giveall), fires 3 times
and the game is still running (the engine read the new waves).
Gun choice "original" (mod/features.ini [silverballer] silverballer = no, the default; owner, playtest 021: "Beretta
SD and the hardballer back their original sound effects"): the owner's sounds are NOT applied - in every level the
Beretta SD / Hardballer / loud Beretta / UZI states name the same sounds as the clean install's level.
`--stock`: the clean install's levels (expected to FAIL with silverballer = yes: no RR_SD sounds).   exit 0 = pass
"""
import glob, os, struct, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import c47spk as S
import rr_sd_sounds as R

RUN_ALONE = False
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
STATES = {"PosBox_MuzzleExit": "RR_SD_Shot", "Beretta92_Silenced_ReloadClipIn": "RR_SD_ClipIn",
          "Beretta92_Silenced_ReloadChamber": "RR_SD_Chamber", "Beretta92_Silenced_Empty": "RR_SD_Empty"}
LOUD = ("GunBeretta92", "GunHardBaller", "SubUzi")
SB = None            # None = the gun choice of mod/features.ini; True = judge the Silverballer checks whatever the build has
MUTATE = [("const", "SB", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)   # (only a proof on a build with silverballer = no, the default)

def item_states(lv, gun):
    out = {}
    for o in lv.objects:
        if gun not in o.path: continue
        try: pr = o.props()
        except Exception: continue
        i = next((k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>"), None)
        if i is not None and len(pr) > i + 11: out[o.name] = (pr[i + 10][2], pr[i + 11][2])
    return out

def silverballer_build():
    import configparser
    c = configparser.ConfigParser(inline_comment_prefixes=(";",)); c.read(os.path.join(os.path.dirname(TOOLS), "mod", "features.ini"))
    return c.get("silverballer", "silverballer", fallback="no").strip().lower() == "yes"

def sound_names(lv):
    _, types, sndr = R.audio(lv)
    names = {}
    for k in range(0, len(sndr.multidata), 2):
        names[struct.unpack("<I", sndr.multidata[k])[0]] = sndr.multidata[k + 1].split(b"\0")[0].decode("latin-1")
    return names

def check_original(z, fresh):
    """Gun choice "original": every pistol / UZI state names the same sound (and event) as the clean level."""
    lv, fl = S.Level(z), S.Level(fresh)
    na, nb = sound_names(lv), sound_names(fl)
    bad = []
    for g in (R.GUN,) + LOUD:
        a, b = item_states(lv, g), item_states(fl, g)
        for st in sorted(set(a) | set(b)):
            sa, sb_ = a.get(st, (0, 0)), b.get(st, (0, 0))
            if (na.get(sa[0]), sa[1]) != (nb.get(sb_[0]), sb_[1]): bad.append("%s %s: %s vs stock %s" % (g, st, na.get(sa[0]), nb.get(sb_[0])))
    rr = sorted(n for n in na.values() if n.startswith(("RR_SD_", "RR_SB_")))
    print("  %-14s original sounds: %s%s" % (os.path.basename(z), "ok" if not bad and not rr else "FAIL", "".join("\n    " + x for x in bad + rr)))
    return not bad and not rr

def check_level(z, fresh):
    lv = S.Level(z); _, types, sndr = R.audio(lv)
    names = sound_names(lv)
    snds = {i: m for i, n, m in R.parse(types["SNDC"], 5)}
    waves = sorted(i for i, n, m in R.parse(types["WAVC"], 0))
    zr = zipfile.ZipFile(z)
    wav = S.read_chunk(zr.read("Pack.WAV")) if "Pack.WAV" in zr.namelist() else None
    sd = item_states(lv, R.GUN); good = []
    for st, want in STATES.items():
        sid, ev = sd.get(st, (0, 0))
        ok = names.get(sid) == want and sid in snds and wav is not None
        if ok:
            wid = struct.unpack("<I", snds[sid][0])[0]
            data = wav.subchunks[waves.index(wid)].maindata if wid in waves else b""
            src = R.game_wav(R.find(next(f for b, f, _, _ in R.SOUNDS if b == want)))
            ok = names.get(wid, "").endswith(want + ".wav") and data == src and struct.unpack_from("<HHI", data, 20) == (17, 1, 22050)
        if st == "PosBox_MuzzleExit": ok = ok and ev == 9                           # SILENT_SHOT
        good.append(ok)
    loud_ok = True
    fl = S.Level(fresh)
    for g in LOUD:
        a, b = item_states(lv, g), item_states(fl, g)
        if g == R.LOUD_GUN: a.pop("PosBox_MuzzleExit", None); b.pop("PosBox_MuzzleExit", None)   # loud_shot_sound, below
        if a != b: loud_ok = False
    # loud_shot_sound: the Hardballer / loud Silverballer's shot = RR_SB_Shot (the owner's unsilenced shot), still SHOT
    sid, ev = item_states(lv, R.LOUD_GUN).get("PosBox_MuzzleExit", (0, 0))
    shot_ok = names.get(sid) == "RR_SB_Shot" and ev == 1 and sid in snds
    if shot_ok:
        wid = struct.unpack("<I", snds[sid][0])[0]
        shot_ok = wid in waves and wav.subchunks[waves.index(wid)].maindata == R.game_wav(R.find(R.LOUD_SOUNDS[0][1]))
    print("  %-14s SD states %s -> %s; loud pistol shot %d %s; other guns unchanged: %s"
          % (os.path.basename(z), {k[-12:]: sd.get(k, (0,))[0] for k in STATES}, good, sid, shot_ok, loud_ok))
    return all(good) and loud_ok and shot_ok

def main():
    stock = "--stock" in sys.argv
    fresh_root = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
    root = fresh_root if stock else headless.GAME
    sb = silverballer_build() if SB is None else SB
    ok = R.available() if sb else True
    print("gun choice: %s" % ("Silverballer (the owner's sounds)" if sb else "original (the game's sounds)"))
    print("owner samples:", [os.path.basename(p) if p else None for p in R.sources()])
    n = 0
    for z in sorted(glob.glob(os.path.join(root, "C*", "C*_*.zip"))):
        if "_Laptop" in z or "_Pre" in z: continue
        fz = os.path.join(fresh_root, os.path.relpath(z, root))
        try:
            if not item_states(S.Level(z), R.GUN): continue
        except Exception: continue
        n += 1; ok = (check_level(z, fz) if sb else check_original(z, fz)) and ok
    ok = ok and n > 0
    print("levels with the SD:", n)
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=[] if stock else [ASI])
    alive = False
    try:
        g.advance(2.0)
        for _ in range(3):
            headless.u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(2)
            headless.u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320); g.advance(0.7)
        g.advance(1.0); alive = g.hero() != 0
        print("C1_2 with the new sounds: running after 3 shots: %s" % alive)
    finally:
        g.close()
    ok = ok and alive
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
