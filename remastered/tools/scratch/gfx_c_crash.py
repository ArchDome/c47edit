"""Scratch: test_graphics_resolution part C dies intermittently (owner's full setup through the real ASI loader,
arrow keys in the main menu). Same boot + key route with the crash catcher on; repeat until it dies and print the
exception (module + offset, stack return addresses into modules)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, test_menu_keys, gfx_common as G
RUN_ALONE = True
BARE = "--bare" in sys.argv                 # hide our c47*.asi in the test install (only h1w through the real loader)
SCR = os.path.join(headless.GAME, "scripts")
hidden = []
if BARE:
    for f in os.listdir(SCR):
        if f.startswith("c47") and f.endswith(".asi"): os.replace(os.path.join(SCR, f), os.path.join(SCR, f + ".off")); hidden.append(f)
import atexit
atexit.register(lambda: [os.replace(os.path.join(SCR, f + ".off"), os.path.join(SCR, f)) for f in hidden if os.path.exists(os.path.join(SCR, f + ".off"))])
for attempt in range(6):
    crash = []
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, res="640x480", sound=True, crash=crash)
    mods = g.p.modules()
    died = False
    try:
        G.boot(g)
        for _ in range(4):
            test_menu_keys.keys(g, "arrowright,arrowright,arrowright,enter,w1.5,arrowdown,arrowdown,enter,w1.5")
            if G.find_screen(g): break
            test_menu_keys.keys(g, "esc,w2")
    except OSError:
        died = True
    finally:
        try: g.close()
        except Exception: pass
    print("attempt %d: %s, %d exception record(s)" % (attempt + 1, "DIED" if died else "ok", len(crash)))
    def where(a):
        best = None
        for n, b in mods.items():
            if b <= a and (best is None or b > best[1]): best = (n, b)
        return "%s+%x" % (best[0], a - best[1]) if best and a - best[1] < 0x1000000 else hex(a)
    for c in crash[-3:]:
        print("   ", {k: (where(v) if isinstance(v, int) and k in ("eip", "address") else v) for k, v in c.items() if k != "stack"})
        if "stack" in c: print("    stack:", [where(v) for v in c["stack"] if isinstance(v, int)][:12])
    if died: break
