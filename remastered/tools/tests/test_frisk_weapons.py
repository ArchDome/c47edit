"""Static test (no game, a few seconds): the brothel search (C1_4) and the SWAT ID check (C5_1) know every weapon this mod can
put into 47's hands there: stock, new Silverballers, second pistols, Armory. Before 2026-12-25 both had the stock level's
list only, so with these features on (every playtest since 023) 47 walked past both searches with two Silverballers.

For each set of switches: the weapons the level then has (read from the clean levels, the features' own rules on top)
against the names in the script text the build writes. Also: without the features the script text is the old one.
`--old`: the lists as they were: FAILS.  exit 0 = pass"""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import c47spk as S, zipfile
import rr_patdown, rr_swat, rr_swat_ids, rr_weapon_names as W, rr_new_pistols, rr_second_pistols
FRESH = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH"); OLD = "--old" in sys.argv
KEYS = ("armory", "new_silverballers", "dual_pistols")

def level_zips(): return {os.path.basename(z)[:4].upper(): z for z in glob.glob(os.path.join(FRESH, "C*", "*.zip"))
                          if re.match(r"^C\d_\d\.zip$", os.path.basename(z), re.I)}
def weapons(z): return {o.name for o in S.Level(z).objects if o.classname == "ZITEMGROUPWEAPON"}

def built(own, every, on):
    """The weapons a level has after build_mod's steps, by the features' own tables (not by rr_weapon_names)."""
    w = set(own) | {"PoisonInjection"}                                        # (feature syringe, on by default)
    if on("armory"): w |= every
    if on("new_silverballers"): w |= {new for src, new, _ in rr_new_pistols.CLONES if src in w}
    if on("dual_pistols"): w |= {new for src, new, _, _ in rr_second_pistols.SECOND if src in w}
    return w

def pimp(z, on):
    with zipfile.ZipFile(z) as f:
        t = rr_patdown.patch(f.read) if OLD else rr_patdown.patch(f.read, on)
    return t[rr_patdown.MEMBER].decode("latin-1")

def swat(z, on):
    with zipfile.ZipFile(z) as f:
        swap = dict(rr_swat.patch("C5_1", f.read, f.namelist()))
    out = rr_swat_ids.patch_swap(swap) if OLD else rr_swat_ids.patch_swap(swap, on=on)
    return next(t for n, t in out.items() if n.lower().endswith("swatbase.sdl")).decode("latin-1")

def asked(t): return re.findall(r'rRRi = Item\.GetRef\(iRefHitman, "(\w+)"\)', t)

def main():
    z = level_zips(); own = {k: weapons(p) for k, p in z.items()}; every = set().union(*own.values()); checks = {}
    checks["13 missions read"] = len(own) == 13
    checks["ARMORY = every mission's weapons but the wire"] = set(W.ARMORY) == every - {W.WIRE} and len(W.ARMORY) == len(set(W.ARMORY))
    for bits in range(8):
        sets = {k: bool(bits >> i & 1) for i, k in enumerate(KEYS)}; on = lambda k: sets.get(k, True)
        tag = "+".join(k for k in KEYS if sets[k]) or "none of the three"
        pt = asked(pimp(z["C1_4"], on)); st = asked(swat(z["C5_1"], on))
        want_p = (built(own["C1_4"], every, on) - {W.WIRE}) | {"SuitcaseSniper"}
        want_s = {n for n in built(own["C5_1"], every, on) if W.is_gun(n)}
        for what, got, want, times in (("brothel", pt, want_p, 2), ("SWAT", st, want_s, 1)):
            miss, more = sorted(want - set(got)), sorted(set(got) - want)
            good = not miss and not more and all(got.count(n) == times for n in want)
            checks["%s, %s" % (tag, what)] = good
            if not good: print("  %s, %s: misses %s, not in the level %s" % (tag, what, miss, more))
    off = lambda k: k not in KEYS
    if not OLD:
        with zipfile.ZipFile(z["C1_4"]) as f: checks["features off: the brothel text is the old one"] = rr_patdown.patch(f.read, off) == rr_patdown.patch(f.read)
        with zipfile.ZipFile(z["C5_1"]) as f: s = dict(rr_swat.patch("C5_1", f.read, f.namelist()))
        checks["features off: the SWAT texts are the old ones"] = rr_swat_ids.patch_swap(s, on=off) == rr_swat_ids.patch_swap(s)
    b = open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read()
    checks["build_mod hands the switches over"] = "rr_patdown.patch(read, on)" in b and re.search(r"rr_swat_ids\.patch_swap\(swap, [^\n]*on=on\)", b) is not None
    for k, v in checks.items(): print("  %-62s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
