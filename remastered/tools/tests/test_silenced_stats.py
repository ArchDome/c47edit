"""NOT RUN YET (written 12-24 by a3-gaps2, no game slots)
(Static, so tried once from the worktree against the main checkout's FRESH, mod/handmade and
build of 12-23, read-only: PASS; --stock FAIL. Not yet run by run_all or mutate.py.)
Static test (no game): mod/features.ini [silverballer] silenced_stats - "silenced Silverballer handles like the
Silverballer (7 rounds, damage x1.5, accuracy)". build_mod.patch_level sets the GunBeretta92_Silenced item group's
ProjectilesPerMagazine 7, DamageMul 1.5, Precision(deg) 0.6, NearRange(m) 10 - only when the level has the Silverballer
(silverballer = yes). The clean game's SD: 15 rounds, x1.0, 0.9 deg, 3 m; its Hardballer: 7, x1.5, 0.6 deg, 10 m.
(test_gun_choice's docstring says "no ... SD stats" for the original choice, but its code never reads these numbers.)

Route:
  build     build_mod's own steps (split_base + patch_level, as test_gun_choice) on every clean mission level that has a
            GunBeretta92_Silenced (C1_2 C1_3 C1_4 C2_1 C2_2 C3_1 C4_3 in the clean install), into
            test-results/silenced_stats/, with ONLY the switches this needs (every other features.ini switch off, so
            nothing else touches the level):
              a  silverballer + model_all_levels + silenced_stats on: the SD's four numbers are 7 / 1.5 / 0.6 / 10 and the
                 same as the level's own GunHardBaller (the Silverballer slot); patch_level's notes say "SD stats"
              b  the same with silenced_stats off: the SD keeps the clean level's numbers (the switch is what does it)
              c  silverballer off, silenced_stats on: the SD keeps the clean numbers (only with the Silverballer)
  release   the built levels (build/release, or --release DIR): with this checkout's features.ini silverballer and
            silenced_stats both on, every SD as in (a); otherwise every SD keeps the clean install's numbers.
PASS: every check above in every level, and at least MIN_LEVELS SD levels were built.
`--stock` (and MUTATE): the clean install's level is read in place of build (a) and of the release: no SD stats: FAIL.
About 1 minute (21 small builds). Not covered: what the numbers do in a fight (rounds in the clip, damage, spread) - the engine reads them from the item
group like every other gun's; no game is started.
Paths: FRESH, mod/handmade and build/release of this checkout, or of the checkout named by env C47_DATA_ROOT (read only;
a worktree without its own build). Not RUN_ALONE: no game, private output folder.
"""
import glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S
import build_mod as B

DATA = os.environ.get("C47_DATA_ROOT") or C47
FRESH = os.path.join(DATA, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(DATA, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean levels in place of build (a) and the release: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
OUT = os.path.join(TOOLS, "test-results", "silenced_stats")
KEYS = ("ProjectilesPerMagazine", "DamageMul", "Precision(deg)", "NearRange(m)")
WANT = (7, 1.5, 0.6, 10.0)
SD, LOUD = "GunBeretta92_Silenced", "GunHardBaller"
MIN_LEVELS = 5

def point_build_mod():
    """build_mod's paths at DATA (FRESH, hand-made levels and the two pistol donors made from them)."""
    B.FRESH = FRESH; B.HANDMADE = os.path.join(DATA, "mod", "handmade")
    B.SILVERBALLER_DONOR = os.path.join(B.HANDMADE, "C1_HongKong", "C1_3.zip")
    B.HARDBALLER_DONOR = os.path.join(B.HANDMADE, "C1_HongKong", "C1_4.zip")

def stats(lv, name):
    """[(4 numbers)] of every item group `name` in the level."""
    return [tuple(round(float(o.get(k)), 3) for k in KEYS) for o in B.weapons(lv, name)]

def same(a, b): return all(abs(x - y) < 1e-3 for x, y in zip(a, b))

def build(rel, sb, ss, tag):
    """split_base + patch_level of the clean `rel` with only silverballer / model_all_levels / silenced_stats set."""
    B.F = {k: False for k in FEATS}; B.F.update(silverballer=sb, model_all_levels=True, silenced_stats=ss)
    src, _ = B.split_base(rel, os.path.join(FRESH, rel), ())
    out = os.path.join(OUT, "%s_%s.zip" % (os.path.basename(rel)[:4], tag))
    try: notes = B.patch_level(src, out, os.path.basename(rel)[:4], False)
    finally:
        if os.path.exists(src): os.remove(src)
    return S.Level(out), notes

def main():
    global FEATS
    point_build_mod(); os.makedirs(OUT, exist_ok=True)
    FEATS = B.load_features(B.FEATURES)
    rel_on = FEATS.get("silverballer", False) is True and FEATS.get("silenced_stats", True) is True
    print("data: %s; release: %s%s; this checkout's features.ini: silverballer=%s silenced_stats=%s" % (
        DATA, REL, "  (--stock: the clean install)" if STOCK else "", FEATS.get("silverballer", False), FEATS.get("silenced_stats", True)))
    ok = True; n = 0
    for z in sorted(glob.glob(os.path.join(FRESH, "C[0-5]_*", "C?_?.zip"))):
        rel = os.path.relpath(z, FRESH).replace("\\", "/"); tag = os.path.basename(z)[:4]
        clean = S.Level(z); c_sd = stats(clean, SD)
        if not c_sd: continue
        n += 1
        if STOCK: a_lv, a_notes = clean, []
        else: a_lv, a_notes = build(rel, True, True, "a")
        b_lv, _ = build(rel, True, False, "b")
        c_lv, _ = build(rel, False, True, "c")
        a_sd, a_hb = stats(a_lv, SD), stats(a_lv, LOUD)
        good_a = bool(a_sd) and all(same(s, WANT) for s in a_sd) and bool(a_hb) and all(same(s, a_hb[0]) for s in a_sd) and "SD stats" in a_notes
        good_b = stats(b_lv, SD) == c_sd
        good_c = stats(c_lv, SD) == c_sd
        bp = glob.glob(os.path.join(REL, "C[0-5]_*", tag + ".zip"))
        r_sd = stats(S.Level(bp[0]), SD) if bp else None
        if r_sd is None: good_r = False
        elif rel_on: good_r = bool(r_sd) and all(same(s, WANT) for s in r_sd)
        else: good_r = r_sd == c_sd
        good = good_a and good_b and good_c and good_r; ok &= good
        print("  %s clean SD %s | (a) SD %s Hardballer %s notes-SD %s | (b) %s | (c) %s | release %s%s" % (
            tag, c_sd, a_sd, a_hb[:1], "SD stats" in a_notes, "kept" if good_b else stats(b_lv, SD),
            "kept" if good_c else stats(c_lv, SD), r_sd, "" if good else "   <-- FAIL " + "".join(
                k for k, v in (("a", good_a), ("b", good_b), ("c", good_c), ("r", good_r)) if not v)))
    ok = ok and n >= MIN_LEVELS
    print("%s: %d levels with a %s (need >= %d); release judged as silenced_stats %s" % (
        "PASS" if ok else "FAIL", n, SD, MIN_LEVELS, "ON" if rel_on else "OFF (silverballer or silenced_stats off: clean SD stats)"))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
