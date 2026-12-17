"""Print the plugin's post-load diff report for a level: real route in, 10 s settle, F5, 47 walks off, F9, wait for the report.
  python tools/scratch/diff_report_probe.py [--level C1_4]   (read-only; RUN_ALONE; one game)"""
import glob, os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_all_levels as A
import test_saves_alert as ta
WATCH = tuple(os.environ.get('WATCH', 'Sewer,GuardQ12,GuardQ13,HallRoomCorr4').split(','))
LONG = [float(x) for x in os.environ.get('LONG', '').split(',') if x]


def watch(g, tag):
    if os.environ.get('HERO'):
        try: print('  %-8s 47 %s health %d' % (tag, [int(x) for x in g.hero_pos()], __import__('struct').unpack('<i', g.p.read(g.hero() + 0x3024, 4))[0]))
        except Exception as e: print('  %-8s 47 ?' % tag, e)
    for nm, t in tc.chars(g).items():
        if any(w in nm for w in WATCH):
            p = A.pos(g, t)
            print('  %-8s %-40s %s %s' % (tag, nm[:40], None if p is None else [int(x) for x in p], ta.state(g, t)))


def main():
    level = "C1_4"
    if "--level" in sys.argv: level = sys.argv[sys.argv.index("--level") + 1]
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[A.ASI])
    call = lambda name, *a: g.plugin_call(A.ASI, name, a)
    manual = [0]
    try:
        A.to_level(g, A.ROW[level], A.has_laptop(level))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, float(os.environ.get("SETTLE", "10")))
        if os.environ.get("NOLOAD"):                 # reference: the same watch on a mission that is never loaded
            tt = 10.0
            for x in LONG:
                tc.run(g, x - tt); tt = x; watch(g, "+%ds" % x)
            return
        watch(g, "save"); g.press("f5"); tc.run(g, 1.5); print("  after F5: dbg %#x state %#x msg %#x laptop_up %d shots %#x" % (call("c47menu_sv_dbg"), call("c47menu_sv_state"), call("c47menu_sv_msg"), call("c47menu_laptop_up"), call("c47menu_sv_shots")), call("c47menu_sv_f5")); print("  f5 stage", call("c47menu_sv_f5"))
        sp = np.array(g.hero_pos())
        for k in ("forward", "back", "left", "right"):
            g.hold(k, 2.5); tc.run(g, 0.5)
            if np.linalg.norm(np.array(g.hero_pos()) - sp) > 100: break
        if os.environ.get("SKIP"): call("c47menu_sv_skip", int(os.environ["SKIP"]))
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9"); tc.run(g, 0.3)
        A.wait_load(g, call, loads0, level, A.has_laptop(level), manual)
        tc.run(g, 1.0); g._hero = 0
        tc.run(g, 1.0); watch(g, "+2s"); tc.run(g, 4.0); watch(g, "+6s"); tc.run(g, 4.0); watch(g, "+10s"); print("  sv_pw %#x" % call("c47menu_sv_pw")); tc.run(g, 4.0)
        tt = 14.0
        for x in LONG:
            tc.run(g, x - tt); tt = x; watch(g, "+%ds" % x)
        if os.environ.get("REQPATH"):      # does the engine's own path request (vfunc 0x85c) set a stuck NIF-walker going?
            import struct
            nm_, t_ = next((n, t) for n, t in tc.chars(g).items() if os.environ["REQPATH"] in n)
            p0 = A.pos(g, t_); to = p0 + np.array([500.0, 0, 0])
            buf = g.remote.alloc(struct.pack("<6f", *p0, *to))
            f = g.p.u32(g.p.u32(t_) + 0x85c)
            print("  path before: %#x observer %#x" % (g.p.u32(t_ + 0x8c5), g.p.u32(t_ + 0xa43)))
            g.game_thread_call(g.remote.alloc(bytes([0xb9]) + struct.pack("<I", t_) + bytes([0x68]) + struct.pack("<I", buf + 12) + bytes([0x68]) + struct.pack("<I", buf) + bytes([0xb8]) + struct.pack("<I", f) + bytes([0xff, 0xd0, 0xc2, 0x04, 0x00])), 0)
            for k in range(6):
                tc.run(g, 2.0); print("  +%d s: path %#x pos %s state %s" % (2 * k + 2, g.p.u32(t_ + 0x8c5), [int(x) for x in A.pos(g, t_)], ta.state(g, t_)))
        fs = sorted(glob.glob(os.path.join(ts.SAVES, "**", "*98.diff.txt"), recursive=True) + glob.glob(os.path.join(headless.GAME, "Feedback", "load_diff_*.txt")), key=os.path.getmtime)
        print("reports:", fs)
        if fs: print(open(fs[-1], errors="replace").read())
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)


if __name__ == "__main__":
    main()
