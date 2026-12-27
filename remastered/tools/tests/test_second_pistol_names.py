"""Static test (no game): the dual-wield second pistol copies (feature dual_pistols, tools/rr_second_pistols.py) carry
the SAME locale name as their first copy - playtest 030: "no need for a second pistol to say 2nd in the inventory".

Runs build_mod.patch_locale on the clean install's Setup/locale.zip with dual_pistols on (other switches as in
mod/features.ini) into a temp zip and checks every <item>2 resource exists and equals its first copy's string.
--stock = expected FAIL is not applicable (static). exit 0 = pass
"""
import os, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
MP = r"J:\GameDev\mind palace\tools"
if os.path.isdir(MP) and MP not in sys.path: sys.path.append(MP)      # c47_to_glb (worktree_setup note)
import build_mod as B
import rr_second_pistols as R
DUAL = True          # the locale built with dual_pistols on; False = without it (no <item>2 names)
MUTATE = [("const", "DUAL", False)]   # tests/mutate.py (batch 11: tasks/notes/audit-batch11.md)

def main():
    B.F.update(B.load_features(os.path.join(os.path.dirname(TOOLS), "mod", "features.ini")))
    B.F["dual_pistols"] = DUAL
    src = os.path.join(B.FRESH, "Setup", "locale.zip")
    os.makedirs(os.path.join(TOOLS, "test-results"), exist_ok=True)
    with tempfile.TemporaryDirectory(dir=os.path.join(TOOLS, "test-results")) as td:
        dst = os.path.join(td, "locale.zip")
        B.patch_locale(src, dst)
        x = zipfile.ZipFile(dst).read("resources.xml")
    bad = 0; seen = 0
    for first, second, _, _ in R.SECOND:
        a = re.findall(rb'<resource id="' + first.encode() + rb'">\s*<string>(.*?)</string>', x, re.S | re.I)
        b = re.findall(rb'<resource id="' + second.encode() + rb'">\s*<string>(.*?)</string>', x, re.S | re.I)
        if not a: continue                    # not in this locale (the Silverballers without new_silverballers)
        seen += 1
        ok = b == a
        bad += not ok
        print("%-24s %-30r %-30r %s" % (second, a, b, "ok" if ok else "FAIL"))
    ok = seen >= 4 and bad == 0
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
