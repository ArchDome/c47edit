"""Automated headless test: 47 walks with Hitman: Contracts' Walk_Forward (tools/anm_walk_port.py, prototype, switch
features.ini contracts_walk = no by default).

Needs the owner's own Hitman: Contracts install (as test_crouch): the clip is converted from it into a private copy
of the test install's C1_2 - without it the test SKIPs (exit 0, says so). Lockstep, C1_2, no plugin needed:
  1. 47's walk slot (hero +0x1cd1, filled by the engine's own "Walk_Forward*" lookup in 0x0fdddc60) holds the
     converted record: name "Walk_Forward", source frame range starting at 0 (the stock record starts at 28) - and the
     stock clip is still there as "C47_Walk_Forward"
  2. walking forward 2 s covers 200-400 cm (sanity band; identical root motion to the stock clip, -149.4 cm a cycle)
     and his ground speed (distance / GAME time, so the screenshot hitches don't count) is Contracts' in-game walk
     within +-SPEED_TOL: WALK_CMS = 155 cm/s (tools/test-results/cards/movement/contracts/contracts.json "walk" 154.6;
     tasks/notes/movement-pace.md). Measured on main 2026-12-21: see the note in tasks/notes (spread of 3 runs)
  3. a frame sequence while walking: tasks/notes/re-contracts-shots/walk_<port|stock>_NN.png (every 2nd frame,
     ~1.3 walk cycles) - look at the legs / feet.
`--stock`: the unconverted level (expected FAIL: the walk slot holds the stock record). exit 0 = pass"""
import os, struct, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless
import numpy as np
from anm_crouch_port import CONTRACTS
SHOTS = os.path.join(C47, "tasks", "notes", "re-contracts-shots")
# STOCK: the unconverted level (feature off); WALK_CMS 120: Contracts' walk made 23 % slower - proves the speed rule
# itself (lesson 4: paired with the feature-off above)
MUTATE = [("const", "STOCK", True), ("const", "WALK_CMS", 120.0)]
WALK_CMS = 155.0    # Contracts' in-game walk forward, cm/s (movement card: 154.6)
SPEED_TOL = 0.10    # +-10 % (movement plan step 5)
STOCK = "--stock" in sys.argv   # the unconverted level; tests/mutate.py sets it as a const sabotage (expected FAIL)
STOCK_DIST = None   # filled from a --stock run's print (informational)

def build(path):
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_walk_port.py"), src, path], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(path): raise RuntimeError("anm_walk_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])

LEGS = (("L", 21, 22, 23, 24), ("R", 25, 26, 27, 28))   # thigh, calf, foot, toe (bone indices, Pack.ANM order; pelvis 2)

