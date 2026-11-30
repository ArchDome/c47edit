"""Probe (2026-11-29 evening playtest): C1_4 garden door guard (AsianBodyguard_YoungGardenNearMeetingRoom, C1_4_DoorGuard)
warns 47, then 47 walks on through the door he guards (DDoor12_03, meeting room side). What does the guard do, and
does 47 stay in a talk animation?  usage: garden_guard_probe.py [--level ZIP] [--shots] [--stay]
"""
import math, os, re, subprocess, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T)
import headless
import numpy as np

GUARD = "AsianBodyguard_YoungGardenNearMeetingRoom"
POST = np.array([-5120.0, 13.0, 4111.0]); DOOR = np.array([-4776.0, 279.0, 4126.0])

def level(src_zip=None, dist=204, edit=None, key=()):     # (168, 116) = post -> centre of his warning box MeetingRoomDooor
    """edit(text of C1_4_DoorGuard.sdl) -> new text: applied in the copy (and the script recompiled at load)."""
    args = ["C1_HongKong/C1_4.zip", GUARD, "--dist", str(dist), "--dx", "168", "--dz", "116"]
    tool = os.path.join(T, "re", "place_near_post.py")
    def build(p):
        r = subprocess.run([sys.executable, tool] + args + ["--out", p], capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stdout + r.stderr)
        if edit:
            import zipfile, testcopy
            m = "Scripts/C1_HongKong/C1_4_DoorGuard.sdl"
            z = zipfile.ZipFile(p); t = z.read(m).decode("latin-1"); z.close()
            testcopy.make(p, p, drop=("",), scripts={m: edit(t).encode("latin-1")})
    return headless.cached_level("C1_HongKong", build, key=("garden_guard", args) + tuple(key),
                                 depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), tool])

def motion(g, n=8, dt=0.3, size=0x1000):
    """47 standing still: how much of the buffer at [hero+0x8c] (per-vertex colours of his mesh - they follow the
    lit, animated pose) changes between samples dt apart. A looping talk gesture keeps changing it; standing idle
    barely does. Found 2026-11-29 by diffing his object at the same lockstep frame in two runs (guard line with /
    without 47 as dialog actor B, `_tmp` scratch anim_ab.py). Returns the mean fraction of dwords changed."""
    import struct
    buf = g.p.u32(g.hero() + 0x8c); prev = None; fr = []
    for _ in range(n):
        g.advance(dt); cur = struct.unpack("<%dI" % (size // 4), g.p.read(buf, size))
        if prev: fr.append(sum(1 for x, y in zip(prev, cur) if x != y) / float(len(cur)))
        prev = cur
    return float(np.mean(fr))

def upper_body(g):
    """hero +0x684..0x6e0: two 3x4 transforms that are identity / zero while 47 has no upper-body overlay animation
    (found by diffing his object before / after a guard's in-world line)."""
    import struct
    v = struct.unpack("<24f", g.p.read(g.hero() + 0x684, 96))
    return max(abs(v[i] - (1.0 if i in (2, 6, 10, 14, 18, 22) else 0.0)) for i in range(24))

OFF = [None]
def calibrate(g):
    """Walking heading = hero_yaw + offset (measured once, in open space)."""
    p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); g.advance(0.2); d = np.array(g.hero_pos()) - p0
    OFF[0] = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw(); print("heading offset", round(OFF[0], 1), "moved", np.round(d))

def face(g, target, tries=30):
    """Turn 47 towards target (x, z) with the turn keys (1 / 2)."""
    off = OFF[0]
    key = "turnleft"
    for _ in range(tries):
        p = np.array(g.hero_pos())
        err = (math.degrees(math.atan2(target[2] - p[2], target[0] - p[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
        if abs(err) < 6: return True
        e0 = err; g.hold(key, min(0.5, max(0.04, abs(err) / 360.0))); g.advance(0.1)
        p = np.array(g.hero_pos())
        e1 = (math.degrees(math.atan2(target[2] - p[2], target[0] - p[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
        if abs(e1) > abs(e0): key = "turnright" if key == "turnleft" else "turnleft"
    return False

def run(rel, shots=False, stay=False, tag="garden"):
    said = []; out = {}
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
    try:
        g.capture_log(); g.advance(1.0)
        print("47 at", np.round(g.hero_pos()))
        # 47 starts inside the warning box (no CheckInsideEnter): walk out to the garden side, then back in
        BOX = np.array([-4952.0, 153.0, 4227.0])
        calibrate(g); face(g, BOX + (BOX - DOOR) * 3); g.hold("forward", 2.5); g.advance(1.5)
        out["idle_motion"] = motion(g); print("idle motion %.2f" % out["idle_motion"])
        print("out at", np.round(g.hero_pos())); shots and g.shot(os.path.join(T, "scratch", "%s_out.png" % tag)); face(g, BOX)
        shots and g.shot(os.path.join(T, "scratch", "%s_facing.png" % tag))
        t_warn = None
        for k in range(60):
            if k < 6: g.hold("forward", 0.4)
            g.advance(0.25)
            for l in g.take_log():
                m = re.search(r"RRSAY (\S+)", l)
                if m: said.append((round(g.time(), 2), m.group(1)))
            if said and t_warn is None: t_warn = g.time()
            if t_warn and g.time() - t_warn > 4: break
        print("said", said)
        g.advance(1.0); out["after_motion"] = motion(g); print("after-line motion %.2f" % out["after_motion"])
        if shots:
            for k in range(4): g.advance(1.0); g.shot(os.path.join(T, "scratch", "%s_after_%d.png" % (tag, k)))
        if not stay:
            face(g, DOOR); g.press("action"); g.advance(1.5)          # open the door he guards
            BEYOND = DOOR + (DOOR - POST) / np.linalg.norm((DOOR - POST)[[0, 2]]) * 400
            face(g, BEYOND)
            for k in range(16):
                g.hold("forward", 0.5)
                p = np.array(g.hero_pos())
                print("%.1f 47 %s to door %.0f" % (g.time(), np.round(p), np.linalg.norm((p - DOOR)[[0, 2]])))
                for l in g.take_log():
                    if "RRSAY" in l or "RRDOOR" in l: print("   ", l.strip()[-90:])
            g.advance(4.0)
            for l in g.take_log():
                if "RRSAY" in l or "RRDOOR" in l: print("   ", l.strip()[-90:])
            print("texts", g.take_text())
            if shots: g.shot(os.path.join(T, "scratch", "%s_walked.png" % tag))
        out["hero"] = g.hero_pos()
    finally:
        g.close()
    return said, out

if __name__ == "__main__":
    edit = None
    if "--b0" in sys.argv: edit = lambda t: t.replace("Dialog.SetActorB(DialogActorB);", "Dialog.SetActorB(0);")
    path, rel = level(edit=edit, key=("b0",) if edit else ())
    try: run(rel, shots="--shots" in sys.argv, stay="--stay" in sys.argv)
    finally:
        if os.path.exists(path): os.remove(path)
