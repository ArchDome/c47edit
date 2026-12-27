"""NOT RUN YET (written 12-24 by a3-gaps2, no game slots)
(Static, so tried once from the worktree against the main checkout's FRESH and build of 12-23, read-only: PASS;
--stock FAIL. Not yet run by run_all or mutate.py.)
Static test (no game): mod/features.ini [silverballer] derringer_python_shot - which shot the Derringer plays
(derringer_sounds, tools/rr_extra_sounds.py apply_derringer): no (default) = the clean game's Beretta shot ("Beretta -
Shot") pitched up 3 semitones, quieter, with a short fade (owner playtest 035); yes = the older borrowed Hitman 2 Colt
Python shot (the owner's HitmanAudioTool export, Derringer_Shot.wav). The shot is the wave of the new sound object
RR_DR_Shot that the Derringer's PosBox_MuzzleExit state plays.

Route (the wave bytes of RR_DR_Shot, read from each level's Pack.WAV):
  expected  beretta = rr_extra_sounds.beretta_shot(FRESH) made here; python = the export as the game's wave
            (rr_sd_sounds.game_wav). They must differ. The beretta one, decoded, is checked against the clean Beretta
            shot: played back 0..6 semitones lower (linear resampling), it matches the clean shot best at exactly 3
            (correlation at least 0.95), and its peak is at most 0.8 of the clean one's (quieter).
  build     build_mod.patch_level on the clean Derringer levels (the clean missions with a GunDerringer and a
            GunDeserteagle: C1_4, C3_1) into test-results/derringer_shot/, with ONLY derringer_sounds on (every other
            switch off) and derringer_python_shot yes, then no: the muzzle state plays RR_DR_Shot, whose wave is the
            python / the beretta one respectively.
  release   the built levels (build/release, or --release DIR): the same, for this checkout's features.ini value
            (with derringer_sounds off: skipped, printed).
PASS: every check in every Derringer level, at least MIN_LEVELS of them.
`--stock` (and MUTATE): the clean install's levels in place of the builds and the release (no RR_DR_Shot): FAIL.
Needs the owner's Colt Python export (rr_extra_sounds.source; HitmanAudioTool export or mod/assets/sounds/extra) for the
"yes" build: without it that build has no Derringer sounds and FAILs (printed). About 10 s.
Not covered: how it sounds in the game (a headless game is silent; test_derringer_live boots the levels and fires).
Paths: FRESH and build/release of this checkout, or of the checkout named by env C47_DATA_ROOT (read only).
Not RUN_ALONE: no game, private output folder.
"""
import glob, os, struct, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S
import rr_sd_sounds as R, rr_extra_sounds as X, rr_voice as V
import build_mod as B

DATA = os.environ.get("C47_DATA_ROOT") or C47
FRESH = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean levels in place of the builds and the release: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
OUT = os.path.join(TOOLS, "test-results", "derringer_shot")
SEMITONES = 3
MIN_CORR = 0.95
PEAK_MAX = 0.8
MIN_LEVELS = 2

def shot_wave(z):
    """The wave bytes the Derringer's muzzle state plays in level zip z, or None (no RR_DR_Shot on the muzzle)."""
    lv = S.Level(z)
    g = X._gun(lv, "GunDerringer")
    st = next((c for c in X.children_of(lv, g) if c.name == "PosBox_MuzzleExit"), None) if g else None
    if st is None: return None
    pr = st.props(); i = next(k for k, p in enumerate(pr) if p[0] == "<end ZGEOM_ItemState>")
    sid = pr[i + 1 + R.SOUND_IDX][2]
    _, types, sndr = R.audio(lv)
    snds = {i: (n, m) for i, n, m in R.parse(types["SNDC"], 5)}
    if sid not in snds or snds[sid][0] != "RR_DR_Shot": return None
    wid = struct.unpack("<I", snds[sid][1][0])[0]
    waves = sorted(i for i, n, m in R.parse(types["WAVC"], 0))
    zr = zipfile.ZipFile(z)
    if "Pack.WAV" not in zr.namelist(): return None
    return S.read_chunk(zr.read("Pack.WAV")).subchunks[waves.index(wid)].maindata

def samples(riff):
    fmt, data = X._wav_data(riff)
    return np.array(V.adpcm_decode(data), float)

