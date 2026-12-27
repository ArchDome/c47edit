r"""Automated headless test: the switch to fullscreen at start (owner, playtests 030 and 042: "OpenGL: Unable to switch to
fullscreen" at the first start, the second start works; c47gfx focus.rs g_cds, borderless.rs start_for_this_run).

The owner's display must never change: in the game's own copy of user32 the ENTRY of ChangeDisplaySettingsA is replaced by
a scripted fake (it records every mode asked for and answers as told) before the engine may run, and every other way to
change a mode (ChangeDisplaySettingsW / ExA / ExW, SetDisplayConfig) by a trip wire that fails and counts. So the real
function cannot run, whoever calls it; the test also checks that the trip wires stayed at 0 and that the desktop's mode
is the same after each run. The game is on the hidden test desktop, its window off-screen (headless.py), in the engine's
fullscreen path ("Window" in the ini is unread: System.dll's keyword is renamed), widescreen fix at 1280x720, c47hud on.

  a      the switch fails twice (-1), then works: main menu, not borderless, the log has mode, code and 2 retries. The
         log folder does not exist before the start (a playtest's first start: Feedback is only made later by c47menu)
  b-on   it always fails (-1), [Window] FullscreenFallback=1: main menu in borderless mode, the log has the code
  b-off  it always fails, no switch in the ini: the engine's message box as before, the log has the code
  c      Windows takes only the real size (-2 = BADMODE for others) and moving the window is slow (0.4 s): c47hud writes its
         HUD layout size (853x480) into the resolution fields between the engine's two reads of them (RenderOpenGL
         0xfb9ba29 .. 0xfb9bbbc), so the engine asks Windows for 853x480. c47gfx must ask for 1280x720: main menu
`--only a,c` runs some. exit 0 = pass.  On the code before this test c fails with the message box (run 12-24); a, b-on
and b-off must fail on the log, b-on also on the message box (run 12-24: tasks/notes/startup-1224.md).
"""
import ctypes, glob, os, re, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from pe_util import Bin

MUTATE = [("env", "C47GFX_SIZEFIX", "0"), ("ini", "c47gfx", "Window", "FullscreenFallback", "0")]   # tests/mutate.py: c red, b-on red
OUT = os.path.join(TOOLS, "test-results", "fullscreen_start")
PLUGINS = os.environ.get("C47_FS_PLUGINS") or os.path.join(ROOT, "mod", "assets", "plugins")   # (an older build: before / after)
WIDE = os.path.join(ROOT, "mod", "setup", "scripts")
W, H = 1280, 720
P = lambda v: struct.pack("<I", v & 0xffffffff)
SYSWOW = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "SysWOW64")
VT_STATEWIN = 0x0feb41c8

def desktop_mode():
    b = ctypes.create_string_buffer(220); struct.pack_into("<H", b, 36, 156)
    ctypes.windll.user32.EnumDisplaySettingsA(None, 0xffffffff, b)       # ENUM_CURRENT_SETTINGS: only reads
    return struct.unpack_from("<3I", b, 104) + struct.unpack_from("<I", b, 120)

def window_key():
    """System.dll's ini keyword "Window" -> "Xindow" (a start-up patch): the harness's "Window" line is ignored, so the
    engine takes its fullscreen path."""
    f = os.path.join(headless.GAME, "System.dll"); d = open(f, "rb").read(); b = Bin(f)
    i = d.find(b"\0Window\0\0LocaleDl") + 1
    assert i > 0, "System.dll: ini keyword not found"
    pe = struct.unpack_from("<I", d, 0x3c)[0]; opt = struct.unpack_from("<H", d, pe + 20)[0]
    for k in range(struct.unpack_from("<H", d, pe + 6)[0]):
        vs, va, rs, ro = struct.unpack_from("<4I", d, pe + 24 + opt + 40 * k + 8)
        if ro <= i < ro + rs: return ("system.dll", va + i - ro, b"Xindow")
    raise RuntimeError("System.dll: section not found")

