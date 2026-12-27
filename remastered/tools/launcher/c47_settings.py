"""C47 Settings: the mod's own setup window (replaces the game's Setup.exe in an install; owner request 2026-12-12).

What the stock Setup.exe (v1.92) did: it edits Hitman.ini only (DrawDll renderer, Resolution, ColorDepth, windowed,
texture compression, blood) and shows a 520x128 "GAME SETUP" banner (RT_BITMAP 148 in Setup.exe, 144 in the
Setup<Language>.dll files). This window edits the same Hitman.ini keys plus the mod's own ini files, and has a
"Reset to safe defaults" button for when a setting stops the game from starting.

The banner is read at run time from the player's own copy of the original Setup.exe (the mod's backup folder, where
the installer keeps it) or the language DLLs: nothing of the game is shipped in this exe.

Usage (built to Setup.exe by tools/build_launcher.py; the game folder is the exe's own folder):
    Setup.exe                 the window
    Setup.exe --reset         safe defaults without the window (backs up first), prints what it changed
    Setup.exe --selftest      builds the window hidden, prints what it read, exits (tests)
    --game <folder>           another game folder (tests; with python c47_settings.py)
Unknown arguments are refused.
"""
import ctypes, datetime, os, re, shutil, struct, subprocess, sys

SAFE_RES = (800, 600)
BACKUPS = "_C47Settings_backups"
MOD_BACKUP = "_RemasteredRestored_backup"          # tools/installer/c47rr_install.py BACKUP_NAME
STOCK_MODES = ((640, 480), (800, 600), (1024, 768), (1152, 864), (1280, 960), (1600, 1200))   # RenderOpenGL's 4:3 list
# c47gfx.ini [Post] switches shown as checkboxes (and turned off by the reset)
POST = [("Bloom", "Bloom (glow around lights)"), ("AmbientOcclusion", "Ambient occlusion (soft contact shadows)"),
        ("Antialias", "Edge smoothing"), ("Sharpen", "Sharpen"), ("ColorGrade", "Colour grade"),
        ("LevelGrade", "Colour grade per chapter"), ("Vignette", "Vignette (dark corners)"), ("FilmGrain", "Film grain"),
        ("DepthHaze", "Distance haze"), ("Tonemap", "Tone mapping"), ("CRT", "CRT screen filter")]
PRESETS = [("0", "Original (the boxes below decide)"), ("1", "Modern"), ("2", "Custom")]
# (file, section, key, label) on/off switches of the other plugins
GAME = [("c47menu.ini", "Menu", "FirstPerson", "First-person camera (F1)"),
        ("c47menu.ini", "Controller", "Enabled", "Controller in menus"),
        ("c47menu.ini", "Controller", "Gameplay", "Controller in missions"),
        ("c47menu.ini", "Saves", "Enabled", "Saving during missions")]
# Headphones (HRTF) box (owner 12-23, Q56): OpenAL Soft's alsoft.ini next to hitman.exe (installed with the eax_reverb
# switch's DSOAL, which plays every game sound). Ticked: these lines in [general]; unticked: removed again (the shipped
# file has them commented out, so OpenAL Soft's own defaults apply). Old 'hrtf = on' is deprecated in this build.
# channels = stereo: OpenAL Soft otherwise opens the device in Windows' mix format, and a 7.1 / virtual-surround headset
# (the owner's: 8 channels) never gets HRTF - stereo-mode only applies to stereo output (OpenAL Soft log, Q56).
HRTF = (("channels", "stereo"), ("stereo-mode", "headphones"), ("stereo-encoding", "hrtf"))
HUD_SCALES = ["auto", "1", "1.25", "1.5", "2"]
MODES = ["Fullscreen", "Borderless window", "Window"]
RENDERERS = [("RenderOpenGL.dll", "OpenGL (needed for the mod's graphics effects)"), ("RenderD3D.dll", "Direct3D")]

# ---------------------------------------------------------------- ini files (comments and order kept)
def _read(p):
    with open(p, encoding="latin-1", newline="") as f: return f.read()

def _write(p, text):
    with open(p, "w", encoding="latin-1", newline="") as f: f.write(text)

