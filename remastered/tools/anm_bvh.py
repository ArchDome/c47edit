"""Export 47's animations to BVH, the motion-capture format Blender opens with no add-on (File > Import > Motion
Capture (.bvh)), so the owner can scrub a clip frame by frame, see the skeleton and compare clips side by side
(tasks/notes/animation-pipeline.md "Seeing the skeleton").

python tools/anm_bvh.py <level zip> [clip ...] [--set N] [--list] [--out DIR]

  <level zip>   a C47 level with a full Pack.ANM (e.g. the playtest copy's C1_HongKong/C1_4.zip: it holds the stock
                clips AND the RR_* clips the installer ported from Contracts; Contracts' own files have no Bip01 -
                export the ported RR_ clip)
  clip          clip names (case-insensitive; a trailing * matches a prefix, e.g. "RR_Crouch*"); none = --list
  --set N       animation set (0 = 47's Skeleton_01, the default)
  --list        print the set's clip names with frame counts and root motion, write nothing
  --out DIR     default tools/_tmp_bvh/ (git-ignored: the files are game data - never upload or share them)

One .bvh a clip, 25 frames a second, centimetres (Blender: set Scale 0.01 in the import options, Forward -Z, Up Y - the
defaults). The root joint is Bip01 (the hips) carrying the clip's root motion (C47's Ground track, the point under
47 that the engine moves him by), so a walk walks forward instead of on the spot; every other bone is as in the clip,
bone lengths from the clip's first frame. tools/capture_bvh.py writes the same kind of file from 47 IN THE GAME
(what the engine finally draws: the blends, the foot IK, the head turn), to put next to the clip it came from.
"""
import math, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import anm_decode as A

OUT = os.path.join(HERE, "_tmp_bvh")

# 47's bone tree (Skeleton_01, 3ds Max Biped; tasks/notes/animation-pipeline.md).
PARENT = {"Bip01": "Ground", "Pelvis": "Bip01", "Spine": "Pelvis", "Spine1": "Spine", "Neck": "Spine1", "Head": "Neck",
          "LClavicle": "Neck", "LUpperArm": "LClavicle", "LLowerArm": "LUpperArm", "LHand": "LLowerArm",
          "LFinger0": "LHand", "LFinger1": "LHand", "LFinger2": "LHand",
          "RClavicle": "Neck", "RUpperArm": "RClavicle", "RLowerArm": "RUpperArm", "RHand": "RLowerArm",
          "RFinger0": "RHand", "RFinger1": "RHand", "RFinger2": "RHand",
          "LThigh": "Pelvis", "LCalf": "LThigh", "LFoot": "LCalf", "LToe": "LFoot",
          "RThigh": "Pelvis", "RCalf": "RThigh", "RFoot": "RCalf", "RToe": "RFoot"}
# ------------------------------------------------------------------ maths (quaternions x y z w, column vectors)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)

def qrot(q, v):
    x, y, z, w = q
    return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), (-x, -y, -z, w))[:3]

def qmat(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]

def euler_zxy(m):
    """Degrees (z, x, y) with m = Rz * Rx * Ry - BVH's "Zrotation Xrotation Yrotation" channel order."""
    x = math.asin(max(-1.0, min(1.0, m[2][1])))
    if abs(m[2][1]) < 1.0 - 1e-9:                         # (0.9999 cost the Pelvis, ~90 deg about x, 0.9 deg)
        y = math.atan2(-m[2][0], m[2][2]); z = math.atan2(-m[0][1], m[1][1])
    else:                                                    # gimbal lock: put it all in z
        y = 0.0; z = math.atan2(m[1][0], m[0][0])
    return math.degrees(z), math.degrees(x), math.degrees(y)


