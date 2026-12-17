"""Draw a BVH (tools/anm_bvh.py or tools/capture_bvh.py) as a contact sheet of stick figures: one column a frame, the
top row seen from the side, the bottom row from the front (or from behind with --back), feet on a floor line. No Blender needed:
a quick look at the skeleton, and a check that the BVH files are right.

python tools/bvh_sheet.py <file.bvh> [more.bvh ...] [--frames a-b] [--every N] [--front] [--back] [--out PNG]

  several files: one row pair each, same frames (put a clip next to its in-game capture)
  --frames a-b  frame range (default all), --every N  every Nth frame (default: ~12 columns)
  --front       only the front view (one row a file)
  --out PNG     default: next to the first file, <name>_sheet.png
Left side of 47 blue, right side red, spine / head black. In-place: each frame is centred on its hips.
"""
import math, os, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def parse(path):
    tok = open(path).read().split()
    i = 0; joints = []; stack = []; chans = []
    while tok[i] != "MOTION":
        t = tok[i]
        if t in ("ROOT", "JOINT"):
            j = {"name": tok[i + 1], "parent": stack[-1] if stack else None, "end": False}; joints.append(j); i += 2
        elif t == "End":
            j = {"name": joints[-1]["name"] + "_end", "parent": len(joints) - 1, "end": True}; joints.append(j); i += 2
        elif t == "{": stack.append(len(joints) - 1); i += 1
        elif t == "}": stack.pop(); i += 1
        elif t == "OFFSET": joints[-1 if not stack else stack[-1]]["offset"] = tuple(float(x) for x in tok[i + 1:i + 4]); i += 4
        elif t == "CHANNELS":
            n = int(tok[i + 1]); joints[stack[-1]]["chans"] = tok[i + 2:i + 2 + n]; i += 2 + n
        else: i += 1
    nfr = int(tok[i + 2]); ft = float(tok[i + 5]); vals = [float(x) for x in tok[i + 6:]]
    per = sum(len(j.get("chans", [])) for j in joints)
    frames = [vals[f * per:(f + 1) * per] for f in range(nfr)]
    return joints, frames, ft


def rot(axis, deg):
    a = math.radians(deg); c, s = math.cos(a), math.sin(a)
    return {"X": [[1, 0, 0], [0, c, -s], [0, s, c]], "Y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "Z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]


def mm(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def mv(a, v): return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def fk(joints, fr):
    pos = []; R = []; c = 0
    for j in joints:
        m = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; t = list(j.get("offset", (0, 0, 0)))
        for ch in j.get("chans", []):
            v = fr[c]; c += 1
            if ch.endswith("position"): t["XYZ".index(ch[0])] = v
            else: m = mm(m, rot(ch[0], v))
        if j["parent"] is None: pos.append(t); R.append(m)
        else:
            p = j["parent"]; pos.append([a + b for a, b in zip(pos[p], mv(R[p], t))]); R.append(mm(R[p], m))
    return pos


def colour(name):
    n = name.lstrip("_")
    if n.startswith("L") and n[1:2].isupper(): return "tab:blue"
    if n.startswith("R") and n[1:2].isupper(): return "tab:red"
    return "black"


def main():
    args = sys.argv[1:]
    if not args or args[0].startswith("--"): sys.exit(__doc__)
    def opt(k, d=None):
        if k in args:
            i = args.index(k); v = args[i + 1]; del args[i:i + 2]; return v
        return d
    rng = opt("--frames"); every = opt("--every"); out = opt("--out")
    back = "--back" in args; front = "--front" in args; args = [a for a in args if a not in ("--back", "--front")]
    views = [(0, 1, "back" if back else "front")] if front else [(2, 1, "side"), (0, 1, "back" if back else "front")]
    data = [(os.path.basename(p)[:-4], *parse(p)) for p in args]
    nfr = min(len(d[2]) for d in data)
    a, b = (int(x) for x in rng.split("-")) if rng else (0, nfr - 1)
    b = min(b, nfr - 1)
    step = int(every) if every else max(1, math.ceil((b - a + 1) / 12))
    cols = list(range(a, b + 1, step))
    nv = len(views)
    fig, axes = plt.subplots(nv * len(data), len(cols), figsize=(1.6 * len(cols), 1.7 * nv * len(data)), squeeze=False)
    for di, (name, joints, frames, ft) in enumerate(data):
        for ci, f in enumerate(cols):
            P = fk(joints, frames[f])
            hip = P[0]; floor = min(p[1] for p in P)
            for row, (u, w, vname) in enumerate(views):              # side: z across; front: x across
                ax = axes[nv * di + row][ci]
                for k, j in enumerate(joints):
                    if j["parent"] is None or j["end"] and "Head" not in j["name"]: continue
                    p, q = P[j["parent"]], P[k]
                    sgn = -1 if (back and u == 0) else 1
                    ax.plot([sgn * (p[u] - hip[u]), sgn * (q[u] - hip[u])], [p[w] - floor, q[w] - floor],
                            color=colour(joints[j["parent"]]["name"] if j["end"] else j["name"]), lw=1.5)
                ax.axhline(0, color="0.7", lw=0.8)
                ax.set_xlim(-70, 70); ax.set_ylim(-5, 195); ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
                if row == 0: ax.set_title("%d" % f, fontsize=8)
                if ci == 0: ax.set_ylabel("%s\n%s" % (name[:22], vname), fontsize=7)
    fig.tight_layout()
    out = out or os.path.join(os.path.dirname(args[0]), "%s_sheet.png" % data[0][0])
    fig.savefig(out, dpi=90); print(out)

if __name__ == "__main__":
    main()
