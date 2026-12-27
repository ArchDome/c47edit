"""Automated test: blending in among the patients in C5_1 (c47menu spotting.rs, [Spotting] Patient* / Blend*;
tasks/notes/detection-warning.md).

Owner 2026-12-17: "as you're disguised as a patient you can reduce your suspicion detection speed by standing next to
another patient and 'blending in'. A bit of social stealth."

Live (headless, muted, god 1; the TEST install's C5_1; two games): 47 is dressed as a patient (hero vfunc 0x504, as
test_suspicion_disguise; "Madman": the patients' clothes - their own character names are not outfit names) and put 1.5 m in front of the porter
SP_Portier (staff: PatientStaff "SP_"; he sits at his desk, so the distance holds). The staff examine a patient-dressed
47 (PatientWatched=1, the disguise examination of suspicion.rs).
  alone  no patient near: the porter's meter rises; its slope from 10 % to 60 % is r_alone.
  blend  a patient (the nearest Madman / Madchild) is put 1 m beside 47 first: "BLENDING IN" is on (c47menu_spot[1],
         and the hint is drawn: [14] > 0) and the slope r_blend / r_alone is BlendPercent (30 %) +-25 %.
`--stock`: [Spotting] Enabled=0 (no patient watching): no rise at all - expected FAIL.
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import detection_rig as R
import test_suspicion_disguise as D

MUTATE = [("ini", "c47menu", "Spotting", "BlendCm", "0"), ("const", "BLEND", 1.0)]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
STOCK = "--stock" in sys.argv
WATCHER = "SP_Portier"
PATIENT_OUTFIT = "Madman"               # the patients' clothes (vfunc 0x504 takes "Madman"; the madmen's own names don't)
BLEND = 0.30
ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))

def put_char(g, t, pos):
    bm = g.remote.alloc(g.p.read(g.hero() + 0x8c4, 36) + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(t) + 0x5a0), (bm, bp), this=t)

def run(case):
    rig = R.Rig(R.C5_1, "blend_%s" % case, {"Enabled": 0 if STOCK else 1})
    g = rig.g
    try:
        g.advance(3.0); g.press("esc"); g.advance(3.0); g._hero = 0
        chars = [t for t in g.characters() if t != g.hero()]
        names = {t: R.name_of(g, t) or "" for t in chars}
        por = [t for t in chars if names[t] == WATCHER and g.char_pos(t) != (0.0, 0.0, 0.0)]
        pats = [t for t in chars if names[t].startswith(("Madman", "Madchild")) and not g.p.read(t + 0x76e, 1)[0]]
        if not por or not pats: check("%s: porter and patients found" % case, False); return None
        P = por[0]
        D.dress(g, PATIENT_OUTFIT); g.advance(0.5); worn = R.outfit(g, g.hero())
        sp = rig.spot()
        print("%s: 47 wears %r (patient outfit flag %d)" % (case, worn, sp[12]))
        if not sp[12]: check("%s: dressed as a patient" % case, False); return None
        gp = g.char_pos(P); fx, fz = R.view_dir(g, P)
        spot = (gp[0] + fx * 150.0, gp[1] + 100.0, gp[2] + fz * 150.0)
        R.place(g, spot, math.degrees(math.atan2(-fz, -fx))); g.advance(0.3)
        if case == "blend":
            hp = g.hero_pos(); mate = min(pats, key=lambda t: R.hdist(g.char_pos(t), hp))
            put_char(g, mate, (hp[0] - fz * 100.0, hp[1] + 50.0, hp[2] + fx * 100.0))   # 1 m to his side
            print("  %s put beside him" % names[mate])
        t0 = g.time(); marks = {}; blend_frames = frames = 0
        while g.time() - t0 < 12.0 and 600 not in marks:
            g.step(1); s = rig.sus(); sp = rig.spot(); t = g.time() - t0
            frames += 1; blend_frames += sp[1]
            for m in (100, 600):
                if m not in marks and s[4] >= m: marks[m] = t
        sp = rig.spot()
        slope = None if not (100 in marks and 600 in marks) else 0.5 / max(marks[600] - marks[100], 1e-3)
        print("  meter 10 %% at %s s, 60 %% at %s s -> %s /s; blending in %d of %d frames, hint frames %d, cover %.2f, patients near %d"
              % (marks.get(100), marks.get(600), "-" if slope is None else "%.3f" % slope, blend_frames, frames, sp[14], sp[2] / 1000.0, sp[8]))
        return slope, blend_frames, frames, sp[14]
    finally:
        rig.close()

if __name__ == "__main__":
    a = run("alone"); b = run("blend")
    check("alone: the porter examines a patient-dressed 47 (meter rises)", a is not None and a[0] is not None)
    check("alone: not blending in", a is not None and a[1] == 0)
    check("blend: blending in shown", b is not None and b[1] > 0.8 * b[2] and b[3] > 0)
    if a and b and a[0] and b[0]:
        r = b[0] / a[0]
        check("blend: rise x %.2f (want %.2f +-25 %%)" % (r, BLEND), abs(r - BLEND) <= 0.25 * BLEND)
    else:
        check("blend: both slopes measured", False)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)
