"""Check that the packaged installer exe opens its checkbox window when started without arguments.

python installer/test_exe_window.py   -> screenshot installer/test_exe_window.png, then closes the window (WM_CLOSE)
"""
import ctypes, os, subprocess, sys, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(os.path.dirname(HERE))
NAME = "C47 Remastered and Restored"
EXE = os.path.join(C47, "build", "nexus", NAME, NAME + ".exe")
u32 = ctypes.windll.user32
try: ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception: pass

def find_window(title):
    hits = []
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        buf = ctypes.create_unicode_buffer(256); u32.GetWindowTextW(h, buf, 256)
        if u32.IsWindowVisible(h) and buf.value.startswith(title): hits.append(h)
        return True
    u32.EnumWindows(cb, 0)
    return hits[0] if hits else None

def main():
    p = subprocess.Popen([EXE], cwd=os.path.dirname(EXE), creationflags=0x00000010)   # CREATE_NEW_CONSOLE, like Explorer
    h = None; t0 = time.time()
    while not h and time.time() - t0 < 60 and p.poll() is None:
        time.sleep(0.5); h = find_window("Hitman: Codename 47 - Remastered")
    if not h: print("no window; exit code", p.poll()); return
    time.sleep(1.5)
    r = wintypes.RECT(); u32.GetWindowRect(h, ctypes.byref(r)); u32.SetForegroundWindow(h); time.sleep(0.5)
    from PIL import ImageGrab
    ImageGrab.grab((r.left, r.top, r.right, r.bottom)).save(os.path.join(HERE, "test_exe_window.png"))
    print("window opened after %.1f s, %dx%d" % (time.time() - t0, r.right - r.left, r.bottom - r.top))
    u32.PostMessageW(h, 0x0010, 0, 0)                                                   # WM_CLOSE
    try: p.wait(15); print("closed, exit code", p.returncode)
    except subprocess.TimeoutExpired: print("did not close in 15 s"); p.terminate()

if __name__ == "__main__":
    main()
