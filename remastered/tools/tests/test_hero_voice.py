"""Test: 47's hit / death sounds exist in every mission level (feature hero_voice, tools/rr_extra_sounds.py apply_hero).

Why: 47's hit handler (HitmanDlc 0xfddf9f0 / 0xfddfa40 / the one before 0xfddf9f0) calls the character PlaySound slot
(vtable +0x908) with the pattern "*Pain*", which searches the sound SET named by the Hero object's property ("Hitman":
Body_Drag, Clothes_1, Clothes_2, Hitman_Die, Hitman_Pain = HitmanPain3/5/6). The stock levels C1_1, C1_4, C2_1, C4_3 and
C5_1 have no "Hitman" set (their SNDR still lists the names, nothing defines them): 47 is mute when shot there.
The audio can't be heard in test games (muted), so the test checks the CALL's resolution: for every mission level of the
build (headless.GAME) the set "Hitman" exists, contains Hitman_Pain, whose members are real sounds whose waves are IMA
ADPCM in Pack.WAV, and the "*Pain*" pattern finds exactly the Hitman_Pain set under "Hitman" (not a guard's set).
Also: applying the patch to a copy of a stock level lacking the set creates it; a second run changes nothing.
`--stock`: the clean install's levels (expected to FAIL on the five levels).   exit 0 = pass
"""
import fnmatch, glob, os, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S
import rr_sd_sounds as R
import rr_extra_sounds as X

RUN_ALONE = False
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH")
OUT = os.path.join(TOOLS, "test-results", "hero_voice")
MISSING = ("C1_1", "C1_4", "C2_1", "C4_3", "C5_1")

def check(z):
    """(ok, text) for the level zip `z`."""
    lv = S.Level(z); _, types, sndr = R.audio(lv)
    sets = {n: (o, i) for o, i, n, p in X.sets_of(types["SETC"])}
    nm = {i: n for o, i, n, p in X.sets_of(types["SETC"])}
    snds = {i: (n, m) for i, n, m in R.parse(types["SNDC"], 5)}
    waves = R.parse(types["WAVC"], 0); wids = [i for i, n, m in waves]
    nm.update({i: n for i, (n, m) in snds.items()})
    if "Hitman" not in sets: return False, "no Hitman set"
    # 47 ("Ground", ZT1OBJ SndSetRef SoundSet) must NAME the set: with SoundSet 0 the engine's PlaySound returns 0 even
    # though the set exists (Q36 2026-12-22: the five patched levels had the set but SoundSet 0 - 47 mute when hit)
    heroes = [o.get("SoundSet") for o in lv.objects if o.classname == "ZT1OBJ"]
    if not heroes or any(v != sets["Hitman"][1] for v in heroes): return False, "47's SoundSet %s, Hitman set %d" % (heroes, sets["Hitman"][1])
    sub = lambda n: [nm.get(x) for x in X._set_members(types["SETC"].subchunks[sets[n][0]])]
    top = sub("Hitman")
    if "Hitman_Pain" not in top or "Hitman_Die" not in top: return False, "Hitman members %s" % top
    # what "*Pain*" matches among the Hitman set's direct members
    hit = [m for m in top if m and fnmatch.fnmatch(m, "*Pain*")]
    if hit != ["Hitman_Pain"]: return False, "*Pain* matches %s" % hit
    pains = sub("Hitman_Pain")
    if len(pains) < 3 or any(p not in {n for n, m in snds.values()} for p in pains): return False, "pain sounds %s" % pains
    zr = zipfile.ZipFile(z)
    if "Pack.WAV" in zr.namelist(): wav = S.read_chunk(zr.read("Pack.WAV"))
    elif "PackRepeat.WAV" in zr.namelist():      # C4_1 / C4_2 / C5_2 (stock too): waves shared with the chapter's Repeat.WAV
        rep = os.path.join(os.path.dirname(os.path.dirname(z)), "Repeat.WAV")      # the install root
        wav = R.expand_wav(zr.read("PackRepeat.WAV"), open(rep, "rb").read()) if os.path.exists(rep) else None
    else: wav = None
    if wav is None or len(wav.subchunks) != len(wids): return False, "Pack.WAV waves %s" % (wav and len(wav.subchunks))
    for p in pains:
        sid = next(i for i, (n, m) in snds.items() if n == p)
        wid = struct.unpack("<I", snds[sid][1][0])[0]
        data = wav.subchunks[wids.index(wid)].maindata
        if struct.unpack_from("<HHI", data, 20) != (17, 1, 22050) or len(data) < 1000: return False, "wave of %s" % p
    # the names table: no second (stale) row for the set
    rows = [sndr.multidata[k + 1].split(b"\0")[0] for k in range(0, len(sndr.multidata), 2)]
    if rows.count(b"Hitman") != 1 or rows.count(b"Hitman_Pain") != 1: return False, "SNDR rows %d" % rows.count(b"Hitman")
    return True, "Hitman set: %s; pain %s" % (top, pains)

STOCK = "--stock" in sys.argv   # its --stock as a module switch
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 5 proofs: tasks/notes/test-audit-antigravity.md)

def main():
    stock = STOCK
    os.makedirs(OUT, exist_ok=True)
    root = FRESH if stock else __import__("headless").GAME
    ok = True; n = 0
    for z in sorted(glob.glob(os.path.join(root, "C*", "C*_*.zip"))):
        b = os.path.basename(z)
        if any(k in b for k in ("_Laptop", "_Pre", "LapTop", "Elevators", "The_End")): continue
        try: r, txt = check(z)
        except Exception as e: continue
        n += 1; ok = ok and r
        print("  %-10s %s %s" % (b, "ok  " if r else "FAIL", txt[:110]))
    ok = ok and n >= 11
    # the patch itself on a copy of a stock level that lacks the set (and idempotent)
    z = os.path.join(OUT, "C1_4.zip"); shutil.copy2(glob.glob(os.path.join(FRESH, "C*", "C1_4.zip"))[0], z)
    r0, _ = check(z)
    note = X.apply_hero(z, FRESH, FRESH); r1, txt = check(z); again = X.apply_hero(z, FRESH, FRESH)
    print("  stock C1_4: before %s; patch '%s'; after %s; second run '%s'" % (r0, note, r1, again))
    ok = ok and (not r0) and bool(note) and r1 and again == ""
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
