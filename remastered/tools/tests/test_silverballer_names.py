"""Static test (no game): the Silverballer names in Setup/locale.zip (tools/build_mod.py patch_locale, loud_name).

Playtest 004: rename "Loud Silverballer" -> "Silverballer". Both name sections of the locale (shop and game) are
checked: GunHardBaller (the loud one) = "Silverballer", GunBeretta92_Silenced (the silenced one, which was called
"Silverballer") = "Silverballer SD". Runs patch_locale on your hand-made locale (mod/handmade/Setup/locale.zip) into
a temporary file, with the gun choice set to the Silverballer ([silverballer] silverballer = yes; the default "no"
keeps the game's own names, checked by test_gun_choice). `--stock`: the hand-made locale as it is (expected to FAIL).
The hand-made files are local only (gitignored): on a machine without them the test says so and passes.
"""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)

RUN_ALONE = False
STOCK = "--stock" in sys.argv   # the hand-made locale as it is
MUTATE = [("const", "STOCK", True)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def main():
    src = os.path.join(C47, "mod", "handmade", "Setup", "locale.zip")
    if not os.path.isfile(src):
        print("no hand-made locale on this machine (%s): nothing to check" % src); print("PASS"); sys.exit(0)
    if STOCK: out = src
    else:
        import build_mod as B
        os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)       # not the C: temp folder (AGENTS.md rule 1)
        out = os.path.join(TOOLS, "test-results", "c47_test_locale_%d.zip" % os.getpid())
        B.log = lambda m: None
        B.F = B.load_features(B.FEATURES); B.F["silverballer"] = True
        B.patch_locale(src, out)
    x = zipfile.ZipFile(out).read("resources.xml")
    names = re.findall(rb'<resource id="(GunHardBaller|GunBeretta92_Silenced)">\s*<string>([^<]*)</string>', x)
    names = [(a.decode(), b.decode()) for a, b in names]
    if out != src: os.remove(out)
    print("names:", names)
    loud = [b for a, b in names if a == "GunHardBaller"]; sd = [b for a, b in names if a == "GunBeretta92_Silenced"]
    ok = len(loud) == 2 and set(loud) == {"Silverballer"} and len(sd) == 2 and set(sd) == {"Silverballer SD"}
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
