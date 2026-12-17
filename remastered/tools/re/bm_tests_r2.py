# Round-2 helpers, exec'd inside bm_repl after bmtests.py (globals: p, bm, bmlib, ke, ms, struct, time, math).
DEAGLE_T = None
def tmpl_named(name):
    for vt in (0x798f54, 0x79930c):
        for t in bm.find_objects(vt):
            if gname(t) == name: return t

def gname(o):
    try:
        a = bm.u32(bm.u32(o + 4) + 0x6c); return p.read(a, 64).split(b'\0')[0].decode('latin1')
    except Exception: return '?'

def held():
    it = bm.u32(bm.hitman() + 0x834); return gname(it) if it else None

def st(g):
    hp = bmlib.wpos(bm, bm.hitman()); gp = bmlib.wpos(bm, g)
    b = p.read(g + 0x9d8, 2) + p.read(g + 0xa3e, 2)
    return "cls %d life %d 9d8 %02x%02x a3e %02x%02x dist %4d ang %3d" % (p.u32(g + 0x900), p.read(g + 0x5e2, 1)[0],
            b[0], b[1], b[2], b[3], round(math.dist(gp, hp)), turned_to_47(g))

def snap(o, n=0x1400): return p.read(o, n)
def diff(a, b, skip=()):
    out = []
    for i in range(0, min(len(a), len(b)), 4):
        if a[i:i + 4] != b[i:i + 4] and i not in skip:
            x, y = struct.unpack_from('<I', a, i)[0], struct.unpack_from('<I', b, i)[0]
            fx, fy = struct.unpack_from('<f', a, i)[0], struct.unpack_from('<f', b, i)[0]
            out.append((i, x, y, fx, fy))
    return out

def fmt(d, lim=60):
    r = []
    for i, x, y, fx, fy in d[:lim]:
        if 1e-6 < abs(fy) < 1e7 or 1e-6 < abs(fx) < 1e7: r.append("%x:%.3g>%.3g" % (i, fx, fy))
        else: r.append("%x:%x>%x" % (i, x, y))
    return " ".join(r)

def aim_away(g):
    hp = bmlib.wpos(bm, bm.hitman()); gp = bmlib.wpos(bm, g)
    tgt = [2 * hp[0] - gp[0], hp[1], 2 * hp[2] - gp[2]]
    return aim_at(ms, bm.hitman(), tgt)

def shot_test(g, d, sil, wait=6.0, tag=''):
    """47 behind guard g at d cm, gun pointed away from him, one shot with the held gun's template silencer = sil."""
    t = tmpl_named(held()); old = p.u32(t + 0x19c); p.write(t + 0x19c, struct.pack('<I', sil))
    behind(g, d); time.sleep(1.0); aim_away(g); behind(g, d); time.sleep(0.8)
    s0 = st(g); q0 = bmlib.wpos(bm, g); a0 = snap(g, 0xc00)
    ms.click(0); rows = []
    t0 = time.time()
    while time.time() - t0 < wait:
        time.sleep(1.0); rows.append("%.0fs %s" % (time.time() - t0, st(g)))
    p.write(t + 0x19c, struct.pack('<I', old))
    moved = round(math.dist(q0, bmlib.wpos(bm, g)))
    print("SHOT %s sil=%d d=%dcm guard %x: before [%s] moved %d cm" % (tag, sil, d, g, s0, moved))
    for r in rows: print("   ", r)
    return moved

def ang_to(g, pt):
    gp = bmlib.wpos(bm, g); fx, fz = fwd(g); tx, tz = pt[0] - gp[0], pt[2] - gp[2]; n = math.hypot(tx, tz) or 1
    return round(math.degrees(math.acos(max(-1, min(1, (fx * tx + fz * tz) / n)))))

