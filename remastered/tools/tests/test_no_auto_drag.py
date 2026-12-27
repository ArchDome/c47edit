"""Static test (no game): a fibre-wire kill does not flow into dragging the body by itself (playtest 003: the owner
asked to disable the auto-drag; the garrote_drag feature was removed 2026-12-20). Checks mod/features.ini has no
garrote_drag switch on and the built TEST install: no level's being.sdl sends "DragdeadBody" (tests get a drag only
through tests/garrote_setup.py's test-only level copies).
No `--stock` mode: the stock game never had the auto-drag. exit 0 = pass"""
import configparser, glob, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

def main():
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
    val = next((cp.get(s, "garrote_drag") for s in cp.sections() if cp.has_option(s, "garrote_drag")), "no (removed)")
    switch_off = val.strip().lower() in ("no", "false", "0", "off", "no (removed)")
    hits, levels = [], 0
    for zp in sorted(glob.glob(os.path.join(headless.GAME, "C*", "C*_*.zip"))):
        try: z = zipfile.ZipFile(zp)
        except zipfile.BadZipFile: continue
        for n in z.namelist():
            if n.replace("\\", "/").lower().endswith("std/being.sdl"):
                levels += 1
                if b"DragdeadBody" in z.read(n) or b"iRRStrangled" in z.read(n): hits.append(os.path.basename(zp))
    print("features.ini garrote_drag = %s; built levels checked: %d, with the auto-drag: %s" % (val, levels, hits or "none"))
    ok = switch_off and levels > 0 and not hits
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
