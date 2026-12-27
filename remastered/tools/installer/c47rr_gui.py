"""Checkbox window for the Remastered and Restored installer (tkinter).

Reads features.ini, shows every yes/no switch as a checkbox and the others as a text box, with the names, groups and
help of c47rr_labels.py, writes the choices back into features.ini (comments
kept), and runs the installer's install() / uninstall in a worker thread with its output in a log pane.
"""
import os, queue, re, sys, threading, traceback
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from c47rr_labels import GROUPS, HIDDEN

TITLE = "Hitman: Codename 47 - Remastered and Restored"

def parse_ini(path):
    """[(section, key, value, description)] in file order. Description = the ; comment lines just above the key."""
    items, section, desc = [], "", []
    for raw in open(path, encoding="utf-8").read().splitlines():
        line = raw.strip()
        if not line: desc = []; continue
        if line.startswith(";"): desc.append(line.lstrip("; ").rstrip()); continue
        m = re.match(r"\[(\w+)\]", line)
        if m: section = m.group(1); desc = []; continue
        m = re.match(r"(\w+)\s*=\s*(.*)$", line)
        if m: items.append((section, m.group(1), m.group(2).strip(), " ".join(desc))); desc = []
    return items

def window_rows(items):
    """parse_ini's items as the window shows them: [(group, key, value, name, help)], in c47rr_labels' order. The ini's own
    comments are notes for developers and stay in the file. A switch without a label comes last, under its key."""
    val = {k: v for _, k, v, _ in items}; out = []; seen = set(HIDDEN)
    for group, rows in GROUPS:
        for key, name, hint in rows:
            if key in val and key not in HIDDEN: out.append((group, key, val[key], name, hint)); seen.add(key)
    return out + [("Other", k, v, k, d) for _, k, v, d in items if k not in seen]

def save_ini(path, values):
    """Replace the value of each key in place, keeping comments and layout."""
    text = open(path, encoding="utf-8").read()
    for key, val in values.items():
        text = re.sub(r"(?m)^(%s\s*=).*$" % re.escape(key), lambda m: m.group(1) + " " + val, text, count=1)
    open(path, "w", encoding="utf-8").write(text)

def detect_game(inst):
    steam = [os.path.join(l, "steamapps", "common", "Hitman Codename 47") for l in inst.steam_libs()] if hasattr(inst, "steam_libs") else []
    for c in (os.path.dirname(inst.ROOT), inst.ROOT, os.path.join(inst.ROOT, ".."), r"C:\GOG Games\Hitman Codename 47",
              r"C:\Program Files (x86)\GOG Galaxy\Games\Hitman Codename 47", *steam):
        if inst.is_game(c): return os.path.abspath(c)
    return ""

def hide_own_console():
    """Hide the console window if it belongs to this process only (exe double-clicked from Explorer)."""
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        arr = (ctypes.c_uint * 4)()
        if k32.GetConsoleProcessList(arr, 4) == 1:
            h = k32.GetConsoleWindow()
            if h: ctypes.windll.user32.ShowWindow(h, 0)
    except Exception:
        pass

class QueueWriter:
    def __init__(self, q): self.q = q
    def write(self, s):
        if s: self.q.put(s)
    def flush(self): pass


