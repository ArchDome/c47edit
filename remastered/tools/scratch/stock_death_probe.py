"""Stock game, NO plugins: kill 47 in --level (default C0_1) and screenshot the aftermath (does the death screen / laptop show?). RUN_ALONE."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import test_saves as ts
import test_saves_all_levels as A
level = sys.argv[sys.argv.index("--level") + 1] if "--level" in sys.argv else "C0_1"
g = headless.Game(None, cmds=[], lock=True, timeout=240, own_profile=True, plugins=[])
try:
    A.to_level(g, A.ROW[level], A.has_laptop(level))
    g.advance(10)
    g.shot(os.path.join(TOOLS, "test-results", "sd_%s_0.png" % level))
    h = g.hero(); print("hero", hex(h))
    import struct
    die = g.p.modules()["hitmandlc.dlc"] + (A.tc.DIE - 0x0fcc0000)
    code = bytes([0xb9]) + struct.pack("<I", h) + bytes([0xb8]) + struct.pack("<I", die) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])
    import time, subprocess
    try: g.game_thread_call(g.remote.alloc(code), 0)
    except OSError as e: print('step failed', e); time.sleep(3); print(subprocess.run(['tasklist','/FI','PID eq %d' % g.p.pid],capture_output=True,text=True).stdout[-200:]); raise SystemExit
    for i in range(8):
        time.sleep(4)
        try: print(i*4, "alive:", g.p.read(g.p.modules()["hitmandlc.dlc"] + 0x1000, 4) is not None, "log:", [l.rstrip()[-90:] for l in g.take_log()[-3:]])
        except Exception as e: print(i*4, "err", e)
    raise SystemExit
    for t in (3, 8, 15, 25):
        g.advance(t if t == 3 else 5 if t == 8 else 7 if t == 15 else 10)
        g.shot(os.path.join(TOOLS, "test-results", "sd_%s_%d.png" % (level, t)))
        if "--enter" in sys.argv: g.press("enter")
    print("log tail:", [l.rstrip()[-110:] for l in g.take_log()[-8:]])
finally:
    try: g.close()
    except Exception: pass
    shutil.rmtree(ts.SAVES, ignore_errors=True)