def shot_hide(g, d, sil, wait=8.0, tag='', fire=True):
    """Shot behind guard g at d cm (gun aimed away), then 47 is held 30 m up (out of sight) while we watch whether
    the guard turns to / walks toward the shot spot."""
    t = tmpl_named(held()); old = p.u32(t + 0x19c); p.write(t + 0x19c, struct.pack('<I', sil))
    behind(g, d); time.sleep(1.0); aim_away(g); behind(g, d); time.sleep(0.6)
    sp = bmlib.wpos(bm, bm.hitman()); q0 = bmlib.wpos(bm, g); s0 = "ang %d d %d 9d8 %s" % (ang_to(g, sp), round(math.dist(q0, sp)), p.read(g + 0x9d8, 2).hex())
    if fire: ms.click(0)
    time.sleep(0.15); up = [sp[0], sp[1] + 3000, sp[2]]
    rows = []; t0 = time.time(); nxt = 1.0
    while time.time() - t0 < wait:
        bmlib.teleport(bm, bm.hitman(), up); time.sleep(0.1)
        if time.time() - t0 >= nxt:
            q = bmlib.wpos(bm, g); rows.append("%ds ang %d d %d 9d8 %s" % (nxt, ang_to(g, sp), round(math.dist(q, sp)), p.read(g + 0x9d8, 2).hex())); nxt += 1
    p.write(t + 0x19c, struct.pack('<I', old))
    print("%s %s sil=%d d=%dcm guard %x | before %s | %s" % ('SHOT' if fire else 'NOSHOT', tag, sil, d, g, s0, ' | '.join(rows)))
    bmlib.teleport(bm, bm.hitman(), SPAWN)

def steps(g, d, mode, hold=2.0, wait=4.0, tag=''):
    """47 placed d cm behind standing guard g, facing away from him, unarmed; mode: 'still' / 'walk' / 'run' /
    'sneak' (LCtrl) held for `hold` s, no re-teleporting while moving."""
    behind(g, d); time.sleep(0.8); aim_away(g); behind(g, d); time.sleep(0.8)
    hp0 = bmlib.wpos(bm, bm.hitman()); a0 = turned_to_47(g)
    keys = {'still': [], 'walk': ['w'], 'run': ['w', 'lshift'], 'sneak': ['w', 'lctrl']}[mode]
    if keys: ke.send([(k, True) for k in keys])
    time.sleep(hold)
    if keys: ke.send([(k, False) for k in keys])
    hp1 = bmlib.wpos(bm, bm.hitman())
    rows = []
    for i in range(int(wait)):
        time.sleep(1); rows.append("ang %d 9d8 %s" % (turned_to_47(g), p.read(g + 0x9d8, 2).hex()))
    print("STEPS %s %s from %dcm: 47 moved %d cm (ends %d cm from guard) | guard ang before %d | %s" % (tag, mode, d,
          round(math.dist(hp0, hp1)), round(math.dist(hp1, bmlib.wpos(bm, g))), a0, ' | '.join(rows)))
    bmlib.teleport(bm, bm.hitman(), SPAWN); time.sleep(0.5)

def yaw(g):
    fx, fz = fwd(g); return math.degrees(math.atan2(fz, fx))
def steps2(g, d, mode, hold=2.0, wait=4.0, tag=''):
    behind(g, d); time.sleep(0.8); aim_away(g); behind(g, d); time.sleep(0.8)
    hp0 = bmlib.wpos(bm, bm.hitman()); y0 = yaw(g); g0 = bmlib.wpos(bm, g)
    keys = {'still': [], 'walk': ['w'], 'run': ['w', 'lshift'], 'sneak': ['w', 'lctrl']}[mode]
    if keys: ke.send([(k, True) for k in keys])
    time.sleep(hold)
    if keys: ke.send([(k, False) for k in keys])
    hp1 = bmlib.wpos(bm, bm.hitman())
    rows = []
    for i in range(int(wait)):
        time.sleep(1); dy = (yaw(g) - y0 + 180) % 360 - 180
        rows.append("turn %d moved %d 9d8 %s" % (round(dy), round(math.dist(g0, bmlib.wpos(bm, g))), p.read(g + 0x9d8, 1).hex()))
    print("STEPS %s %s from %dcm: 47 moved %d cm to %d cm from guard | %s" % (tag, mode, d,
          round(math.dist(hp0, hp1)), round(math.dist(hp1, g0)), ' | '.join(rows)))
    bmlib.teleport(bm, bm.hitman(), SPAWN); time.sleep(0.5)

def front(g, d):
    gp = bmlib.wpos(bm, g); fx, fz = fwd(g); bmlib.teleport(bm, bm.hitman(), [gp[0] + fx * d, gp[1], gp[2] + fz * d])

