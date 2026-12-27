"""Headphones (HRTF) box in the settings window (owner 12-23, Q56; tools/launcher/c47_settings.py). No game runs.

The eax_reverb switch installs DSOAL + OpenAL Soft (every game sound plays through it) with the mod's alsoft.ini next
to hitman.exe. The box writes / removes three [general] lines in that file (channels = stereo too: with a 7.1 /
virtual-surround headset OpenAL Soft otherwise opens 8 channels and never applies HRTF - seen in its log, Q56):
1. shipped file: the box reads OFF (default off) and the shipped file has no active channels / stereo-mode /
   stereo-encoding line.
2. this OpenAL Soft build knows the keys and the value: dsoal-aldrv.dll holds the strings "stereo-mode",
   "stereo-encoding", "headphones" and its built-in HRTF data set name (not the deprecated 'hrtf = on').
3. ticked + Save (on a scratch copy): exactly those three lines appear, inside [general] (OpenAL Soft reads nothing
   else from there), every other line is as shipped; the box then reads ON.
4. unticked again: the file is byte for byte the shipped one.
5. no alsoft.ini (DSOAL not installed): the box is greyed out (None) and nothing is written.
6. the settings backup / Undo includes alsoft.ini.
7. the window builds with the box (python c47_settings.py --selftest on the scratch folder: "headphones on").
8. in ONE window (never shown): tick, Save, untick, Save: on, then off, and the file is the shipped one again.
--stock: the box writes nothing (as before Q56): 3 fails.
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "launcher"))
import c47_settings as L

STOCK = "--stock" in sys.argv          # no Headphones box: ticking it writes nothing
MUTATE = [("const", "STOCK", True)]    # tests/mutate.py
OUT = os.path.join(TOOLS, "test-results", "hrtf_switch")
DSOAL = os.path.join(C47, "mod", "assets", "dsoal")
WANT = (("channels", "stereo"), ("stereo-mode", "headphones"), ("stereo-encoding", "hrtf"))

def rb(p): return open(p, "rb").read()

def sections(text):
    """[(section, line)] for the active key lines."""
    out, cur = [], None
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("[") and "]" in s: cur = s[1:s.index("]")]; continue
        if s and not s.startswith(("#", ";")) and "=" in s: out.append((cur, s))
    return out

def window_tick_untick(game):
    """The real window, never shown: tick Headphones, Save, untick, Save; the box state in the file after each Save.
    (Review 12-23: collect() compared with the state read when the window opened, so the 2nd Save left HRTF on.)"""
    import tkinter as tk
    from tkinter import ttk
    seen = []
    def drive(root, *a):
        root.withdraw()
        ws, todo = [], [root]
        while todo: w = todo.pop(); ws.append(w); todo += w.winfo_children()
        box = next(w for w in ws if isinstance(w, ttk.Checkbutton) and str(w.cget("text")).startswith("Headphones"))
        save = next(w for w in ws if isinstance(w, ttk.Button) and str(w.cget("text")) == "Save")
        for _ in range(2):
            box.invoke(); save.invoke(); seen.append(L.Settings(game).hrtf())
        root.destroy()
    old = tk.Tk.mainloop; tk.Tk.mainloop = drive
    try: L.window(game)
    finally: tk.Tk.mainloop = old
    return tuple(seen)

def main():
    checks = {}
    shipped = os.path.join(DSOAL, "alsoft.ini")
    game = os.path.join(OUT, "game"); shutil.rmtree(OUT, ignore_errors=True); os.makedirs(game)
    open(os.path.join(game, "Hitman.ini"), "w").write("DrawDll RenderOpenGL.dll\nResolution 800x600\nColorDepth 32\nWindow\n")
    shutil.copy2(shipped, os.path.join(game, "alsoft.ini"))
    ini = os.path.join(game, "alsoft.ini")
    # 1
    s = L.Settings(game)
    act = sections(rb(shipped).decode("latin-1"))
    print("1. shipped: box %s; active lines %s" % (s.hrtf(), act or "none"))
    checks["1 default off"] = s.hrtf() is False and not any(l.split("=")[0].strip() in ("channels", "stereo-mode", "stereo-encoding", "hrtf") for _, l in act)
    # 2
    dll = rb(os.path.join(DSOAL, "dsoal-aldrv.dll"))
    names = [b"stereo-mode", b"stereo-encoding", b"headphones", b"Built-In HRTF"]
    found = {n.decode(): n in dll for n in names}
    print("2. dsoal-aldrv.dll strings: %s" % found)
    checks["2 OpenAL Soft knows the keys"] = all(found.values()) and dict(WANT) == dict(L.HRTF)
    # 3
    s = L.Settings(game)
    if not STOCK: s.set_hrtf(True)
    s.save()
    after = rb(ini).decode("latin-1")
    new = [x for x in sections(after) if x not in act]
    print("3. ticked: new active lines %s; box %s" % (new, L.Settings(game).hrtf()))
    base = [l for l in rb(shipped).decode("latin-1").splitlines()]
    rest = [l for l in after.splitlines() if l.strip() not in ("%s=%s" % kv for kv in WANT)]
    checks["3 ticked writes the lines in [general]"] = sorted(new) == sorted(("general", "%s=%s" % kv) for kv in WANT) and L.Settings(game).hrtf() is True
    checks["3 nothing else changed"] = rest == base
    # 7 (while ticked)
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "launcher", "c47_settings.py"), "--game", game, "--selftest"],
                       capture_output=True, text=True, timeout=120)
    print("7. selftest rc %d: %s" % (r.returncode, (r.stdout + r.stderr).strip()[-300:]))
    checks["7 window builds with the box"] = r.returncode == 0 and "headphones on" in r.stdout
    # 6
    d = L.backup(game, "test")
    checks["6 backup has alsoft.ini"] = os.path.exists(os.path.join(d, "alsoft.ini")) and rb(os.path.join(d, "alsoft.ini")) == rb(ini)
    print("6. backup: %s" % os.listdir(d))
    # 4
    s = L.Settings(game); s.set_hrtf(False); s.save()
    checks["4 unticked = shipped file"] = rb(ini) == rb(shipped) and L.Settings(game).hrtf() is False
    print("4. unticked: identical to shipped %s" % (rb(ini) == rb(shipped)))
    # 8 (file back to shipped after 4)
    seen = window_tick_untick(game)
    print("8. one window: after tick+Save %s, after untick+Save %s" % seen)
    checks["8 one window: tick, Save, untick, Save"] = seen == (True, False) and rb(ini) == rb(shipped)
    # 5
    os.remove(ini); s = L.Settings(game); s.set_hrtf(True); s.save()
    checks["5 no DSOAL: greyed, nothing written"] = s.hrtf() is None and not os.path.exists(ini)
    print("5. no alsoft.ini: box %s, file written %s" % (s.hrtf(), os.path.exists(ini)))
    for k, v in checks.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values())
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