def _nl(text): return "\r\n" if "\r\n" in text or not text else "\n"

class KvIni:
    """[Section] Key=value file (the plugin inis, h47.ini). Missing keys are added at the end of their section."""
    def __init__(self, path):
        self.path = path; self.text = _read(path) if os.path.exists(path) else None
    def get(self, sec, key):
        if self.text is None: return None
        cur = None
        for line in self.text.splitlines():
            s = line.strip()
            if s.startswith("[") and "]" in s: cur = s[1:s.index("]")].strip().lower(); continue
            if cur == sec.lower() and "=" in s and not s.startswith((";", "#", "//")):
                k, v = s.split("=", 1)
                if k.strip().lower() == key.lower(): return v.split("//")[0].strip()
        return None
    def set(self, sec, key, value):
        if self.text is None: return False
        nl = _nl(self.text); lines = self.text.split(nl); cur = None; last = None
        for i, line in enumerate(lines):
            s = line.strip()
            if s.startswith("[") and "]" in s: cur = s[1:s.index("]")].strip().lower(); continue
            if cur == sec.lower():
                if s and not s.startswith((";", "#", "//")): last = i
                if "=" in s and not s.startswith((";", "#", "//")) and s.split("=", 1)[0].strip().lower() == key.lower():
                    m = re.match(r"(\s*[^=]*?\s*=\s*)", line)
                    lines[i] = m.group(1) + str(value); self.text = nl.join(lines); return True
        if last is None:
            heads = [i for i, l in enumerate(lines) if l.strip().lower() == "[%s]" % sec.lower()]
            if heads: last = heads[0]
            else:
                while lines and lines[-1] == "": lines.pop()
                lines += ["[%s]" % sec]; last = len(lines) - 1; lines.append("")
        lines.insert(last + 1, "%s=%s" % (key, value)); self.text = nl.join(lines); return True
    def remove(self, sec, key):
        """Drop every active key= line of the section (comments stay)."""
        if self.text is None: return False
        nl = _nl(self.text); out = []; cur = None; hit = False
        for line in self.text.split(nl):
            s = line.strip()
            if s.startswith("[") and "]" in s: cur = s[1:s.index("]")].strip().lower()
            elif cur == sec.lower() and "=" in s and not s.startswith((";", "#", "//")) and s.split("=", 1)[0].strip().lower() == key.lower():
                hit = True; continue
            out.append(line)
        self.text = nl.join(out); return hit
    def save(self):
        if self.text is not None: _write(self.path, self.text)

class GameIni:
    """Hitman.ini: one 'Key value' (or bare 'Key' flag) per line; '//' lines are switched off."""
    def __init__(self, path):
        self.path = path; self.text = _read(path)
    def _lines(self): return self.text.split(_nl(self.text))
    def _active(self, key):
        return [i for i, l in enumerate(self._lines()) if l.strip().split(None, 1)[:1] and l.strip().split(None, 1)[0].lower() == key.lower()]
    def get(self, key):
        idx = self._active(key)
        if not idx: return None
        parts = self._lines()[idx[-1]].strip().split(None, 1)
        return parts[1].strip() if len(parts) > 1 else ""
    def set(self, key, value):
        """value None = remove the line; "" = a bare flag line."""
        nl = _nl(self.text); lines = self._lines(); idx = self._active(key)
        new = key if value == "" else "%s %s" % (key, value)
        if value is None:
            lines = [l for i, l in enumerate(lines) if i not in idx]
        elif idx:
            lines[idx[0]] = new; lines = [l for i, l in enumerate(lines) if i not in idx[1:]]
        else:
            while lines and lines[-1].strip() == "": lines.pop()
            lines += [new, ""]
        self.text = nl.join(lines)
    def save(self): _write(self.path, self.text)

