# exec'd inside bm_repl (globals: p, bm, bmlib, ke, struct, time). Local test helpers, not game data.
import math

def guards_near(maxn=6):
    hp = bmlib.wpos(bm, bm.hitman()); rows = []
    for a in bm.find_objects(0x795334):
        try: q = bmlib.wpos(bm, a)
        except OSError: continue
        if p.u32(a + 0x900) in (1, 3, 5, 6): rows.append((math.dist(q, hp), a))
    return [a for d, a in sorted(rows)[:maxn]]

def sees(g): return bool(p.read(g + 0xa3e, 1)[0] & 0x10)

def flags(g): return "9d8 %#04x 9d9 %#04x a3e %#04x a3f %#04x" % tuple(p.read(g + o, 1)[0] for o in (0x9d8, 0x9d9, 0xa3e, 0xa3f))

def place(g, axis, d):
    gp = bmlib.wpos(bm, g); f = bmlib.facing(bm, g)
    if axis[0] == 'r': v = f[int(axis[1])]
    else: v = [-x for x in f[int(axis[1])]]
    bmlib.teleport(bm, bm.hitman(), [gp[0] + v[0] * d, gp[1], gp[2] + v[2] * d])

def find_forward(g, d=250):
    best = None
    for axis in ('r0', 'n0', 'r2', 'n2'):
        place(g, 'n2' if axis == 'r2' and False else axis, 1500); time.sleep(1.2)      # out of sight first
        place(g, axis, d); time.sleep(1.5)
        if sees(g): best = axis; break
    return best

def hold_at(g, axis, d, secs, tag, every=0.5, extra=None):
    out = []
    t0 = time.time()
    while time.time() - t0 < secs:
        place(g, axis, d); time.sleep(every)
        recs = [(r[0], round(r[1], 3), r[4]) for r in bmlib.cloth_records(bm)]
        out.append("%s t=%4.1f d=%d sees=%d %s recs=%s HUD %.1f/%.1f%s" % (tag, time.time() - t0, d, sees(g), flags(g), recs,
                   bm.f(bm.hud() + 0x188), bm.f(bm.hud() + 0x18c), (" " + extra()) if extra else ""))
    return out

SPAWN = [-1109.0, -160.0, 2488.0]          # 47's M01 start (open courtyard, guard by the door ahead)
def place(g, axis, d):                     # override: along the line guard -> SPAWN (clear line of sight)
    gp = bmlib.wpos(bm, g); v = [SPAWN[0] - gp[0], 0.0, SPAWN[2] - gp[2]]; n = math.hypot(v[0], v[2]) or 1.0
    bmlib.teleport(bm, bm.hitman(), [gp[0] + v[0] / n * d, SPAWN[1], gp[2] + v[2] / n * d])

def place_dir(g, ang, d):
    gp = bmlib.wpos(bm, g); hy = bmlib.wpos(bm, bm.hitman())[1]
    bmlib.teleport(bm, bm.hitman(), [gp[0] + math.cos(ang) * d, gp[1], gp[2] + math.sin(ang) * d])

def find_side(g, d=150):
    for k in range(8):
        a = k * math.pi / 4
        place_dir(g, a, 2500); time.sleep(0.8)
        place_dir(g, a, d); time.sleep(1.5)
        if sees(g): return a
    return None

def rec_of(g):
    # record whose actor ref resolves to g: refs are engine handles; match by the record that appears/changes
    return [(r[0], round(r[1], 3), r[2] != 0, r[4]) for r in bmlib.cloth_records(bm)]

def drain(g, ang, d, secs, tag, run=False):
    out = []; t0 = time.time()
    if run: ke.send([('lshift', True), ('w', True)])
    while time.time() - t0 < secs:
        place_dir(g, ang, d); time.sleep(1.0)
        out.append("%s t=%4.1f sees=%d recs=%s HUD %.1f/%.1f" % (tag, time.time() - t0, sees(g), rec_of(g), bm.f(bm.hud() + 0x188), bm.f(bm.hud() + 0x18c)))
    if run: ke.send([('lshift', False), ('w', False)])
    return out

def node_of(obj):
    g = bm.u32(obj + 4)
    while g:
        if any(abs(v) > 1e-3 for v in struct.unpack("<3f", p.read(g + 0x24, 12))): return g
        g = bm.u32(g + 0x50)

def face(obj, target):
    """Turn a character to face target (x, z): his forward is -row0 of the positioned node."""
    me = bmlib.wpos(bm, obj); fx, fz = target[0] - me[0], target[2] - me[2]; n = math.hypot(fx, fz) or 1.0
    fx, fz = fx / n, fz / n; a, b = -fx, -fz
    p.write(node_of(obj), struct.pack("<9f", a, 0, b, 0, 1, 0, b, 0, -a))

def yaw_err(obj, target):
    f = bmlib.facing(bm, obj)[0]; fx, fz = -f[0], -f[2]
    me = bmlib.wpos(bm, obj); tx, tz = target[0] - me[0], target[2] - me[2]
    return math.atan2(fx * tz - fz * tx, fx * tx + fz * tz)     # signed angle facing -> target

def aim_at(ms, obj, target, tries=12):
    k = 100.0; last = None
    for i in range(tries):
        e = yaw_err(obj, target)
        if abs(e) < 0.02: return e
        if last is not None and abs(e - last) > 1e-4: k = abs(step / (last - e)) if abs(step) > 0 else k
        step = int(max(-400, min(400, e * k))); ms.move(step, 0); time.sleep(0.25); last = e
    return yaw_err(obj, target)

def fwd(obj):
    f = bmlib.facing(bm, obj)[0]; return (-f[0], -f[2])

def behind(g, d):
    gp = bmlib.wpos(bm, g); fx, fz = fwd(g)
    bmlib.teleport(bm, bm.hitman(), [gp[0] - fx * d, gp[1], gp[2] - fz * d])

def turned_to_47(g):
    gp = bmlib.wpos(bm, g); hp = bmlib.wpos(bm, bm.hitman()); fx, fz = fwd(g)
    tx, tz = hp[0] - gp[0], hp[2] - gp[2]; n = math.hypot(tx, tz) or 1
    return round(math.degrees(math.acos(max(-1, min(1, (fx * tx + fz * tz) / n)))))   # 180 = back to 47, 0 = facing him
