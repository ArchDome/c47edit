"""Closed-loop driver for Hitman C47 running windowed.
Usage: python -I drive.py <cmd> [args]
  shot NAME              screenshot game client area -> NAME.png
  goto X Y               move game cursor tip to client pixel (X,Y), verified by screenshots
  click X Y              goto then left click
  key VK                 press a virtual key (hex like 0x1B or decimal)
"""
import ctypes, sys, time, os
from ctypes import wintypes
from PIL import ImageGrab, ImageChops

HERE = os.path.dirname(os.path.abspath(__file__))
u32 = ctypes.windll.user32
u32.SetProcessDPIAware()

class MI(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("data", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("extra", ctypes.c_void_p)]
class KI(ctypes.Structure):
    _fields_ = [("vk", wintypes.WORD), ("scan", wintypes.WORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("extra", ctypes.c_void_p)]
class U(ctypes.Union):
    _fields_ = [("mi", MI), ("ki", KI), ("pad", ctypes.c_byte * 32)]
class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", U)]

def send(inp):
    u32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

def mouse(dx, dy, flags):
    i = INPUT(type=0); i.u.mi = MI(dx, dy, 0, flags, 0, None); send(i)

def key(vk, up=False):
    scan = u32.MapVirtualKeyW(vk, 0)
    i = INPUT(type=1); i.u.ki = KI(0, scan, 0x8 | (0x2 if up else 0), 0, None); send(i)

def game_hwnd():
    found = []
    pid = wintypes.DWORD()
    import subprocess
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq hitman.exe", "/FO", "CSV", "/NH"],
                         capture_output=True, text=True).stdout
    if "hitman" not in out.lower():
        sys.exit("GAME NOT RUNNING")
    gpid = int(out.split(",")[1].strip('"'))
    @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        u32.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value == gpid and u32.IsWindowVisible(h):
            found.append(h)
        return True
    u32.EnumWindows(cb, 0)
    return found[0]

H = game_hwnd()

def focus():
    if u32.GetForegroundWindow() == H:
        return
    fg = u32.GetForegroundWindow()
    ft = u32.GetWindowThreadProcessId(fg, None)
    me = ctypes.windll.kernel32.GetCurrentThreadId()
    u32.AttachThreadInput(me, ft, True)
    u32.ShowWindow(H, 9); u32.BringWindowToTop(H); u32.SetForegroundWindow(H)
    u32.AttachThreadInput(me, ft, False)
    time.sleep(0.4)

def client_box():
    r = wintypes.RECT(); u32.GetClientRect(H, ctypes.byref(r))
    p = wintypes.POINT(0, 0); u32.ClientToScreen(H, ctypes.byref(p))
    return (p.x, p.y, p.x + r.right, p.y + r.bottom)

def shot(name=None):
    im = ImageGrab.grab(bbox=client_box(), all_screens=True).convert("RGB")
    if name:
        im.save(os.path.join(HERE, name + ".png"))
    return im

def steps(dx, dy, s=3):
    """Move by (dx,dy) raw units in fixed small diagonal-capable steps."""
    sx = sy = 0
    while sx != dx or sy != dy:
        mx = max(-s, min(s, dx - sx)); my = max(-s, min(s, dy - sy))
        mouse(mx, my, 1); sx += mx; sy += my
        time.sleep(0.004)

def home():
    for _ in range(40):
        mouse(-100, -100, 1); time.sleep(0.01)
    time.sleep(0.15)

def locate(ref, cur, near=None, r=140):
    """Cursor tip = top-left of the diff between a cursor-in-corner frame and the current frame.
    near=(x,y) limits the search to a window around the expected spot (ignores animated backgrounds)."""
    d = ImageChops.difference(ref, cur).convert("L").point(lambda v: 255 if v > 50 else 0)
    w, h = d.size
    d.paste(0, (0, 0, 40, 40))           # ignore the parked cursor in the corner
    ox = oy = 0
    if near is not None:
        ox, oy = max(0, int(near[0]) - r), max(0, int(near[1]) - r)
        d = d.crop((ox, oy, min(w, int(near[0]) + r), min(h, int(near[1]) + r)))
    bb = d.getbbox()
    if not bb or (bb[2] - bb[0]) > 60 or (bb[3] - bb[1]) > 60:
        return None, bb
    return (bb[0] + ox, bb[1] + oy), bb

def goto(x, y, tol=8):
    focus()
    home(); ref = shot()
    gain = 0.55                            # px per raw unit (initial guess, refined)
    pos = (0, 0)
    for it in range(8):
        ex, ey = x - pos[0], y - pos[1]
        if abs(ex) <= tol and abs(ey) <= tol:
            return pos
        steps(int(ex / gain), int(ey / gain))
        time.sleep(0.25)
        cur = shot()
        new, bb = locate(ref, cur)
        if new is None:                      # animated background: search near where we aimed
            new, bb = locate(ref, cur, near=(x, y), r=160)
        if new is None:
            print("cursor not found (bbox %s); screen probably changed" % (bb,)); return None
        moved = max(abs(new[0] - pos[0]), abs(new[1] - pos[1]))
        want = max(abs(ex), abs(ey))
        if moved > 10 and want > 10:
            gain = max(0.2, min(2.0, gain * moved / want))
        pos = new
        print("iter %d at %s (gain %.2f)" % (it, pos, gain))
    return pos

def click():
    mouse(0, 0, 2); time.sleep(0.2); mouse(0, 0, 4)

if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "shot":
        focus(); shot(sys.argv[2]); print("saved", sys.argv[2])
    elif cmd in ("goto", "click"):
        x, y = int(sys.argv[2]), int(sys.argv[3])
        pos = goto(x, y)
        print("cursor at", pos)
        if cmd == "click" and pos is not None:
            click(); time.sleep(float(sys.argv[4]) if len(sys.argv) > 4 else 2.0)
        shot(sys.argv[5] if len(sys.argv) > 5 else "last"); print("saved shot")
    elif cmd == "hold":                     # hold a key for N seconds, screenshot every second: hold VK SECONDS NAME
        focus(); vk = int(sys.argv[2], 0); secs = float(sys.argv[3]); name = sys.argv[4] if len(sys.argv) > 4 else "hold"
        key(vk); t0 = time.time(); i = 0
        while time.time() - t0 < secs:
            time.sleep(1.0); i += 1; shot("%s_%02d" % (name, i))
        key(vk, True); time.sleep(0.5); shot("last"); print("held", i)
    elif cmd == "type":                     # type text (letters, digits, space) then optional Enter
        focus(); text = sys.argv[2]
        for ch in text:
            vk = u32.VkKeyScanW(ord(ch)) & 0xFF; shift = (u32.VkKeyScanW(ord(ch)) >> 8) & 1
            if shift: key(0x10)
            key(vk); time.sleep(0.08); key(vk, True)
            if shift: key(0x10, True)
            time.sleep(0.08)
        if "--enter" in sys.argv: key(0x0D); time.sleep(0.05); key(0x0D, True)
        time.sleep(1.0); shot("last"); print("typed")
    elif cmd == "wheel":
        focus(); n = int(sys.argv[2])
        for _ in range(abs(n)):
            i = INPUT(type=0); i.u.mi = MI(0, 0, ctypes.c_uint32(-120 if n > 0 else 120).value, 0x0800, 0, None); send(i)
            time.sleep(0.4)
        time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 1.5)
        shot(sys.argv[4] if len(sys.argv) > 4 else "last"); print("saved shot")
    elif cmd == "clickhere":
        focus(); click(); time.sleep(float(sys.argv[2]) if len(sys.argv) > 2 else 2.0)
        shot(sys.argv[3] if len(sys.argv) > 3 else "last"); print("saved shot")
    elif cmd == "move":
        focus(); steps(int(sys.argv[2]), int(sys.argv[3])); time.sleep(0.3); shot("last"); print("saved shot")
    elif cmd == "rawgoto":
        # open-loop: home, then the exact step pattern that hit "Start game" at raw (921,640)
        focus(); home()
        dx, dy = int(sys.argv[2]), int(sys.argv[3]); n = max(1, -(-max(dx, dy) // 20))
        for _ in range(n):
            mouse(int(dx / n), int(dy / n), 1); time.sleep(0.015)
        time.sleep(0.4); shot(sys.argv[4] if len(sys.argv) > 4 else "last"); print("saved shot")
    elif cmd in ("place", "refocus"):
        if cmd == "place":
            u32.SetWindowPos(H, 0, 0, 0, 0, 0, 0x0001 | 0x0004); time.sleep(0.5)
        # bounce focus so the game re-clips its mouse to the new window position
        sh = u32.GetShellWindow(); me = ctypes.windll.kernel32.GetCurrentThreadId()
        ft = u32.GetWindowThreadProcessId(u32.GetForegroundWindow(), None)
        u32.AttachThreadInput(me, ft, True); u32.SetForegroundWindow(sh); u32.AttachThreadInput(me, ft, False)
        time.sleep(0.6); focus(); time.sleep(0.5)
        pt = wintypes.POINT(); u32.GetCursorPos(ctypes.byref(pt)); shot("last"); print(cmd, "os cursor", pt.x, pt.y)
    elif cmd == "key":
        focus(); vk = int(sys.argv[2], 0); key(vk); time.sleep(0.15); key(vk, True)
        time.sleep(float(sys.argv[3]) if len(sys.argv) > 3 else 2.0); shot("last"); print("saved shot")
