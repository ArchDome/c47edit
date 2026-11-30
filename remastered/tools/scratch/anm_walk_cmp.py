"""Scratch: compare C47 Skeleton_01 Walk_Forward with Contracts Hero Walk_Forward (same root motion -149.41):
per mapped bone, the angle between the two games' local rotations per frame. Small = same rest frames, so
Contracts clips can be copied bone-for-bone; large = needs retargeting."""
import math, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))   # tools/ (anm_decode lives there)
import anm_decode as A

MAP = {"Ground": "GROUND", "Pelvis": "PELVIS", "Spine": "SPINE", "Spine1": "SPINE_1", "Neck": "NECK", "Head": "HEAD",
       "LClavicle": "LEFT_CLAVICLE", "LUpperArm": "LEFT_UPPER_ARM", "LLowerArm": "LEFT_FOREARM", "LHand": "LEFT_HAND",
       "RClavicle": "RIGHT_CLAVICLE", "RUpperArm": "RIGHT_UPPER_ARM", "RLowerArm": "RIGHT_FOREARM", "RHand": "RIGHT_HAND",
       "LThigh": "LEFT_THIGH", "LCalf": "LEFT_CALF", "LFoot": "LEFT_FOOT", "LToe": "LEFT_TOE",
       "RThigh": "RIGHT_THIGH", "RCalf": "RIGHT_CALF", "RFoot": "RIGHT_FOOT", "RToe": "RIGHT_TOE"}


def load(zp, member, anim):
    anm = A.Anm(zipfile.ZipFile(zp).read(member))
    si, m = anm.find(anim, 0)
    rec, bones, rots, poss, nk = A.decode(anm, si, m)
    return {anm.name_at(b[0]): (r, p) for b, r, p in zip(bones, rots, poss)}


c = load(os.path.join(C47, "mod/handmade/C1_HongKong/C1_2.zip"), "Pack.ANM", "Walk_Forward")
h = load(os.path.join(C47, "other hitman titles/Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP"),
         "SCENES/C02-1/C02-1_MAIN.ANM", "Walk_Forward")
print("%-10s %-16s %8s %8s   pos C47 f0 / Contracts f0" % ("C47", "Contracts", "mean deg", "max deg"))
for cb, hb in MAP.items():
    rc, pc = c[cb]; rh, ph = h[hb]
    d = [A.qdist(a, b) for a, b in zip(rc, rh)]
    print("%-10s %-16s %8.2f %8.2f   (%.2f %.2f %.2f) / (%.2f %.2f %.2f)" % (cb, hb, sum(d) / len(d), max(d), *pc[0], *ph[0]))
def qmul(a, b):  # (x, y, z, w) Hamilton product a*b
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz)


# Contracts has no Bip01: is its PELVIS = C47 Bip01 * Pelvis (either multiplication order)?
for nm, f in (("Bip01*Pelvis", lambda a, b: qmul(a, b)), ("Pelvis*Bip01", lambda a, b: qmul(b, a))):
    d = [A.qdist(f(a, b), hq) for a, b, hq in zip(c["Bip01"][0], c["Pelvis"][0], h["PELVIS"][0])]
    print("C47 %s vs Contracts PELVIS: mean %.2f max %.2f deg" % (nm, sum(d) / len(d), max(d)))
print("C47 Bip01 pos f0", ["%.2f" % x for x in c["Bip01"][1][0]], " Contracts PELVIS pos f0",
      ["%.2f" % x for x in h["PELVIS"][1][0]])
