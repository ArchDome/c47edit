"""Q57: compile C5_1's SWAT scripts (stock and rr_swat-patched) inside a running C5_1 with gsc.py, NativeImports
stubbed (the offline compiler has no level objects: "nonexistent NIF method"), to see the real compile errors.
Loose files go into this checkout's TEST install Scripts/C5_Sanitarium/5_1/SWAT_FINAL/ and are deleted afterwards."""
import os, re, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, gsc, rr_swat, rr_swat_ids

CLEAN = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH", "C5_Sanitarium", "C5_1.zip")
DIR = os.path.join(headless.GAME, "Scripts", "C5_Sanitarium", "5_1", "SWAT_FINAL")

def stub(t, base_name=None):
    t = t.replace("\r\n", "\n")
    t = re.sub(r"\tNativeImport \{.*?\n\t\}", "", t, flags=re.S)
    t = re.sub(r"\bHitman\.", "TrackLinkObj.", t)
    t = re.sub(r"\b(geomObj|GeomObj|TrackLinkObj)\.Parent\(\)", "0", t)
    t = t.replace("WayPoints.GetSeqLocation(iRefLastSweepLoc)", "cr")
    t = t.replace("SwatCorners.GetAttackCorner(ev.iRefMember, ev.iLastPos, ev.fx, ev.fy, ev.fz)", "0")
    for n in ("CenCtrl", "CentralControl"):
        t = re.sub(r"(\nScript \w+( extends \w+)? \{\n)", r"\1\tint %s = 0;\n" % n, t, count=1) if re.search(r"\b%s\b" % n, t) else t
    if base_name: t = t.replace('#include "SwatBase.sdl"', '#include "%s"' % base_name)
    return t

def main():
    z = zipfile.ZipFile(CLEAN)
    src = {b: z.read([n for n in z.namelist() if n.lower().endswith("/swat_final/" + b)][0]).decode("latin-1").replace("\r\n", "\n")
           for b in ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl")}
    pat = {b: rr_swat.patch_text(b, t) for b, t in src.items()}
    ids = rr_swat_ids.patch_texts({"x/swat_final/" + b: t for b, t in pat.items()})
    ids = {k.split("/")[-1]: v for k, v in ids.items()}
    path, rel = headless.private_level("C5_Sanitarium")
    import shutil; shutil.copy2(os.path.join(headless.GAME, "C5_Sanitarium", "C5_1.zip"), path)
    os.makedirs(DIR, exist_ok=True); made = []
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True)
        try:
            c = gsc.GSC(g.p); c.set_interfaces(c.find_interfaces(("TrackLinkObj", "GeomObj")))
            for tag, S in (("stock", src), ("patched", pat), ("ids", ids)):
                for kind in ("member", "team"):
                    if kind == "member":
                        bn = "RR%sBase.sdl" % tag; open(os.path.join(DIR, bn), "wb").write(stub(S["swatbase.sdl"]).encode("latin-1")); made.append(bn)
                        fn = "RR%sMember.sdl" % tag; open(os.path.join(DIR, fn), "wb").write(stub(S["swatmember.sdl"], bn).encode("latin-1"))
                    else:
                        fn = "RR%sTeam.sdl" % tag; open(os.path.join(DIR, fn), "wb").write(stub(S["teamctrl.sdl"]).encode("latin-1"))
                    made.append(fn)
                    r = c.compile("Scripts\\C5_Sanitarium\\5_1\\SWAT_FINAL\\" + fn)
                    print("== %s %s: errors %d warnings %d" % (tag, kind, r["errors"], r["warnings"]))
                    for l in r["log"]:
                        if "rror" in l or "abort" in l or "arning" in l: print("   ", l[:260])
            c.restore()
        finally:
            g.close()
    finally:
        for f in made:
            try: os.remove(os.path.join(DIR, f))
            except OSError: pass
        if os.path.exists(path): os.remove(path)

if __name__ == "__main__":
    main()
