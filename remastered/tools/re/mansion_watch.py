"""C1_4: record what Lee Hong's mansion guards do (positions, facing, script state) without 47 disturbing them.

    python tools/re/mansion_watch.py OUT.json [--secs 60] [--every 0.25] [--zip LEVEL.zip]

47 is god + invisible and stays at his start, so nobody reacts. Lockstep game, hidden desktop. The JSON is a list of
{"t", "g": {guard: [x, y, z, yaw, state]}}; yaw as on the level map (0 = +z, 90 = +x). Read by mansion_sight.py.
"""
import json, math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS)

GUARD = "RedDragonMemberTriadHQ"            # every mansion guard's name starts with this (14 of them)


def opt(name, default=None, cast=str):
    return cast(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def guards(g):
    """{short name: track-link object} of the mansion guards."""
    out = {}
    for t in g.characters():
        try: n = g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 64) or ""
        except OSError: continue
        if n.startswith(GUARD): out[n[len(GUARD):]] = t
        elif n == "TriadLeader": out["LeeHong"] = t              # he attacks 47 on sight too, and walks round the top floor
    return out


def state(g, t):
    try:
        vm = g.p.u32(t + 0xa43)
        return (g.p.cstr(g.p.u32(vm + 0xb9), 96) or "").split(".")[-1] if vm else ""
    except OSError: return ""


def yaw(g, t):
    """Facing on the map (0 = +z, 90 = +x): the character geometry's 3x3 matrix is behind [[tlo+0x44]+4], row 0 points
    backwards (the matrix vfunc 0x190 returns, without a remote call: 14 calls per sample took 1.5 s)."""
    r = struct.unpack("<3f", g.p.read(g.p.u32(g.p.u32(t + 0x44) + 4), 12))
    return math.degrees(math.atan2(-r[0], -r[2]))


class Watch:
    def __init__(self, g): self.g = g; self.gs = guards(g)
    def snap(self):
        out = {}
        for n, t in self.gs.items():
            x, y, z = self.g.char_pos(t)
            out[n] = [round(x, 1), round(y, 1), round(z, 1), round(yaw(self.g, t), 1), state(self.g, t)]
        return {"t": round(self.g.time(), 3), "g": out}


def main():
    import headless
    out = sys.argv[1]; secs = opt("--secs", 60.0, float); every = opt("--every", 0.25, float)
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(opt("--zip") or os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    rec = []
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "invisible 1"], lock=True, timeout=600)
        try:
            g.advance(3.0)                       # the scripts' constructors put everyone on his post first
            w = Watch(g); end = g.time() + secs
            while g.time() < end:
                try: rec.append(w.snap())
                except OSError as e:
                    print("read failed at %.2f s after %d samples, game alive: %s (%s)" % (g.time(), len(rec), g.alive(), e)); raise
                g.advance(every)
        finally: g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    json.dump(rec, open(out, "w"))
    for n in sorted(rec[-1]["g"]):
        ps = [r["g"][n] for r in rec if n in r["g"]]; a = ps[0]; b = ps[-1]
        span = max(abs(p[0] - q[0]) + abs(p[2] - q[2]) for p in ps for q in (a, b))
        print("%-20s start (%5.0f %5.0f %6.0f) yaw %4.0f   moved %5.0f cm   yaws %s   states %s" % (n, *a[:4], span,
              sorted({int(round(p[3] / 15.0) * 15) for p in ps}), sorted({p[4] for p in ps})))


if __name__ == "__main__": main()
