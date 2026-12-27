"""NOT RUN YET (written 12-24 by a3-gaps, no game slots)
(Static, so tried once from the worktree against the main checkout's build of 12-23, read-only: PASS, 304 changes in
13 levels; --stock FAIL, 0 in. Not yet run by run_all or mutate.py.)
Static test (no game): the hand-made level edits of mod/features.ini [base] are in the built levels, each switch on
its own - hires_weapons (HiRes item / weapon meshes), hires_suit (47's 512x512 suit texture), restored_crosswalks
(C1_2 / C1_3 road stripes), no_invisible_walls (C1_1 blockers, C1_3 exit boxes) and level_edits (everything else).
build_mod.split_base grafts them from mod/handmade into the clean levels (tools/c47_handmade_split.py; which object
belongs to which group is in tools/handmade_groups.json).

Route: for every mission level with a hand-made file, the built level (build/release, or --release DIR) is compared
with the clean install (Hitman Codename 47 GOG FRESH) and the hand-made level, object by object (the split's own path
keys, c47_handmade_split._keyed):
  meshes    the built mesh's vertices are not the clean install's (the group's change is in); how many are exactly the
            hand-made vertices is printed too (a later build step may replace a mesh again, e.g. tzun_golden_deagle)
  moved     the built object's world position is within MOVED_CM of the hand-made one
  hide      the built object's world position is at least HIDE_CM below / away (the split puts it 5 km down)
  textures  the built Pack.PAL / Pack.DXT data for that texture id is the hand-made one (hires_suit: 47's suit)
A group switched OFF in mod/features.ini is judged the other way: none of its changes may be in the build.
PASS: every change of every switched-on group is in and none of a switched-off group (per group: changes in / listed,
printed per level), and at least one level and one change were checked. skip_levels' levels are skipped.
`--stock` (and MUTATE): the clean install's levels in place of the build - every switched-on group missing: FAIL.
Needs FRESH, mod/handmade and a built release (worktree_setup.py / build_mod.py); about 1-3 minutes (loads 3 copies
of each of the 13 levels). Not RUN_ALONE: no game, no shared files.
"""
import configparser, json, os, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import numpy as np
import c47spk as S, c47mesh as M

FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
HANDMADE = os.path.join(C47, "mod", "handmade")
REL = os.path.join(C47, "build", "release")
if "--release" in sys.argv: REL = sys.argv[sys.argv.index("--release") + 1]
STOCK = "--stock" in sys.argv          # the clean install's levels in place of the build: a module switch for mutate.py
MUTATE = [("const", "STOCK", True)]
if STOCK: REL = FRESH
GROUPS = ("hires_weapons", "hires_suit", "restored_crosswalks", "no_invisible_walls", "level_edits")
MOVED_CM = 1.0
HIDE_CM = 100000.0

cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(os.path.join(C47, "mod", "features.ini"))
def setting(k, default="yes"):
    for s in cp.sections():
        if cp.has_option(s, k): return cp.get(s, k).strip()
    return default
def on(k): return setting(k).lower() in ("yes", "true", "1", "on")

def verts(lv, o):
    if not M.has_mesh(lv, o): return None
    v = np.frombuffer(M.mesh_raw(lv, o)["verts"], "<f4").astype(np.float64) + 0.0   # -0.0 == 0.0 (c47edit re-saves)
    return v

def tex_data(path, rel):
    """{texture id: chunk data} of a level's full Pack.PAL + Pack.DXT (a PackRepeat index expanded like the split)."""
    import c47_unrepeat
    z = zipfile.ZipFile(path); names = {n.lower(): n for n in z.namelist()}; out = {}
    for kind in ("PAL", "DXT"):
        if ("pack.%s" % kind.lower()) in names: b = z.read(names["pack.%s" % kind.lower()])
        elif ("packrepeat.%s" % kind.lower()) in names:
            b = c47_unrepeat.expand(z.read(names["packrepeat.%s" % kind.lower()]), open(os.path.join(FRESH, "Repeat." + kind), "rb").read())
        else: continue
        for c in S.read_chunk(b).subchunks:
            if len(c.maindata) >= 4: out[(kind, struct.unpack_from("<I", c.maindata, 0)[0])] = c.maindata
    return out

