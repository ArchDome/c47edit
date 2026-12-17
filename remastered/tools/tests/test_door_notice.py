"""Static test (no game): guards notice doors (feature door_notice, tools/rr_door_notice.py).

For every mission level of the clean install with a Guard.sdl: the new `case 5:` lands once, in the main handler's
Msg_Sound switch right before its `case 6:`, alone and after the noise lure (rr_lure, which edits the same switch);
idempotent; line endings kept; reads RR_DoorRange / HitmanNotAllowedHere / RR_AlertLevel.
In-game part (to write): C1_4 restricted zone, 47 opens a door 4 m behind an idle guard -> "RRDOOR" and the guard
walks to the door; the same in a public area at alert level 0 -> nothing.
"""
import glob, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS)
import rr_door_notice as D, rr_lure, rr_small_talk

def main():
    fresh = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
    if not os.path.isdir(fresh): fresh = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
    ok, n = True, 0
    for z in sorted(glob.glob(os.path.join(fresh, "C*", "C?_?.zip"))):
        zf = zipfile.ZipFile(z)
        out = D.patch("x", zf.read, zf.namelist())
        if not out: continue
        n += 1
        for member, b in out.items():
            orig = zf.read(member).decode("latin-1"); t = b.decode("latin-1")
            h = list(rr_small_talk.MAIN_HANDLER.finditer(t))[-1].start()
            i5 = t.index("R&R door notice"); i6 = t.index("case 6:", i5)
            lured = rr_lure.patch("x", zf.read, [member])
            both = D.patch("x", lambda m: lured[member], [member]) if lured else {}
            checks = {
                "once": t.count("R&R door notice") == 1,
                "in main handler, before case 6": h < i5 < i6,
                "idempotent": D.patch("x", lambda m: b, [member]) == {},
                "with the lure": bool(both) and "R&R lure" in both[member].decode("latin-1") and "R&R door notice" in both[member].decode("latin-1"),
                "line endings": ("\r\n" in orig) == ("\r\n" in t),
                "scene ints": all(k in t for k in ('"RR_DoorRange"', '"HitmanNotAllowedHere"', '"RR_AlertLevel"')),
            }
            bad = [k for k, v in checks.items() if not v]
            print("%-8s %-36s %s" % (os.path.basename(z), member, "ok" if not bad else "FAIL " + ", ".join(bad)))
            ok &= not bad
    ok &= n > 0
    print("%d levels patched" % n); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
