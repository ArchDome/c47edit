"""Automated headless test (UNMUTED): C2_2's gate guards say their "leave" line, with its subtitle, every time 47 walks
up to a gate (owner, playtest 041: "sometimes in C2_2 the guards at the gates that tell 47 to leave have their dialogue
silent and the subtitles don't even pop up"; tools/rr_gate_lines.py, switch gate_lines).

Causes (stock C2_2 Enemy.sdl, DenyAccess): (1) the line only starts when the scene float "DialogTimeStamp" - ONE speech
clock for every C2_2 enemy, also set by each combat shout, Ivan and the other gates - is over 10 s old, otherwise the
guard only gestures; (2) C2_2 was no rr_free_speech target, so the line ran through being.sdl's DialogRun, which waits
for the engine's single dialog mode (Dialog.RequestEnter) - not granted = DialogRun without voice or subtitle.

Live, C2_2 (the TEST install's level), 47 in the mercs' suit (HarbourGuard, the owner's outfit there: in his own suit
the gate guards open fire), god mode, sound on and unmuted (C47_TEST_AUDIBLE=1). For each gate (warning box
WarningBoxA#k, 10 x 10 m, sends both gate guards EnterWarningBoxA): 47 is put on the gate's walkway 6.5 m out, walks
OUT with real input at an angle (7+ m from the box's middle, on the pier's floor; sides without a walkway are skipped),
turns round and walks back in (exact turn through the hero's set-position call, then W in 0.5 s holds) - always from the gate's outer half (box B, just inside A,
means "open fire" after a warning). ATTEMPTS walk-ins per gate, each from another angle:
  1. a plain first approach (often soon after the previous gate's warning);
  2. right after another line: the shared clock is set to "now" the way a guard's combat shout sets it
     (Com.SetSceneFloat through the scene store's own setter);
  3. again, soon after his own previous warning.
One attempt = walk in until a guard of that gate is in DenyAccess / DialogRun / RRSpeech (or 14 s). Judged per attempt
where a guard denied him: within 8 s one of that gate's guards is in the speaking state (RRSpeech; stock DialogRun) AND
the HUD's SubTitles window is up from then on (each walk-in first waits up to 12 s for the last line's subtitle to
go; a partner's line or a bark may still hold it up); fixed build also: free speech's "RRSAY C2_2/Dialog/
<voice>/1/<n>" print names the gate line. Pass = every gate denied 47 at least ATTEMPTS - 1 times and every denial was
spoken. (The voice itself is not measured: ShowText starts voice and subtitle together; the SubTitles window's text
could not be read back - playtest.rs logs it as "?" too.)
`--stock` = a private copy of the test install's C2_2 with the clean install's Enemy.sdl (no gate_lines, no free speech:
both causes back): attempts 1 and 2 go silent there -> expected FAIL.   `--gate K` (repeatable) = only those gates.   exit 0 = pass
"""
import math, os, re, struct, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, walklib, testcopy
from test_subtitle_clear import subtitle_window
from test_saves_scene import set_ as scene_set
from test_suspicion_disguise import dress, outfit

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
RUN_ALONE = False
SHOWN = 0x100000
ATTEMPTS = 3
ENEMY = "Scripts/C2_RotterdamHabor/C2_2/Enemy.sdl"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C2_RotterdamHarbor", "C2_2.zip")
GATES = [int(sys.argv[i + 1]) for i, a in enumerate(sys.argv[:-1]) if a == "--gate"]

def stock_copy(path):
    """The test install's C2_2 with the clean Enemy.sdl source (and no precompiled Enemy entry)."""
    src = os.path.join(headless.GAME, "C2_RotterdamHarbor", "C2_2.zip")
    clean = zipfile.ZipFile(FRESH).read(ENEMY)
    testcopy.make(src, path, drop=("Enemy.sdl",), scripts={ENEMY: clean})