# ---------------------------------------------------------------- the game folder's settings
class Settings:
    def __init__(self, game):
        self.game = game
        self.ini = GameIni(os.path.join(game, "Hitman.ini"))
        sc = os.path.join(game, "scripts")
        self.gfx = KvIni(os.path.join(sc, "c47gfx.ini")); self.hud = KvIni(os.path.join(sc, "c47hud.ini"))
        self.h47 = KvIni(os.path.join(sc, "h47.ini"))        # third-party widescreen fix, if the player has it
        self.inis = {"c47menu.ini": KvIni(os.path.join(sc, "c47menu.ini"))}
        self.alsoft = KvIni(os.path.join(game, "alsoft.ini"))   # OpenAL Soft (DSOAL); None text = not installed
    def files(self):
        return [self.ini, self.gfx, self.hud, self.h47, self.alsoft] + list(self.inis.values())
    def hrtf(self):
        """None = no alsoft.ini (no DSOAL: the box is greyed out); else whether headphones HRTF is on."""
        if self.alsoft.text is None: return None
        return all((self.alsoft.get("general", k) or "").lower() == v for k, v in HRTF)
    def set_hrtf(self, on):
        if self.alsoft.text is None: return
        for k, v in HRTF:
            if on: self.alsoft.set("general", k, v)
            else: self.alsoft.remove("general", k)
    # resolution: with the widescreen fix its h47.ini holds the real size and Hitman.ini a stock 4:3 mode
    # (c47rr_install.first_launch_resolution: a wide Resolution in Hitman.ini failed the next start)
    def widescreen(self): return self.h47.get("MAIN", "Width") is not None
    def resolution(self):
        if self.widescreen():
            try: return int(self.h47.get("MAIN", "Width")), int(self.h47.get("MAIN", "Height"))
            except ValueError: pass
        m = re.match(r"(\d+)\s*x\s*(\d+)", self.ini.get("Resolution") or "")
        return (int(m.group(1)), int(m.group(2))) if m else SAFE_RES
    def set_resolution(self, w, h):
        if self.widescreen():
            self.h47.set("MAIN", "Width", w); self.h47.set("MAIN", "Height", h)
            sw, sh = STOCK_MODES[0]
            for mw, mh in STOCK_MODES:
                if mw <= w and mh <= h: sw, sh = mw, mh
            self.ini.set("Resolution", "%dx%d" % (sw, sh))
        else:
            self.ini.set("Resolution", "%dx%d" % (w, h))
    def mode(self):
        if self.ini.get("Window") is not None: return "Window"
        return "Borderless window" if self.gfx.get("Window", "DisplayMode") == "1" else "Fullscreen"
    def set_mode(self, mode):
        self.ini.set("Window", "" if mode == "Window" else None)
        if self.gfx.get("Window", "DisplayMode") is not None or mode == "Borderless window":
            self.gfx.set("Window", "DisplayMode", 1 if mode == "Borderless window" else 0)
    def renderer(self): return self.ini.get("DrawDll") or "RenderD3D.dll"
    def set_renderer(self, dll): self.ini.set("DrawDll", dll)
    def save(self):
        for f in self.files():
            f.save()

def backup(game, why):
    """Copy every settings file into _C47Settings_backups/<time> <why>/; returns that folder."""
    d = os.path.join(game, BACKUPS, datetime.datetime.now().strftime("%Y-%m-%d %H%M%S") + " " + why)
    n = 1; base = d
    while os.path.exists(d): n += 1; d = "%s (%d)" % (base, n)
    for rel in ["Hitman.ini", "Hitman.cfg", "alsoft.ini"] + [os.path.join("scripts", f) for f in
                ("c47gfx.ini", "c47hud.ini", "c47menu.ini", "c47turn.ini", "h47.ini")]:
        src = os.path.join(game, rel)
        if os.path.exists(src):
            os.makedirs(os.path.dirname(os.path.join(d, rel)), exist_ok=True); shutil.copy2(src, os.path.join(d, rel))
    return d

def latest_backup(game):
    root = os.path.join(game, BACKUPS)
    if not os.path.isdir(root): return None
    ds = sorted(x for x in os.listdir(root) if os.path.isdir(os.path.join(root, x)))
    return os.path.join(root, ds[-1]) if ds else None

def restore(game, d):
    for dp, dn, fs in os.walk(d):
        for f in fs:
            p = os.path.join(dp, f); shutil.copy2(p, os.path.join(game, os.path.relpath(p, d)))

