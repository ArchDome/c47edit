"""A/B helper for the EAX reverb tuning (mod/eax_tuning.ini, feature eax_tuning): writes private copies of one built level, one per variant, so the same spot can
be heard with different reverb. python tools/eax_ab.py [LEVEL=C1_4] [variants: stock a b c default ...]   (default: stock default a b c)
Output: tools/test-results/eax_ab/<level>_<variant>.zip (a level pack, same format as the build's). To listen: copy one over the test install's
<chapter>/<level>.zip (keep a backup), start the game with Options > Sound > Hardware + EAX on (DSOAL installed: installer switch eax_reverb), stand in Lee Hong's
basement (C1_4: take the stairs behind the kitchen) and clap / shoot: the first echo after a shot and the length of the tail are the things to compare.
`stock` = the level unchanged, `default` = the [global] / [preset] / [room] sections, a b c = the variant sections of the ini. The number of changed rooms is printed."""
import os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "re"))
import headless, c47spk as S, c47_eax as E

def main():
    args = sys.argv[1:]
    level = args[0] if args and args[0].startswith("C") else "C1_4"
    variants = [a for a in args if not (a.startswith("C") and a == level)] or ["stock", "default", "a", "b", "c"]
    src = glob.glob(os.path.join(headless.GAME, "*", level + ".zip"))
    orig = [p + ".eax_orig" for p in src if os.path.exists(p + ".eax_orig")]
    if orig: src = orig                       # tools/eax_listen.py swapped a variant in: tune the saved original, not the variant
    if not src: raise SystemExit("level %s not found under %s" % (level, headless.GAME))
    out = os.path.join(HERE, "test-results", "eax_ab"); os.makedirs(out, exist_ok=True)
    for v in variants:
        lv = S.Level(src[0]); n = 0
        if v != "stock": n = E.apply(lv, variant=None if v == "default" else v)
        lv.dirty.add(lv.objects[0]); p = os.path.join(out, "%s_%s.zip" % (level, v)); lv.save(p)
        print("%-8s %3d rooms changed -> %s" % (v, n, p))

if __name__ == "__main__":
    main()