class Game(headless.Game):
    """headless.Game whose user32 cannot change a display mode."""
    def __init__(self, seen, fails, slow_ms, *a, **kw):
        self.seen, self.fails, self.slow_ms, self.cells = seen, fails, slow_ms, 0
        super().__init__(*a, **kw)

    def _neuter_user32(self, base):
        super()._neuter_user32(base)
        if self.cells: return
        if self._gate is None: raise RuntimeError("the engine is not held at its start: no safe moment for the fake")
        b = Bin(os.path.join(SYSWOW, "user32.dll")); at = lambda n: base + b.exports[n] - b.base
        # cells: calls, restores (NULL), trip wire, fails, code of a failure, allowed w, allowed h, -, ring of 32 x (w, h, bpp, flags)
        c = self.remote.alloc(struct.pack("<3IIiII", 0, 0, 0, self.fails, -1, W, H) + bytes(4 + 32 * 16))
        ring = c + 32
        store = lambda off, i: b"\x8b\x56" + bytes([off]) + b"\x89\x91" + P(ring + 4 * i)       # mov edx,[esi+off]; mov [ecx+ring],edx
        out = b"\x5e\x5a\x59\xc2\x08\x00"                                                       # pop esi, edx, ecx; ret 8
        bad = b"\xb8\xfe\xff\xff\xff" + out                                                     # DISP_CHANGE_BADMODE
        good = b"\x31\xc0" + out
        chk_h = b"\x8b\x56\x70\x3b\x15" + P(c + 24) + b"\x75" + bytes([len(good)]) + good + bad
        chk_w = b"\x8b\x56\x6c\x3b\x15" + P(c + 20) + b"\x75" + bytes([len(chk_h) - len(bad)]) + chk_h
        scripted = b"\xa1" + P(c + 16) + out
        mode = (b"\xb8\x01\x00\x00\x00\xf0\x0f\xc1\x05" + P(c)                                  # eax = calls++
                + b"\x8b\xc8\x83\xe1\x1f\xc1\xe1\x04" + store(108, 0) + store(112, 1) + store(104, 2)
                + b"\x8b\x54\x24\x14\x89\x91" + P(ring + 12)                                    # the flags
                + b"\x3b\x05" + P(c + 12) + b"\x73" + bytes([len(scripted)]) + scripted + chk_w)
        null = b"\xf0\xff\x05" + P(c + 4) + good
        fake = self.remote.alloc(b"\x51\x52\x56\x8b\x74\x24\x10\x85\xf6\x75" + bytes([len(null)]) + null + mode)
        entry = at("ChangeDisplaySettingsA")
        self.patch_memory(entry, b"\xe9" + struct.pack("<i", fake - (entry + 5)))
        for n, pop in (("ChangeDisplaySettingsW", 8), ("ChangeDisplaySettingsExA", 20), ("ChangeDisplaySettingsExW", 20),
                       ("SetDisplayConfig", 20)):
            self.patch_memory(at(n), b"\xf0\xff\x05" + P(c + 8) + b"\xb8\xff\xff\xff\xff\xc2" + struct.pack("<H", pop))
        if self.slow_ms:                                                 # MoveWindow: Sleep(slow_ms) first
            e = at("MoveWindow"); head = self.p.read(e, 6)
            n = 5 if head[:5] == bytes.fromhex("8bff558bec") else 6 if head[:2] == b"\xff\x25" else 0
            if not n: raise RuntimeError("user32!MoveWindow starts with unknown bytes %s" % head.hex())
            kb = Bin(os.path.join(SYSWOW, "kernel32.dll"))
            sleep = self.p.modules()["kernel32.dll"] + kb.exports["Sleep"] - kb.base
            code = b"\x60\x68" + P(self.slow_ms) + b"\xb8" + P(sleep) + b"\xff\xd0\x61" + head[:n]
            stub = self.remote.alloc(code + bytes(5))
            self.p.write(stub + len(code), b"\xe9" + struct.pack("<i", e + n - (stub + len(code) + 5)))
            self.patch_memory(e, b"\xe9" + struct.pack("<i", stub - (e + 5)))
        self.cells = c

    def _patch_window_imports(self, path, base):
        # the engine is held (GATE_SITE) until this has run: no fake in user32 yet = not now (OSError: tried again)
        if not self.cells: raise OSError("the fake ChangeDisplaySettingsA is not in yet")
        super()._patch_window_imports(path, base)

    def look(self):
        if not self.cells: return
        try: raw = self.p.read(self.cells, 32 + 32 * 16)
        except OSError: return
        n, self.seen["restores"], self.seen["trips"] = struct.unpack_from("<3I", raw)
        self.seen["calls"] = n
        self.seen["modes"] = [struct.unpack_from("<4I", raw, 32 + 16 * i) for i in range(min(n, 32))]

    def close(self, *a, **kw):
        self.look()
        return super().close(*a, **kw)

def menu_up(g):
    """The main menu's window (StateIntro) is up and shown."""
    p = g.p; d = p.modules()["hitmandlc.dlc"]
    for o in struct.unpack("<%dI" % 0x40000, p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4)):
        if not o or o == 0xffffffff: continue
        try:
            if p.u32(o) - d + 0x0fcc0000 == VT_STATEWIN and p.read(p.u32(o + 0x34), 11) == b"StateIntro\0" \
                    and p.u32(o + 0x3c) & 0x100000: return True
        except OSError: pass
    return False

