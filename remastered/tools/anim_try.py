"""Try an edited animation in the game: one command puts a BVH (edited in Blender, tasks/notes/animation-pipeline.md
section 8) into a COPY of a level in the TEST install, then `play` boots that copy.

python tools/anim_try.py --export <clip> [--level C1_4]   (the clip as a .bvh for Blender: tools/_tmp_bvh/<clip>.bvh)
python tools/anim_try.py <clip> <edited.bvh> [--level C1_4] [--as OWN_NAME] [--fresh] [--stock]
python tools/anim_try.py --restore [--level C1_4]       (delete the try copies: all, or that level's)
python tools/anim_try.py --list                          (the try copies there are, and what is in them)

  clip        the clip the BVH replaces, e.g. Walk_Forward (anm_bvh.py exported it as Walk_Forward.bvh)
  --level     the mission level (default C1_4); the copy is <level>_try.zip next to it, e.g.
              C1_HongKong/C1_4_try.zip - then:  tools\\play.cmd C1_4_try
  --as NAME   add the motion as a new clip (OWN_... / RR_...) instead of replacing the clip (nothing plays it until a
              plugin or script picks it up - for keeping versions side by side)
  --fresh     start the copy anew (default: a second edit adds to the copy, so several clips can be changed)
  --stock     start from the stock level (default: with the RR_* clips the installer adds from your Contracts, as in
              the playtest builds - crouch, 8-direction walk, side-step - if Contracts is found)

Only the TEST install (build/Hitman Codename 47 TEST, or C47_GAME) is touched, and only the *_try.zip copies: the
original level files, the owner's playtest builds and any FRESH install are never written. Game data stays local.
"""
import os, sys, time, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import anm_expand as E
import bvh_anm as BA

GAME = os.environ.get("C47_GAME", E.TEST_GAME)
LOG = "anim_try.txt"         # inside each try copy: what was put in, when


def level_zip(name):
    import glob
    hits = [p for p in glob.glob(os.path.join(GAME, "C*_*", name + ".zip"))]
    if not hits: sys.exit("no level %s in %s" % (name, GAME))
    return hits[0]


def safe():
    g = os.path.abspath(GAME).lower()
    if "fresh" in g or "playtest" in g or "release" in g or "TEST" not in os.path.basename(os.path.abspath(GAME)):
        sys.exit("refusing: %s is not the TEST install (only that one is ever patched)" % GAME)


def tries():
    import glob
    return sorted(glob.glob(os.path.join(GAME, "C*_*", "C*_try.zip")))


def ported_base(level, src_zip, stock):
    """The level as the playtests have it: + the RR_ clips ported from the player's Contracts (cached in
    tools/_tmp_bvh/), or the stock level (--stock, or no Contracts found)."""
    if stock: return src_zip
    import anm_crouch_port as P
    base = os.path.join(BA.OUT, "try_%s_ported.zip" % level)
    if os.path.exists(base) and os.path.getmtime(base) >= os.path.getmtime(src_zip): return base
    if not P.CONTRACTS or not os.path.exists(P.CONTRACTS):
        print("Contracts not found: starting from the stock level (no RR_ clips)"); return src_zip
    print("adding the RR_ clips from your Contracts (once, ~20 s) ...")
    import contextlib, io
    os.makedirs(BA.OUT, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        P.port(src_zip, base, P.CONTRACTS, "SCENES/C02-1/C02-1_MAIN.ANM", GAME)
    return base


def main():
    args = sys.argv[1:]
    def opt(k, d=None):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    level = opt("--level"); new = opt("--as")
    flags = {a for a in args if a.startswith("--")}; args = [a for a in args if not a.startswith("--")]
    safe()
    if "--list" in flags:
        for t in tries():
            z = zipfile.ZipFile(t)
            print(os.path.relpath(t, GAME)); print("  " + (z.read(LOG).decode().replace("\n", "\n  ").rstrip() if LOG in z.namelist() else "(no log)"))
        if not tries(): print("no try copies in", GAME)
        return
    if "--restore" in flags:
        gone = [t for t in tries() if not level or os.path.basename(t).lower() == (level + "_try.zip").lower()]
        for t in gone: os.remove(t); print("deleted", os.path.relpath(t, GAME))
        if not gone: print("nothing to restore")
        return
    if "--export" in flags:
        if len(args) != 1: sys.exit(__doc__)
        level = level or "C1_4"; src_zip = level_zip(level)
        dst = os.path.join(os.path.dirname(src_zip), level + "_try.zip")
        base = dst if os.path.exists(dst) else ported_base(level, src_zip, "--stock" in flags)
        import anm_bvh as B, anm_decode as A
        zin, full_m, rep_m, src = BA.load_pack(base, GAME)
        anm = A.Anm(src); si, m = anm.find(args[0], 0)
        os.makedirs(BA.OUT, exist_ok=True)
        path, n = B.export_clip(anm, si, args[0], m, BA.OUT)
        print("%s: %d frames (%s at 25 fps) -> %s" % (args[0], n, "%.2f s" % ((n - 1) / 25.0), path))
        return
    if len(args) != 2: sys.exit(__doc__)
    clip, bvh = args; level = level or "C1_4"
    src_zip = level_zip(level)
    dst = os.path.join(os.path.dirname(src_zip), level + "_try.zip")
    log = ""
    if os.path.exists(dst) and "--fresh" not in flags:
        base = dst; log = zipfile.ZipFile(dst).read(LOG).decode() if LOG in zipfile.ZipFile(dst).namelist() else ""
        print("adding to", os.path.relpath(dst, GAME))
    else:
        base = ported_base(level, src_zip, "--stock" in flags)
        log = "from %s%s\n" % (os.path.basename(src_zip), " + the RR_ clips" if base != src_zip else "")
    zin, full_m, rep_m, src = BA.load_pack(base, GAME)
    pack = BA.apply(src, [(clip, bvh, new)])
    log += "%s %s <- %s\n" % (time.strftime("%Y-%m-%d %H:%M"), new or clip, os.path.abspath(bvh))
    tmp = dst + ".new"
    BA.write_level(zin, full_m, rep_m, pack, tmp, skip=(LOG,))
    with zipfile.ZipFile(tmp, "a") as z: z.writestr(LOG, log)
    zin.close()
    os.replace(tmp, dst)
    print("wrote %s\nplay it:   tools\\play.cmd %s_try\nundo:      python tools\\anim_try.py --restore" % (os.path.relpath(dst, GAME), level))


if __name__ == "__main__":
    main()
