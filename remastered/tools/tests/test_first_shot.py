"""Automated headless test: first-shot accuracy (c47menu FirstShotAccurate, switch first_shot_accuracy).

C1_2, giveall, silenced Silverballer, first person, aim held still. Five shots 1.5 s apart; each shot's initial ray
direction is read where the projectile casts it (scene vfunc 0x3c0 called from HitmanDlc 0xfdd7123, like
test_first_person_aim). Runs:
  default ini (pause 0.8 s): every shot is a "first shot" -> shots 2-5 go the same way within the view's own drift (< 0.1 deg; spread is 0.3-0.6) (shot 1 may sit apart:
                             the first-person view settles after the first shot), and the plugin counted 5 exact shots;
  FirstShotPauseMs=100000:   only the first shot is exact, the others get the weapon's spread -> they scatter;
  no plugin:                 all scatter.
"""
import os, struct, sys, threading, time, shutil, ctypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, watch
from test_quick_items import to_row
os.environ["C47_CRASHLOG"] = "0"     # this test attaches its own debugger (watch.trace_calls): one per process
from headless import u32, wintypes
import numpy as np

ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
MUTATE = [("ini", "c47menu", "Menu", "FirstShotAccurate", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True        # mouse input + breakpoints

def run(plugin, ini=None):
    plugins = []
    if plugin:
        d = os.path.join(TOOLS, "test-results", "firstshot_%s" % ("ini" if ini else "default")); os.makedirs(d, exist_ok=True)
        shutil.copy2(ASI, d)
        with open(os.path.join(d, "c47menu.ini"), "w") as f: f.write("[Menu]\n" + (ini or ""))
        plugins = [os.path.join(d, "c47menu.asi")]
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1", "giveall"], plugins=plugins)
    try:
        g.advance(2)
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); c = ((r.bottom // 2) << 16) | (r.right // 2)
        to_row(g, "GunBeretta92Silenced")     # by name: the 3rd row became the syringe (8d61930e, 2026-12-23)
        u32.PostMessageW(g.hwnd, 0x0201, 1, c); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, c); g.advance(2)
        if plugin: g.press("f1"); g.advance(2)
        si = g.sysinterface(); scene = g.p.u32(g.p.u32(si + 0x59) + 0x10a); fn = g.p.u32(g.p.u32(scene) + 0x3c0)
        shot_ret = g.p.modules()["hitmandlc.dlc"] + (0xfdd7123 - 0xfcc0000)
        dirs = []
        for k in range(5):
            res = []
            t = threading.Thread(target=lambda: res.extend(watch.trace_calls(g.pid, fn, nargs=3, secs=1.6, deref=(0, 24))))
            t.start(); time.sleep(0.5)
            u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)
            u32.PostMessageW(g.hwnd, 0x0201, 1, c)
            for _ in range(6): g.step(2)
            u32.PostMessageW(g.hwnd, 0x0202, 0, c)
            t.join()
            rays = [np.array(struct.unpack("<6f", ray)[3:]) for ret, a, e, ray in res if ret == shot_ret]
            if rays: dirs.append(rays[0] / np.linalg.norm(rays[0]))
            g.advance(1.5)
        if len(dirs) < 4: return None
        # shot 1 can sit apart (the view settles after the first shot): spread of shots 2-5 around their mean
        later = dirs[1:]; m = np.mean(later, axis=0); m /= np.linalg.norm(m)
        dev = [float(np.degrees(np.arccos(np.clip(d @ m, -1, 1)))) for d in later]
        if plugin:
            k = g.plugin_call(plugins[0], "c47menu_firstshots")          # read at the end: no input follows
            dev.append(-k)                                               # (negative = number of exact first shots)
        return dev
    finally:
        g.close()

def main():
    a = run(True); b = run(True, "FirstShotPauseMs=100000\n"); c = run(False)
    fmt = lambda v: "?" if v is None else " ".join(("%.3f" % x) if x >= 0 else ("[%d exact]" % -x) for x in v)
    print("shots 2-5 off their mean (deg) - first-shot rule: %s | only the first exact: %s | stock: %s" % (fmt(a), fmt(b), fmt(c)))
    sp = lambda v: max(x for x in v if x >= 0)
    ok = (a is not None and b is not None and c is not None and sp(a) < 0.1 and sp(a) * 3 < sp(c) and sp(b) > 0.15 and sp(c) > 0.15
          and a[-1] <= -5 and b[-1] == -1)
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
