"""Static test (no game, 1-7 min a level): the level steps find their data files inside the packaged installer.

Why: the playtest preset re-runs the packaged installer with other switches. In there a module's folder is PyInstaller's
unpack folder, not tools/, so a step that reads <repo>/mod/... only works if package_nexus.DATA_FILES bundles the file and
the module falls back to its own folder. eax_tuning and street_civilians did neither until 2026-12-25: switched on by a
preset, the install stopped with FileNotFoundError (nobody saw it, both were off in every packaged build).

What it does: copies tools/*.py and DATA_FILES into an empty folder (nothing of the repo beside it), and in a new process
runs build_mod.patch_level from THERE on a mission level with the switches of preset `playtest023` over mod/features.ini
(= all of the preset's level steps together, in the build's order). PASS: no exception, the notes name the steps below, nothing
NOT APPLIED, and no mesh of the result has light-map coordinates over another's data (c47mesh.uv2_overruns). The first run found
furniture_break's pieces doing that: with new_silverballers the build stopped at c47_transplant's own check.
`--stock`: without the two files 2026-12-25 added = the old package: must FAIL.
--keep DIR: leaves the level as DIR/<chapter>/<level>.zip (for tests/test_script_refs.py --built DIR).
python tests/test_installer_data.py [level] [--stock] [--keep DIR]     default C1_4"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
RUN_ALONE = False
RUN_ALL_SPLIT = [["C1_4"], ["C5_1"]]                       # the two with most of the steps; the other 11 by hand after a change to a level step
NEW = ("eax_tuning.ini", "c1_4_street_civilians.json")
WANT = ("EAX rooms tuned", "smooth head", "enforcers (all)", "alert levels", "talk animations")
WANT_C1_4 = WANT + ("street civilians", "breakable furniture", "witness reports")   # (rigid chairs: every chair is breakable by then, furniture_physics finds none)

NONE = {"C4_1": ("smooth head",), "C4_2": ("smooth head",), "C4_3": ("smooth head",),                                  # no bald-head mesh of 47 in there
        "C0_1": ("enforcers (all)", "alert levels", "talk animations")}                       # the training: no guard routines, no small talk

CHILD = r"""
import sys, os
fake, src, dst, feats, fresh, assets, mind, hm, tag = sys.argv[1:10]
sys._MEIPASS = fake; sys.path[:0] = [fake, mind]
import build_mod as B
assert os.path.normcase(os.path.dirname(os.path.abspath(B.__file__))) == os.path.normcase(os.path.abspath(fake))
B.FRESH = fresh; B.REPEAT_DIR = fresh; B.ASSETS = assets; B.OWN_CLIPS = False
# as c47rr_install.install does
B.HANDMADE = hm; B.SILVERBALLER_DONOR = os.path.join(hm, "C1_HongKong", "C1_3.zip"); B.HARDBALLER_DONOR = os.path.join(hm, "C1_HongKong", "C1_4.zip")
B.LOUD_ICON = os.path.join(assets, "icons", "Weapons_Monitor_Silverballer.png"); B.SD_ICON = os.path.join(assets, "icons", "Weapons_Monitor_SilverballerSilenced.png")
B.FENCE_MOD = os.path.join(assets, "fence", "C4_3.zip")
if hasattr(B, "rebase_models"): B.rebase_models()
B.F = B.load_features(feats); B.BIG_SCRIPTS = True
B.RELEASE = os.path.dirname(dst)
src, notes = B.split_base(src, os.path.join(fresh, src), set())        # as main() does: the original level + the hand-made groups
print("NOTES " + " | ".join(notes + B.patch_level(src, dst, tag, False)))
import c47spk, c47mesh
print("OVERRUNS %d %s" % ((lambda b: (len(b), b[:3]))(c47mesh.uv2_overruns(c47spk.Level(dst)))))
"""

def main():
    stock = "--stock" in sys.argv
    keep = sys.argv[sys.argv.index("--keep") + 1] if "--keep" in sys.argv else None
    tag = ([a for a in sys.argv[1:] if not a.startswith("--") and a != keep] or ["C1_4"])[0]
    sys.path.insert(0, TOOLS)
    import package_nexus as N, playtest_preset as P
    work = os.path.join(TOOLS, "test-results", "installer_data_" + tag + ("_stock" if stock else ""))
    shutil.rmtree(work, ignore_errors=True)
    fake = os.path.join(work, "exe"); os.makedirs(fake)
    try:
        for f in os.listdir(TOOLS):
            if f.endswith(".py"): shutil.copy2(os.path.join(TOOLS, f), os.path.join(fake, f))
        for rel, to in N.DATA_FILES:
            s = os.path.join(C47, *rel.split("/"))
            if stock and os.path.basename(s) in NEW: continue
            if os.path.isdir(s): shutil.copytree(s, os.path.join(fake, to), dirs_exist_ok=True)
            else: shutil.copy2(s, os.path.join(fake, to))
        feats = os.path.join(work, "features.ini")
        base = open(os.path.join(C47, "mod", "features.ini"), encoding="utf-8", newline="").read()
        open(feats, "w", encoding="utf-8", newline="").write(P.features_text(base, P.load("playtest023")))
        child = os.path.join(work, "child.py"); open(child, "w").write(CHILD)
        fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
        chap = next(d for d in os.listdir(fresh) if os.path.exists(os.path.join(fresh, d, tag + ".zip")))
        hand = os.path.join(C47, "mod", "handmade"); src = chap + "/" + tag + ".zip"
        import c47_to_glb                                  # c47_to_glb lives beside the main checkout; PyInstaller bundles it (--paths)
        r = subprocess.run([sys.executable, child, fake, src, os.path.join(work, tag + ".zip"),
                            feats, fresh, os.path.join(C47, "mod", "assets"), os.path.dirname(os.path.abspath(c47_to_glb.__file__)), hand, tag], cwd=work, env=dict(os.environ, TEMP=work, TMP=work), capture_output=True, text=True, timeout=850)
        notes = next((l for l in r.stdout.splitlines() if l.startswith("NOTES ")), "")
        miss = [w for w in (WANT_C1_4 if tag == "C1_4" else WANT) if w not in notes and w not in NONE.get(tag, ())]
        print(notes[:3000] or (r.stdout + r.stderr)[-1500:])
        over = next((l for l in r.stdout.splitlines() if l.startswith("OVERRUNS ")), "OVERRUNS ?"); print(over[:400])
        ok = r.returncode == 0 and over.startswith("OVERRUNS 0") and not miss and "NOT APPLIED" not in notes
        if miss: print("missing:", ", ".join(miss))
        if keep and r.returncode == 0:
            os.makedirs(os.path.join(keep, chap), exist_ok=True); shutil.copy2(os.path.join(work, tag + ".zip"), os.path.join(keep, chap, tag + ".zip"))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("RESULT", "PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
