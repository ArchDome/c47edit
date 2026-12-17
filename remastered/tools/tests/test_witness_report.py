"""Static test (no game): civilians report a gun in a disguise (feature witness_reports, tools/rr_witness_report.py).

For every mission level of the clean install with a Neutral.sdl (C1_1..C2_1, C3_1, C5_1): the patch finds its anchor,
inserts the block exactly once right after it (inside the ObjectVisible handler, before the stock armed check), is
idempotent (a second patch changes nothing), keeps the line endings, and reads RR_WitnessRange / sets RR_DressSeen.
The in-game part (a civilian panics when 47 draws a gun in a disguise near him) is listed in notoriety.md.
"""
import glob, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_witness_report as W

def main():
    fresh = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
    if not os.path.isdir(fresh): fresh = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
    ok, n = True, 0
    for z in sorted(glob.glob(os.path.join(fresh, "C*", "C?_?.zip"))):
        zf = zipfile.ZipFile(z)
        out = W.patch(os.path.basename(z)[:4], zf.read, zf.namelist())
        if not out: continue
        n += 1
        for member, b in out.items():
            t = b.decode("latin-1"); orig = zf.read(member).decode("latin-1")
            again = W.patch("x", lambda m: b, [member])
            checks = {
                "once": t.count("R&R witness report") == 1,
                "after anchor": t.index(W.ANCHOR) < t.index("R&R witness report") < t.index('checkdress.contains("Hero") || iIsKilling'),
                "idempotent": again == {},
                "line endings": ("\r\n" in orig) == ("\r\n" in t) and t.count("\n") > orig.count("\n"),
                "scene ints": '"RR_WitnessRange"' in t and '"RR_DressSeen"' in t,
            }
            bad = [k for k, v in checks.items() if not v]
            print("%-8s %-36s %s" % (os.path.basename(z), member, "ok" if not bad else "FAIL " + ", ".join(bad)))
            ok &= not bad
    ok &= n >= 7
    print("%d levels patched" % n); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