def tres_log(g, secs=36, tag='', every=0.25):
    h = bm.hitman(); front(g, 400); time.sleep(0.2)
    rows = []; t0 = time.time(); last = None; shots = [10, 20, 30]
    while time.time() - t0 < secs:
        t = time.time() - t0
        cur = (round(bm.f(g + 0x92c)), p.read(g + 0xad0, 1)[0], p.u32(g + 0x208) & 0xffff, round(bm.f(g + 0xb0c), 1),
               p.read(g + 0x9d8, 1)[0], bm.f(g + 0x8f4) > 0, p.u32(h + 0x12dc), round(bm.f(bm.hud() + 0x18c) / 10))
        if cur != last:
            rows.append('%4.1f d %4d ang %3d alert %d face %x 208 %x b0c %.1f 9d8 %x aim %d ok %d hud %d0' % (
                (t, round(math.dist(bmlib.wpos(bm, g), bmlib.wpos(bm, h))), turned_to_47(g)) + cur)); last = cur
        if shots and t >= shots[0]: bm.shot('r2_tres%s_%ds' % (tag, shots.pop(0)))
        time.sleep(every)
    for r in rows: print(r)

def select(name, key='1', tries=12):
    for k in range(tries):
        if held() == name: return True
        ke.tap(key); time.sleep(0.8)
    return held() == name

def use_on(g, d=70, wait=6.0, tag=''):
    """47 d cm behind guard g facing him, left click (use the held close-combat item)."""
    behind(g, d); time.sleep(0.6); aim_at(ms, bm.hitman(), bmlib.wpos(bm, g)); behind(g, d); time.sleep(0.4)
    a = snap(g); s0 = st(g); ms.click(0); rows = []
    for i in range(int(wait)):
        time.sleep(1); rows.append(st(g))
    b = snap(g)
    print("USE %s %s on %x: before [%s]" % (tag, held(), g, s0)); [print("   ", r) for r in rows]
    return a, b

def walk_dir(t=0.25):
    a = bmlib.wpos(bm, bm.hitman()); ke.send([('w', True)]); time.sleep(t); ke.send([('w', False)]); time.sleep(0.25)
    b = bmlib.wpos(bm, bm.hitman()); return math.atan2(b[2] - a[2], b[0] - a[0]), math.dist(a, b)

def steer_to(g, d=200, tries=8):
    """Turn the camera (mouse) until W walks 47 straight at guard g; 47 re-placed d cm behind g each try."""
    k = None; last = None
    for i in range(tries):
        behind(g, d); time.sleep(0.3)
        hp = bmlib.wpos(bm, bm.hitman()); gp = bmlib.wpos(bm, g)
        want = math.atan2(gp[2] - hp[2], gp[0] - hp[0])
        got, moved = walk_dir()
        err = (want - got + math.pi) % (2 * math.pi) - math.pi
        if abs(err) < 0.08: behind(g, d); return err
        if last is not None and abs(last[0] - err) > 1e-3 and last[1]: k = last[1] / (last[0] - err)
        step = int(max(-500, min(500, err * (k if k else 150))))
        ms.move(step, 0); time.sleep(0.3); last = (err, step)
    behind(g, d); return err

def knock_down(x, state=2):
    """Remote: x->vfunc_0x570(state) (0x63e4f0 for NPCs: 2 = down / body, what death and sedation both call)."""
    k = bm.k32; import ctypes
    from ctypes import wintypes
    k.VirtualAllocEx.restype = ctypes.c_void_p
    k.VirtualAllocEx.argtypes = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_size_t, wintypes.DWORD, wintypes.DWORD]
    mem = k.VirtualAllocEx(p.h, None, 0x100, 0x3000, 0x40)
    p.write(mem, b"\xb9" + struct.pack('<I', x) + b"\x6a" + bytes([state]) + b"\x8b\x01" + b"\xff\x90\x70\x05\x00\x00" + b"\xc3")
    return bmlib.remote_async(bm, mem)

def watch_body(x, y, secs=40, tag='', shots=(2, 10, 25)):
    qx = bmlib.wpos(bm, x); rows = []; t0 = time.time(); last = None; shots = list(shots)
    while time.time() - t0 < secs:
        tt = time.time() - t0; gy = bmlib.wpos(bm, y)
        cur = (round(bm.f(y + 0x92c)), p.read(y + 0x9d8, 2).hex(), p.read(y + 0xa3e, 2).hex(), p.read(x + 0x5e2, 1)[0],
               round(math.dist(gy, qx) / 50))
        if cur != last:
            rows.append('%4.1f Y alert %d 9d8 %s a3e %s | X life %d | Y-body %d cm ang %d' % ((tt,) + cur[:4] + (cur[4] * 50, ang_to(y, qx)))); last = cur
        if shots and tt >= shots[0]: bm.shot('r2_body%s_%ds' % (tag, shots.pop(0)))
        time.sleep(0.25)
    for r in rows: print(r)

