"""Headless smoke test: boot levels off-screen in parallel, let them run, screenshot, report OK / CRASH / HANG /
ERROR-DIALOG. Replaces the windowed c47test.py run for routine checks (no mouse, no focus, the PC stays usable).

python re/smoke.py all|C1_4 C4_3 ... [--secs 20] [--jobs 6] [--cmd "god 1"] [--speed 4] [--plugin X.asi ...]
  --secs is GAME time; --speed N runs the game N x faster than real time (engine dt scale).
  --lock: lockstep (1/30 s per frame, vsync off, as fast as the machine renders; --speed is ignored).
Screenshots: tools/test-results/<LEVEL>_headless.png (+ a contact sheet test-results/headless_sheet.png).
"""
import glob, os, sys, time, ctypes
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE)
import headless
from headless import Game, windows_of
k32 = ctypes.windll.kernel32; u32 = ctypes.windll.user32
OUT = os.path.join(TOOLS, "test-results")

def levels(args):
    if args == ["all"] or not args:
        return sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(headless.GAME, "C*", "C?_?.zip")))
    return args

def run(level, secs, cmds, timescale, lock=False, plugins=()):
    t0 = time.time()
    try:
        g = Game(level, cmds=cmds, lock=lock, plugins=list(plugins))
    except Exception as e:
        return level, "CRASH" if "exited" in str(e) else "FAIL", "start: %s" % e, None, time.time() - t0
    try:
        if timescale and not lock: g.speed(timescale)
        boot = time.time() - t0
        status = "OK"; note = "%d scripts, up in %.1f s" % (g.scripts, boot)
        gt0 = g.time(); wall_end = time.time() + secs * 2 + 30
        while g.alive() and g.time() - gt0 < secs and time.time() < wall_end:
            if not g.alive():
                c = ctypes.c_ulong(); k32.GetExitCodeProcess(g.hproc, ctypes.byref(c))
                status, note = "CRASH", "exit 0x%08x after %.0f s" % (c.value, time.time() - t0); break
            dlg = [h for h, cls in windows_of(g.pid, g.desk) if cls == "#32770"]
            if dlg:
                buf = ctypes.create_unicode_buffer(512)
                texts = []
                @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
                def cb(h, l):
                    u32.GetWindowTextW(h, buf, 512)
                    if buf.value: texts.append(buf.value)
                    return True
                u32.EnumChildWindows(dlg[0], cb, 0)
                status, note = "ERROR-DIALOG", " | ".join(texts)[:200]; break
            if lock:                                   # lockstep: frames on demand; a frame that never ends = hang
                try: g.step(15, timeout=20)
                except TimeoutError: status, note = "HANG", "frame did not finish within 20 s"; break
                except RuntimeError: continue          # exited: reported by the alive() check above
                continue
            if g.hwnd and u32.IsHungAppWindow(g.hwnd):
                status, note = "HANG", "window not responding"; break
            time.sleep(0.5)
        img = None
        if status == "OK" or status == "HANG":
            img = g.shot(os.path.join(OUT, level + "_headless.png"))
        return level, status, note, img, time.time() - t0
    finally:
        g.close()

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    def opt(name, default, conv=str):
        if name in sys.argv:
            v = sys.argv[sys.argv.index(name) + 1]
            if v in args: args.remove(v)
            return conv(v)
        return default
    secs = opt("--secs", 20.0, float); jobs = opt("--jobs", 6, int); timescale = opt("--speed", 0.0, float)
    cmds = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--cmd"]
    plugins = [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == "--plugin"]   # e.g. the shipped .asi files
    for c in cmds + plugins:
        if c in args: args.remove(c)
    os.makedirs(OUT, exist_ok=True)
    lv = levels(args); t0 = time.time()
    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(lambda l: run(l, secs, cmds, timescale, "--lock" in sys.argv, plugins), lv))
    for k, r in enumerate(res):                # one serial retry: a frame timeout under a full parallel suite is load,
        if r[1] != "OK":                       # a real crash/hang repeats
            again = run(r[0], secs, cmds, timescale, "--lock" in sys.argv, plugins)
            if again[1] == "OK":
                again = again[:2] + ("%s (retry; first run %s: %s)" % (again[2], r[1], r[2][:80]),) + again[3:]
            res[k] = again
    for level, status, note, img, dt in res:
        print("%-6s %-12s %5.0f s  %s" % (level, status, dt, note))
    imgs = [(l, i) for l, s, n, i, d in res if i is not None]
    if len(imgs) > 1:              # one level (run_all runs one job per level, in parallel): no shared sheet to race on
        from PIL import Image, ImageDraw
        w, h = 400, 225; cols = 4; rows = (len(imgs) + cols - 1) // cols
        sheet = Image.new("RGB", (w * cols, h * rows), (20, 20, 20))
        for k, (l, i) in enumerate(imgs):
            x, y = (k % cols) * w, (k // cols) * h
            sheet.paste(i.resize((w, h)), (x, y)); ImageDraw.Draw(sheet).text((x + 6, y + 6), l, fill=(255, 255, 0))
        sheet.save(os.path.join(OUT, "headless_sheet.png"))
    bad = [r for r in res if r[1] != "OK"]
    print(("all OK" if not bad else "PROBLEMS: %d of %d" % (len(bad), len(res))) + "  (%.0f s total, %d at a time)" % (time.time() - t0, jobs))
    sys.exit(1 if bad else 0)

if __name__ == "__main__":
    main()