def main():
    import c47_handmade_split as H, testcopy
    groups = json.load(open(os.path.join(TOOLS, "handmade_groups.json")))
    skip = set(setting("skip_levels", "").split())
    print("build: %s%s" % (REL, "  (--stock: the clean install)" if STOCK else ""))
    print("switches: " + ", ".join("%s=%s" % (g, "yes" if on(g) else "no") for g in GROUPS) + (" ; skip_levels: %s" % " ".join(sorted(skip)) if skip else ""))
    ok = True; levels = 0; checked = 0
    total = {g: [0, 0] for g in GROUPS}                 # group -> [in, listed]
    for rel in sorted(groups):
        tag = os.path.basename(rel)[:4]
        if tag in skip: print("  %-4s skipped (skip_levels)" % tag); continue
        paths = [os.path.join(d, rel) for d in (REL, FRESH, HANDMADE)]
        if not all(os.path.exists(p) for p in paths): print("  %-4s missing: %s" % (tag, [p for p in paths if not os.path.exists(p)])); ok = False; continue
        g = {k: v for k, v in groups[rel].items() if k in GROUPS and any(v.values())}
        if not g: continue
        B, F, D = (S.Level(p) for p in paths)
        kb, kf, kd = H._keyed(B), H._keyed(F), H._keyed(D)
        need_pos = any(v.get("moved") or v.get("hide") for v in g.values())
        Wb, Wd = (testcopy.world_positions(B), testcopy.world_positions(D)) if need_pos else ({}, {})
        need_tex = any(v.get("textures") for v in g.values())
        tb, tf, td = (tex_data(paths[0], rel), tex_data(paths[1], rel), tex_data(paths[2], rel)) if need_tex else ({}, {}, {})
        levels += 1; row = []
        for grp, v in g.items():
            want = on(grp); n_in = n = 0; same_hm = 0; bad = []
            for k in v.get("meshes", []):
                n += 1
                if k not in kb or k not in kf: bad.append("%s (not in the level)" % k); continue
                vb, vf = verts(B, kb[k]), verts(F, kf[k])
                changed = vb is not None and (vf is None or vb.shape != vf.shape or not np.array_equal(vb, vf))
                if changed and k in kd:
                    vd = verts(D, kd[k]); same_hm += int(vd is not None and vd.shape == vb.shape and np.array_equal(vb, vd))
                n_in += int(changed)
                if changed != want: bad.append(k)
            for k in v.get("moved", []):
                n += 1
                if k not in kb or k not in kd: bad.append("%s (not in the level)" % k); continue
                d = float(np.linalg.norm(Wb[kb[k].id][3, :3] - Wd[kd[k].id][3, :3]))
                there = d <= MOVED_CM; n_in += int(there)
                if there != want: bad.append("%s (%.1f cm from the hand-made spot)" % (k, d))
            for k in v.get("hide", []):
                n += 1
                if k not in kb: bad.append("%s (not in the level)" % k); continue
                y =float(Wb[kb[k].id][3, 1]); hidden = y <= -HIDE_CM; n_in += int(hidden)
                if hidden != want: bad.append("%s (y %.0f)" % (k, y))
            for t in v.get("textures", []):
                for kind in ("PAL", "DXT"):
                    if (kind, t) not in td: continue
                    n += 1
                    there = tb.get((kind, t)) == td[(kind, t)] and td[(kind, t)] != tf.get((kind, t)); n_in += int(there)
                    if there != want: bad.append("texture %d (%s)" % (t, kind))
            total[grp][0] += n_in; total[grp][1] += n; checked += n
            good = not bad
            ok &= good
            row.append("%s %s %d/%d in%s%s" % (grp, "on" if want else "OFF", n_in, n,
                       (" (hand-made vertices %d)" % same_hm) if v.get("meshes") and want else "", "" if good else " <-- FAIL"))
            for b in bad[:5]: row.append("    " + b)
        print("  %-4s " % tag + "; ".join(r for r in row if not r.startswith("    ")))
        for r in row:
            if r.startswith("    "): print("       " + r.strip())
    print("totals: " + ", ".join("%s %d/%d" % (k, a, b) for k, (a, b) in total.items()))
    ok = ok and levels > 0 and checked > 0
    print("%s: %d levels, %d changes checked" % ("PASS" if ok else "FAIL", levels, checked))
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
