"""Test: the Derringer's sound effects (feature derringer_sounds) and the sleeper's snoring (feature sleep_sounds),
tools/rr_extra_sounds.py (+ rr_sleep.py's snore loop). Static (headless sound is unreliable on this PC: the DSOAL device
can't be opened), so the test proves the sound objects EXIST and RESOLVE; what to listen for is in tasks/notes/audio-009.md.

Private copies of C1_4 and C3_1 (the Derringer levels) and C5_1 (any level) from the clean install, in test-results/
(nothing on C:), get the features applied:
 1. Derringer: PosBox_MuzzleExit's Sound = RR_DR_Shot (SNDC, wave in Pack.WAV is IMA ADPCM 22050 Hz mono); the states
    Derringer_Empty (stock Gun_Empty), Derringer_ReloadClipIn (RR_DR_Open) and _ReloadChamber (RR_DR_Close) exist under
    GunDerringer with the state masks 256 / 512 / 512; the Deagle keeps its own sounds; applying twice changes nothing;
    the level still loads (Level() re-parses, ids consistent).
 2. Snore: SNDC has RR_Snore, its wave is ADPCM; being.sdl patched with snore=True plays PlaySound("RR_Snore")
    inside `state RRSedated` (and without snore=True it does not).
python tests/test_extra_sounds.py   exit 0 = pass.  `--stock`: the clean levels (expected to FAIL).
"""
import glob, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S
import rr_sd_sounds as R
import rr_extra_sounds as X
import rr_sleep

RUN_ALONE = False
# the module switch (tests/mutate.py const): the clean levels, nothing applied (= --stock)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "extra_sounds")

def names_of(sndr):
    return {struct.unpack("<I", sndr.multidata[k])[0]: sndr.multidata[k + 1].split(b"\0")[0].decode("latin-1")
            for k in range(0, len(sndr.multidata), 2)}

def state_sound(lv, gun, name):
    g = X._gun(lv, gun)
    c = next((x for x in X.children_of(lv, g) if x.name == name), None) if g else None
    if c is None: return None
    pr = c.props(); i = next(k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>")
    return pr[i][2], pr[i + 1 + R.SOUND_IDX][2]

def wave_ok(lv, z, sid):
    """sound `sid` -> its wave exists in Pack.WAV as IMA ADPCM 22050 Hz mono."""
    _, types, sndr = R.audio(lv)
    snds = {i: m for i, n, m in R.parse(types["SNDC"], 5)}
    waves = sorted(i for i, n, m in R.parse(types["WAVC"], 0))
    wid = struct.unpack("<I", snds[sid][0])[0]
    wav = S.read_chunk(zipfile.ZipFile(z).read("Pack.WAV"))
    data = wav.subchunks[waves.index(wid)].maindata
    return struct.unpack_from("<HHI", data, 20) == (17, 1, 22050) and len(data) > 1000

def derringer(tag, stock):
    src = glob.glob(os.path.join(FRESH, "C*", tag + ".zip"))[0]
    z = os.path.join(OUT, tag + ".zip"); shutil.copy2(src, z)
    note = "" if stock else X.apply_derringer(z, FRESH)
    lv = S.Level(z); _, types, sndr = R.audio(lv); nm = names_of(sndr)
    snds = {i: n for i, n, m in R.parse(types["SNDC"], 5)}
    res = {}
    for st, want, mask in (("PosBox_MuzzleExit", "RR_DR_Shot", 32), ("Derringer_Empty", "Gun_Empty", 256),
                           ("Derringer_ReloadClipIn", "RR_DR_Open", 512), ("Derringer_ReloadChamber", "RR_DR_Close", 512)):
        r = state_sound(lv, "GunDerringer", st)
        res[st] = bool(r) and r[0] == mask and snds.get(r[1]) == want and (not want.startswith("RR_") or wave_ok(lv, z, r[1]))
    deag = state_sound(lv, "GunDeserteagle", "PosBox_MuzzleExit")
    fl = S.Level(src); fnm = state_sound(fl, "GunDeserteagle", "PosBox_MuzzleExit")
    res["deagle unchanged"] = deag == fnm
    again = "" if stock else X.apply_derringer(z, FRESH)                      # second run: nothing to do
    res["idempotent"] = again == ""
    print("  %s: %s | %s" % (tag, note, res))
    return all(res.values())

def snore(stock):
    tag = "C5_1"
    src = glob.glob(os.path.join(FRESH, "C*", tag + ".zip"))[0]
    z = os.path.join(OUT, tag + ".zip"); shutil.copy2(src, z)
    note = "" if stock else X.apply_snore(z, FRESH)
    lv = S.Level(z); _, types, sndr = R.audio(lv)
    sid = next((i for i, n, m in R.parse(types["SNDC"], 5) if n == X.SNORE_NAME), None)
    ok = sid is not None and wave_ok(lv, z, sid)
    zr = zipfile.ZipFile(src)
    being = [n for n in zr.namelist() if n.replace("\\", "/").lower().endswith("std/being.sdl")][0]
    txt = zr.read(being).decode("latin-1")
    on, off = rr_sleep.patch_being(txt, True), rr_sleep.patch_being(txt, False)
    def in_state(t):
        a = t.index("state RRSedated()"); b = t.index("state Dead()")
        return 'PlaySound("RR_Snore")' in t[a:b] and "RRSNORE" in t[a:b]
    script = in_state(on) and not in_state(off) and 'PlaySound("RR_Snore")' not in off
    print("  %s: %s | sound resolves %s; script plays it in RRSedated %s" % (tag, note, ok, script))
    return ok and script

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True)
    print("sources:", {n: bool(X.source(n)) for n in X.SRC})
    ok = all(X.source(n) for n in X.SRC)
    for tag in ("C1_4", "C3_1"): ok = derringer(tag, stock) and ok
    ok = snore(stock) and ok
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
