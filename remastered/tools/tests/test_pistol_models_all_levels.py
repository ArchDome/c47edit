"""NOT RUN YET (written 12-24 by a3-gaps, no game slots)
(Static, so tried once from the worktree against the main checkout's build of 12-23, read-only: PASS; --stock FAIL.
Not yet run by run_all or mutate.py.)
Static test (no game): one hi-res pistol set in every mission level (mod/features.ini [silverballer] model_all_levels:
"put the chosen pistol models into every level"; build_mod.patch_level's first step transplants SILVERBALLER_PARTS from
HARDBALLER_DONOR - or the Silverballer donor with silverballer = yes - into each level).

Route: every built mission level (build/release, or --release DIR; C0_1 - C5_2) is opened and its pistol frames
Items/GunHardBaller/Hardballer and Items/GunBeretta92_Silenced/Beretta92Silenced are read (c47mesh.mesh_raw):
  - hi-res: triangle-only, no quads and no lightmap UVs (the clean install's frames are 32 / 41-vertex quad meshes)
  - the same model everywhere: each frame's vertices are byte-identical in every level that has it
  - with mod/handmade present and silverballer = no: the vertices are the donor's (mod/handmade C1_4's frame)
PASS: every frame found is hi-res and the same in every level, the Hardballer frame in at least MIN_LEVELS levels
(13 in the 12-23 build; the 92SD is in 7). Prints each level's vertex / quad / triangle counts. With
model_all_levels = no the test only prints the counts and passes (nothing to check).
`--stock` (and MUTATE): the clean install's levels in place of the build - low-res frames: FAIL.
About 15 s (13 levels). Not RUN_ALONE: no game, no shared files.
"""
import configparser, glob, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import c47spk as S, c47mesh as M

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
DONOR = os.path.join(C47, "mod", "handmade", "C1_HongKong", "C1_4.zip")     # build_mod.HARDBALLER_DONOR
REL = os.path.join(C47, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's levels in place of the build: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
FRAMES = ("Items/GunHardBaller/Hardballer", "Items/GunBeretta92_Silenced/Beretta92Silenced")
MIN_LEVELS = 10

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def on(k, default=True):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip().lower() in ("yes", "true", "1", "on")
    return default

def frames(path):
    """{frame path: mesh_raw} of the pistol frames in one level (unique paths only)."""
    lv = S.Level(path); out = {}; seen = {}
    for o in lv.objects:
        p = "/".join(o.path + [o.name])
        for f in FRAMES:
            if p.endswith(f) and M.has_mesh(lv, o): seen.setdefault(f, []).append(M.mesh_raw(lv, o))
    for f, ms in seen.items():
        if len(ms) == 1: out[f] = ms[0]
    return out

def main():
    want = on("model_all_levels"); sb = on("silverballer", False)
    print("build: %s%s; model_all_levels=%s silverballer=%s" % (REL, "  (--stock: the clean install)" if STOCK else "",
          "yes" if want else "no", "yes" if sb else "no"))
    zips = sorted(glob.glob(os.path.join(REL, "C[0-5]_*", "C?_?.zip")))
    donor = frames(DONOR) if os.path.exists(DONOR) and not sb else {}
    ok = True; ref = {}; count = {f: 0 for f in FRAMES}
    for z in zips:
        tag = os.path.basename(z)[:4]; fs = frames(z); row = []
        for f in FRAMES:
            m = fs.get(f)
            if m is None: continue
            count[f] += 1
            nv, nq, nt, nl = len(m["verts"]) // 12, len(m["quads"]) // 8, len(m["tris"]) // 6, len(m["uv2"])
            hires = nq == 0 and nl == 0 and nt > 0
            same = ref.setdefault(f, (tag, m["verts"]))[1] == m["verts"]
            is_donor = (donor[f]["verts"] == m["verts"]) if f in donor else None
            good = (hires and same and is_donor is not False) if want else True
            ok &= good
            row.append("%s v%d q%d t%d%s%s%s%s" % (f.rsplit("/", 1)[1], nv, nq, nt, " lit" if nl else "",
                       "" if same else " (not the %s model)" % ref[f][0], "" if is_donor is None else (" donor" if is_donor else " NOT the donor"),
                       "" if good else " <-- FAIL"))
        print("  %-4s %s" % (tag, "; ".join(row) or "(no pistol frame)"))
    print("levels with each frame: " + ", ".join("%s %d" % (f.rsplit("/", 1)[1], n) for f, n in count.items()))
    if want:
        ok = ok and count[FRAMES[0]] >= MIN_LEVELS
        print("%s: one hi-res pistol set in every level (Hardballer frame in %d levels, need >= %d)"
              % ("PASS" if ok else "FAIL", count[FRAMES[0]], MIN_LEVELS))
    else:
        print("PASS: model_all_levels = no (nothing to check; counts above)")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
