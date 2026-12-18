"""GIFs of the detection warning, first pass (owner 2026-12-17: "Would love to fine tune the detection speed based on
distances, put together a series of gifs for a first pass"). c47menu spotting.rs + suspicion.rs; the numbers are in
tasks/notes/detection-warning.md.

python tools/capture_detection_gifs.py [case ...] [--out DIR]
  Cases (default: all):
    walk30 walk20 walk10 walk5   C4_1, jungle suit, no gun: 47 walks at a Colombian soldier from that distance
    run20                        ... runs from 20 m
    crouch10                     ... crouch-walks (Ctrl) from 10 m (c47menu's crouch needs its clips in the level: none
                                 in the TEST install's C4_1, so this is a plain walk there - see sneak10)
    sneak10                      ... in the stock sneak walk (Space) from 10 m
    tree_still tree_walk         C4_1: stepping up to a tree ~10 m in front of a soldier and freezing there vs walking on past it
    patient patient_blend        C5_1 (urban disguise): 47 in the patients' clothes 1.5 m from the porter, alone vs
                                 with a patient beside him (blending in)
  Real game, headless, lockstep 30 fps, muted, god 1; the TEST install's levels and this checkout's c47menu.asi with
  its own c47menu.ini (Suspicion bar on, [Spotting] defaults). Every 2nd frame kept (15 fps), 640x480.
  The caption: case, distance now, meter %, time; "SPOTTED" (meter full) and "ATTACK" (the soldier's log line).
  Output (git-ignored game imagery): tools/test-results/detection_gifs/<case>_<detect time>.gif + index.md.
"""
import math, os, struct, sys, time
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
from PIL import Image, ImageDraw
import detection_rig as R
from capture_gif import save_gif

FPS = 30
KEEP = 3                                            # every 3rd frame -> 10 fps
WIDTH = 480                                         # px (owner: small GIFs)
OUT = os.path.join(TOOLS, "test-results", "detection_gifs")
WALK = {"walk30": 3000, "walk20": 2000, "walk10": 1000, "walk5": 500, "run20": 2000, "crouch10": 1000, "sneak10": 1000}
CASES = list(WALK) + ["tree_still", "tree_walk", "patient", "patient_blend"]

def label(im, lines):
    d = ImageDraw.Draw(im)
    for i, (text, col) in enumerate(lines):
        d.rectangle((0, i * 16, 8 + d.textlength(text), i * 16 + 15), fill=(0, 0, 0)); d.text((4, i * 16 + 2), text, fill=col)
    return im

def soldiers(g):
    return [t for t in g.characters() if t != g.hero() and (R.name_of(g, t) or "").startswith(("ColumbianSoldier", "ColumbianOfficer"))
            and "Heli" not in R.state(g, t)]

