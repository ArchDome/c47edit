"""Mirror one of 47's clips left <-> right (owner 023: "the strafe left animation is already looking pretty good. So
when it comes to strafe right, use that as a baseline").

mirror(tracks, rest) -> tracks: the left and right bones swap (clavicles, arms, hands, fingers, legs, feet, toes), every
bone's pose is reflected across 47's centre plane (model x = his left -> x = 0), and so are the hips' sideways motion
and the root motion (Ground). Works on GLOBAL poses (forward kinematics), so it doesn't depend on how the 3ds Max
Biped set up each bone's local axes: for a bone b and its mirror b', the reflected global rotation S R S (S = diag(-1,
1, 1)) is turned onto b''s own axes by a constant C_b = (S R_b,rest S)^T R_b',rest, taken from a standing pose and
snapped to the nearest exact axis swap (90 deg steps), so a slightly uneven rest pose doesn't creep in. Every joint
lands exactly on the reflection of its mirror joint (bone offsets too: a swapped bone takes the other side's).
tools/anm_crouch_port.py builds RR_Walk_Strafe_Right_Mir from RR_Walk_Strafe_Left (Contracts' Walk_Left, ported)
at install time; c47turn plays it in the walk-right slot ([Move] StrafeRight=1).

python tools/anm_mirror.py <level zip> <clip> [--check]   (prints how the mirror compares; --check: mirror twice = same)
"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from anm_sidestep import PARENT, qmul, qinv, qrot, qmat, matq, mm, tr

S = [[-1, 0, 0], [0, 1, 0], [0, 0, 1]]


def other(b):
    """The mirror bone's name: LThigh <-> RThigh, LClavicle <-> RClavicle, ...; centre bones are their own."""
    if len(b) > 1 and b[0] in "LR" and b[1].isupper():
        return ("R" if b[0] == "L" else "L") + b[1:]
    return b


def fk(rots, poss, order):
    G = {}
    def g(b):
        if b not in G:
            if b == "Ground" or PARENT.get(b) not in rots: G[b] = (rots[b], poss[b])
            else:
                pr, pp = g(PARENT[b]); G[b] = (qmul(pr, rots[b]), tuple(a + c for a, c in zip(pp, qrot(pr, poss[b]))))
        return G[b]
    for b in order: g(b)
    return G


def snap(m):
    """Nearest signed permutation matrix (an exact 90-degree axis swap)."""
    out = [[0, 0, 0] for _ in range(3)]; used = set()
    cells = sorted(((abs(m[i][j]), i, j) for i in range(3) for j in range(3)), reverse=True)
    rows = set()
    for v, i, j in cells:
        if i in rows or j in used: continue
        out[i][j] = 1 if m[i][j] > 0 else -1; rows.add(i); used.add(j)
    return out


def corrections(rest_rots, rest_poss, order):
    """C_b for every bone, from a standing pose (one frame: {bone: quat}, {bone: pos})."""
    G = fk(rest_rots, rest_poss, order)
    C = {}; worst = 0.0
    for b in order:
        o = other(b)
        Rb = qmat(G[b][0]); Ro = qmat(G[o][0])
        c = mm(tr(mm(mm(S, Rb), S)), Ro)
        sc = snap(c)
        worst = max(worst, max(abs(c[i][j] - sc[i][j]) for i in range(3) for j in range(3)))
        C[b] = sc
    return C, worst


