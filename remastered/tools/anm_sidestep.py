"""A real side-step for 47 (owner, playtest 022 strafe sheet: "both legs appear to move together, almost on top of each
other ... it almost looks like a little hop with both legs. The legs need to alternate").

Every side-walk clip in both games is a CROSSOVER walk: the hips turn 35-90 deg into the move and the legs walk
forward along that line, so the trailing foot passes 45-64 cm across the leading one (C47 Walk_Right / Left, Contracts
Walk_Right / Left, _1P, _Minigun, the sneak and crouch strafes - tasks/notes/movement-020.md "Owner 022/023: strafe").
Seen from the front the legs swing toward and away from the viewer and cover each other. There is no side-step to
copy, so this builds one from C47's own standing pose:
  - hips and chest square to the front (Stand_Relaxed frame 0: upper body, head, arms, bone lengths);
  - one side-step a cycle: the LEAD foot (right foot for a step right) lifts and reaches out STEP cm, then the TRAIL
    foot lifts and closes in to the normal stance - the feet never cross, one foot always on the floor;
  - the legs are solved by two-bone IK (thigh, calf) on those foot paths, knees forward; the feet stay flat with
    their standing turn-out; the hips dip a little when the stance is wide (the legs can't reach otherwise) and sway
    over the planted foot;
  - Ground (root motion) moves at an even speed, STEP a cycle; first frame = last frame (the loop).
CARRIER = True (the default, what ships): the engine's walk logic can't play that side-step (it held the lead foot down
and moved 47 in 33 cm jumps), so the clip's legs are an even leapfrog instead - only there to make the engine move him
smoothly - and c47turn draws the real side-step legs over them every frame (plugins/c47turn/src/sidestep.rs, the same
gait as above). CARRIER = False builds the side-step itself (for sheets / Blender).
build(c, side) returns the per-bone tracks in C47's bone order for tools/anm_crouch_port.py, which appends the clips
"RR_SideStep_Right" / "RR_SideStep_Left" with the others at install time (C47 data only: no Contracts file needed,
nothing shipped). c47turn plays them in the walk side slots ([Move] SideStep=1).
"""
import math

FRAMES = 16          # ONE side-step a cycle: 15 frames at 25 fps (0.6 s) + the closing frame (= the first). The engine
                     # plants each foot once a cycle (as in a walk): two steps a cycle made it hold the feet wrongly
STEP = 50.0          # cm a side-step = a cycle (83 cm/s at the clip's own rate)
SWING = 6.0          # frames a foot is in the air (of the 15-frame cycle: lead 0-6, both down, trail 7.5-13.5, both down)
LIFT = 7.0           # cm the swinging ankle rises
SWAY = 2.5           # cm the hips lean over the planted foot
KNEE = 3.0           # cm lower than standing: the knees a little bent (a side-step is never stiff-legged)
REST = "Stand_Relaxed"
CARRIER = True       # the clip only carries the motion: a leapfrog (see build); False = the side-step itself

PARENT = {"Bip01": "Ground", "Pelvis": "Bip01", "Spine": "Pelvis", "Spine1": "Spine", "Neck": "Spine1", "Head": "Neck",
          "LClavicle": "Neck", "LUpperArm": "LClavicle", "LLowerArm": "LUpperArm", "LHand": "LLowerArm",
          "LFinger0": "LHand", "LFinger1": "LHand", "LFinger2": "LHand",
          "RClavicle": "Neck", "RUpperArm": "RClavicle", "RLowerArm": "RUpperArm", "RHand": "RLowerArm",
          "RFinger0": "RHand", "RFinger1": "RHand", "RFinger2": "RHand",
          "LThigh": "Pelvis", "LCalf": "LThigh", "LFoot": "LCalf", "LToe": "LFoot",
          "RThigh": "Pelvis", "RCalf": "RThigh", "RFoot": "RCalf", "RToe": "RFoot"}


# ------------------------------------------------------------------ small maths (quaternions x y z w; 3x3 matrices)
def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)

def qinv(q): return (-q[0], -q[1], -q[2], q[3])

def qrot(q, v): return qmul(qmul(q, (v[0], v[1], v[2], 0.0)), qinv(q))[:3]

