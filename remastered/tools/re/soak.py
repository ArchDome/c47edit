"""Soak every level with all shipped plugins (c47hud, c47menu, c47turn) under random play: walk/run/sneak,
turn and look, V (views), quick keys 3/4/6, fire, item menu (PageDown + click), laptop (B) closed with Esc or
Backspace, arrows. Lockstep with real-time pauses (the plugins time things on the wall clock). 4 levels at a time.
python re/soak.py [SECONDS of game time per level=90] [--wide] [level filter ...]"""
import os, random, sys, glob, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)   # tools/re -> tools
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
headless.Game.KEYS["t"] = (0x54, 0x14)
headless.Game.KEYS.setdefault("f1", (0x70, 0x3B))   # laptop (B is c47menu's DragKey since playtest 004)
from headless import u32, wintypes, ctypes
PLUG = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")
# c47menu LAST: remote calls suspend every game thread, and a plugin worker suspended inside the loader lock (it
# loads user32 at start) would deadlock the next remote LoadLibrary (harness only - the real game never suspends)
PLUGINS = [os.path.join(PLUG, n) for n in ("c47hud.asi", "c47turn.asi", "c47menu.asi")]
WIDE = "--wide" in sys.argv          # + the third-party widescreen fix (h1w.asi + h47.ini, private copy), 1280x720
# --f5: also press F5 (c47menu checkpoint save, reads 47's inventory in every level). It writes the SHARED
# <game>\c47_checkpoint.bin - never run it alongside tests/test_checkpoint.py (clobbered its file, 2026-11-30)
F5 = "--f5" in sys.argv
args = [a for a in sys.argv[1:] if a not in ("--wide", "--f5")]
if WIDE:
    import shutil, uuid
    _d = os.path.join(headless.RUNS, "soak_" + uuid.uuid4().hex[:6]); os.makedirs(_d)
    for n in ("h1w.asi", "h47.ini"): shutil.copy2(os.path.join(os.path.dirname(TOOLS), "mod", "setup", "scripts", n), _d)
    PLUGINS = [os.path.join(_d, "h1w.asi")] + PLUGINS
SECS = float(args.pop(0)) if args and args[0].replace(".", "").isdigit() else 90.0
levels = sorted(os.path.relpath(p, headless.GAME).replace("\\", "/") for p in glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))
if args: levels = [l for l in levels if any(a in l for a in args)]

def run(rel):
    rnd = random.Random(rel)
    time.sleep(4 * (levels.index(rel) % 4))      # stagger start-ups: 4 loading the widescreen fix at once can time out
    t0 = time.time(); acts = []
    g = None
    for attempt in range(2):        # a start can time out in the harness (remote calls suspend the game's threads)
        try:
            g = headless.Game(rel, lock=True, cmds=["god 1", "giveall"], plugins=PLUGINS, timeout=120,
                              **({"res": "1280x720"} if WIDE else {}))
            break
        except Exception as e:
            err = e; time.sleep(3)
    if g is None:
        return rel, "START FAIL %s" % err
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        def pause(s):
            end = time.time() + s
            while time.time() < end: g.step(1); time.sleep(0.01)
        def click(frames):
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(frames); u32.PostMessageW(g.hwnd, 0x0202, 0, c)
        actions = {
            "walk": lambda: g.hold(rnd.choice(["forward", "back", "left", "right"]), rnd.uniform(0.3, 1.5)),
            "run": lambda: (g.key_down("run"), g.hold("forward", rnd.uniform(0.5, 1.5)), g.key_up("run")),
            "sneak": lambda: (g.key_down("sneak"), g.hold("forward", rnd.uniform(0.3, 1.0)), g.key_up("sneak")),
            "turn": lambda: (g.turn(rnd.randint(-600, 600), rnd.randint(-300, 300)), g.step(5)),
            "view": lambda: (g.press("v"), g.advance(0.5)),
            "quick": lambda: (g.press(rnd.choice(["3", "4", "6"])), pause(1.2)),
            "fire": lambda: (click(rnd.randint(3, 30)), g.advance(0.3)),
            "menu": lambda: ([g.press("pagedown") for _ in range(rnd.randint(1, 4))], click(3), g.advance(0.5)),
            "holster": lambda: (g.press("holster"), g.advance(0.5)),
            "laptop": lambda: (g.press("f1"), pause(0.6), g.press(rnd.choice(["backspace", "esc", "esc"])), pause(0.6),
                               g.press("esc") if rnd.random() < 0.3 else None, pause(0.4)),
            "arrows": lambda: ([g.press(rnd.choice(["arrowup", "arrowdown", "arrowleft", "arrowright"])) for _ in range(3)]),
            "wheel": lambda: ([(u32.PostMessageW(g.hwnd, 0x020A, ((rnd.choice([-120, 120])) & 0xffff) << 16, 0), g.step(2))
                               for _ in range(rnd.randint(1, 4))], pause(1.2)),
            "fastfwd": lambda: (g.key_down("t"), g.advance(rnd.uniform(0.5, 2.0)), g.key_up("t"), g.step(2)),
            # F5 = c47menu checkpoint save: reads 47's inventory + Items_Group templates (checkpoint.rs) in every level
            "ck_save": lambda: (g.press("f5"), pause(0.5)),
            # hold Ctrl = c47menu crouch (no crouch clips in the level = Ctrl does nothing; both paths soak)
            "crouch": lambda: (g.key_down("ctrl"), pause(0.2), g.hold(rnd.choice(["forward", "back", "left", "right"]), rnd.uniform(0.3, 1.2)),
                               g.key_up("ctrl"), pause(0.2)),
        }
        names = list(actions); weights = [6, 3, 2, 5, 2, 3, 3, 1, 1, 1, 1, 2, 1, 1 if F5 else 0, 2]
        start = g.time()
        while g.time() - start < SECS:
            if not g.alive(): return rel, "CRASH after %s" % acts[-5:]
            a = rnd.choices(names, weights)[0]; acts.append(a); actions[a]()
        g.shot(os.path.join(TOOLS, "test-results", "soak_%s.png" % os.path.basename(rel)[:-4]))
        return rel, ("OK  %d actions, %.0f s game, %.0f s wall" % (len(acts), g.time() - start, time.time() - t0)) if g.alive() \
            else "CRASH after %s" % acts[-5:]
    except Exception as e:
        return rel, "%s %s (alive %s) after %s" % (type(e).__name__, str(e)[:60], g.alive(), acts[-5:])
    finally:
        g.close()

headless.Game.KEYS.setdefault("f5", (0x74, 0x3F))
with ThreadPoolExecutor(4) as ex:
    for rel, res in ex.map(run, levels): print("%-32s %s" % (rel, res), flush=True)
# the F5 action writes <game>\c47_checkpoint.bin: don't leave it for other tests / runs
_ck = os.path.join(headless.GAME, "c47_checkpoint.bin")
if F5 and os.path.exists(_ck): os.remove(_ck)
