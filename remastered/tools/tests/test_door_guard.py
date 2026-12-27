"""Automated headless test: C1_4 garden door guard (playtest 2026-11-29 evening: "he said leave immediately, but I
could still walk straight in and he did nothing; 47 was looped in the talking animation after the conversation").

Test copy of the built C1_4 with 47 placed in the warning box of AsianBodyguard_YoungGardenNearMeetingRoom (door
DDoor12_03, meeting room / VIP wing). The copy's C1_4_DoorGuard.sdl is built here from the clean source + the current
modules: fixed = rr_door_guard (switch door_guard_teeth) + rr_free_speech's in-world speech; `--stock` = in-world
speech as before (47 dialog actor B) and no door watch.
47 walks out of the box and back in -> the guard warns (RRSAY NoEntrance).
  1. talk loop: 47 stands still 1-3.4 s after the line; the buffer at [hero+0x8c] (per-vertex colours of his mesh,
     they follow his animated pose) must stay still: fraction of dwords changing per 0.3 s < 0.15 (talk loop ~0.37,
     idle ~0.06 - measured with scratch/garden_guard_probe.py).
  2. teeth: 47 opens the door and walks into the meeting room -> "RRDOOR final" (final warning line + HUD) and
     "RRDOOR attack" (HUD "guards are hostile", he attacks) within 15 s.
  3. (separate run) warned, 47 walks back into the garden -> "RRDOOR left", no final warning, no attack.
`--stock` (expected FAIL): the talk loop is there, and walking in gets nothing.
"""
import math, os, re, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless, testcopy, rr_door_guard, rr_free_speech
RUN_ALONE = "timing"  # measures 47's animation (mesh buffer changes): under parallel game load the settle phase reads high
import numpy as np

