"""NOT RUN YET (written 12-24 by a3-gaps, no game slots)
(Static, so tried once from the worktree against the main checkout's build of 12-23, read-only: PASS; --stock FAIL.
Not yet run by run_all or mutate.py.)
Static test (no game): two small fixes of mod/features.ini [fixes] in the built release (build/release, or --release DIR):
  menu_label_fix  the main menu's logo swirl no longer covers "Credits" / "Start game": Intro.zip's LogoEffect
                  Camera01 sits at z = CAM_Z (build_mod.patch_intro -> tools/c47_menu_logo.py; the clean install has
                  -314.9, a camera further back = a smaller swirl). Judged: |z - CAM_Z| <= 0.01.
  c4_1_typo       the C4_1 briefing says "one of his planes crashed a few days ago": Setup/locale.zip holds the fixed
                  sentence and not the old "crashed few days ago" (build_mod.patch_locale).
Each check is skipped (printed, not failed) when its switch is off in mod/features.ini; with both off the test fails
(nothing checked). Prints Camera01's position and how often each sentence occurs.
`--stock` (and MUTATE): the clean install's Intro.zip and locale.zip in place of the build: FAIL.
About 1 s. Not RUN_ALONE: no game, no shared files.
Not covered: how the menu looks (the labels are readable) - a screenshot test would need a game slot.
"""
import configparser, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(os.path.dirname(C47), "mind palace", "tools"))     # c47_to_glb (as c47_menu_logo.py)

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(C47, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's files in place of the build: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
CAM_Z = -360.0                         # build_mod.patch_intro's c47_menu_logo.apply(src, dst, -360.0)
OLD = b"one of his planes crashed few days ago"
NEW = b"one of his planes crashed a few days ago"

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def camera01(path):
    from c47_to_glb import load_chunk, read_header
    raw = zipfile.ZipFile(path).read("Pack.SPK"); spk = load_chunk(raw); G = spk.find
    phea, pnam, ppos, prot = G("AEHP"), G("MANP"), G("SOPP"), G("TORP"); found = []
    def visit(c):
        p = read_header(phea.maindata, c.tag & 0xFFFFFF); e = pnam.maindata.index(b"\0", p[2])
        if pnam.maindata[p[2]:e] == b"Camera01": found.append(struct.unpack("<3f", ppos.maindata[p[4]:p[4] + 12]))
        for sc in c.subchunks: visit(sc)
    for sc in prot.subchunks: visit(sc)
    return found

def main():
    print("build: %s%s" % (REL, "  (--stock: the clean install)" if STOCK else ""))
    ok = True; n = 0
    if on("menu_label_fix"):
        cams = camera01(os.path.join(REL, "Intro.zip")); n += 1
        good = len(cams) == 1 and abs(cams[0][2] - CAM_Z) <= 0.01
        ok &= good
        print("%-4s menu_label_fix: Intro.zip Camera01 at %s (want z %.1f)" % ("ok" if good else "FAIL",
              [tuple(round(v, 2) for v in c) for c in cams], CAM_Z))
    else: print("skip menu_label_fix (feature off)")
    if on("c4_1_typo"):
        z = zipfile.ZipFile(os.path.join(REL, "Setup", "locale.zip")); old = new = 0
        for name in z.namelist():
            b = z.read(name); old += b.count(OLD); new += b.count(NEW)
        n += 1; good = new >= 1 and old == 0
        ok &= good
        print("%-4s c4_1_typo: Setup/locale.zip has \"crashed a few days ago\" x%d, \"crashed few days ago\" x%d" % ("ok" if good else "FAIL", new, old))
    else: print("skip c4_1_typo (feature off)")
    ok = ok and n > 0
    print("%s: %d checks" % ("PASS" if ok else "FAIL", n))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