def main():
    level, path = "C2_RotterdamHarbor/C2_2.zip", None
    if STOCK:
        path, rel = headless.private_level("C2_RotterdamHarbor"); stock_copy(path); level = rel.replace("\\", "/")
    else:
        t = zipfile.ZipFile(os.path.join(headless.GAME, "C2_RotterdamHarbor", "C2_2.zip")).read(ENEMY).decode("latin-1")
        if "RR_GateLineAt" not in t or "RRSpeech" not in t:
            print("FAIL: the test install's C2_2 Enemy.sdl has no gate_lines patch (rebuild: tools/worktree_setup.py)")
            sys.exit(1)
    g = headless.Game(level, cmds=["god 1"], lock=True, sound=True, timeout=600)
    results = {}
    try:
        g.capture_log(); g.advance(3.0)
        w = walklib.Walk(g, lambda *a: 0, os.path.join(headless.GAME, "C2_RotterdamHarbor", "C2_2.zip"), log=lambda *a: None)
        sub = subtitle_window(g)
        if not sub: raise SystemExit("FAIL: no SubTitles window")
        chars = w.chars()
        boxes = {k: np.array(w.nav.objects["WarningBoxA#%d" % k], float) for k in range(8) if "WarningBoxA#%d" % k in w.nav.objects}
        inner = {k: np.array(w.nav.objects["WarningBoxB#%d" % k], float) for k in boxes}
        print("gates (WarningBoxA#k):", sorted(boxes), flush=True)
        dress(g, "HarbourGuard"); g.advance(0.5)                      # the mercs' suit (the owner's outfit at the gates)
        print("47 wears", outfit(g, g.hero()), flush=True)
        def near(p, r):
            out = []
            for n, t in chars.items():
                try: q = np.array(g.char_pos(t))
                except Exception: continue
                if np.linalg.norm((q - p)[[0, 2]]) < r: out.append(n)
            return out
        turn_sign = [None]
        def turn_to(target):
            """Face 47 exactly towards target: the hero's set-position call (vfunc 0x5a0, as walklib place) with his
            rotation matrix turned about the vertical (walklib face() steers with the mouse and zigzags: 20-30 s of
            game time per call here, so the walks ran out of time 8 m from the gate)."""
            h = g.hero(); m0 = np.array(struct.unpack("<9f", g.p.read(h + 0x8c4, 36))).reshape(3, 3)
            e = math.radians(w.err(target))
            for sg in ([turn_sign[0]] if turn_sign[0] else [1, -1]):
                c, sn = math.cos(sg * e), math.sin(sg * e)
                r = np.array([[c, 0.0, -sn], [0.0, 1.0, 0.0], [sn, 0.0, c]])
                m = (m0 @ r).astype("<f4").tobytes()
                q = w.pos()
                mm = g.remote.alloc(m + bytes(16)); qq = g.remote.alloc(struct.pack("<3f", *q) + bytes(4))
                g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (mm, qq), this=h); g.step(2)
                if abs(w.err(target)) < 8.0: turn_sign[0] = sg; return True
                # wrong way round: put the old matrix back and try the other sign
                g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m0.astype("<f4").tobytes() + bytes(16)), qq), this=h); g.step(2)
            return abs(w.err(target)) < 8.0
        def attempt(k, p, guards, ang, label, base):
            # the warning boxes are 10 x 10 m (scale 500 x 300 x 500): 47 is put on the gate's own walkway 6.5 m out
            # (outside the box, at the pier's floor height - the boxes' centres are 3 m up), walks OUT with real input
            # along `ang` (only where there is floor: a placement 11 m out often landed in the harbour or among crates),
            # turns round and walks back in
            u = np.array([math.cos(math.radians(base)), 0.0, math.sin(math.radians(base))])
            front = p + u * 650.0; front[1] = 830.0
            try: w.place(front)
            except walklib.Fail as e: return {"label": label, "placed": False, "why": str(e)}
            g.advance(1.0)
            d = np.array([math.cos(math.radians(ang)), 0.0, math.sin(math.radians(ang))])
            far = front + d * 2000.0; stuck = 0
            for _ in range(14):
                if w.dist(p) > 1050.0: break
                q = w.pos(); turn_to(far); g.hold("forward", 0.5)
                if np.linalg.norm((w.pos() - q)[[0, 2]]) < 20.0: stuck += 1
                if stuck >= 2 or abs(w.pos()[1] - 814.0) > 60.0: break            # blocked, or off the pier's floor
            if w.dist(p) < 700.0 or abs(w.pos()[1] - 814.0) > 60.0:          # 2 m outside the box at least
                return {"label": label, "placed": False, "why": "no walkway that way (%.0f cm out)" % w.dist(p)}
            g.advance(1.5)
            t_clear = g.time()                          # the previous line's subtitle off first (its hold, a partner's line)
            while g.p.u32(sub + 0x3c) & SHOWN and g.time() - t_clear < 12.0: g.step(3)
            if label == "after other speech":
                scene_set(g, "DialogTimeStamp", float(g.time()), flt=True)      # what a guard's combat shout does
            pre = [l.split(")")[-1].strip()[-70:] for l in g.take_log() if re.search(r"RRSAY|RRGATE|Dialog|rror", l)]
            if pre: print("   (before gate %d %s: %s)" % (k, label, pre), flush=True)
            o = {"t0": g.time(), "denied": None, "talk": None, "up": None, "was_up": bool(g.p.u32(sub + 0x3c) & SHOWN),
                 "st": {}, "gate": [], "line": None, "log": []}
            def look():
                for n in guards:
                    s = w.state(n).split(".")[-1]
                    if s != o["st"].get(n): o["st"][n] = s
                    if o["denied"] is None and s in ("DenyAccess", "DialogRun", "RRSpeech"): o["denied"] = g.time()
                    if o["talk"] is None and s in ("DialogRun", "RRSpeech"): o["talk"] = (round(g.time() - o["t0"], 1), n)
                if o["talk"] is not None and o["up"] is None and g.p.u32(sub + 0x3c) & SHOWN:
                    o["up"] = round(g.time() - o["t0"], 1)
                for l in g.take_log():
                    if re.search(r"RRSAY|RRGATE|Dialog|rror", l): o["log"].append("%.1f %s" % (g.time() - o["t0"], l.split(")")[-1].strip()[-70:]))
                    if "RRGATE" in l: o["gate"].append(round(g.time() - o["t0"], 1))
                    m = re.search(r"RRSAY (C2_2/Dialog/\w+/1/\w+)", l)
                    if m and o["line"] is None: o["line"] = (round(g.time() - o["t0"], 1), m.group(1))
            def done(): return o["denied"] is not None and (o["up"] is not None or g.time() - o["denied"] > 8.0)
            # real walking: face the box's middle, W in 0.5 s holds (~0.75 m each), until a guard denies him (then 47
            # stands still) or he is 1.5 m from the middle; at most 14 s, then 8 s more after a denial
            turn_to(p)
            end = g.time() + 14.0
            while not done() and (g.time() < end or o["denied"] is not None):
                if o["denied"] is None and w.dist(p) > 150.0:
                    turn_to(p); g.hold("forward", 0.5)
                else:
                    g.step(3)
                look()
            return {"label": label, "placed": True, "from_deg": round(ang), "dist_min_cm": None,
                    "denied": None if o["denied"] is None else round(o["denied"] - o["t0"], 1), "talks": o["talk"], "line": o["line"], "log": o["log"],
                    "subtitle_up": o["up"], "subtitle_was_up": o["was_up"], "rrgate": o["gate"], "states": o["st"],
                    "at_cm": round(w.dist(p))}
        for k, p in boxes.items():
            if GATES and k not in GATES: continue
            guards = near(p, 1500.0)
            # from the outer side of the gate only: box B (inside A, ~1.5 m on) after a warning means "open fire"
            base = math.degrees(math.atan2((p - inner[k])[2], (p - inner[k])[0]))
            res = []; angs = [base, base + 35, base - 35, base + 20, base - 20, base + 55, base - 55, base + 10]; i = 0
            labels = ["first approach", "after other speech", "again soon after"]
            for label in labels:
                r = None
                while i < len(angs):
                    r = attempt(k, p, guards, angs[i], label, base); i += 1
                    if r["placed"] and r["denied"] is not None: break
                    res.append(r); r = None                  # no denial from that side: try the next side
                if r: res.append(r)
            results[k] = (guards, res)
            for r in res: print("gate %d %s" % (k, r), flush=True)
    finally:
        g.close()
        if path and os.path.exists(path): os.remove(path)
    ok = bool(results)
    for k, (guards, res) in sorted(results.items()):
        den = [r for r in res if r.get("denied") is not None]
        # spoken = a guard of that gate in the speaking state and the SubTitles window up from then on (other speech may
        # still have it up when 47 sets off - a partner's line, a bark); fixed build: free speech's RRSAY print names
        # the gate line too
        voiced = [r for r in den if r["talks"] and r["subtitle_up"] is not None and (STOCK or r["line"])]
        good = len(den) >= ATTEMPTS - 1 and len(voiced) == len(den)
        ok &= good
        print("%-4s gate %d (%s): %d denials, %d spoken with the subtitle up; %s" % ("ok" if good else "FAIL", k, ", ".join(guards[:3]),
              len(den), len(voiced), "; ".join("%s: denied %.1f s, %s, subtitle %s" % (
                  r["label"], r["denied"], "%s talks at %.1f s" % (r["talks"][1], r["talks"][0]) if r["talks"] else "SILENT",
                  "up at %.1f s" % r["subtitle_up"] if r["subtitle_up"] is not None else "never up") for r in den)))
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