class App:
    def __init__(self, root, inst):
        self.root, self.inst = root, inst
        self.q = queue.Queue(); self.busy = False; self.uninstalling = False
        root.title(TITLE); root.geometry("900x760"); root.minsize(700, 500)
        top = ttk.Frame(root, padding=8); top.pack(fill="x")
        ttk.Label(top, text="Game folder:").pack(side="left")
        self.game = tk.StringVar(value=detect_game(inst))
        ttk.Entry(top, textvariable=self.game).pack(side="left", fill="x", expand=True, padx=6)
        ttk.Button(top, text="Browse...", command=self.browse).pack(side="left")

        body = ttk.PanedWindow(root, orient="vertical"); body.pack(fill="both", expand=True, padx=8)
        outer = ttk.Frame(body); body.add(outer, weight=3)
        canvas = tk.Canvas(outer, highlightthickness=0); sb = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
        self.inner = ttk.Frame(canvas); self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        win = canvas.create_window((0, 0), window=self.inner, anchor="nw")
        canvas.bind("<Configure>", lambda e: canvas.itemconfigure(win, width=e.width))
        canvas.configure(yscrollcommand=sb.set); canvas.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")
        canvas.bind_all("<MouseWheel>", lambda e: canvas.yview_scroll(int(-e.delta / 120), "units"))

        self.vars = {}; frames = {}
        for group, key, val, name, desc in window_rows(parse_ini(inst.FEATURES)):
            if group not in frames:
                frames[group] = ttk.LabelFrame(self.inner, text=group, padding=6)
                frames[group].pack(fill="x", pady=4, padx=2)
            f = frames[group]
            if val.lower() in ("yes", "no"):
                v = tk.BooleanVar(value=val.lower() == "yes"); self.vars[key] = v
                ttk.Checkbutton(f, text=name, variable=v).pack(anchor="w")
            else:
                v = tk.StringVar(value=val); self.vars[key] = v
                row = ttk.Frame(f); row.pack(fill="x"); ttk.Label(row, text=name + ":").pack(side="left")
                ttk.Entry(row, textvariable=v).pack(side="left", fill="x", expand=True, padx=6)
            if desc:
                ttk.Label(f, text=desc, wraplength=780, foreground="#555").pack(anchor="w", padx=22, pady=(0, 4))

        logf = ttk.Frame(body); body.add(logf, weight=2)
        self.log = tk.Text(logf, height=10, wrap="word", state="disabled")
        lsb = ttk.Scrollbar(logf, orient="vertical", command=self.log.yview); self.log.configure(yscrollcommand=lsb.set)
        self.log.pack(side="left", fill="both", expand=True); lsb.pack(side="right", fill="y")

        bar = ttk.Frame(root, padding=8); bar.pack(fill="x")
        self.b_install = ttk.Button(bar, text="Save and install", command=lambda: self.start(False))
        self.b_uninstall = ttk.Button(bar, text="Uninstall (restore originals)", command=lambda: self.start(True))
        self.b_save = ttk.Button(bar, text="Save switches only", command=self.save)
        self.b_install.pack(side="right"); self.b_uninstall.pack(side="right", padx=6); self.b_save.pack(side="left")
        ttk.Button(bar, text="Quit", command=self.close).pack(side="left", padx=6)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.write("Pick the features you want, then Save and install. Your original files are backed up first.\n")
        root.after(100, self.pump)

    def close(self):
        """Closing the window in the middle of an install would stop it half way (some files copied, some not)."""
        if self.busy:
            messagebox.showwarning(TITLE, "Please wait until the %s has finished." % ("uninstall" if self.uninstalling else "install"))
            return False
        self.root.destroy(); return True

    def browse(self):
        p = filedialog.askdirectory(title="Hitman Codename 47 folder (contains hitman.exe)")
        if p: self.game.set(os.path.normpath(p))

    def values(self):
        return {k: (("yes" if v.get() else "no") if isinstance(v, tk.BooleanVar) else v.get().strip()) for k, v in self.vars.items()}

    def save(self):
        save_ini(self.inst.FEATURES, self.values()); self.write("Saved features.ini\n")

    def write(self, s):
        self.log.configure(state="normal"); self.log.insert("end", s); self.log.see("end"); self.log.configure(state="disabled")

    def pump(self):
        try:
            while True:
                item = self.q.get_nowait()
                if isinstance(item, tuple): self.done(*item)        # ("done", ok, uninstall) from the worker
                else: self.write(item)
        except queue.Empty:
            pass
        self.root.after(100, self.pump)

    def start(self, uninstall):
        if self.busy: return
        game = self.game.get().strip()
        if not self.inst.is_game(game):
            messagebox.showerror(TITLE, "hitman.exe not found in that folder. Use Browse... to pick your game folder."); return
        if uninstall and not messagebox.askyesno(TITLE, "Restore the original game files from the backup?"): return
        if not uninstall: self.save()
        self.busy = True; self.uninstalling = uninstall
        for b in (self.b_install, self.b_uninstall, self.b_save): b.state(["disabled"])
        threading.Thread(target=self.work, args=(game, uninstall), daemon=True).start()

    def work(self, game, uninstall):
        old = sys.stdout, sys.stderr
        sys.stdout = sys.stderr = QueueWriter(self.q)
        try:
            self.inst.install(game, uninstall); ok = True
        except Exception as e:
            if isinstance(e, getattr(self.inst, "InstallError", ())): print("\n" + str(e))   # the player can fix it: no traceback
            else: traceback.print_exc(); print("\nFailed (the lines above say where). Your original files are safe in the"
                                               " backup folder: install again, or Uninstall to put them back.")
            ok = False
        finally:
            sys.stdout, sys.stderr = old
        self.q.put((ok, uninstall))                 # tkinter is not thread-safe: the UI thread picks this up in pump()

    def done(self, ok, uninstall):
        self.busy = False
        for b in (self.b_install, self.b_uninstall, self.b_save): b.state(["!disabled"])
        if ok: self.write("\nDone - %s.\n" % ("original files restored" if uninstall else "the mod is installed"))

def dpi_aware():
    try:
        import ctypes; ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

def run(inst):
    hide_own_console(); dpi_aware()
    root = tk.Tk()
    try:
        if hasattr(inst, "check_package"): inst.check_package()     # run from inside the .zip: say so, don't vanish
        App(root, inst)
    except Exception as e:                    # the console is hidden: without this the window would just never appear
        root.withdraw()
        known = isinstance(e, getattr(inst, "InstallError", ()))
        messagebox.showerror(TITLE, str(e) if known else "The installer could not start:\n\n" + traceback.format_exc()[-1500:])
        root.destroy(); return
    root.mainloop()
