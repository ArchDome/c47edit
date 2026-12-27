"""The coin's flight as c47menu coin.rs computes it (branch coin-shop), for many throws at once, against a level's meshes. No game.

flights(tris, at, aims, fars) -> dict of arrays [aim][far]: heard (x, y, z of the FIRST floor it touches; nan = none), when (s), path
(every step's place up to then), walls (how many it met first). A floor is anything whose normal points up by more than 0.5: a wall's
45 degree foot counts. Differences from the plugin: which meshes its ray (mask 5) meets is not known, here all textured ones do;
characters are not there; the plugin takes the normal from two rays beside the first, here it is the triangle's.
"""
import math
import numpy as np
G, LIFT, WALL, HAND_Y, AHEAD, R, DT = 981.0, math.tan(math.radians(15)), 0.5, 130.0, 30.0, 2.0, 1 / 60
NEAR, FAR, HOLD, QUICK = 500.0, 1200.0, 0.8, 0.15


def far(held):
    """cm thrown for a key held `held` seconds."""
    return NEAR + (FAR - NEAR) * min(1.0, max(0.0, (held - QUICK) / (HOLD - QUICK)))


def flights(tris, at, aims, fars, secs=2.5):
    t = np.asarray(tris, float); a, e1, e2 = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
    n = np.cross(e1, e2); ln = np.linalg.norm(n, axis=1); k = ln > 1e-6; a, e1, e2, n = a[k], e1[k], e2[k], n[k] / ln[k, None]
    A, F = [q.ravel() for q in np.meshgrid(np.radians(aims), fars, indexing="ij")]; m = len(A); d = np.stack([np.sin(A), 0 * A, np.cos(A)], 1)
    run = np.maximum(F - AHEAD, 20); s = run * np.sqrt(G / (2 * (HAND_Y + LIFT * run)))
    @np.errstate(all="ignore")
    def first(p, u, L):
        """(distance to the nearest triangle, its index) along u within L, inf if none."""
        det = u @ np.cross(e2, e1).T; w = p[:, None] - a[None]; q = np.cross(w, e1[None]); c = np.cross(e2[None], w)
        uu = np.einsum("ik,ijk->ij", u, c) / det; vv = np.einsum("ik,ijk->ij", u, q) / det; tt = np.einsum("jk,ijk->ij", e2, q) / det
        tt = np.where((np.abs(det) > 1e-6) & (uu >= -1e-6) & (vv >= -1e-6) & (uu + vv <= 1 + 1e-6) & (tt > 1e-4) & (tt <= L[:, None]), tt, np.inf); i = tt.argmin(1)
        return tt[np.arange(len(p)), i], i
    hand = np.array([at[0], at[1] + HAND_Y, at[2]]); p = np.repeat(hand[None], m, 0); D, i = first(p, d, np.full(m, AHEAD + R))
    p = np.where(np.isfinite(D)[:, None], p + d * np.maximum(np.where(np.isfinite(D), D, 0) - R, 0)[:, None], p + d * AHEAD); v = d * s[:, None]; v[:, 1] = LIFT * s
    heard = np.full((m, 3), np.nan); when = np.full(m, np.nan); hits = np.zeros(m, int); path = [p.copy()]; on = np.ones(m, bool)
    for step in range(int(secs / DT)):
        j = np.where(on)[0]
        if not len(j): break
        v[j, 1] -= G * DT; l = np.linalg.norm(v[j], axis=1); u = v[j] / l[:, None]; go = l * DT; D, i = first(p[j], u, go + R); h = np.isfinite(D)
        p[j[~h]] += u[~h] * go[~h, None]
        for q, dd, ii, uu in zip(j[h], D[h], i[h], u[h]):
            nn = n[ii] if n[ii] @ uu < 0 else -n[ii]; p[q] = p[q] + uu * dd + nn * R
            if nn[1] > 0.5: heard[q] = p[q]; when[q] = (step + 1) * DT; on[q] = False
            else: v[q] = (v[q] - 2 * (v[q] @ nn) * nn) * WALL; hits[q] += 1; on[q] = hits[q] < 40
        path.append(p.copy())
    sh = (len(aims), len(fars)); return {"heard": heard.reshape(*sh, 3), "when": when.reshape(sh), "walls": hits.reshape(sh), "path": np.array(path).reshape(-1, *sh, 3)}