# ------------------------------------------------------------------ BVH writer (shared with capture_bvh.py)
def write_bvh(path, names, parent, offsets, frames, fps=25.0):
    """names: joints, parents before children, names[0] = root. parent: {name: parent name}. offsets: {name: (x,y,z)}
    (the root's is ignored). frames: list of {name: (rot matrix 3x3 LOCAL to the parent; root: (pos, matrix))}."""
    kids = {n: [c for c in names if parent.get(c) == n] for n in names}
    root = names[0]; order = []
    lines = ["HIERARCHY"]
    def joint(n, depth):
        ind = "  " * depth
        lines.append("%s%s %s" % (ind, "ROOT" if n == root else "JOINT", n)); lines.append(ind + "{")
        o = (0.0, 0.0, 0.0) if n == root else offsets[n]
        lines.append("%s  OFFSET %.4f %.4f %.4f" % ((ind,) + tuple(o)))
        lines.append(ind + ("  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation" if n == root
                            else "  CHANNELS 3 Zrotation Xrotation Yrotation"))
        order.append(n)
        for c in kids[n]: joint(c, depth + 1)
        if not kids[n]:
            end = offsets.get(n, (0.0, 1.0, 0.0)); ln = math.sqrt(sum(a * a for a in end)) or 1.0
            lines.append("%s  End Site" % ind); lines.append(ind + "  {")
            lines.append("%s    OFFSET %.4f %.4f %.4f" % ((ind,) + tuple(a / ln * 5.0 for a in end))); lines.append(ind + "  }")
        lines.append(ind + "}")
    joint(root, 0)
    lines += ["MOTION", "Frames: %d" % len(frames), "Frame Time: %.6f" % (1.0 / fps)]
    for fr in frames:
        vals = []
        for n in order:
            if n == root:
                pos, m = fr[n]; vals += list(pos) + list(euler_zxy(m))
            else:
                vals += list(euler_zxy(fr[n]))
        lines.append(" ".join("%.4f" % v for v in vals))
    with open(path, "w") as f: f.write("\n".join(lines) + "\n")


# ------------------------------------------------------------------ clips
def clip_frames(anm, si, m):
    rec, bones, rots, poss, _ = A.decode(anm, si, m)
    tr = {}
    for b, r, p in zip(bones, rots, poss):
        nm = anm.name_at(b[0])
        tr[nm] = (r, p)
    return rec, tr

def export_clip(anm, si, name, m, out):
    rec, tr = clip_frames(anm, si, m)
    return export_tracks(tr, name, out, rec.get("fps") or 25.0)

def export_tracks(tr, name, out, fps=25.0):
    """tr: {bone: (rots, poss)} (local quaternions / positions a frame, as anm_decode gives them)."""
    if "Bip01" not in tr:
        print("  %s: no Bip01 track (a Contracts clip? export the ported RR_ clip from a C47 level instead) - skipped" % name)
        return None
    names = [n for n in PARENT if n in tr]
    # parents before children
    ordered = ["Bip01"]
    while True:
        add = [n for n in names if n not in ordered and PARENT[n] in ordered]
        if not add: break
        ordered += add
    nfr = len(tr["Bip01"][0])
    offsets = {n: tr[n][1][0] for n in ordered}
    frames = []
    for f in range(nfr):
        gr, gp = tr["Ground"] if "Ground" in tr else ([(0, 0, 0, 1)] * nfr, [(0, 0, 0)] * nfr)
        brot = qmul(gr[f], tr["Bip01"][0][f])
        bpos = tuple(a + d for a, d in zip(gp[f], qrot(gr[f], tr["Bip01"][1][f])))
        fr = {"Bip01": (bpos, qmat(brot))}
        for n in ordered[1:]: fr[n] = qmat(tr[n][0][f])
        frames.append(fr)
    path = os.path.join(out, "%s.bvh" % name)
    write_bvh(path, ordered, PARENT, offsets, frames, fps)
    return path, nfr


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"): sys.exit(__doc__)
    def opt(k, d=None):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    si = int(opt("--set", "0")); out = opt("--out", OUT)
    lst = "--list" in args; args = [a for a in args if a != "--list"]
    level, names = args[0], args[1:]
    z = zipfile.ZipFile(level)
    member = [n for n in z.namelist() if n.lower().endswith("pack.anm")] or [n for n in z.namelist() if n.lower().endswith(".anm")]
    if not member: sys.exit("no .ANM in " + level)
    anm = A.Anm(z.read(member[0]))
    if anm.contracts: sys.exit("a Contracts file: export the ported RR_ clips from a C47 level instead")
    if "PackRepeat" in member[0]:
        sys.exit("this level holds only PackRepeat.ANM: use a playtest copy's level (it has a full Pack.ANM)")
    recs = list(anm.records(si))
    print("set %d: %s, %d clips" % (si, anm.set_name(si), len(recs)))
    if lst or not names:
        for nm, m in recs:
            r = anm.parse_record(m)
            print("  %-30s %4d frames  root motion %s" % (nm, r["last_frame"] - r["first_frame"] + 1,
                                                          " ".join("%.0f" % v for v in r["root_motion"])))
        return
    os.makedirs(out, exist_ok=True)
    for want in names:
        hits = [(nm, m) for nm, m in recs if (nm.lower().startswith(want[:-1].lower()) if want.endswith("*") else nm.lower() == want.lower())]
        if not hits: print("  %s: not in this set" % want)
        for nm, m in hits:
            r = export_clip(anm, si, nm, m, out)
            if r: print("  %s: %d frames -> %s" % (nm, r[1], r[0]))

if __name__ == "__main__":
    main()