def write_post_boxes(gfx, boxes):
    """[Post] key -> ticked (0/1) from the Graphics tab. Only a box whose on / off differs from the file is written, so a
    key with more than one 'on' value keeps it: CRT 2 / 3 (Arcade, Old TV, set in game with Ctrl+F8) is not saved as 1."""
    for key, ticked in boxes.items():
        old = gfx.get("Post", key)
        if old is not None and (old.strip() not in ("", "0")) != bool(ticked): gfx.set("Post", key, 1 if ticked else 0)

def safe_defaults(game):
    """Back up, then: window, 800x600, 32-bit colour, the mod's OpenGL renderer (Direct3D if it is missing), every
    post effect off, HUD scale auto. Controls, sound, saves and gameplay switches are left alone. Returns
    (backup folder, list of changes)."""
    d = backup(game, "before reset")
    s = Settings(game); changes = []
    def note(what, old, new):
        if str(old) != str(new): changes.append("%s: %s -> %s" % (what, old, new))
    note("Display", s.mode(), "Window"); s.set_mode("Window")
    note("Resolution", "%dx%d" % s.resolution(), "%dx%d" % SAFE_RES); s.set_resolution(*SAFE_RES)
    dll = "RenderOpenGL.dll" if os.path.exists(os.path.join(game, "RenderOpenGL.dll")) else "RenderD3D.dll"
    note("Renderer", s.renderer(), dll); s.set_renderer(dll)
    note("Colour depth", s.ini.get("ColorDepth"), 32); s.ini.set("ColorDepth", "32")
    if s.gfx.text is not None:
        note("Graphics look", s.gfx.get("Post", "Preset"), 0); s.gfx.set("Post", "Preset", 0)
        for key, label in POST + [("FocusLook", "Focus look")]:    # FocusLook needs the OpenGL 2 path too
            if s.gfx.get("Post", key) is not None:
                note(label, s.gfx.get("Post", key), 0); s.gfx.set("Post", key, 0)
    if s.hud.text is not None:
        note("HUD size", s.hud.get("HUD", "Scale"), "auto"); s.hud.set("HUD", "Scale", "auto")
    s.save()
    return d, changes

# ---------------------------------------------------------------- the 47 banner from the player's own files
def _resource(path, res_id, res_type=2):
    """Bytes of resource res_id (RT_BITMAP = 2) in a PE file, loaded as data (no code runs), or None."""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.LoadLibraryExW.restype = ctypes.c_void_p; k32.LoadLibraryExW.argtypes = [ctypes.c_wchar_p, ctypes.c_void_p, ctypes.c_uint32]
        k32.FindResourceW.restype = ctypes.c_void_p; k32.FindResourceW.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        k32.SizeofResource.restype = ctypes.c_uint32; k32.SizeofResource.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k32.LoadResource.restype = ctypes.c_void_p; k32.LoadResource.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        k32.LockResource.restype = ctypes.c_void_p; k32.LockResource.argtypes = [ctypes.c_void_p]
        k32.FreeLibrary.argtypes = [ctypes.c_void_p]
        h = k32.LoadLibraryExW(path, None, 0x2 | 0x20)    # LOAD_LIBRARY_AS_DATAFILE | AS_IMAGE_RESOURCE
        if not h: return None
        try:
            r = k32.FindResourceW(h, ctypes.c_void_p(res_id), ctypes.c_void_p(res_type))
            if not r: return None
            n = k32.SizeofResource(h, r); p = k32.LockResource(k32.LoadResource(h, r))
            return ctypes.string_at(p, n) if p and n else None
        finally:
            k32.FreeLibrary(h)
    except Exception:
        return None

