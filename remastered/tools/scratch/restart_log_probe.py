"""C1_1 (or --level X): the engine log of the FIRST mission start vs the log of the restart behind an F9, filtered to scene /
cut-sequence / hero placement lines. Read-only; RUN_ALONE; one game.   python tools/scratch/restart_log_probe.py [--level C1_1]"""
import os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as A

KEEP = re.compile(os.environ.get("KEEPRE", r"cene|CutSeq|cs on|HM pos|Hitman|HitmanArrive|Starting|Terminate|Intro|Mission objective|Setting"), re.I)


def show(tag, lines):
    print("== %s (%d lines, filtered)" % (tag, len(lines)))
    for l in lines:
        l = l.rstrip()
        if KEEP.search(l) and "Compiling" not in l and "Linking" not in l: print("   " + l[-150:])


def main():
    level = "C1_1"
    if "--level" in sys.argv: level = sys.argv[sys.argv.index("--level") + 1]
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[A.ASI])
    call = lambda name, *a: g.plugin_call(A.ASI, name, a)
    manual = [0]
    try:
        A.to_level(g, A.ROW[level], A.has_laptop(level))
        show("first start", g.take_log())
        if os.environ.get('SHOT'): g.shot(os.path.join(TOOLS, 'test-results', 'rl_%s_first.png' % level)); tc.run(g, 5.0); g.shot(os.path.join(TOOLS, 'test-results', 'rl_%s_first5.png' % level))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 10.0 + float(os.environ.get('PRE', '0')))
        g.take_log(); g.press("f5"); tc.run(g, 1.5)
        if os.environ.get("WALK"):
            sp = np.array(g.hero_pos())
            for k in ("forward", "back", "left", "right"):
                g.hold(k, 2.5); tc.run(g, 0.5)
                if np.linalg.norm(np.array(g.hero_pos()) - sp) > 100: break
            print("walked to", g.hero_pos())
        if os.environ.get('SHOT'): call('c47menu_ck_no_curtain', 1)
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        acc = []
        if os.environ.get("WL"):
            print("wait_load ->", A.wait_load(g, call, loads0, level, A.has_laptop(level), manual))
            g._hero = 0
            for t in (2, 10, 30):
                tc.run(g, t if t == 2 else t - 2 if t == 10 else 20); g._hero = 0; print("47 at +%ds" % t, g.hero_pos())
            return
        for i in range(160):
            tc.run(g, 0.5); acc += g.take_log()
            if os.environ.get('KEYS') and i in (24, 40): g.press(os.environ['KEYS'])
            if os.environ.get('SHOT') and i in (8, 30, 60, 100): g.shot(os.path.join(TOOLS, 'test-results', 'rl_%s_%d.png' % (level, i)))
            if os.environ.get('LC') and i % 20 == 5:
                lc = call('c47menu_lc'); print('  lc=%x' % lc, [hex(int.from_bytes(g.p.read(lc + 0x3d0 + k, 4), 'little')) for k in (0, 4)] if lc else None, 'dbg', hex(call('c47menu_respawn_dbg')))
            if os.environ.get('BTN') and i % 10 == 5:
                buf = g.remote.alloc(bytes(1024)); nb = call('c47menu_shown_buttons', buf, 1024)
                try: print('  t=%.1f nbtn=%s %s rs=%x state=%x dbg=%x err=%x hero=%x hp=%x lm=%x old=%x gms=%d' % (i*0.5, nb, g.p.read(buf, 300).split(bytes(1))[0], call('c47menu_rs'), call('c47menu_sv_state'), call('c47menu_sv_dbg'), call('c47menu_sv_err'), call('c47menu_ck_dbg2',0), call('c47menu_ck_dbg2',1), call('c47menu_ck_dbg2',2), call('c47menu_ck_dbg2',3), call('c47menu_ck_dbg2',4)) + ' n=%d' % call('c47menu_ck_dbg2',5))
                except Exception as e: print('btn err', e)
            if i > 20 and (call("c47menu_sv_state") >> 28) == 0 and ((call("c47menu_sv_dbg") >> 8) & 0xff) > loads0: break
        show("restart behind F9", acc)
        print("47 now", g.hero_pos() if True else "")
    except OSError:
        try: g._crash_report()
        except Exception as e: print('crash report failed', e)
        [print('  L', l.rstrip()[-150:]) for l in acc[-12:] + g.take_log()[-12:]]
        raise
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)


if __name__ == "__main__":
    main()
