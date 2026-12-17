"""Which of 47's Hitman: Contracts clips are worth porting to C47? (tasks/notes/re-contracts-animations.md section 6)

python tools/anm_compare_hero.py [--level C1_2] [--contracts ZIP] [--member SCENES/C02-1/C02-1_MAIN.ANM]

For every clip name in both games' 47 set (C47 set 0 "Skeleton_01", Contracts "Hero"): frame count, root motion (cm,
the Ground track's last - first position), and how different the poses are. Both clips are sampled at the same
fraction of their length (so differing frame counts compare phase to phase); per bone the angle between the C47
track and the Contracts track (bones whose axes agree: anm_crouch_port.COPY, i.e. spine, arms, legs; no fingers);
reported: mean over bones and samples, the largest bone mean, and which bone. Prints a table; reads only local files.
"""
import argparse, math, os, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import anm_decode as A
import anm_expand as E
import anm_crouch_port as P

def c47_anm(level_zip, game):
    z = zipfile.ZipFile(level_zip)
    full = E.member(z, "Pack.ANM")
    if full: return A.Anm(z.read(full))
    return A.Anm(E.expand_anm(z.read(E.member(z, "PackRepeat.ANM")), open(os.path.join(game, "Repeat.ANM"), "rb").read()))

def ang(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return math.degrees(2 * math.acos(min(1.0, d)))

def compare(c, h, name):
    cc, crec, _, _ = P.clip(c, name); hc, hrec, _, _ = P.clip(h, name)
    nc = crec["last_frame"] - crec["first_frame"] + 1; nh = hrec["last_frame"] - hrec["first_frame"] + 1
    def root(cl):
        ps = cl["Ground"][1] if "Ground" in cl else cl["GROUND"][1]
        return tuple(round(b - a, 1) for a, b in zip(ps[0], ps[-1]))
    per = {}
    for cb, hb in P.COPY.items():
        if cb == "Ground" or cb not in cc or hb not in hc or "Finger" in cb: continue
        cr, hr = cc[cb][0], hc[hb][0]
        s = [ang(cr[min(len(cr) - 1, round(i * (len(cr) - 1) / 19))], hr[min(len(hr) - 1, round(i * (len(hr) - 1) / 19))]) for i in range(20)]
        per[cb] = sum(s) / len(s)
    worst = max(per, key=per.get) if per else "-"
    return nc, nh, root(cc), root(hc), (sum(per.values()) / len(per) if per else 0.0), worst, per.get(worst, 0.0)

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--level", default="C1_2"); ap.add_argument("--contracts", default=P.CONTRACTS)
    ap.add_argument("--member", default="SCENES/C02-1/C02-1_MAIN.ANM"); ap.add_argument("--game", default=E.TEST_GAME)
    a = ap.parse_args()
    chapter = {"C1": "C1_HongKong"}.get(a.level[:2], None)
    lz = os.path.join(a.game, chapter, a.level + ".zip") if chapter else a.level
    c = c47_anm(lz, a.game); h = A.Anm(zipfile.ZipFile(a.contracts).read(a.member))
    cn = {nm for nm, _ in c.records(0)}; hn = {nm for nm, _ in h.records(0)}
    print("%-24s %9s %22s %22s %7s %s" % ("clip", "frames", "root C47", "root Contracts", "mean", "most different bone"))
    for nm in sorted(cn & hn):
        try:
            nc, nh, rc, rh, mean, wb, wv = compare(c, h, nm)
        except Exception as e:
            print("%-24s error %s" % (nm, e)); continue
        print("%-24s %4d/%-4d %22s %22s %6.1f  %s %.1f" % (nm, nc, nh, rc, rh, mean, wb, wv))

if __name__ == "__main__":
    main()
