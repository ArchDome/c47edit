"""Test: every weapon makes its sounds in every mission (feature weapon_sounds, tools/rr_weapon_sounds.py) and the
Derringer's shot is the pitched-up Beretta shot (rr_extra_sounds.beretta_shot; owner playtest 035).

Static, no game:
  1. every mission zip of the build (headless.GAME, or --dir <install>): every sound ref inside a ZITEMGROUPWEAPON
     subtree names a live SNDC / SETC object whose wave is in Pack.WAV (an SNDR-only name = a silent shot; playtest 035
     audit: Deagle, Beretta SD, Luger, R93, Blowgun ... in the missions the armory brought them to).
  2. a copy of the clean C1_1 gets weapons it never had (GunDeserteagle, GunBeretta92_Silenced, RifleM16A2,
     GunDerringer; rr_armory_groups as the build does), then the Derringer sounds and rr_weapon_sounds: no missing refs;
     each new weapon's shot names the same sound NAME as in its donor; the Derringer's RR_DR_Shot wave is IMA ADPCM
     and DR_SEMITONES shorter than the Beretta's (pitched up), quieter (peak), not the Colt Python file; a second run
     changes nothing.
--stock: step 2 without rr_weapon_sounds (expected FAIL: the imported weapons' sounds are missing).   exit 0 = pass
"""
import glob, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S
import rr_sd_sounds as R
import rr_extra_sounds as X
import rr_weapon_sounds as W

RUN_ALONE = False
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "weapon_sounds")
NEW = ["GunDeserteagle", "GunBeretta92_Silenced", "RifleM16A2", "GunDerringer"]
STOCK = "--stock" in sys.argv   # step 2 without rr_weapon_sounds: expected FAIL (step 1 reads the built install either way)
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 13 notes: tasks/notes/audit-batch13.md)

def wave_of(z, lv, sid):
    """Pack.WAV / PackRepeat wave bytes of sound id `sid` in level zip z, or None."""
    _, types, sndr = R.audio(lv)
    snds = {i: m for i, n, m in R.parse(types["SNDC"], 5)}
    if sid not in snds: return None
    waves = [i for i, n, m in R.parse(types["WAVC"], 0)]
    wid = struct.unpack("<I", snds[sid][0])[0]
    if wid not in waves: return None
    zr = zipfile.ZipFile(z); names = zr.namelist()
    wav = S.read_chunk(zr.read("Pack.WAV")) if "Pack.WAV" in names else \
        R.expand_wav(zr.read("PackRepeat.WAV"), open(os.path.join(FRESH, "Repeat.WAV"), "rb").read())
    zr.close()
    k = waves.index(wid)
    return wav.subchunks[k].maindata if k < len(wav.subchunks) else None

def audit(z):
    """[text] of the weapon sound refs of level z with no live sound object or no wave."""
    lv = S.Level(z); _, types, sndr = R.audio(lv)
    bad = ["%s/%s -> %d %r" % (g, o.name, v, n) for g, o, v, n in W.missing_refs(lv, types, sndr)]
    snds = {i: m for i, n, m in R.parse(types["SNDC"], 5)}
    wids = {i for i, n, m in R.parse(types["WAVC"], 0)}
    for g, o in W.weapon_objects(lv):
        for ents, k in W.snd_entries(o.dbl):
            v = ents[k][2]
            if v in snds and struct.unpack("<I", snds[v][0])[0] not in wids: bad.append("%s/%s -> %d: no wave" % (g, o.name, v))
    return sorted(set(bad))

def muzzle_sound(lv, gun):
    """SNDR name of gun's PosBox_MuzzleExit Sound, or None."""
    _, types, sndr = R.audio(lv); nm = W.sndr_names(sndr)
    for g, o in W.weapon_objects(lv):
        if g == gun and o.name == "PosBox_MuzzleExit":
            e = [ents[k][2] for ents, k in W.snd_entries(o.dbl)]
            return (e[0], nm.get(e[0])) if e else (0, None)
    return None

def built(root):
    zs = sorted(glob.glob(os.path.join(root, "C*", "*.zip")))
    zs = [z for z in zs if len(os.path.basename(z)) == 8 and os.path.basename(z)[2] == "_"]   # C1_1.zip ...
    ok = True
    for z in zs:
        bad = audit(z)
        print("  %s: %s" % (os.path.basename(z), "ok" if not bad else "%d missing: %s" % (len(bad), "; ".join(bad[:4]))))
        ok = ok and not bad
    return ok and bool(zs)

def peak(riff):
    import rr_voice as V
    f, d = X._wav_data(riff)
    x = V.adpcm_decode(d)
    return len(x), max(abs(v) for v in x)

def synthetic(stock):
    import rr_armory_groups as A
    os.makedirs(OUT, exist_ok=True)
    src = os.path.join(FRESH, "C1_HongKong", "C1_1.zip"); z = os.path.join(OUT, "C1_1.zip"); tmp = os.path.join(OUT, "C1_1_src.zip")
    shutil.copy2(src, tmp)
    donors = A.donor_map(FRESH)
    import c47lvl as L
    gd = L._game_dir; L._game_dir = lambda p: FRESH       # the copy's PackRepeat textures index the clean install's Repeat.*
    try: added = A.apply_zip(tmp, z, donors, only=set(NEW), log=lambda m: None)
    finally: L._game_dir = gd
    res = {"imported": all(w in added for w in NEW)}
    X.apply_derringer(z, FRESH, fresh=FRESH)
    note = "" if stock else W.apply_zip(z, FRESH, FRESH, log=lambda m: None)
    bad = audit(z)
    res["no missing refs"] = not bad
    lv = S.Level(z)
    for w in NEW:
        dz, dl = donors[w]; got, want = muzzle_sound(lv, w), muzzle_sound(dl, w)
        if w == "GunDerringer": res[w + " shot"] = bool(got) and got[1] == "RR_DR_Shot"
        else: res[w + " shot"] = bool(got) and got[1] == want[1] and wave_of(z, lv, got[0]) is not None
    sid = muzzle_sound(lv, "GunDerringer")[0]
    dr = wave_of(z, lv, sid)
    ber = W.find_sound("Beretta - Shot", FRESH, FRESH)[2]
    if dr:
        (nd, pd), (nb, pb) = peak(dr), peak(ber)
        want_n = nb / 2 ** (X.DR_SEMITONES / 12.0)
        print("  Derringer shot: %d samples (Beretta %d -> expected ~%d), peak %d (Beretta %d)" % (nd, nb, want_n, pd, pb))
        res["derringer = pitched Beretta"] = struct.unpack_from("<H", dr, 20)[0] == 17 and abs(nd - want_n) < 1100 and pd < pb
    else: res["derringer = pitched Beretta"] = False
    again = W.apply_zip(z, FRESH, FRESH, log=lambda m: None)
    res["idempotent"] = again == ""
    print("  synthetic C1_1 + %s: %s" % (",".join(NEW), note))
    if bad: print("    missing: %s" % "; ".join(bad[:6]))
    print("    %s" % res)
    return all(res.values())

def main():
    stock = STOCK
    root = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else None
    if root is None:
        import headless; root = headless.GAME
    print("1. built missions in %s" % root)
    a = built(root)
    print("2. weapons new to a mission")
    b = synthetic(stock)
    ok = a and b
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
