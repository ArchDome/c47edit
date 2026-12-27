"""Test (no game): the installer's window as a player sees it, drawn on the hidden test desktop (nothing shows on screen).

Builds c47rr_gui.App on a private copy of mod/features.ini, checks that every switch but the hidden ones has its row with
the name from c47rr_labels.py, that no text is cut off at the right edge, and that saving the switches changes only the
one that was clicked. Pictures of the whole list: tools/test-results/installer_window/*.png.
--stock: a switch without a name is added to the copy: expected FAIL.  exit 0 = pass
"""
import ctypes, glob, os, shutil, sys, tempfile, types
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
for d in ("re", "installer"): sys.path.insert(0, os.path.join(TOOLS, d))
import headless

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
OUT = os.path.join(TOOLS, "test-results", "installer_window")

def shot(root, path):
    """PrintWindow into a PNG (a hidden desktop has no screen to copy from)."""
    from PIL import Image
    u, g = ctypes.windll.user32, ctypes.windll.gdi32
    for f in (u.GetDC, u.GetParent, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject): f.restype = ctypes.c_void_p
    hwnd = ctypes.c_void_p(u.GetParent(ctypes.c_void_p(root.winfo_id()))); r = wintypes.RECT(); u.GetWindowRect(hwnd, ctypes.byref(r))
    w, h = r.right - r.left, r.bottom - r.top
    dc = ctypes.c_void_p(u.GetDC(None)); mem = ctypes.c_void_p(g.CreateCompatibleDC(dc)); bmp = ctypes.c_void_p(g.CreateCompatibleBitmap(dc, w, h))
    g.SelectObject(mem, bmp); u.PrintWindow(hwnd, mem, 2)
    hdr = (ctypes.c_uint32 * 10)(40, w, ctypes.c_uint32(-h).value, 1 | 32 << 16, 0, 0, 0, 0, 0, 0); buf = ctypes.create_string_buffer(w * h * 4)
    g.GetDIBits(mem, bmp, 0, h, buf, hdr, 0)
    img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1); img.save(path)
    g.DeleteDC(mem); g.DeleteObject(bmp); u.ReleaseDC(None, dc); return img

def walk(w):
    yield w
    for c in w.winfo_children(): yield from walk(c)

def main():
    desk = headless.test_desktop()
    if desk and not ctypes.windll.user32.SetThreadDesktop(wintypes.HANDLE(desk)): raise OSError("could not switch to the hidden desktop")
    import tkinter as tk, c47rr_gui as G, c47rr_labels as L
    os.makedirs(OUT, exist_ok=True)
    for p in glob.glob(os.path.join(OUT, "*.png")): os.remove(p)
    tmp = tempfile.mkdtemp(dir=OUT); ini = os.path.join(tmp, "features.ini"); shutil.copy2(os.path.join(C47, "mod", "features.ini"), ini)
    if STOCK:
        with open(ini, "a") as f: f.write("\n[x]\n; no name\nunnamed_switch = no\n")
    before = {k: v for _, k, v, _ in G.parse_ini(ini)}; bad = []
    root = None
    try:
        G.dpi_aware(); root = tk.Tk()
        app = G.App(root, types.SimpleNamespace(FEATURES=ini, ROOT=tmp, is_game=lambda p: False)); root.update()
        texts = {str(w.cget("text")).rstrip(":") for w in walk(app.inner) if w.winfo_class() in ("TCheckbutton", "TLabel")}
        names = {n for _, rs in L.GROUPS for _, n, _ in rs}
        bad += ["not in the window: " + n for n in sorted(names - texts)]
        bad += ["shown by its key: " + k for k in sorted(set(before) & texts)]
        bad += ["shown: " + k for k in L.HIDDEN if k in app.vars]
        canvas = app.inner.master; width = canvas.winfo_width()
        bad += ["cut off: " + str(w.cget("text"))[:60] for w in walk(app.inner) if w.winfo_class() in ("TCheckbutton", "TLabel", "TLabelframe")
                and w.winfo_rootx() + w.winfo_reqwidth() > canvas.winfo_rootx() + width]
        n = 0; blank = False
        while True:
            root.update(); img = shot(root, os.path.join(OUT, "%02d.png" % n)); n += 1
            blank |= len(img.getcolors(1 << 24)) < 10
            if canvas.yview()[1] >= 0.999 or n > 60: break
            canvas.yview_scroll(1, "pages")
        if blank: bad.append("a picture is empty")
        app.vars["coin"].set(before["coin"] != "yes"); app.save()
        after = {k: v for _, k, v, _ in G.parse_ini(ini)}
        if [k for k in before if after.get(k) != before[k]] != ["coin"]: bad.append("saving changed: %s" % [k for k in before if after.get(k) != before[k]])
        print("%d switches, %d pictures in %s" % (len(app.vars), n, OUT))
    finally:
        if root: root.destroy()
        shutil.rmtree(tmp, ignore_errors=True)
    for b in bad: print("  " + b)
    print("PASS" if not bad else "FAIL: %d problems" % len(bad)); return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