def legs(rows, tag):
    """Side-view stick figures of both legs (model z right, y up) for 12 frames -> walk_<tag>_legs.png, plus the
    planted-toe world slide (scoring as test_walk_feet: toe within 2 cm of its lowest point) and the max knee bend."""
    import math
    from PIL import Image, ImageDraw
    W, Hh, S = 160, 220, 1.5
    sheet = Image.new("RGB", (W * 6, Hh * 2), (250, 250, 250)); d = ImageDraw.Draw(sheet)
    for k, i in enumerate(range(0, 60, 5)):
        pose = rows[i][0]; ox, oy = (k % 6) * W + W // 2, (k // 6) * Hh + Hh - 15
        d.line((ox - 70, oy, ox + 70, oy), fill=(160, 160, 160))
        for side, *bones in LEGS:
            pts = [(ox + pose[12 * b + 2] * S * 0.8, oy - (pose[12 * b + 1] + 118) * S) for b in [2] + bones]   # model origin = hips (toe y ~ -114)
            d.line(pts, fill=(200, 40, 40) if side == "R" else (40, 40, 200), width=3)
        d.text((ox - 70, (k // 6) * Hh + 4), "%s f%d" % (tag, i), fill=(0, 0, 0))
    sheet.save(os.path.join(SHOTS, "walk_%s_legs.png" % tag))
    steps = []; bend = {}
    for side, th, ca, fo, to in LEGS:
        ys = [r[0][12 * to + 1] for r in rows]; lo = min(ys)
        def wpos(r):
            p, m, geo = r; f = p[12 * to:12 * to + 3]
            return (geo[0] + f[2] * m[0] + f[0] * m[6], geo[2] + f[2] * m[2] + f[0] * m[8])
        for i in range(1, len(rows)):
            if ys[i] < lo + 2 and ys[i - 1] < lo + 2:
                a, b = wpos(rows[i - 1]), wpos(rows[i]); steps.append(math.hypot(b[0] - a[0], b[1] - a[1]))
        mx = 0
        for r in rows:
            p = r[0]; P_ = lambda b: p[12 * b:12 * b + 3]
            u = [P_(th)[j] - P_(ca)[j] for j in range(3)]; v = [P_(fo)[j] - P_(ca)[j] for j in range(3)]
            c = sum(x * y for x, y in zip(u, v)) / (math.sqrt(sum(x * x for x in u)) * math.sqrt(sum(x * x for x in v)) + 1e-9)
            mx = max(mx, 180 - math.degrees(math.acos(max(-1, min(1, c)))))
        bend[side] = mx
    steps.sort()
    return (steps[len(steps) // 2] if steps else -1, steps[int(len(steps) * 0.95)] if steps else -1, len(steps), bend["L"], bend["R"])

def main():
    stock = STOCK
    if not os.path.exists(CONTRACTS):
        print("SKIP: no Hitman: Contracts install to convert the walk from (%s)" % CONTRACTS); sys.exit(0)
    if stock:
        import shutil
        path, rel = headless.private_level("C1_HongKong")
        shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), path)
    else:
        path, rel = headless.cached_level("C1_HongKong", build, key=("contracts_walk", 1),
            depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_walk_port.py"),
                     os.path.join(TOOLS, "anm_crouch_port.py")])
    os.makedirs(SHOTS, exist_ok=True); tag = "stock" if stock else "port"
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[])
    try:
        g.advance(2); g.press("esc"); g.advance(1); h = g.hero()
        slot = g.p.u32(h + 0x1cd1)
        name = g.p.cstr(slot, 40); first = g.p.u32(slot + 0x60); last = g.p.u32(slot + 0x64)
        look = lambda nm: g.remote.call(g.p.u32(g.p.u32(h) + 0x690), (g.remote.alloc(nm.encode() + b"\0"),), this=h)
        old = look("C47_Walk_Forward")
        # one pass from a standing start (further on, 47 walks into a ledge in C1_2 and climbs): 15 frames to get
        # going, then 60 frames (2 s, ~1.7 walk cycles) with 47's pose every frame and a screenshot every 3rd.
        # Pose = what the over-the-shoulder camera hides (the legs), as test_walk_feet (fp-walk): skin = [hero+0x1f6],
        # pose = [skin+0x18], 12 floats a bone (model-space translation + 3x3), Pack.ANM bone order
        g.key_down("forward"); g.step(15)
        p0 = np.array(g.hero_pos()); t0 = g.time(); rows = []
        for i in range(60):
            g.step(1)
            skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
            pose = struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36)); geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12))
            rows.append((pose, m, geo))
            if i % 3 == 0: g.shot(os.path.join(SHOTS, "walk_%s_%02d.png" % (tag, i // 3)))
        dist = float(np.linalg.norm((np.array(g.hero_pos()) - p0)[[0, 2]])); secs = g.time() - t0
        g.key_up("forward")
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
    slide = legs(rows, tag)
    print("walk slot +0x1cd1: %r frames %d-%d; C47_Walk_Forward lookup %#x; walked %.0f cm in 2 s" % (name, first, last, old, dist))
    print("planted toe slide (world cm per frame at 30 fps, stance frames): median %.2f, p95 %.2f, n %d; knee bend max L %.0f / R %.0f deg"
          % slide)
    speed = dist / secs if secs > 0 else 0.0; err = speed / WALK_CMS - 1
    fast = abs(err) <= SPEED_TOL
    print("speed %.1f cm/s over %.2f s of game time; Contracts' walk %.0f cm/s: %+.1f %% (limit +-%.0f %%) %s"
          % (speed, secs, WALK_CMS, 100 * err, 100 * SPEED_TOL, "ok" if fast else "WRONG"))
    ok = name == "Walk_Forward" and first == 0 and last == 29 and old != 0 and 200 < dist < 400 and fast
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