def dib_to_ppm(dib):
    """A packed DIB (24-bit, or 8-bit with a palette) as a binary PPM that tkinter.PhotoImage reads."""
    hs, w, h, planes, bpp = struct.unpack("<IiiHH", dib[:16])
    ncol = struct.unpack("<I", dib[32:36])[0] or (1 << bpp if bpp <= 8 else 0)
    pal = [dib[hs + 4 * i: hs + 4 * i + 3][::-1] for i in range(ncol)]
    data = dib[hs + 4 * ncol:]; ah = abs(h); stride = ((w * bpp + 31) // 32) * 4
    rows = []
    for y in range(ah):
        src = data[(ah - 1 - y if h > 0 else y) * stride:][:stride]
        if bpp == 24:
            row = bytearray(w * 3); row[0::3] = src[2:3 * w:3]; row[1::3] = src[1:3 * w:3]; row[2::3] = src[0:3 * w:3]
        elif bpp == 8:
            row = b"".join(pal[b] for b in src[:w])
        else:
            return None
        rows.append(bytes(row))
    return b"P6 %d %d 255\n" % (w, ah) + b"".join(rows)

def banner(game):
    """(ppm bytes, source file) of the original setup art, or (None, None)."""
    tries = [(os.path.join(game, MOD_BACKUP, "Setup.exe"), 148), (os.path.join(game, "Setup_original.exe"), 148),
             (os.path.join(game, "Setup.exe"), 148)]
    tries += [(os.path.join(game, "Setup%s.dll" % l), 144) for l in ("English", "French", "German", "Italian", "Spanish")]
    for path, rid in tries:
        if os.path.exists(path):
            dib = _resource(os.path.abspath(path), rid)
            ppm = dib and dib_to_ppm(dib)
            if ppm: return ppm, path
    return None, None

def display_modes():
    """Sizes the primary display reports (EnumDisplaySettingsW), at least 640x480."""
    out = set()
    try:
        class DM(ctypes.Structure):
            _fields_ = [("name", ctypes.c_wchar * 32), ("v1", ctypes.c_uint16), ("v2", ctypes.c_uint16),
                        ("size", ctypes.c_uint16), ("extra", ctypes.c_uint16), ("fields", ctypes.c_uint32),
                        ("u", ctypes.c_byte * 16), ("color", ctypes.c_int16 * 5), ("form", ctypes.c_wchar * 32),
                        ("logpix", ctypes.c_uint16), ("bpp", ctypes.c_uint32), ("w", ctypes.c_uint32), ("h", ctypes.c_uint32),
                        ("flags", ctypes.c_uint32), ("freq", ctypes.c_uint32), ("rest", ctypes.c_byte * 32)]
        dm = DM(); dm.size = ctypes.sizeof(DM); i = 0
        while ctypes.windll.user32.EnumDisplaySettingsW(None, i, ctypes.byref(dm)):
            if dm.w >= 640 and dm.h >= 480: out.add((dm.w, dm.h))
            i += 1
    except Exception:
        pass
    return sorted(out | set(STOCK_MODES))

# ---------------------------------------------------------------- the window
def window(game, selftest=False):
    import tkinter as tk
    from tkinter import ttk, messagebox
    s = Settings(game)
    try: ctypes.windll.user32.SetProcessDPIAware()          # sharp text with Windows display scaling
    except Exception: pass
    root = tk.Tk(); root.title("Hitman: Codename 47 - Remastered and Restored - Settings"); root.resizable(False, False)
    if selftest: root.withdraw()
    ppm, art_src = banner(game)
    if ppm:
        img = tk.PhotoImage(data=ppm); tk.Label(root, image=img, bd=0).pack(); root._img = img
    else:
        tk.Label(root, text="GAME SETUP", font=("Arial", 22, "bold"), pady=14).pack()
    nb = ttk.Notebook(root); nb.pack(fill="both", expand=True, padx=8, pady=6)
    # display
    f = ttk.Frame(nb, padding=10); nb.add(f, text="Display")
    modes = display_modes(); cur = s.resolution()
    if cur not in modes: modes = sorted(modes + [cur])
    res = tk.StringVar(value="%dx%d" % cur)
    ttk.Label(f, text="Resolution").grid(row=0, column=0, sticky="w", pady=3)
    ttk.Combobox(f, textvariable=res, values=["%dx%d" % m for m in modes], state="readonly", width=14).grid(row=0, column=1, sticky="w")
    mode = tk.StringVar(value=s.mode())
    ttk.Label(f, text="Display").grid(row=1, column=0, sticky="w", pady=3)
    ttk.Combobox(f, textvariable=mode, values=MODES, state="readonly", width=20).grid(row=1, column=1, sticky="w")
    rnames = dict(RENDERERS); rend = tk.StringVar(value=rnames.get(s.renderer(), s.renderer()))
    ttk.Label(f, text="Renderer").grid(row=2, column=0, sticky="w", pady=3)
    ttk.Combobox(f, textvariable=rend, values=[n for d, n in RENDERERS], state="readonly", width=44).grid(row=2, column=1, sticky="w")
    depth = tk.StringVar(value=s.ini.get("ColorDepth") or "32")
    ttk.Label(f, text="Colour depth").grid(row=3, column=0, sticky="w", pady=3)
    ttk.Combobox(f, textvariable=depth, values=["16", "32"], state="readonly", width=6).grid(row=3, column=1, sticky="w")
    hudv = tk.StringVar(value=s.hud.get("HUD", "Scale") or "auto")
    ttk.Label(f, text="HUD size").grid(row=4, column=0, sticky="w", pady=3)
    ttk.Combobox(f, textvariable=hudv, values=HUD_SCALES, width=6, state="normal" if s.hud.text is not None else "disabled").grid(row=4, column=1, sticky="w")
    if s.widescreen():
        ttk.Label(f, text="Widescreen fix found: the resolution goes to its h47.ini.", foreground="#555").grid(row=5, column=0, columnspan=2, sticky="w", pady=(8, 0))
    # graphics
    g = ttk.Frame(nb, padding=10); nb.add(g, text="Graphics")
    pnames = dict(PRESETS); pre = tk.StringVar(value=pnames.get(s.gfx.get("Post", "Preset") or "0", PRESETS[0][1]))
    ttk.Label(g, text="Look").grid(row=0, column=0, sticky="w")
    ttk.Combobox(g, textvariable=pre, values=[n for k, n in PRESETS], state="readonly", width=34).grid(row=0, column=1, sticky="w", pady=(0, 6))
    post = {}
    for i, (key, label) in enumerate(POST):
        v = s.gfx.get("Post", key)
        post[key] = tk.IntVar(value=1 if v not in (None, "", "0") else 0)
        ttk.Checkbutton(g, text=label, variable=post[key], state="normal" if v is not None else "disabled").grid(row=1 + i // 2, column=i % 2, sticky="w", padx=(0, 16))
    # game
    gm = ttk.Frame(nb, padding=10); nb.add(gm, text="Game")
    game_vars = {}
    for i, (fn, sec, key, label) in enumerate(GAME):
        v = s.inis[fn].get(sec, key)
        game_vars[(fn, sec, key)] = tk.IntVar(value=1 if v not in (None, "", "0") else 0)
        ttk.Checkbutton(gm, text=label, variable=game_vars[(fn, sec, key)], state="normal" if v is not None else "disabled").grid(row=i, column=0, sticky="w", pady=2)
    hv = s.hrtf(); hrtf = tk.IntVar(value=1 if hv else 0)
    ttk.Checkbutton(gm, text="Headphones (HRTF 3D sound: hear above, behind and in front; turn the headset's own surround off)", variable=hrtf,
                    state="normal" if hv is not None else "disabled").grid(row=len(GAME), column=0, sticky="w", pady=2)
    ttk.Label(gm, text="Every other switch is in the game's Options menu and in the scripts\\*.ini files.", foreground="#555").grid(row=len(GAME) + 1, column=0, sticky="w", pady=(8, 0))
    status = tk.StringVar(value="Settings of " + game)
    def collect():
        m = re.match(r"(\d+)x(\d+)", res.get()); s.set_resolution(int(m.group(1)), int(m.group(2)))
        s.set_mode(mode.get())
        s.set_renderer({n: d for d, n in RENDERERS}.get(rend.get(), rend.get()))
        s.ini.set("ColorDepth", depth.get())
        if s.hud.text is not None: s.hud.set("HUD", "Scale", hudv.get().strip() or "auto")
        if s.gfx.text is not None:
            s.gfx.set("Post", "Preset", {n: k for k, n in PRESETS}.get(pre.get(), "0"))
            write_post_boxes(s.gfx, {key: var.get() for key, var in post.items()})
        for (fn, sec, key), var in game_vars.items():
            if s.inis[fn].get(sec, key) is not None: s.inis[fn].set(sec, key, var.get())
        cur = s.hrtf()   # live, not hv from when the window opened: tick, Save, untick, Save must remove the lines again
        if cur is not None and bool(hrtf.get()) != cur: s.set_hrtf(bool(hrtf.get()))   # box as the file: file as it was
    def save():
        try:
            backup(game, "before save"); collect(); s.save()
        except OSError as e:                               # Program Files without admin rights, a read-only file ...
            status.set("Not saved.")
            messagebox.showerror("C47 Settings", "The settings could not be saved:\n%s\n\nIf the game is in 'Program Files',"
                                 " right-click Setup.exe and pick 'Run as administrator'." % e)
            return False
        status.set("Saved."); return True
    def play():
        if not save() and not messagebox.askyesno("C47 Settings", "Start the game with the settings it had before?"): return
        exe = next((os.path.join(game, n) for n in os.listdir(game) if n.lower() == "hitman.exe"), None)
        if not exe: messagebox.showerror("C47 Settings", "hitman.exe was not found in " + game); return
        subprocess.Popen([exe], cwd=game); root.destroy()
    def reset():
        if not messagebox.askyesno("Reset to safe defaults",
                "Set a 800x600 window, the standard renderer and no graphics effects?\n\n"
                "Your current settings are copied to the %s folder first, and 'Undo' puts them back." % BACKUPS): return
        d, changes = safe_defaults(game); root.destroy(); window(game)
    def undo():
        d = latest_backup(game)
        if not d: messagebox.showinfo("C47 Settings", "There is no backup yet."); return
        if not messagebox.askyesno("Undo", "Put back the settings saved in\n%s ?" % os.path.basename(d)): return
        restore(game, d); shutil.rmtree(d, ignore_errors=True); root.destroy(); window(game)
    b = ttk.Frame(root, padding=(8, 0, 8, 8)); b.pack(fill="x")
    ttk.Button(b, text="Play", command=play).pack(side="left")
    ttk.Button(b, text="Save", command=save).pack(side="left", padx=4)
    ttk.Button(b, text="Reset to safe defaults", command=reset).pack(side="left", padx=(16, 4))
    ttk.Button(b, text="Undo", command=undo).pack(side="left")
    ttk.Button(b, text="Close", command=root.destroy).pack(side="right")
    ttk.Label(root, textvariable=status, foreground="#555", padding=(8, 0, 8, 6)).pack(fill="x")
    if selftest:
        root.update()
        print("window ok; art %s; resolution %dx%d; mode %s; renderer %s; post %d; game %d" % (
            "from " + art_src if art_src else "missing", s.resolution()[0], s.resolution()[1], s.mode(), s.renderer(),
            sum(v.get() for v in post.values()), sum(v.get() for v in game_vars.values())) +
            "; headphones %s" % {None: "n/a", True: "on", False: "off"}[s.hrtf()])
        root.destroy(); return
    root.mainloop()

def main(argv):
    game = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else __file__))
    args = list(argv); mode = "window"
    while args:
        a = args.pop(0)
        if a == "--game" and args: game = os.path.abspath(args.pop(0))
        elif a in ("--reset", "--selftest"): mode = a[2:]
        else: return 2                                   # unknown argument: refused
    if sys.stdout is None:                                 # the windowed exe has no console: --reset / --selftest report here
        try:                                               # (the window itself prints nothing: no file left in the game folder)
            if mode == "window": raise OSError
            sys.stdout = open(os.path.join(game, "C47Settings.log"), "w", encoding="utf-8")
        except OSError: sys.stdout = open(os.devnull, "w")
    if not os.path.exists(os.path.join(game, "Hitman.ini")):
        msg = "Hitman.ini was not found in %s. Put this program in the game folder." % game
        if mode == "window":
            try:
                import tkinter.messagebox as mb, tkinter as tk; tk.Tk().withdraw(); mb.showerror("C47 Settings", msg)
            except Exception: pass
        print(msg); return 1
    if mode == "reset":
        d, changes = safe_defaults(game)
        print("backup: %s" % d); print("\n".join(changes) or "already at safe defaults"); return 0
    window(game, selftest=(mode == "selftest")); return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
