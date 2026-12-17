"""Remastered and Restored: the Armory's per-mission weapon lists (feature `armory`; c47menu armory.rs).

The shop may only offer an unlocked weapon when the NEXT mission has its item group (the level start hands the
purchase over by template; a missing group = money spent, no gun). build_mod writes, into the release c47menu.ini:

    [Armory]
    Enabled=1
    C1_2=GunHardBaller,GunBeretta92,...      (every ZITEMGROUPWEAPON in the built C1_2.zip)

python armory_lists.py GAME_OR_RELEASE_DIR     (prints the block)
"""
import os, re, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S

LAST_COUNT = 0

def mission_weapons(root):
    """{tag: sorted weapon group names} for every mission zip C<d>_<d>.zip under root."""
    out = {}
    for z in sorted(glob.glob(os.path.join(root, "C*", "*.zip"))):
        m = re.match(r"^(C\d_\d)\.zip$", os.path.basename(z), re.I)
        if not m: continue
        try: lv = S.Level(z)
        except Exception: continue
        out[m.group(1).upper()] = sorted(set(o.name for o in lv.objects if o.classname == "ZITEMGROUPWEAPON"))
    return out

def ini_text(root):
    global LAST_COUNT
    w = mission_weapons(root)
    LAST_COUNT = len(w)
    lines = ["[Armory]", "; armory.rs: weapons 47 carries out of a mission unlock in later shops (per profile, C47Saves\\<profile>\\",
             "; armory.ini). <mission> = the weapon groups that mission has (written by the build; only those can be offered).",
             "Enabled=1"]
    lines += ["%s=%s" % (t, ",".join(n)) for t, n in sorted(w.items())]
    return "\r\n".join(lines) + "\r\n"

if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    sys.stdout.write(ini_text(sys.argv[1]).replace("\r\n", "\n"))