class Cap:
    """One recorded run: frames + the times."""
    def __init__(self, rig, title):
        self.rig = rig; self.g = rig.g; self.title = title; self.frames = []; self.times = []; self.k = 0
        self.first = self.full = self.attack = None; self.d_first = self.d_full = None; self.t0 = None; self.keys = ()
        self.base = rig.sus(); self.g.capture_log(); self.g.take_log()
    def start(self): self.t0 = self.g.time()
    def frame(self, watcher_pos=None):
        g = self.g; g.step(1); self.k += 1
        if self.keys and self.k % 3 == 2: R.keep_keys(g, self.keys)
        t = g.time() - self.t0; s = self.rig.sus(); sp = self.rig.spot()
        d = s[8] / 100.0 if s[8] else (R.hdist(g.hero_pos(), watcher_pos) / 100.0 if watcher_pos else 0.0)
        if self.first is None and (s[1] > self.base[1] or s[4] > 0): self.first = t; self.d_first = d
        if self.full is None and s[3] > self.base[3]: self.full = t; self.d_full = d
        for l in g.take_log():
            if self.attack is None and ("RRJUNGLE attack" in l or "OV bad guy detected" in l or "RRRECOG attack" in l): self.attack = t
        if self.k % KEEP: return t
        im = g.shot()
        if im.width != WIDTH: im = im.resize((WIDTH, im.height * WIDTH // im.width))
        extra = []
        if sp[1]: extra.append("BLENDING IN")
        if sp[2] < 1000: extra.append("camo x%.2f" % (sp[2] / 1000.0))
        cols = [("%s   t=%.1f s" % (self.title, t), (255, 255, 0)),
                ("watcher %.1f m   meter %3d%%   %s" % (d, s[4] / 10, "  ".join(extra)), (255, 255, 0))]
        if self.full is not None:
            cols.append(("SPOTTED at %.1f m: meter %.1f s after first noticed%s" % (self.d_full or 0, self.full - (self.first or self.full),
                         "   ATTACK" if self.attack is not None else ""), (255, 80, 80)))
        self.frames.append(label(im, cols)); self.times.append(t)
        return t
    def trimmed(self):
        """The frames from 1 s before he first noticed 47 (the unseen walk-up before it is cut)."""
        if self.first is None: return self.frames
        return [f for f, t in zip(self.frames, self.times) if t >= self.first - 1.0] or self.frames
    def detect(self): return None if self.full is None else self.full - (self.first or self.full)

def jungle(case, spot_extra=None):
    rig = R.Rig(R.C4_1, "gif_" + case, dict({"StillPercent": 80}, **(spot_extra or {})))
    g = rig.g
    g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
    return rig, g

def walk_case(case):
    d0 = WALK[case]
    rig, g = jungle(case)
    try:
        mode = ("running" if case.startswith("run") else "crouch-walking" if case.startswith("crouch")
                else "sneak-walking" if case.startswith("sneak") else "walking")
        for A in soldiers(g)[:8]:
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            R.place(g, (gp[0] + fx * d0, gp[1] + 150.0, gp[2] + fz * d0), math.degrees(math.atan2(-fz, -fx)))
            cap = Cap(rig, "C4_1 jungle suit, %s at a soldier from %d m" % (mode, d0 // 100))
            keys = ("forward",) + (("run",) if mode == "running" else ()) + (("ctrl",) if mode == "crouch-walking" else ())
            if mode == "crouch-walking": g.key_down("ctrl"); g.step(3)
            if mode == "sneak-walking" and not g.p.u32(g.hero() + 0x3034) & 0x40000: g.press("sneak"); g.step(3)
            for kk in keys: g.key_down(kk)
            cap.keys = keys; cap.start(); end = None
            while g.time() - cap.t0 < 25.0:
                t = cap.frame(g.char_pos(A))
                if end is None and cap.attack is not None: end = t + 1.5
                if end is not None and t > end: break
                if R.hdist(g.hero_pos(), g.char_pos(A)) < 120 and cap.first is None: break      # reached him unseen
            for kk in keys: g.key_up(kk)
            if cap.first is not None: return cap
            print("  %s: not seen in front of %s, next soldier" % (case, R.name_of(g, A)))
        return cap
    finally:
        rig.close()

def tree_case(case):
    """tree_still: 47 walks 1.5 m up to the side of a tree ~10 m in front of a soldier and freezes there (still = camo);
    tree_walk: he walks on past it at the same distance. Candidates in turn until the soldier notices him on the way."""
    rig, g = jungle(case)
    try:
        trees = R.foliage(rig, 0); tries = 0; cap = None
        for A in soldiers(g):
            gp = g.char_pos(A); fx, fz = R.view_dir(g, A)
            for tp in trees:
                dx, dz = tp[0] - gp[0], tp[2] - gp[2]; d = math.hypot(dx, dz)
                if 800 <= d <= 1200 and abs(tp[1] - gp[1]) < 200 and (dx * fx + dz * fz) / d > math.cos(math.radians(20)):
                    break
            else: continue
            tries += 1
            if tries > 8: break
            ux, uz = (gp[0] - tp[0]) / d, (gp[2] - tp[2]) / d
            px, pz = -uz, ux                                         # across his view
            spot = (tp[0] + px * 70.0 + ux * 30.0, tp[1] + 120.0, tp[2] + pz * 70.0 + uz * 30.0)   # beside the trunk
            back = 150 if case == "tree_still" else 400              # (from 4 m he was spotted before he got there)
            R.place(g, (spot[0] - px * back, spot[1], spot[2] - pz * back), math.degrees(math.atan2(pz, px)))
            what = "walks up to a tree %.0f m in front of a soldier and freezes" if case == "tree_still" else "walks past a tree %.0f m in front of a soldier"
            cap = Cap(rig, "C4_1 jungle suit, " + what % (d / 100))
            cap.keys = ("forward",); g.key_down("forward")
            cap.start(); end = None; stopped = False; stop_t = None
            while g.time() - cap.t0 < 14.0:
                t = cap.frame(g.char_pos(A))
                if case == "tree_still" and not stopped and (R.hdist(g.hero_pos(), spot) < 40 or t > 6.0):
                    g.key_up("forward"); cap.keys = (); stopped = True; stop_t = t
                if end is None and cap.attack is not None: end = t + 1.5
                if end is not None and t > end: break
                if cap.first is None and t > 4.0: break            # not noticed on the way: the next soldier / tree
            if cap.keys: g.key_up("forward")
            if case == "tree_still" and cap.full is not None and stop_t is not None and cap.full < stop_t + 0.5:
                print("  %s: spotted before he froze by the tree (%s), next" % (case, R.name_of(g, A))); cap.first = None
            if cap.first is not None: return cap
            print("  %s: not noticed near %s, next" % (case, R.name_of(g, A)))
            R.place(g, (gp[0], gp[1] + 3000, gp[2])); g.advance(0.5)
        return cap
    finally:
        rig.close()

def patient_case(case):
    import test_suspicion_disguise as D
    from test_blend_in import put_char
    rig = R.Rig(R.C5_1, "gif_" + case, {})
    g = rig.g
    try:
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        chars = [t for t in g.characters() if t != g.hero()]
        names = {t: R.name_of(g, t) or "" for t in chars}
        P = [t for t in chars if names[t] == "SP_Portier" and g.char_pos(t) != (0.0, 0.0, 0.0)][0]
        pats = [t for t in chars if names[t].startswith(("Madman", "Madchild")) and not g.p.read(t + 0x76e, 1)[0]]
        D.dress(g, "Madman"); g.advance(0.5)
        gp = g.char_pos(P); fx, fz = R.view_dir(g, P)
        R.place(g, (gp[0] + fx * 150.0, gp[1] + 100.0, gp[2] + fz * 150.0), math.degrees(math.atan2(-fz, -fx))); g.advance(0.3)
        if case == "patient_blend":
            hp = g.hero_pos(); mate = min(pats, key=lambda t: R.hdist(g.char_pos(t), hp))
            put_char(g, mate, (hp[0] - fz * 100.0, hp[1] + 50.0, hp[2] + fx * 100.0))
        cap = Cap(rig, "C5_1 patient's clothes, 1.5 m from the porter%s" % (", a patient beside him" if case == "patient_blend" else ", alone"))
        cap.start(); end = None
        while g.time() - cap.t0 < 12.0:
            t = cap.frame(g.char_pos(P))
            if end is None and cap.full is not None: end = t + 1.5
            if end is not None and t > end: break
        return cap
    finally:
        rig.close()

def main():
    want = [a for a in sys.argv[1:] if a in CASES] or CASES
    out = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else OUT
    os.makedirs(out, exist_ok=True)
    rows = []
    for c in want:
        t = time.time()
        cap = walk_case(c) if c in WALK else tree_case(c) if c.startswith("tree") else patient_case(c)
        if cap is None or not cap.frames: print("%s: nothing captured" % c); continue
        det = cap.detect()
        tag = "detect%.1fs" % det if det is not None else "notspotted"
        path = os.path.join(out, "%s_%s.gif" % (c, tag))
        for old in os.listdir(out):
            if old.startswith(c + "_") and old.endswith(".gif"): os.remove(os.path.join(out, old))
        save_gif(cap.trimmed(), path, FPS // KEEP, colors=48)
        f = lambda v: "-" if v is None else "%.1f" % v
        rows.append((c, cap.title, f(cap.d_first), f(cap.first), f(cap.d_full), f(det), f(cap.attack), os.path.basename(path)))
        print("%s: first noticed at %s m (t %s s), full at %s m, meter %s s, attack t %s s  (%.0f s)" % (c, rows[-1][2], rows[-1][3], rows[-1][4], rows[-1][5], rows[-1][6], time.time() - t))
    idx = os.path.join(out, "index.md")
    old = {}
    if os.path.exists(idx):
        for l in open(idx, encoding="utf-8"):
            p = [x.strip() for x in l.strip().strip("|").split("|")]
            if len(p) == 8 and p[0] in CASES: old[p[0]] = tuple(p)
    for r in rows: old[r[0]] = r
    with open(idx, "w", encoding="utf-8") as fh:
        fh.write("# Detection warning GIFs (first pass)\n\nMade by tools/capture_detection_gifs.py; numbers: tasks/notes/detection-warning.md.\n"
                 "Times in game seconds from the start of the clip; 'meter' = first noticed -> full (the warning time).\n\n"
                 "| case | what | noticed at (m) | noticed (t s) | spotted at (m) | meter (s) | attack (t s) | file |\n|---|---|---|---|---|---|---|---|\n")
        for c in CASES:
            if c in old: fh.write("| " + " | ".join(old[c]) + " |\n")
    print("index:", idx)

if __name__ == "__main__":
    main()
