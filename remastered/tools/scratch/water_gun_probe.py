"""Scratch probe (Q48 "the gun still floats on the water"): drop items over many water spots of one level and print where each
ends. Spots come from water_floor_survey.py (SPOTS_JSON=...): [sheet, x, z, surface y, highest solid y under it or null].
Each spot: 47 is put LIFT cm over the water, lets go of the next item of his giveall inventory (MSG_DROPITEM, the engine's drop,
as test_weapons_sink), its height is read every 0.25 s for SECS s. A new game when the inventory runs out.
usage: python water_gun_probe.py TAG spots.json [--stock] [--first N]
Prints one line per spot: sheet, spot, model, heights, end, FLOATS (end within 60 cm of the surface or above) / ok."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, HERE)
import headless
import test_checkpoint as tc
import test_weapons_sink as ws

SECS = float(os.environ.get("SECS", "5"))
LIFT = float(os.environ.get("LIFT", "200"))
SKIP = ("Ammo", "Binocular", "Key", "Card", "Bomb", "Camera", "Passport", "Group")

def main():
    tag, sp = sys.argv[1], json.load(open(sys.argv[2]))
    stock = "--stock" in sys.argv
    if "--first" in sys.argv: sp = sp[:int(sys.argv[sys.argv.index("--first") + 1])]
    todo = list(sp); bad = 0
    while todo:
        if os.environ.get("LEVEL_ZIP"):                         # a given level file (e.g. a variant made by hand)
            import glob, shutil
            ch = os.path.basename(os.path.dirname(glob.glob(os.path.join(headless.GAME, "C*", tag + ".zip"))[0]))
            path, rel = headless.private_level(ch); shutil.copy2(os.environ["LEVEL_ZIP"], path)
        else:
            path, rel = ws.level_path(tag, stock)
        g = headless.Game(rel.replace("\\", "/"), lock=True, timeout=150, cmds=["god 1", "invisible 1", "giveall"])
        try:
            g.advance(2); g.press("esc"); g.advance(1)
            used = set(); n0 = len(todo)
            while todo:
                inv = [(w, m) for w, m, a in tc.inventory(g) if w not in used and not any(s in m for s in SKIP)]
                if not inv: break
                w, m = inv[0]; used.add(w)
                sheet, x, z, surf, solid = todo.pop(0)
                tc.move(g, g.hero(), (x, surf + LIFT, z)); g.step(1)
                ws.drop(g, w)
                ys = []
                for _ in range(int(SECS * 4)):
                    g.advance(0.25)
                    if not g.alive(): break
                    ys.append(float(ws.getpos(g, w)[1][1]))
                if not ys: print("game died", flush=True); todo.insert(0, (sheet, x, z, surf, solid)); break
                end = ys[-1]; fl = end > surf - 60
                bad += fl
                print("%-34s (%7.0f %7.0f) surf %4.0f solid %5s %-14s %s end %6.0f %s"
                      % (sheet[-34:], x, z, surf, "-" if solid is None else "%.0f" % solid, m[:14], [round(v) for v in ys[1::4]], end,
                         "FLOATS" if fl else "ok"), flush=True)
            if len(todo) == n0: print("no progress, stop"); break
        finally:
            g.close()
            try: os.remove(path)
            except OSError: pass
    print("%d spots floated" % bad)

if __name__ == "__main__":
    main()