def cam_obj():
    return bm.find_objects(0x78db90)[0]
def cam_yaw(c=None):
    c = c or cam_obj(); cx, cz = bm.f(c + 0x20), bm.f(c + 0x28); hp = bmlib.wpos(bm, bm.hitman())
    return math.atan2(hp[2] - cz, hp[0] - cx)
def set_cam_yaw(want, tol=0.03, tries=15):
    c = cam_obj(); k = None
    for i in range(tries):
        y = cam_yaw(c); err = (want - y + math.pi) % (2 * math.pi) - math.pi
        if abs(err) < tol: return err
        step = int(max(-600, min(600, err * (k or 300))))
        if step == 0: step = 1 if err > 0 else -1
        ms.move(step, 0); time.sleep(0.35)
        y2 = cam_yaw(c); dy = (y2 - y + math.pi) % (2 * math.pi) - math.pi
        if abs(dy) > 1e-3: k = abs(step / dy) * (1 if (step > 0) == (dy > 0) else -1)
    return err
def face_target(pt, tap=0.12):
    """Point the camera from behind 47 at pt, then a short W tap so 47 turns to it."""
    hp = bmlib.wpos(bm, bm.hitman()); want = math.atan2(pt[2] - hp[2], pt[0] - hp[0])
    e = set_cam_yaw(want)
    if tap: ke.send([('w', True)]); time.sleep(tap); ke.send([('w', False)]); time.sleep(0.4)
    return e

def face_target(pt, tap=0.12):
    hp = bmlib.wpos(bm, bm.hitman()); want = math.atan2(pt[2] - hp[2], pt[0] - hp[0])
    e = set_cam_yaw(want + math.pi / 2)
    if tap: ke.send([('w', True)]); time.sleep(tap); ke.send([('w', False)]); time.sleep(0.4)
    return e

def sneak_use(g, start=260, stop=95, press=0.3):
    behind(g, start); time.sleep(0.4); face_target(bmlib.wpos(bm, g), tap=0)
    ke.send([('lctrl', True), ('w', True)]); t0 = time.time()
    while time.time() - t0 < 4 and math.dist(bmlib.wpos(bm, g), bmlib.wpos(bm, bm.hitman())) > stop: time.sleep(0.05)
    ke.send([('w', False)]); time.sleep(0.2)
    ms.press(0); time.sleep(press); ms.release(0); ke.send([('lctrl', False)])

def alerts():
    c = {}
    for a in bm.find_objects(0x795334):
        try:
            if p.read(a + 0x5e2, 1)[0] != 1: continue
            v = round(bm.f(a + 0x92c))
        except OSError: continue
        c[v] = c.get(v, 0) + 1
    return c

def pair_test(X, Y, item, secs=110, tag=''):
    e = bm.u32(0x81f820); h = bm.hitman()
    print('start X', st(X), round(bm.f(X + 0x92c)), 'Y', st(Y), round(bm.f(Y + 0x92c)), alerts())
    ms.click(1); time.sleep(0.8); print(select(item, key='1'))
    p.write(0x99b840, b'\x01'); sneak_use(X); time.sleep(1.5); bmlib.teleport(bm, h, [SPAWN[0], SPAWN[1] + 3000, SPAWN[2]])
    pass
    qx = bmlib.wpos(bm, X); t0 = time.time(); last = None; rows = []; shots = [8, 25, 60]
    while time.time() - t0 < secs:
        cur = (p.read(X + 0x5e2, 1)[0], round(bm.f(Y + 0x92c)), round(math.dist(bmlib.wpos(bm, Y), qx) / 100), p.read(Y + 0x9d8, 1)[0])
        if cur != last: rows.append('%5.1f X life %d | Y alert %d dist %dm 9d8 %x' % ((time.time() - t0,) + cur)); last = cur
        if shots and time.time() - t0 > shots[0]: shots.pop(0); rows.append('      alerts %s' % alerts())
        time.sleep(0.3)
    for r in rows[:45]: print(r)
    print('end', alerts(), 'ms', bm.u32(e + 0x48))