def corr(new, clean, semis):
    """`new` played `semis` semitones lower (stretched), correlated with `clean` over their common length."""
    r = 2.0 ** (semis / 12.0)
    t = np.arange(len(clean)) / r; t = t[t < len(new) - 1]
    s = np.interp(t, np.arange(len(new)), new); c = clean[:len(s)]
    return float(np.dot(s, c) / (np.linalg.norm(s) * np.linalg.norm(c) + 1e-9))

def build(z, python):
    B.F = {k: False for k in FEATS}; B.F.update(derringer_sounds=True, derringer_python_shot=python)
    out = os.path.join(OUT, "%s_%s.zip" % (os.path.basename(z)[:4], "python" if python else "beretta"))
    if STOCK: return z, []
    return out, B.patch_level(z, out, os.path.basename(z)[:4], False)

def main():
    global FEATS
    B.FRESH = FRESH; os.makedirs(OUT, exist_ok=True)
    FEATS = B.load_features(B.FEATURES)
    rel_sounds = FEATS.get("derringer_sounds", True) is True
    rel_python = FEATS.get("derringer_python_shot", False) is True
    print("data: %s; release: %s%s; this checkout's features.ini: derringer_sounds=%s derringer_python_shot=%s" % (
        DATA, REL, "  (--stock: the clean install)" if STOCK else "", rel_sounds, rel_python))
    ok = True
    beretta = X.beretta_shot(FRESH, FRESH)
    src = X.source("Derringer_Shot.wav")
    python = R.game_wav(src) if src else None
    clean = X._wav_data(__import__("rr_weapon_sounds").find_sound("Beretta - Shot", FRESH, FRESH)[2])
    c_s = np.array(V.adpcm_decode(clean[1]), float)
    b_s = samples(beretta) if beretta else np.zeros(2)
    cs = [corr(b_s, c_s, k) for k in range(7)]
    peak = float(np.abs(b_s).max() / np.abs(c_s).max())
    good = (beretta is not None and python is not None and beretta != python and max(range(7), key=lambda k: cs[k]) == SEMITONES
            and cs[SEMITONES] >= MIN_CORR and peak <= PEAK_MAX)
    ok &= good
    print("%-4s expected waves: beretta %s bytes (vs the clean shot played 0-6 semitones lower: correlation %s, want the best at %d and >= %.2f;"
          " peak x%.2f, want <= %.1f), python %s bytes (%s)"
          % ("ok" if good else "FAIL", None if beretta is None else len(beretta), [round(x, 2) for x in cs], SEMITONES, MIN_CORR, peak, PEAK_MAX,
             None if python is None else len(python), src or "the Colt Python export is not on this PC"))
    name = lambda w: "none" if w is None else "beretta" if w == beretta else "python" if w == python else "other (%d bytes)" % len(w)
    n = 0
    for z in sorted(glob.glob(os.path.join(FRESH, "C[0-5]_*", "C?_?.zip"))):
        lv = S.Level(z)
        if X._gun(lv, "GunDerringer") is None or X._gun(lv, "GunDeserteagle") is None: continue
        n += 1; tag = os.path.basename(z)[:4]
        res = {}
        for py in (True, False):
            out, notes = build(z, py)
            w = shot_wave(out); res[py] = name(w)
            good = w is not None and w == (python if py else beretta); ok &= good
            print("%-4s %s build derringer_python_shot=%s: RR_DR_Shot wave = %s" % ("ok" if good else "FAIL", tag, "yes" if py else "no", res[py]))
        bp = glob.glob(os.path.join(REL, "C[0-5]_*", tag + ".zip"))
        if not rel_sounds and not STOCK: print("skip %s release: derringer_sounds off" % tag); continue
        w = shot_wave(bp[0]) if bp else None
        good = w is not None and w == (python if rel_python else beretta); ok &= good
        print("%-4s %s release (derringer_python_shot=%s): RR_DR_Shot wave = %s" % ("ok" if good else "FAIL", tag,
              "yes" if rel_python else "no", name(w) if bp else "no built level"))
    ok = ok and n >= MIN_LEVELS
    print("%s: %d Derringer levels (need >= %d)" % ("PASS" if ok else "FAIL", n, MIN_LEVELS))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
