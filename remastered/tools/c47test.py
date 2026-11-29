"""Fast level smoke test for Hitman: Codename 47 (windowed).

python c47test.py LEVEL [LEVEL ...] [--wait 25] [--weapons] [--keep]
  LEVEL     e.g. C1_1, C4_3, C5_1 (or a path relative to the game folder)
  --wait    seconds to let the level run after the window appears
  --weapons N  step through N weapon-menu entries (mouse wheel) and capture the HUD each time
  --keep    leave the last game running (default: close it)

Boots straight into the level via Hitman.ini "DefaultScene" (restored right after launch, so normal
play is unaffected), puts the window at the top-left of the primary monitor, and reports
OK / CRASH (process exited) / HANG (not responding) / ERROR-DIALOG, with screenshots in
C47/tools/test-results/.
"""
import argparse, ctypes, glob, os, subprocess, sys, time
from ctypes import wintypes

GAME = os.environ.get("C47_GAME", os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "Hitman Codename 47 TEST"))
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "test-results")
DRIVER = os.path.join(HERE, "game-driver", "drive.py")
u32 = ctypes.windll.user32
u32.SetProcessDPIAware()

def level_path(name):
    if name.lower().endswith(".zip"): return name
    hits = glob.glob(os.path.join(GAME, "C*_*", name + ".zip"))
    if not hits: sys.exit("no level zip for %s" % name)
    return os.path.relpath(hits[0], GAME)

CMDS = []   # console commands run at startup via Hitman.ini "ConsoleCmd" (e.g. "god 1")
def set_default_scene(scene):
    ini = os.path.join(GAME, "Hitman.ini")
    lines = [l for l in open(ini, encoding="latin-1").read().splitlines()
             if not l.strip().lower().startswith(("defaultscene", "consolecmd"))]
    if scene:
        lines.append("DefaultScene " + scene)
        lines += ["ConsoleCmd " + c for c in CMDS]
    open(ini, "w", encoding="latin-1", newline="\r\n").write("\n".join(lines) + "\n")

def game_pids():
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hitman.exe", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    return [int(l.split(",")[1].strip('"')) for l in out.splitlines() if "hitman" in l.lower()]

def kill():
    """Close the game: WM_CLOSE to its windows first, then TerminateProcess if it hangs on (no taskkill)."""
    k32 = ctypes.windll.kernel32
    pids = game_pids()
    for pid in pids:
        for h, _, _ in windows_of(pid):
            u32.PostMessageW(h, 0x0010, 0, 0)                      # WM_CLOSE
    t0 = time.time()
    while pids and time.time() - t0 < 4.0:
        time.sleep(0.25); pids = [p for p in pids if p in game_pids()]
    for pid in pids:
        h = k32.OpenProcess(0x0001 | 0x00100000, False, pid)       # PROCESS_TERMINATE | SYNCHRONIZE
        if h:
            k32.TerminateProcess(h, 0); k32.WaitForSingleObject(h, 5000); k32.CloseHandle(h)
    time.sleep(1.0)

def windows_of(pid):
    found = []
    p = wintypes.DWORD()
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        u32.GetWindowThreadProcessId(h, ctypes.byref(p))
        if p.value == pid and u32.IsWindowVisible(h):
            buf = ctypes.create_unicode_buffer(256); u32.GetWindowTextW(h, buf, 256)
            cls = ctypes.create_unicode_buffer(256); u32.GetClassNameW(h, cls, 256)
            found.append((h, buf.value, cls.value))
        return True
    u32.EnumWindows(cb, 0)
    return found

def hung(h):
    return bool(u32.IsHungAppWindow(h))

def driver(*args):
    r = subprocess.run([sys.executable, DRIVER] + list(args), capture_output=True, text=True, cwd=os.path.dirname(DRIVER))
    return (r.stdout + r.stderr).strip()

def test(level, wait, weapons):
    scene = level_path(level)
    tag = os.path.splitext(os.path.basename(scene))[0]
    kill()
    set_default_scene(scene)
    t0 = time.time()
    proc = subprocess.Popen([os.path.join(GAME, "hitman.exe")], cwd=GAME)
    try:
        time.sleep(6)
    finally:
        set_default_scene(None)           # restore immediately; the game has read its ini by now
    status, detail = "OK", ""
    win = None
    deadline = time.time() + 60
    while time.time() < deadline:
        if proc.poll() is not None:
            status, detail = "CRASH", "exited with code %s during load" % proc.returncode; break
        ws = windows_of(proc.pid)
        dialogs = [w for w in ws if w[2] == "#32770"]
        if dialogs:
            status, detail = "ERROR-DIALOG", " | ".join(w[1] for w in dialogs); break
        main = [w for w in ws if w[2] != "#32770"]
        if main: win = main[0][0]; break
        time.sleep(1)
    if status == "OK" and win is None:
        status, detail = "HANG", "no window after 60s"
    if status == "OK":
        driver("place")
        end = time.time() + wait
        while time.time() < end:
            time.sleep(2)
            if proc.poll() is not None:
                status, detail = "CRASH", "exited with code %s after %.0fs" % (proc.returncode, time.time() - t0); break
            ws = windows_of(proc.pid)
            if any(w[2] == "#32770" for w in ws):
                status, detail = "ERROR-DIALOG", " | ".join(w[1] for w in ws if w[2] == "#32770"); break
    if status == "OK":
        if hung(win):
            time.sleep(10)
            if hung(win): status, detail = "HANG", "window not responding"
    os.makedirs(OUT, exist_ok=True)
    shots = []
    if status in ("OK", "HANG", "ERROR-DIALOG") and proc.poll() is None:
        driver("shot", "x"); src = os.path.join(os.path.dirname(DRIVER), "x.png")
        dst = os.path.join(OUT, tag + "_ingame.png"); os.replace(src, dst); shots.append(dst)
        if weapons and status == "OK":
            from PIL import Image
            strip = []
            for i in range(weapons):
                driver("wheel", "1", "0.8", "w")
                im = Image.open(os.path.join(os.path.dirname(DRIVER), "w.png"))
                k = im.width / 1280.0
                strip.append(im.crop((int(925 * k), 0, im.width, int(128 * k))))
            sheet = Image.new("RGB", (strip[0].width, strip[0].height * len(strip)))
            for i, s in enumerate(strip): sheet.paste(s, (0, i * strip[0].height))
            dst = os.path.join(OUT, tag + "_weapons.png"); sheet.save(dst); shots.append(dst)
    print("%-6s %-13s %5.0fs  %s  %s" % (tag, status, time.time() - t0, detail, " ".join(os.path.basename(s) for s in shots)), flush=True)
    return status, proc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("levels", nargs="+")
    ap.add_argument("--wait", type=float, default=25)
    ap.add_argument("--weapons", type=int, default=0, help="step N entries through the weapon menu and capture each")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--cmd", action="append", default=[], help='console command at startup, e.g. --cmd "god 1"')
    a = ap.parse_args()
    CMDS[:] = a.cmd
    if a.levels == ["all"]:
        a.levels = sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(GAME, "C*_*", "C?_?.zip")))
    proc = None
    try:
        for lv in a.levels:
            _, proc = test(lv, a.wait, a.weapons)
    finally:
        set_default_scene(None)
        if not a.keep: kill()

if __name__ == "__main__":
    main()