def corpse_log(X, secs=60, radius=1500, every=0.25):
    qx = bmlib.wpos(bm, X); NP = [a for a in bm.find_objects(0x795334) if a != X]
    info = {}; rows = []; t0 = time.time(); lastslot = None
    while time.time() - t0 < secs:
        sl = (p.read(X + 0x5e2, 1)[0], p.read(X + 0x68, 1)[0])
        if sl != lastslot: rows.append('%5.1f X life %d slot %d' % ((time.time() - t0,) + sl)); lastslot = sl
        for a in NP:
            try:
                if p.read(a + 0x5e2, 1)[0] != 1: continue
                d = math.dist(qx, bmlib.wpos(bm, a)); al = round(bm.f(a + 0x92c))
            except OSError: continue
            if d < radius:
                k = (round(d / 300), al, p.read(a + 0x9d8, 1)[0])
                if info.get(a) != k: rows.append('%5.1f %x cls %d d %4.1fm alert %d ang %d 9d8 %x' % (time.time() - t0, a, p.u32(a + 0x900), d / 100, al, ang_to(a, qx), k[2])); info[a] = k
        time.sleep(every)
    return rows

def sneak_use2(g, start=260, stop=95, press=0.3, angles=(180, 150, 210, 120, 240, 90, 270)):
    """Like sneak_use, but tries approach directions (deg from the guard's facing; 180 = behind) until 47 stands
    level with the guard and the crouch-walk actually closes the distance."""
    h = bm.hitman()
    for a in angles:
        gp = bmlib.wpos(bm, g); fx, fz = fwd(g); r = math.radians(a)
        dx, dz = fx * math.cos(r) - fz * math.sin(r), fx * math.sin(r) + fz * math.cos(r)
        bmlib.teleport(bm, h, [gp[0] + dx * start, gp[1], gp[2] + dz * start]); time.sleep(0.5)
        if abs(bmlib.wpos(bm, h)[1] - gp[1]) > 60: continue
        face_target(bmlib.wpos(bm, g), tap=0)
        d0 = math.dist(bmlib.wpos(bm, g), bmlib.wpos(bm, h))
        ke.send([('lctrl', True), ('w', True)]); t0 = time.time()
        while time.time() - t0 < 4 and math.dist(bmlib.wpos(bm, g), bmlib.wpos(bm, h)) > stop: time.sleep(0.05)
        ke.send([('w', False)]); time.sleep(0.2)
        d1 = math.dist(bmlib.wpos(bm, g), bmlib.wpos(bm, h))
        if d1 > stop + 40: ke.send([('lctrl', False)]); continue
        ms.press(0); time.sleep(press); ms.release(0); ke.send([('lctrl', False)])
        return a, round(d0), round(d1)
    return None

def place_open(g, d=250, angles=(180, 150, 210, 120, 240, 90, 270, 0, 30, 330)):
    h = bm.hitman()
    for a in angles:
        gp = bmlib.wpos(bm, g); fx, fz = fwd(g); r = math.radians(a)
        dx, dz = fx * math.cos(r) - fz * math.sin(r), fx * math.sin(r) + fz * math.cos(r)
        bmlib.teleport(bm, h, [gp[0] + dx * d, gp[1], gp[2] + dz * d]); time.sleep(0.5)
        if abs(bmlib.wpos(bm, h)[1] - gp[1]) < 60: return a
    return None

def shoot_dead(g, d=250, maxshots=6, sil=4):
    ms.click(1); time.sleep(0.8)
    for k in range(4):
        ke.tap('2'); time.sleep(1.2)
        if held() and held().startswith('Gun_'): break
    t = tmpl_named(held()); old = p.u32(t + 0x19c); p.write(t + 0x19c, struct.pack('<I', sil))
    a = place_open(g, d); n = 0
    for k in range(maxshots):
        gp = bmlib.wpos(bm, g); hp = bmlib.wpos(bm, bm.hitman())
        set_cam_yaw(math.atan2(gp[2] - hp[2], gp[0] - hp[0]) + math.pi / 2); time.sleep(0.2)
        ms.click(0); n += 1; time.sleep(0.8)
        if p.read(g + 0x5e2, 1)[0] != 1: break
    p.write(t + 0x19c, struct.pack('<I', old))
    return held(), a, n, p.read(g + 0x5e2, 1)[0]