def run(case, fails, fallback, slow_ms=0, make_logdir=True):
    d = os.path.join(OUT, case); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for n in ("c47gfx.asi", "c47hud.asi"): shutil.copy2(os.path.join(PLUGINS, n), d)
    shutil.copy2(os.path.join(WIDE, "h1w.asi"), d)
    open(os.path.join(d, "h47.ini"), "w").write("[MAIN]\n\nWidth = %d\nHeight = %d\n\n[MISC]\n\nDraw_Distance = 6.0\n" % (W, H))
    open(os.path.join(d, "c47hud.ini"), "w").write("[HUD]\nScale=auto\n")
    open(os.path.join(d, "c47gfx.ini"), "w").write("[Window]\nDisplayMode=0\n" + ("FullscreenFallback=1\n" if fallback else ""))
    open(os.path.join(d, "c47menu.ini"), "w").write("[Menu]\nPlaytestDebug=1\n")      # = a playtest build (the log folder)
    logs = os.path.join(d, "Feedback")
    if make_logdir: os.makedirs(logs)
    os.environ["C47GFX_STARTLOG_DIR"] = logs
    r = {"calls": 0, "restores": 0, "trips": 0, "modes": [], "box": "", "menu": False, "borderless": None}
    before = desktop_mode(); g = None; gfx = os.path.join(d, "c47gfx.asi")
    try:
        g = Game(r, fails, slow_ms, None, lock=True, timeout=150, own_profile=True, res="1024x768", patches=[window_key()],
                 plugins=[os.path.join(d, "h1w.asi"), gfx, os.path.join(d, "c47hud.asi")])
        for s in ("w3", "esc", "w3", "esc", "w4", "esc", "w4", "esc", "w4"):
            if menu_up(g): break
            if s == "esc": g.press(s)
            else: g.advance(float(s[1:]))
        r["menu"] = menu_up(g); r["borderless"] = g.plugin_call(gfx, "c47gfx_bl_state") & 1
        si = g.sysinterface()
        r["real"] = (g.p.u32(si + 0x21), g.p.u32(si + 0x25)); r["hud"] = (g.p.u32(si + 0x19), g.p.u32(si + 0x1d))
        rgl = g.p.modules()["renderopengl.dll"]
        dev = g.p.u32(g.p.u32(rgl + 0x0fba7274 - 0x0fb70000) + 0x74)
        r["device"] = (g.p.u32(dev + 0x83), g.p.u32(dev + 0x87))
        g.shot(os.path.join(OUT, case + ".png"))
    except RuntimeError as e:
        if "message box" not in str(e): raise
        r["box"] = str(e)
    finally:
        if g: g.close()
        os.environ.pop("C47GFX_STARTLOG_DIR", None)
    r["log"] = "".join(open(f, "rb").read().decode("latin-1") for f in glob.glob(os.path.join(logs, "startup_*.txt")))
    r["same desktop"] = desktop_mode() == before
    print("--- %s: %d switches asked %s, %d restores, trip wires %d, desktop mode unchanged %s" % (
        case, r["calls"], sorted(set(m[:2] for m in r["modes"])), r["restores"], r["trips"], r["same desktop"]))
    print("    menu %s, borderless %s, real size %s, HUD size %s, renderer's size %s, box %s" % (
        r["menu"], r["borderless"], r.get("real"), r.get("hud"), r.get("device"), r["box"] or "none"))
    print("    " + "\n    ".join(l for l in r["log"].splitlines() if "display mode" in l or "borderless" in l) or "    (no log)")
    return r

def main():
    only = sys.argv[sys.argv.index("--only") + 1].split(",") if "--only" in sys.argv else ("a", "b-on", "b-off", "c")
    os.makedirs(OUT, exist_ok=True); res = []
    def judge(case, r, **checks):
        checks["the real function was not reached"] = r["trips"] == 0 and r["same desktop"] and r["calls"] > 0
        for k, v in checks.items():
            res.append(bool(v)); print("    %-6s %-60s %s" % (case, k.replace("_", " "), "ok" if v else "FAIL"))
    line = lambda r, pat: re.search(pat, r["log"]) is not None
    size = r"display mode %dx%d " % (W, H)
    if "a" in only:
        r = run("a", 2, False, make_logdir=False)
        judge("a", r, menu=r["menu"], fullscreen_not_borderless=r["borderless"] == 0, three_switches=r["calls"] == 3,
              log_has_mode_code_and_2_retries=line(r, size + r".*code 0 .*2 retries"), log_has_the_first_code=line(r, r"first code -1"))
    if "b-on" in only:
        r = run("b-on", 0x7fffffff, True)
        judge("b-on", r, menu=r["menu"], borderless=r["borderless"] == 1,
              log_has_the_code=line(r, size + r".*code -1 .*12 retries"), log_says_borderless=line(r, r"borderless window for this run"))
    if "b-off" in only:
        r = run("b-off", 0x7fffffff, False)
        judge("b-off", r, the_engines_message_as_before="Unable to switch to fullscreen" in r["box"],
              log_has_the_code=line(r, size + r".*code -1 .*12 retries"), no_fallback=not line(r, r"borderless window for this run"))
    if "c" in only:
        r = run("c", 0, False, slow_ms=400)
        judge("c", r, menu=r["menu"], asked_for_the_real_size=r["modes"][-1:] and r["modes"][-1][:2] == (W, H),
              renderer_has_the_real_size=r.get("device") == (W, H), HUD_layout_size_kept=r.get("hud") == (853, 480),
              log_says_so=line(r, r"853x480"))
    ok = bool(res) and all(res)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