def qmat(q):
    x, y, z, w = q
    return [[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]

def matq(m):
    t = m[0][0] + m[1][1] + m[2][2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2; q = ((m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s, 0.25 * s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = (0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s, (m[2][1] - m[1][2]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s, (m[0][2] - m[2][0]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s, (m[1][0] - m[0][1]) / s)
    n = math.sqrt(sum(c * c for c in q)); return tuple(c / n for c in q)

def mm(a, b): return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
def tr(a): return [[a[j][i] for j in range(3)] for i in range(3)]
def sub(a, b): return tuple(x - y for x, y in zip(a, b))
def add(a, b): return tuple(x + y for x, y in zip(a, b))
def mul(a, s): return tuple(x * s for x in a)
def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def norm(a): n = math.sqrt(dot(a, a)); return mul(a, 1.0 / n)
def frame(u, f):
    """Columns: the bone axis u, the knee hinge n = f x u, and u x n (f = 47's forward)."""
    n = norm(cross(f, u)); w = cross(u, n)
    return [[u[i], n[i], w[i]] for i in range(3)]

def smooth(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def build(c, side, clip):
    """c: the C47 Anm (47's set 0). side: "Right" (lead foot right, moving -x) or "Left". clip: anm_crouch_port.clip.
    Returns (tracks {bone: (rots, poss)} in C47 order, order, frames)."""
    rest, _, bones, _ = clip(c, REST)
    order = [c.name_at(b[0]) for b in bones]
    lr = {b: rest[b][0][0] for b in order}; lp = {b: rest[b][1][0] for b in order}
    sgn = -1.0 if side == "Right" else 1.0          # +x is 47's left
    lead, trail = ("R", "L") if side == "Right" else ("L", "R")
    fwd = (0.0, 0.0, -1.0)
    P = FRAMES - 1; half = float(P)                 # one step of each foot a cycle

    def fk(loc_r, loc_p):
        G = {}
        def g(b):
            if b not in G:
                if b == "Ground": G[b] = (loc_r[b], loc_p[b])
                else:
                    pr, pp = g(PARENT[b]); G[b] = (qmul(pr, loc_r[b]), add(pp, qrot(pr, loc_p[b])))
            return G[b]
        for b in order: g(b)
        return G

    G0 = fk(lr, lp)
    foot0 = {s: G0[s + "Foot"][1] for s in "LR"}
    toe0 = {s: G0[s + "Toe"][1] for s in "LR"}
    reach = {s: math.dist(G0[s + "Thigh"][1], foot0[s]) + 0.3 for s in "LR"}
    l1 = {s: math.dist(G0[s + "Thigh"][1], G0[s + "Calf"][1]) for s in "LR"}
    l2 = {s: math.dist(G0[s + "Calf"][1], foot0[s]) for s in "LR"}
    footrot = {s: G0[s + "Foot"][0] for s in "LR"}

    tracks = {b: ([], []) for b in order}
    for t in range(FRAMES):
        loc_r = dict(lr); loc_p = dict(lp)
        ground = (sgn * STEP * t / P, 0.0, 0.0)
        loc_p["Ground"] = ground
        # foot targets (clip space)
        tgt = {}; air = {}
        if CARRIER:
            # the engine's walk logic moves him by the clip's planted foot and the step lengths it analyses (made for
            # leapfrogging feet); a real side-step made it move in a saw-tooth (33 cm jumps a cycle). So the clip is a
            # plain leapfrog along the move - each foot planted half a cycle, swinging STEP in the other half, both
            # on the centre line, toe-to-toe STEP/2 at every plant - and 47 moves at an even speed. c47turn draws the
            # real side-step legs over it (sidestep.rs); the clip's own legs are never seen.
            for s_ in "LR":
                off = 0.0 if s_ == lead else half / 2.0
                k = math.floor((t - off) / half); ph = (t - off) - k * half
                sw = ph < half / 2.0
                n = k + (smooth(ph / (half / 2.0)) if sw else 1.0)
                x = sgn * STEP * (n - 0.25) if s_ == lead else sgn * STEP * (n + 0.25)
                # off the floor at once and down at once: a foot near the floor counts as planted
                lift = LIFT * min(1.0, 4.0 * math.sin(math.pi * ph / (half / 2.0))) if sw else 0.0
                tgt[s_] = (x - toe0[s_][0] + foot0[s_][0], foot0[s_][1] + lift, foot0[s_][2])   # the TOES on the lattice (the analysis measures toe to toe)
            mid = ground[0]; lean = 0.0
        else:
            for s in "LR":
                start = 0.0 if s == lead else half / 2.0      # the trail foot lifts half a step after the lead one
                k = math.floor((t - start) / half); ph = (t - start) - k * half
                n = k + smooth(ph / SWING)                    # steps taken (whole ones + this one's progress)
                lift = LIFT * math.sin(math.pi * ph / SWING) if ph < SWING else 0.0
                tgt[s] = add(foot0[s], (sgn * STEP * n, lift, 0.0))
                air[s] = 0.0 < ph < SWING
            # hips: over the feet, leaning over the planted one, low enough for both legs to reach
            mid = (tgt["L"][0] + tgt["R"][0]) / 2.0
            lean = 0.0                                           # over the planted foot while the other one swings
            for s in "LR":
                start = 0.0 if s == lead else half / 2.0
                ph = (t - start) - math.floor((t - start) / half) * half
                if ph < SWING: lean += SWAY * math.sin(math.pi * ph / SWING) * (-1 if s == "L" else 1)
        bip = (mid - ground[0] + lean, lp["Bip01"][1] - KNEE, lp["Bip01"][2])
        loc_p["Bip01"] = bip
        G = fk(loc_r, loc_p)
        drop = 0.0
        for s in "LR":
            h, a = G[s + "Thigh"][1], tgt[s]
            dx2 = (h[0] - a[0]) ** 2 + (h[2] - a[2]) ** 2
            need = a[1] + math.sqrt(max(0.0, reach[s] ** 2 - dx2))
            drop = min(drop, need - h[1])
        if drop < 0:
            loc_p["Bip01"] = (bip[0], bip[1] + drop, bip[2]); G = fk(loc_r, loc_p)
        # legs: two-bone IK, knee towards 47's forward
        for s in "LR":
            H = G[s + "Thigh"][1]; Ft = tgt[s]
            d = min(math.dist(H, Ft), l1[s] + l2[s] - 0.05)
            u = norm(sub(Ft, H))
            a_ = (l1[s] ** 2 - l2[s] ** 2 + d * d) / (2 * d); hh = math.sqrt(max(0.0, l1[s] ** 2 - a_ * a_))
            pole = norm(sub(fwd, mul(u, dot(fwd, u))))
            K = add(add(H, mul(u, a_)), mul(pole, hh))
            Fp = add(H, mul(u, d))
            Rp = qmat(G["Pelvis"][0])
            # thigh / calf: their rest global rotation turned so the bone points at the knee / foot, hinge kept
            for bone, top, end, child in ((s + "Thigh", H, K, s + "Calf"), (s + "Calf", K, Fp, s + "Foot")):
                R0 = qmat(G0[bone][0]); u0 = norm(qrot(G0[bone][0], lp[child]))
                R1 = mm(mm(frame(norm(sub(end, top)), fwd), tr(frame(u0, fwd))), R0)
                parent_g = qmat(G[PARENT[bone]][0])
                loc_r[bone] = matq(mm(tr(parent_g), R1))
                G = fk(loc_r, loc_p)
            # the foot flat, as standing
            loc_r[s + "Foot"] = qmul(qinv(G[s + "Calf"][0]), footrot[s])
            G = fk(loc_r, loc_p)
        for b in order:
            tracks[b][0].append(loc_r[b]); tracks[b][1].append(loc_p[b])
    # one hemisphere per track (shortest slerp between keys)
    for b in order:
        rs = tracks[b][0]; fixed = [rs[0]]
        for q in rs[1:]: fixed.append(q if dot(q, fixed[-1]) >= 0 else tuple(-x for x in q))
        tracks[b] = (fixed, tracks[b][1])
    return tracks, order, FRAMES


def feet_report(tracks, order):
    """Per frame: (L - R) foot x, both ankle heights above the lowest toe - for checks."""
    out = []
    n = len(tracks["Ground"][0])
    for t in range(n):
        lr = {b: tracks[b][0][t] for b in order}; lp = {b: tracks[b][1][t] for b in order}
        G = {}
        def g(b):
            if b not in G:
                if b == "Ground": G[b] = (lr[b], lp[b])
                else:
                    pr, pp = g(PARENT[b]); G[b] = (qmul(pr, lr[b]), add(pp, qrot(pr, lp[b])))
            return G[b]
        L, R = g("LFoot")[1], g("RFoot")[1]; floor = min(g("LToe")[1][1], g("RToe")[1][1])
        out.append((L[0] - R[0], L[1] - floor, R[1] - floor, g("LToe")[1][1], g("RToe")[1][1]))
    return out
