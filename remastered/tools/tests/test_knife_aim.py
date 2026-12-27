"""Test: the knife stab as a modern melee (owner 12-23; c47menu knife_aim.rs, c47turn camera.rs menu_stab,
tools/anm_crouch_port.py OWN_UPPER RR_Stab_UB; tasks/notes/knife-aim.md).
C1_2, muted lockstep 30 fps, god + invisible, giveall, quick key 1 until the knife is in hand. c47turn.ini HeadFollowAngle=80 /
HeadNeckLimit=90 (only so a standing 47 keeps facing one way while the camera looks 75 deg off: the state the aim is about).
Standing guards (the nearest, not patrols / the limo), one per case:
  A walk:  W held and a stab started: 47 walks >= WALK_CM during the first 0.7 s of the stab, and the stab played on the upper
           body (c47menu_knife_aim[3] +1).
  B aim:   47 60 cm from the guard but turned 75 deg away from him; the camera on the guard. Stab: the guard is hit.
  B2 turn: 47 and the camera both 75 deg away from the guard; stab, then the camera turned onto him (3 frames): hit.
  C off:   47 faces the guard from 60 cm, the camera 75 deg off him. Stab: the guard is NOT hit.
  D load:  the state a load / restart mid-stab leaves (start / end in the new clock's future, [0] = 1, KA_HERO = 47): HeadFollow
           still turns 47 after the camera, and the next stab plays (not refused).
"Hit" = the guard died, or the knife's damage stub ran (c47menu_knife_hits). (The engine's blade test returns 1 when it hit
OR when the swing is over, so c47menu_knife_aim[5] is printed only.)
MUTATE: WalkStab=0 (A red: the stock full-body stab locks him), AimStab=0 (B, B2 red and C red: the stab goes where 47 faces).
exit 0 = pass
"""
import math, os, shutil, struct, sys, time, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
from pe_util import Bin

RUN_ALONE = False
PL = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
headless.Game.KEYS.setdefault("one", (0x31, 0x02))
MUTATE = [("ini", "c47menu", "Knife", "WalkStab", "0"), ("ini", "c47menu", "Knife", "AimStab", "0")]
WALK_CM = 50.0
OFF_DEG = 75.0
DIST_CM = 60.0          # melee distance (inside the blade sweep 30..90 cm; the upper-body hand alone missed at 50-60 cm in runs 8-9)
FPS = 30

def wrap(a): return (a + 180) % 360 - 180
def f32(u): return struct.unpack("<f", struct.pack("<I", u))[0]