def mirror(tracks, order, rest):
    """tracks: {bone: (rots, poss)} local. rest: ({bone: quat}, {bone: pos}) a standing frame. -> mirrored tracks."""
    C, _ = corrections(rest[0], rest[1], order)
    nfr = len(tracks[order[0]][0])
    out = {b: ([], []) for b in order}
    for f in range(nfr):
        G = fk({b: tracks[b][0][f] for b in order}, {b: tracks[b][1][f] for b in order}, order)
        NG = {}
        for b in order:
            o = other(b)                                     # b's new pose = o's old pose, reflected
            R = mm(mm(mm(S, qmat(G[o][0])), S), C[o])
            p = G[o][1]
            NG[b] = (matq(R), (-p[0], p[1], p[2]))
        for b in order:
            q, p = NG[b]
            par = PARENT.get(b)
            if b == "Ground" or par not in NG:
                lq, lp = q, p
            else:
                pq, pp = NG[par]; iq = qinv(pq)
                lq = qmul(iq, q)
                lp = qrot(iq, tuple(a - c for a, c in zip(p, pp)))   # (a swapped bone gets the other side's length)
            out[b][0].append(lq); out[b][1].append(lp)
    for b in order:                                          # one hemisphere per track (shortest slerp)
        rs = out[b][0]; fixed = [rs[0]]
        for q in rs[1:]: fixed.append(q if sum(x * y for x, y in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
        out[b] = (fixed, out[b][1])
    return out


def shift(tracks, k):
    """The looping clip started k frames later (last frame = first + root motion, so the period is nfr - 1). A mirrored
    walk starts on the other foot: the engine's step analysis then lists its steps the other way round (strafe left
    79.1 / 71.2 cm, mirrored 71.3 / 79.1) and its walk logic moved 47 at ~0.9 of the clip's pace - the feet slid
    (test_walk_feet --ported strafe_r 95 % 1.39 cm a frame). Shifted half a cycle it starts like the source.
    A bone whose position drifts over the cycle (Ground's root motion) keeps the drift across the wrap."""
    out = {}
    for b, (rots, poss) in tracks.items():
        P = len(rots) - 1; k %= P
        drift = tuple(a - c for a, c in zip(poss[P], poss[0]))
        # only along an axis it drifts on (the travel): starts where the source started; the rest is periodic as it is
        base = tuple(a - c if abs(d) > 1.0 else 0.0 for a, c, d in zip(poss[k], poss[0], drift))
        nr, np_ = [], []
        for i in range(P + 1):
            j = i + k; w = j >= P; j = j - P if w else j
            nr.append(rots[j])
            np_.append(tuple(a + (d if w else 0.0) - s for a, d, s in zip(poss[j], drift, base)))
        fixed = [nr[0]]                                      # one hemisphere per track
        for q in nr[1:]: fixed.append(q if sum(x * y for x, y in zip(q, fixed[-1])) >= 0 else tuple(-x for x in q))
        out[b] = (fixed, np_)
    return out


def best_shift(src, mir, order, feet=("LFoot", "RFoot")):
    """The k for shift(mir, k) whose feet rise and fall as the source's do (same foot down at the same frame): the
    least squared difference of the feet's heights over the cycle."""
    def heights(t):
        n = len(t[order[0]][0]) - 1
        hs = []
        for f in range(n):
            G = fk({b: t[b][0][f] for b in order}, {b: t[b][1][f] for b in order}, order)
            hs.append([G[x][1][1] for x in feet])
        return hs
    a, m = heights(src), heights(mir); n = len(a)
    return min(range(n), key=lambda k: sum((a[i][j] - m[(i + k) % n][j]) ** 2 for i in range(n) for j in range(len(feet))))


def main():
    import zipfile
    import anm_decode as A
    import bvh_anm as BA
    if len(sys.argv) < 3: sys.exit(__doc__)
    zin, fm, rm, src = BA.load_pack(sys.argv[1], BA.E.TEST_GAME)
    anm = A.Anm(src)
    si, m = anm.find(sys.argv[2], 0); _, bones, tr0 = BA.clip_tracks(anm, si, m)
    order = [anm.name_at(b[0]) for b in bones]
    si, m = anm.find("Stand_Relaxed", 0); _, _, st = BA.clip_tracks(anm, si, m)
    rest = ({b: st[b][0][0] for b in order}, {b: st[b][1][0] for b in order})
    C, worst = corrections(rest[0], rest[1], order)
    print("axis corrections: largest snap %.3f (0 = the standing pose is exactly symmetric)" % worst)
    mt = mirror(tr0, order, rest)
    print("root motion %s -> %s" % (tuple(round(v, 1) for v in tr0["Ground"][1][-1]), tuple(round(v, 1) for v in mt["Ground"][1][-1])))
    if "--check" in sys.argv:
        back = mirror(mt, order, rest)
        dr = max(BA.qang(x, y) for b in order for x, y in zip(tr0[b][0], back[b][0]))
        dp = max(max(abs(u - v) for u, v in zip(x, y)) for b in order for x, y in zip(tr0[b][1], back[b][1]))
        print("mirrored twice vs original: %.4f deg, %.4f cm" % (dr, dp))


if __name__ == "__main__":
    main()
