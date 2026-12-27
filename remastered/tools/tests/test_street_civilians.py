"""In game (lockstep, muted, off-screen): C1_4's street civilians (tools/rr_street_civilians.py, journal
mod/levels/c1_4_street_civilians.json) exist and WALK their routes.

A private copy of this checkout's built C1_4 gets the journal (rr_street_civilians.apply_zip, through the save gate)
and runs headless with god mode. Each of RRStreetCivilian1..4 is found by object name; positions are sampled every
second from 5 to 80 s (early and late: AGENTS, motion checks look again late).
Pass: all four found and alive; each walks early AND late (average pace over 5-40 s and over 40-80 s between 30 and
300 cm/s; a run is ~400+); NO jump (no 1 s step over 400 cm: with the first coarse routes the engine snapped men
10-47 m to their next point when a straight leg was blocked); stays out of the restaurant / garden (z < -500) and
within 5 m of its dense route loop.
--stock: the built C1_4 without the journal -> no civilians -> expected FAIL.   exit 0 = pass
"""
import math, os, shutil, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, rr_street_civilians as R

NAMES = ["RRStreetCivilian%d" % i for i in range(1, 5)]
# module switch for tests/mutate.py: the built C1_4 without the journal (features.ini street_civilians = no, so the
# test install's C1_4 has none of its own; check that before proving if the feature is ever switched on - lesson 21)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]


def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 64)
    except OSError: return "?"


def to_route(p, pts):
    """Distance (cm) from p to the closed polyline through pts (x, z)."""
    best = 1e18
    for a, b in zip(pts, pts[1:] + pts[:1]):
        ax, az, bx, bz = a[0], a[1], b[0], b[1]
        dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz or 1
        t = max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - az) * dz) / L2))
        best = min(best, math.dist(p, (ax + t * dx, az + t * dz)))
    return best


def main():
    stock = STOCK
    path, rel = headless.private_level("C1_HongKong")
    shutil.copyfile(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    ok = False
    try:
        import c47spk
        there = sum(o.name in NAMES for o in c47spk.Level(path).objects)      # a build with street_civilians on: his own four, not eight
        print("in the build already: %d" % there)
        if not stock and not there: print("journal:", R.apply_zip(path, os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH"), headless.GAME))
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, timeout=150)
        try:
            g.advance(5)
            found = {}
            for t in g.characters():
                n = name_of(g, t)
                if n in NAMES: found[n] = t
            print("found: %s" % sorted(found))
            track = {n: [] for n in found}
            for sec in range(5, 81):
                while g.time() < sec: g.advance(min(1.0, sec - g.time() + 0.01))
                for n, t in found.items():
                    p = g.char_pos(t); track[n].append((sec, p[0], p[2]))
            cells = R.street_cells()
            good = len(found) == 4 and g.alive()
            for i, n in enumerate(NAMES):
                if n not in track: print("  %s: missing" % n); good = False; continue
                tr = track[n]; xz = [(x, z) for _, x, z in tr]
                steps = [math.dist(a, b) for a, b in zip(xz, xz[1:])]
                early = sum(steps[:35]) / 35; late = sum(steps[35:]) / max(1, len(steps) - 35)
                jump = max(steps)
                route = [(x, z) for x, y, z in R.dense_route(R.ROUTES[i][3], cells)]
                near = max(to_route(q, route) for q in xz)
                south = all(q[1] < -500 for q in xz)
                dead = g.p.read(found[n] + 0x76e, 1)[0]
                print("  %s: 5 s %s, 80 s %s; pace %.0f / %.0f cm/s; biggest 1 s step %.0f cm; up to %.0f cm off its route; south %s; dead %d" % (
                    n, [round(v) for v in xz[0]], [round(v) for v in xz[-1]], early, late, jump, near, south, dead))
                for k, d in enumerate(steps):                # where each pop happens (level-editor note, next step c)
                    if d > 400 or to_route(xz[k + 1], route) > 500:
                        print("    %d s: %s -> %s (%.0f cm; %.0f cm off the route)" % (
                            tr[k + 1][0], [round(v) for v in xz[k]], [round(v) for v in xz[k + 1]], d, to_route(xz[k + 1], route)))
                good = good and 30 <= early < 300 and 30 <= late < 300 and jump <= 400 and near <= 500 and south and not dead
            ok = good
        finally:
            g.close()
    except Exception as e:
        print("error:", type(e).__name__, str(e)[:200])
    finally:
        for _ in range(30):
            try:
                if os.path.exists(path): os.remove(path)
                break
            except PermissionError: time.sleep(1)
    print("street civilians: %s" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