def plugins():
    d = os.path.join(headless.RUNS, "knifeaim_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    open(os.path.join(d, "c47turn.ini"), "w").write("[Camera]\nHeadFollowAngle=80\nHeadNeckLimit=90\n")
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def main():
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, deterministic=1.0 / FPS, cmds=["god 1", "invisible 1", "giveall"],
                      plugins=plugins())
    u32w = headless.u32
    res = {}; ok = False
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        r = headless.wintypes.RECT(); u32w.GetClientRect(g.hwnd, headless.ctypes.byref(r))
        cx, cy = r.right // 2, r.bottom // 2
        h = g.hero()
        mb = Bin(g.plugins[1]); mbase = g.p.modules()["c47menu.asi"] - mb.base
        tb = Bin(g.plugins[0]); tbase = g.p.modules()["c47turn.asi"] - tb.base
        ka = lambda: struct.unpack("<30I", g.p.read(mbase + mb.exports["c47menu_knife_aim"], 120))
        kh = lambda: g.p.u32(mbase + mb.exports["c47menu_knife_hits"])
        cam_h = lambda: f32(struct.unpack("<12I", g.p.read(tbase + tb.exports["c47turn_cam"], 48))[7])
        def body_h():
            m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36)); return math.degrees(math.atan2(m[2], m[0]))
        def heading_of(f): return math.degrees(math.atan2(-f[2], -f[0]))      # facing (x, z) -> his heading terms
        def place(pos, f):                         # 47 at pos facing f (his matrix row 0 = -forward)
            a, b = f[0], f[2]; m = [-a, 0, -b, 0, 1, 0, -b, 0, a]
            bm = g.remote.alloc(struct.pack("<9f", *m) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
            g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (bm, bp), this=h)
        def rot(f, deg):
            c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
            return np.array([f[0] * c - f[2] * s, 0.0, f[0] * s + f[2] * c])
        def activate():
            u32w.PostMessageW(g.hwnd, 0x001C, 1, 0); u32w.PostMessageW(g.hwnd, 0x0006, 1, 0)
        def click():
            activate(); u32w.PostMessageW(g.hwnd, 0x0201, 1, (cy << 16) | cx); g.step(2)
            u32w.PostMessageW(g.hwnd, 0x0202, 0, (cy << 16) | cx)
        def camera_to(target, frames=12, per=900):  # mouse until the camera heading is within 3 deg of target
            for _ in range(frames):
                gap = wrap(target - cam_h())
                if abs(gap) < 3: return True
                px = int(max(-per, min(per, -gap / 0.03125)))    # mouse +x lowers the heading (c47turn orbit_frame)
                u32w.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | ((cx + px) & 0xffff)); g.step(1)
                u32w.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xffff) << 16) | (cx & 0xffff)); g.step(1)
            return abs(wrap(target - cam_h())) < 3
        # the knife
        from test_quick_items import held
        hn = None
        for _ in range(6):
            try: hn = held(g)[0]
            except Exception: hn = None
            if hn and "Knife" in hn: break
            g.press("one"); end = time.time() + 1.2
            while time.time() < end: g.step(1); time.sleep(0.01)
            g.advance(1.0)
        print("in hand:", hn, "| knife_aim flags %d" % ka()[7])
        hp0 = np.array(g.hero_pos())
        nm = lambda t: g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 40)
        chars = sorted([t for t in g.characters() if g.p.read(t + 0x76e, 1)[0] == 0 and "patrol" not in nm(t).lower()
                        and "limo" not in nm(t).lower()], key=lambda t: np.linalg.norm(np.array(g.char_pos(t)) - hp0))[:4]
        dead = lambda t: g.p.read(t + 0x76e, 1)[0] != 0
        def settle():
            for _ in range(40):
                if not (g.p.u32(h + 0x3034) & 0x8000000) and ka()[0] == 0: break
                g.advance(0.25)
            g.advance(0.5)

        # A: walk during the stab, in open ground away from the guards (his own start spot, facing his start way)
        settle(); camera_to(body_h()); g.advance(0.5)
        q0 = np.array(g.hero_pos()); activate(); g.key_down("forward"); g.advance(0.7); g.key_up("forward")
        ctl = float(np.linalg.norm((np.array(g.hero_pos()) - q0)[[0, 2]])); g.advance(1.0)
        print("A control: W alone 0.7 s: %.0f cm" % ctl)
        k0 = ka(); p0 = np.array(g.hero_pos())
        click(); g.key_down("forward")                       # (click() re-activates the window: the game drops held keys then)
        def clips():
            k = ka(); cn = lambda a: g.p.cstr(a, 32) if a else "-"
            return "stab calls %d, plays %d, last clip %s (stab handle %s) frames %d-%d; aimed hits %d (last %.0f cm ahead), nobody on the aim line %d, wall refused %d; looked at %d, closest to the line %.0f cm away (%.0f along, %.0f off the line, %+.0f up)" % (
                k[10], k[11], cn(k[12]), cn(k[13]), k[14], k[15], k[17], f32(k[16]), k[18], k[19], k[21], f32(k[22]), f32(k[23]), f32(k[24]), f32(k[25]))
        print("  after the click: busy %d | %s" % ((g.p.u32(h + 0x3034) >> 27) & 1, clips()))
        for i in range(21):
            g.step(1)
            if i % 3 == 0 or "--trace" in sys.argv:
                pp = np.array(g.hero_pos())
                print("  f%02d st %08x lock8a6 %d ctl8a1 %d moved %.0f cm" % (i, g.p.u32(h + 0x3034), g.p.u32(h + 0x8a6),
                      g.p.read(h + 0x8a1, 1)[0], float(np.linalg.norm((pp - p0)[[0, 2]]))))
        p1 = np.array(g.hero_pos()); g.key_up("forward")
        d = float(np.linalg.norm((p1 - p0)[[0, 2]])); k1 = ka()
        res["A"] = (d, k1[3] - k0[3])
        print("A walk: 47 walked %.0f cm in the first 0.7 s of the stab; upper-body stabs +%d" % res["A"])
        settle()

        def case(name, guard, body_off, cam_off, turn_after=None, d0=(1.0, 0.0, 0.0)):
            gp = np.array(g.char_pos(guard)); d0 = np.array(d0)
            to_guard = -d0                                         # 47 at guard + d0 * 70 faces the guard along -d0
            place(gp + d0 * DIST_CM, rot(to_guard, body_off)); g.step(3)
            ok_cam = camera_to(heading_of(rot(to_guard, cam_off)), frames=20)
            moved = float(np.linalg.norm((np.array(g.char_pos(guard)) - gp)[[0, 2]]))
            gp = np.array(g.char_pos(guard))                       # a guard may have stepped meanwhile: stand off him again
            place(gp + d0 * DIST_CM, rot(to_guard, body_off)); g.step(2)
            before = (body_h(), cam_h(), heading_of(to_guard))
            k0, h0 = ka(), kh()
            click()
            if turn_after is not None: camera_to(heading_of(rot(to_guard, turn_after)), frames=3, per=1400)
            g.advance(1.5)
            k1 = ka()
            hit = dead(guard) or kh() > h0
            ka_ = ka(); gq = np.array(g.char_pos(guard))
            print("  aim check: aim (%.2f, %.2f) = heading %.0f, 47 at (%.0f, %.0f); guard at (%.0f, %.0f) = heading %.0f; "
                  "c47turn jumps followed %d" % (f32(ka_[26]), f32(ka_[27]), heading_of([f32(ka_[26]), 0, f32(ka_[27])]), f32(ka_[28]), f32(ka_[29]),
                     gq[0], gq[2], heading_of([gq[0] - f32(ka_[28]), 0, gq[2] - f32(ka_[29])]),
                     struct.unpack("<12I", g.p.read(tbase + tb.exports["c47turn_cam"], 48))[11]))
            print("  guard moved %.0f cm while the camera turned; now %.0f cm from 47; heights: 47 %.0f, guard %.0f" % (
                moved, float(np.linalg.norm((np.array(g.char_pos(guard)) - np.array(g.hero_pos()))[[0, 2]])),
                g.hero_pos()[1], g.char_pos(guard)[1]))
            print("%s: %s | body %+.0f, camera %+.0f, guard at %+.0f deg (camera set: %s) | turned at the start %+.1f deg | "
                  "dead %s, knife damage +%d, blade test done +%d, upper-body stabs +%d -> hit %s"
                  % (name, nm(guard), before[0], before[1], before[2], ok_cam, f32(k1[8]), dead(guard), kh() - h0,
                     k1[5] - k0[5], k1[3] - k0[3], hit))
            print("  " + clips())
            settle()
            return hit, ok_cam
        res["B"] = case("B aim", chars[1], OFF_DEG, 0.0, d0=(0.0, 0.0, 1.0))   # from +z: from +x 47 stood oddly (hand +51 cm up)
        res["B2"] = case("B2 turn", chars[2], OFF_DEG, OFF_DEG, turn_after=0.0)
        res["C"] = case("C off", chars[3], 0.0, OFF_DEG)

        # D: a load / restart mid-stab (review 12-23). Game time restarts then, so a stab cut off by it leaves [0] = 1,
        # KA_HERO = 47 (a new hero may sit at the same address) and start / end in the future of the new clock. Made
        # here by hand after a finished stab: start = its start + 48 s, end = + 51.2 s (F9 at t = 48 s). Then
        # (1) c47turn must still turn 47 after the camera (HeadFollow, off only while a stab plays) and
        # (2) the next stab must play, not be refused as "the last stab still plays".
        hc = cam_h(); fc = np.array([-math.cos(math.radians(hc)), 0.0, -math.sin(math.radians(hc))])
        place(hp0, fc); g.step(3)
        t0 = f32(ka()[20]); a0 = mbase + mb.exports["c47menu_knife_aim"]
        g.p.write(a0 + 20 * 4, struct.pack("<f", t0 + 48.0)); g.p.write(a0 + 1 * 4, struct.pack("<f", t0 + 51.2))
        g.p.write(a0, struct.pack("<I", 1))
        g.remote.call(mbase + mb.exports["c47menu_knife_hero"], (h,))
        b0 = body_h(); camera_to(wrap(b0 + 120.0), frames=20); g.advance(1.5)
        turned = abs(wrap(body_h() - b0))
        k2 = ka(); click(); g.step(2); k3 = ka()
        res["D"] = (turned >= 40.0, k3[3] == k2[3] + 1 and k3[6] == k2[6])
        print("D load mid-stab: camera +120 deg -> body turned %.0f deg (HeadFollow on: %s) | next stab plays %s "
              "(upper-body stabs +%d, refused +%d)" % (turned, res["D"][0], res["D"][1], k3[3] - k2[3], k3[6] - k2[6]))
        settle()
        okA = res["A"][0] >= WALK_CM and res["A"][1] >= 1
        okB = res["B"][0] and res["B"][1]; okB2 = res["B2"][0] and res["B2"][1]; okC = (not res["C"][0]) and res["C"][1]
        okD = all(res["D"])
        print("checks: A walk %s, B aim %s, B2 turn %s, C off %s, D load %s" % (okA, okB, okB2, okC, okD))
        ok = okA and okB and okB2 and okC and okD
    finally:
        g.close()
        print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
