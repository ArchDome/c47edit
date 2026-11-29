"""Scratch: main menu + in-game menu (Esc in a mission started the real way) - screenshots + pushed scenes.
python scratch/try_options.py main [X,Y ...]     main menu, then click each point (a shot after each)
python scratch/try_options.py ingame [X,Y ...]   C1_1 via level list + laptop power button, Esc, then the clicks
python scratch/try_options.py ... --keys k1,k2   press keys instead of / after the clicks (w1.5 = wait)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
OUT = os.path.join(TOOLS, "test-results", "options"); os.makedirs(OUT, exist_ok=True)
mode = sys.argv[1]
keys = sys.argv[sys.argv.index("--keys") + 1].split(",") if "--keys" in sys.argv else []
patches = []
if "--gfx" in sys.argv:                  # Graphics button: "jle (enabled)" after the scene-count check -> always enabled
    import pe_util
    b = pe_util.Bin(os.path.join(headless.GAME, "HitmanDlc.dlc")); va = 0xfd2bf90
    assert b.data[b.rva(va)] == 0x7e, hex(b.data[b.rva(va)])
    patches = [("hitmandlc.dlc", b.rva(va), bytes([0xEB]))]
g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, patches=patches)
n = [0]
def shot(tag):
    n[0] += 1
    try: g.shot(os.path.join(OUT, "%s_%02d_%s.png" % (mode, n[0], tag)))
    except Exception as e: print("shot %s failed: %s" % (tag, e))
INI = os.path.join(headless.GAME, "Hitman.ini")
before = {p: open(p, encoding="latin-1").read() for p in (INI, g.ini)}
mt = os.path.getmtime(INI)
def snap():
    out = {}
    for d, ds, fs in os.walk(headless.GAME):
        ds[:] = [x for x in ds if x not in ("headless_runs",)]
        for f in fs:
            p = os.path.join(d, f)
            try: out[p] = os.path.getmtime(p)
            except OSError: pass
    return out
files0 = snap()
try:
    g.capture_log()
    if mode == "main":
        for s in "w3,esc,w3,esc,w4,esc,w4,esc,w4".split(","):
            g.advance(float(s[1:])) if s.startswith("w") else g.press(s)
    else:
        lvl = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C1_2"
        g.menu_start_level(lvl); g.menu_click(503, 413); g.advance(10)
        g.hold("forward", 2.0); g.advance(0.5)
        print("before options: time %.1f, 47 at %s" % (g.time(), [round(v) for v in g.hero_pos()]))
        shot("mission"); g.press("esc"); g.advance(1.5)
    shot("start")
    for a in (x for x in sys.argv[2:] if "," in x and not x.startswith("w") and x not in keys):
        if a == sys.argv[-1] and keys: break
        v = list(map(int, a.split(",")))
        if len(v) == 4: g.menu_drag(*v); g.advance(1.5); shot("drag_%d_%d_%d_%d" % tuple(v)); continue
        x, y = v; g.menu_click(x, y); g.advance(1.5); shot("click_%d_%d" % (x, y))
    for k in keys:
        if k.startswith("w"): g.advance(float(k[1:]))
        else: g.press(k); g.step(10); shot("key_" + k)
    for l in g.take_log():
        if "Scene" in l or "rror" in l or "ptions" in l: print(l.strip()[:160])
    print("alive", g.alive(), "time %.1f" % g.time())
    try: print("hero", hex(g.hero()), [round(v) for v in g.hero_pos()])
    except Exception as e: print("hero: none", e)
    import difflib
    for p, old in before.items():
        new = open(p, encoding="latin-1").read()
        d = list(difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0))
        print("== %s: %s" % (os.path.basename(p), "changed" if d else "unchanged"), "\n".join(d[2:40]))
    print("Hitman.ini mtime changed:", os.path.getmtime(INI) != mt)
    files1 = snap()
    print("files written:", [os.path.relpath(p, headless.GAME) for p in files1 if files0.get(p) != files1[p]])
finally:
    real = g.ini; g.ini = real + ".gone"           # keep the run ini through close() to see what exit writes
    g.close()
    import difflib
    d = list(difflib.unified_diff(before[real].splitlines(), open(real, encoding="latin-1").read().splitlines(),
                                  lineterm="", n=0))
    print("run ini after exit:", "changed" if d else "unchanged"); print("\n".join(d[2:40]))
    os.remove(real)
