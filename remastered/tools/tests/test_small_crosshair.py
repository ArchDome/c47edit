"""NOT RUN YET (written 12-24 by a3-gaps, no game slots)
(Static, so tried once from the worktree against the main checkout's build of 12-23, read-only: PASS; --stock FAIL.
Not yet run by run_all or mutate.py.)
Static test (no game): the small HUD crosshair in every mission (mod/features.ini [crosshair]):
  small_crosshair_all_levels  build_mod.patch_level copies the small crosshair pictures (from the hand-made C4_2) over
                              the stock ones: every ZPICOBJ "CrossHair_02-Normal" / "CrossHair_02-Normal+Context" under
                              a CrossHair group has PictureFormat 0 (the small one; the clean install's are format 2)
  items_use_small_crosshair   held items (flyer, envelopes, keys, cases) point at the small pictures: no ZITEMGROUP*
                              rPointerPicture / rPointerContextPicture refers to a format-2 CrossHair_02-Normal(+Context),
                              and at least one item refers to the small ones (judged only with
                              small_crosshair_all_levels on too: the small pictures come from it)
Route: every built mission level (build/release, or --release DIR; C0_1 - C5_2) is opened with c47spk and the objects
above are counted. PASS: both checks hold in every level and at least MIN_LEVELS levels were read. A switch that is
off in mod/features.ini is skipped (printed), not failed. Prints per level: small / stock crosshair pictures and how
many items point at small / stock ones.
`--stock` (and MUTATE): the clean install's levels in place of the build - stock crosshairs everywhere: FAIL.
About 10 s (13 levels). Not RUN_ALONE: no game, no shared files.
Not covered: how the crosshair looks on screen (a screenshot test would need a game slot).
"""
import configparser, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
REL = os.path.join(C47, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's levels in place of the build: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
NAMES = ("CrossHair_02-Normal", "CrossHair_02-Normal+Context")
FIELDS = ("rPointerPicture", "rPointerContextPicture")
MIN_LEVELS = 10

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def level(path):
    lv = S.Level(path)
    pics = [o for o in lv.objects if o.classname == "ZPICOBJ" and o.name in NAMES]
    hud = [o for o in pics if o.path[-1:] == ["CrossHair"]]
    fmt = {o.id: o.get("PictureFormat") for o in pics}
    item_small = item_stock = 0
    for o in lv.objects:
        if not o.classname.startswith("ZITEMGROUP"): continue
        for f in FIELDS:
            try: v = o.get(f)
            except Exception: continue                      # an item group without that member
            if v in fmt:
                if fmt[v] == 0: item_small += 1
                elif fmt[v] == 2: item_stock += 1
    return dict(hud_small=sum(1 for o in hud if o.get("PictureFormat") == 0), hud_stock=sum(1 for o in hud if o.get("PictureFormat") == 2),
                hud=len(hud), item_small=item_small, item_stock=item_stock)

def main():
    a = on("small_crosshair_all_levels"); b = a and on("items_use_small_crosshair")
    print("build: %s%s; small_crosshair_all_levels=%s items_use_small_crosshair=%s" % (REL, "  (--stock: the clean install)" if STOCK else "",
          "yes" if a else "no", "yes" if b else "no"))
    zips = sorted(glob.glob(os.path.join(REL, "C[0-5]_*", "C?_?.zip")))
    ok = True; n = 0
    for z in zips:
        r = level(z); n += 1
        good_a = r["hud"] > 0 and r["hud_stock"] == 0 and r["hud_small"] == r["hud"]
        good_b = r["item_stock"] == 0 and r["item_small"] > 0
        bad = (a and not good_a) or (b and not good_b)
        ok &= not bad
        print("  %-4s HUD crosshair pictures: %d small, %d stock; items pointing at them: %d small, %d stock%s"
              % (os.path.basename(z)[:4], r["hud_small"], r["hud_stock"], r["item_small"], r["item_stock"], "   <-- FAIL" if bad else ""))
    if not a: print("skip small_crosshair_all_levels (feature off)")
    if not b: print("skip items_use_small_crosshair (feature off, or small_crosshair_all_levels off)")
    ok = ok and n >= MIN_LEVELS
    print("%s: %d levels read (need >= %d)" % ("PASS" if ok else "FAIL", n, MIN_LEVELS))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