GUARD = "AsianBodyguard_YoungGardenNearMeetingRoom"
POST = np.array([-5120.0, 13.0, 4111.0]); DOOR = np.array([-4776.0, 279.0, 4126.0]); BOX = np.array([-4952.0, 153.0, 4227.0])
FRESH = os.path.join(TOOLS, "..", "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
# the module switch (tests/mutate.py const): the door watch off, 47 dialog actor B as before (= --stock)
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
OLD_ACTORS = "\t\tDialog.SetActorA(DialogActorA);\n\t\tDialog.SetActorB(DialogActorB);\n"

def door_guard_text(stock):
    z = zipfile.ZipFile(FRESH); t = z.read(rr_door_guard.MEMBER).decode("latin-1").replace("\r\n", "\n"); z.close()
    if not stock: t = rr_door_guard.patch_text(t)
    t, n = rr_free_speech.transform(t, full=True); assert n
    if stock:      # the in-world speech as it was: 47 set as dialog actor B
        i = t.index("\t\t// only the speaking NPC is a dialog actor"); j = t.index("\t\tDialog.SetActorB(0);\n", i)
        t = t[:i] + OLD_ACTORS + t[j + len("\t\tDialog.SetActorB(0);\n"):]
    return t.replace("\n", "\r\n")

def build(p, stock):
    tool = os.path.join(TOOLS, "re", "place_near_post.py")      # (168, 116) = post -> centre of his warning box
    r = subprocess.run([sys.executable, tool, "C1_HongKong/C1_4.zip", GUARD, "--dist", "204", "--dx", "168", "--dz", "116",
                        "--out", p], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    testcopy.make(p, p, drop=("",), scripts={rr_door_guard.MEMBER: door_guard_text(stock).encode("latin-1")})

class Walker:
    def __init__(self, g):
        self.g = g; self.log = []
        p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); g.advance(0.2); d = np.array(g.hero_pos()) - p0
        self.off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()     # walking heading = yaw + off
    def err(self, target):
        p = np.array(self.g.hero_pos())
        return (math.degrees(math.atan2(target[2] - p[2], target[0] - p[0])) - (self.g.hero_yaw() + self.off) + 180) % 360 - 180
    def face(self, target):
        key = "turnleft"
        for _ in range(30):
            e0 = self.err(target)
            if abs(e0) < 6: return
            self.g.hold(key, min(0.5, max(0.04, abs(e0) / 360.0))); self.g.advance(0.1)
            if abs(self.err(target)) > abs(e0): key = "turnright" if key == "turnleft" else "turnleft"
    def pump(self):
        for l in self.g.take_log():
            m = re.search(r"(RRSAY \S+|RRDOOR [^\r\n]*)", l)
            if m: self.log.append((round(self.g.time(), 2), m.group(1).strip()))
    def said(self, s): return [x for x in self.log if s in x[1]]

def motion(g, n=8, dt=0.3, size=0x1000):
    import struct
    buf = g.p.u32(g.hero() + 0x8c); prev = None; fr = []
    for _ in range(n):
        g.advance(dt); cur = struct.unpack("<%dI" % (size // 4), g.p.read(buf, size))
        if prev: fr.append(sum(1 for x, y in zip(prev, cur) if x != y) / float(len(cur)))
        prev = cur
    return float(np.mean(fr))

def warned(g):
    """47 starts inside the box (no CheckInsideEnter): out to the garden side, back in, wait for the warning."""
    w = Walker(g)
    w.face(BOX + (BOX - DOOR) * 3); g.hold("forward", 2.5); g.advance(1.5); w.face(BOX)
    for k in range(60):
        if k < 15 and not w.said("NoEntrance"): g.hold("forward", 0.2)      # walk in until he speaks, then stand
        g.advance(0.25); w.pump()
        if w.said("NoEntrance") and g.time() - w.said("NoEntrance")[0][0] > 3.0: break
    return w

def run(rel, walk_in):
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, text=True)
    res = {}
    try:
        g.capture_log(); g.advance(1.0)
        w = warned(g)
        res["warning"] = [x[1] for x in w.said("NoEntrance")]
        if walk_in:
            res["motion"] = min(motion(g) for _ in range(4))     # a loop that never ends moves in every window; the line's own gestures (slow under load) only in the first ones
            w.pump(); w.face(DOOR); g.press("action"); g.advance(1.5)          # open the door he keeps
            w.face(DOOR + (DOOR - POST) / np.linalg.norm((DOOR - POST)[[0, 2]]) * 400)
            for k in range(30):
                if k < 6: g.hold("forward", 0.5)
                else: g.advance(0.5)
                w.pump()
                if w.said("RRDOOR attack"): break
            p = np.array(g.hero_pos()); res["past_door"] = float(np.dot((p - DOOR)[[0, 2]], (DOOR - POST)[[0, 2]]) / np.linalg.norm((DOOR - POST)[[0, 2]]))
        else:
            w.face(BOX + (BOX - DOOR) * 3); g.hold("forward", 3.0)
            for k in range(20): g.advance(0.5); w.pump()
        w.pump(); res["log"] = w.log
        res["hud"] = [k for t, k, s in g.take_text() if "RRTrespass" in k]
    finally:
        g.close()
    return res

def main():
    stock = STOCK
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("door_guard", stock, door_guard_text(stock)),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.join(TOOLS, "rr_door_guard.py"), os.path.join(TOOLS, "rr_free_speech.py")])
    try:
        a = run(rel, True)
        print("walk in: warning %s; 47 still after the line: %.2f of his mesh buffer changes per 0.3 s (talk loop ~0.37, idle ~0.06); "
              "47 %.0f cm past the door\n   log %s\n   HUD %s" % (a["warning"], a["motion"], a["past_door"], a["log"], a["hud"]))
        loop = a["motion"] >= 0.15
        teeth = any("RRDOOR final" in x[1] for x in a["log"]) and any("RRDOOR attack" in x[1] for x in a["log"])
        hud = "C1_4/Info/RRTrespassFinal" in a["hud"] and "C1_4/Info/RRTrespassHostile" in a["hud"]
        ok = bool(a["warning"]) and not loop and teeth and hud
        print("%s: no talk loop %s, final warning + attack %s (HUD %s)" % ("stock" if stock else "fixed", not loop, teeth, hud))
        if ok:
            b = run(rel, False)
            print("walk away: warning %s\n   log %s\n   HUD %s" % (b["warning"], b["log"], b["hud"]))
            quiet = any("RRDOOR left" in x[1] for x in b["log"]) and not any("RRDOOR final" in x[1] or "RRDOOR attack" in x[1] for x in b["log"])
            ok = bool(b["warning"]) and quiet
            print("walk away = left in peace %s" % quiet)
    finally:
        if os.path.exists(path): os.remove(path)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
