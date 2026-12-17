"""Probe (owner 021, item c): with [Move] ContractsSneak=1, sneaking diagonally front-right, 47's head looks off to the
right instead of forward. Walks W / W+A / W+D, sneaking and not, in the crouch-ported C1_4 (Contracts' RR_* clips, as the playtest builds), c47turn + c47menu with the
built-in defaults, 30 fps lockstep, muted, and prints per case (averaged over 1 s once the walk has settled):
his heading vs the camera, the head bone's and the pelvis's forward direction in model space (yaw, deg), and
c47turn's own head turn (c47turn_head[1]). --shots: one screenshot per case in tools/test-results/sneak_head/.
--off: [Move] SneakLookAhead=0 (the clips' own head). No other arguments."""
import math, os, shutil, struct, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import headless
from pe_util import Bin

PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
OUT = os.path.join(TOOLS, "test-results", "sneak_head")

def yaw_of(m):
    # pose rows: out_k = p2*m[3+k] + p1*m[6+k] + p0*m[9+k]; the bone's local x axis -> model space = (m[9], m[10], m[11])
    return [math.degrees(math.atan2(m[11 - 3 * j], m[9 - 3 * j])) for j in range(3)]

def ported_level():
    """The crouch-ported private C1_4 (tools/anm_crouch_port.py: Contracts' RR_* walk / sneak / crouch clips, as in
    the playtest builds), cached like test_walk_directions --walkdirs. Returns the game-relative level path."""
    import subprocess
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    def build(p):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_crouch_port.py"), src, p], capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(p): raise RuntimeError("anm_crouch_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
    path, rel = headless.cached_level("C1_HongKong", build, key=("crouch_c14", 1),
        depends=[src, os.path.join(TOOLS, "anm_crouch_port.py")])
    return rel.replace("\\", "/")

def main():
    shots = "--shots" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    d = os.path.join(headless.RUNS, "sneakhead_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Move]\nSneakLookAhead=0\n" if "--off" in sys.argv else "")
    pl = [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]
    g = headless.Game(ported_level(), lock=True, cmds=["god 1", "invisible 1"], plugins=pl)
    try:
        g.advance(2); h = g.hero()
        cb = Bin(pl[0]); cbase = g.p.modules()["c47turn.asi"] - cb.base
        th = lambda: struct.unpack("<4f", g.p.read(cbase + cb.exports["c47turn_head"], 16))
        sk = lambda: struct.unpack("<f", g.p.read(cbase + cb.exports["c47turn_head_sneak"], 4))[0]
        def bones():
            arr = g.p.u32(g.p.u32(h + 0x1f6) + 0x18)
            return {n: struct.unpack("<12f", g.p.read(arr + k * 0x30, 48)) for n, k in (("Pelvis", 2), ("Head", 6), ("B5", 5), ("B4", 4), ("B3", 3))}
        print("clips found (c47turn_clips[7]): %#x" % struct.unpack("<8I", g.p.read(cbase + cb.exports["c47turn_clips"], 32))[7])
        for sneak in (False, True):
            if sneak:
                g.press("sneak"); g.advance(1.0)
                print("state after Space: %#x" % g.p.u32(h + 0x3034))
            for keys in (("forward",), ("forward", "left"), ("forward", "right")):
                y0 = g.hero_yaw()
                for k in keys: g.key_down(k)
                g.advance(1.0)
                acc = []
                for _ in range(30):
                    g.step(1); b = bones()
                    acc.append((g.hero_yaw(), th()[1], sk(), {n: yaw_of(v) for n, v in b.items()}, g.p.u32(h + 0x3034), b))
                if shots: g.shot(os.path.join(OUT, "%s%s_%s.png" % ("off_" if "--off" in sys.argv else "", "sneak" if sneak else "walk", "_".join(keys))))
                for k in keys: g.key_up(k)
                g.advance(1.0)
                av = lambda f: sum(f(a) for a in acc) / len(acc)
                print("%-6s %-16s state %#x  heading moved %+6.1f  our head turn %+5.1f (sneak head fix %+5.1f)" % (
                    "sneak" if sneak else "walk", "+".join(keys), acc[-1][4], acc[-1][0] - y0, av(lambda a: a[1]), av(lambda a: a[2])))
                for n in ("Pelvis", "B3", "B4", "B5", "Head"):
                    if n == "Head": print("        head forward yaw (model space, deg) %+.1f" % av(lambda a: math.degrees(math.atan2(a[5]["Head"][8], a[5]["Head"][6]))))
                    print("        %-6s axes yaw x/y/z %s   | axes %s" % (n, " ".join("%+7.1f" % av(lambda a, j=j: a[3][n][j]) for j in range(3)),
                          "  ".join("(%s)" % ",".join("%+.2f" % av(lambda a, j=j, i=i: a[5][n][9 - 3 * j + i]) for i in range(3)) for j in range(3))))
                # back to the start heading for the next case
    finally:
        g.close()

if __name__ == "__main__":
    main()
