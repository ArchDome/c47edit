"""Owner-setup mouse probe (playtest 004): real-time frames, and a REAL cursor emulated in the game process.

The renderer (RenderOpenGL 0xfb99ac0) takes a WM_MOUSEMOVE's client position minus (width/2, height/2) of its own
mode as the move, then SetCursorPos()es the cursor back to that centre; ClipCursor keeps it in the client rect.
Headless runs stub both (no focus / mouse grabbing), and earlier probes posted moves "relative to the window centre".
Here SetCursorPos / ClipCursor are recorded instead (virtual cursor), and a 1000 Hz "mouse" moves that virtual cursor
by raw counts, clamped to the recorded clip rect, posting one WM_MOUSEMOVE at the cursor's client position whenever
the game has taken the previous one (as Windows generates them: at most one pending, with the latest position).

argv: [res (Hitman.ini Resolution, default 800x600 = the owner's)] [counts per ms (default 2)] [dpi (1 = DPI aware
like the owner's c47gfx; default 1)]
env C47_GAME = install (default build/owner_like: owner's inis, plugins, Hitman.cfg, Hitman.sav, h47 1920x1080).
"""
import math, os, struct, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
os.environ.setdefault("C47_GAME", os.path.join(ROOT, "build", "owner_like"))
RES = sys.argv[1] if len(sys.argv) > 1 else "800x600"
CPM = int(sys.argv[2]) if len(sys.argv) > 2 else 2
if (sys.argv[3] if len(sys.argv) > 3 else "1") == "1": os.environ["C47GFX_NO_DPI"] = ""   # empty = c47gfx makes it aware
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from pe_util import Bin

def wrap(a): return (a + 180) % 360 - 180
GAME = headless.GAME
k32 = headless.k32; u32 = headless.u32

g = headless.Game("C1_HongKong/C1_2.zip", cmds=["god 1"], sound=True, res=RES)
try:
    p = g.p
    # recording stubs: D+0 x, +4 y, +8 SetCursorPos calls, +16..+32 clip rect, +32 clip on
    mem = k32.VirtualAllocEx(p.h, None, 0x1000, 0x3000, 0x40)
    D = mem + 0x800
    sc = (b"\x8b\x44\x24\x04\xa3" + struct.pack("<I", D) + b"\x8b\x44\x24\x08\xa3" + struct.pack("<I", D + 4) +
          b"\xff\x05" + struct.pack("<I", D + 8) + b"\xb8\x01\x00\x00\x00\xc2\x08\x00")
    cc = (b"\x8b\x44\x24\x04\x85\xc0\x74\x2a" +
          b"".join(b"\x8b\x48" + bytes([4 * i]) + b"\x89\x0d" + struct.pack("<I", D + 16 + 4 * i) for i in range(4)) +
          b"\xc7\x05" + struct.pack("<I", D + 32) + b"\x01\x00\x00\x00\xeb\x0a" +
          b"\xc7\x05" + struct.pack("<I", D + 32) + b"\x00\x00\x00\x00" + b"\xb8\x01\x00\x00\x00\xc2\x04\x00")
    p.write(mem, sc); p.write(mem + 0x100, cc)
    for name, to in (("SetCursorPos", mem), ("ClipCursor", mem + 0x100)):
        st = g.stubs[name]
        p.write(st, b"\xe9" + struct.pack("<i", to - (st + 5)))
    # activate (the renderer captures the cursor on activation: ClipCursor + flag +0x12b)
    u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0); time.sleep(1.0)
    rd = lambda: struct.unpack("<iiII4iI", p.read(D, 36))
    x, y, n, _, l, t, r, b_, on = rd()
    print("after activate: cursor (%d,%d) setcursor calls %d clip on %d rect (%d,%d)-(%d,%d)" % (x, y, n, on, l, t, r, b_))
    asi = os.path.join(GAME, "scripts", "c47menu.asi")
    bb = Bin(asi); va = p.modules()["c47menu.asi"] + bb.exports["c47menu_fpview"] - bb.base
    fv = lambda: struct.unpack("<16f", p.read(va, 64))
    vyaw = lambda: (lambda v: math.degrees(math.atan2(v[2], v[0])))(fv())
    si = g.sysinterface()
    acc = lambda: struct.unpack("<2f", p.read(si + 0xa95, 8))

    # the mouse: a thread at 1000 Hz
    state = {"dx": 0, "dy": 0, "run": True, "posted": 0, "lost": 0}
    cur = {"x": None, "y": None, "seen": n}
    def mouse():
        while state["run"]:
            x, y, n, _, l, t, r, b_, on = rd()
            if cur["x"] is None or n != cur["seen"]:          # the game re-centred the cursor
                cur["x"], cur["y"], cur["seen"] = x, y, n; pending = False
            else:
                pending = state.get("pending", False)
            nx, ny = cur["x"] + state["dx"], cur["y"] + state["dy"]
            if on: nx = min(max(nx, l), r - 1); ny = min(max(ny, t), b_ - 1)
            moved = (nx, ny) != (cur["x"], cur["y"])
            cur["x"], cur["y"] = nx, ny
            if moved and not pending:
                cx, cy = nx - l, ny - t                        # client coordinates (clip rect = client rect)
                u32.PostMessageW(g.hwnd, 0x0200, 0, ((cy & 0xFFFF) << 16) | (cx & 0xFFFF))
                state["posted"] += 1; state["pending"] = True
            elif moved: state["lost"] += 0
            if not moved: state["pending"] = pending
            time.sleep(0.001)
    th = threading.Thread(target=mouse, daemon=True); th.start()

    hero = g.hero()
    def slow(on): p.write(si + 0x398d, struct.pack("<f", 0.1 if on else 1.0))
    def inoff(on): p.write(hero + 0x8a1, bytes([0 if on else 1]))
    def phase(tag, dx, dy, secs, hold=None, mod=None):
        if mod: mod(True); time.sleep(0.2)
        h0 = g.hero_yaw(); v0 = vyaw(); a0 = acc(); f0 = fv()[12]; pos0 = g.hero_pos(); t0 = time.perf_counter()
        state["posted"] = 0
        if hold: g.key_down(hold)
        state["dx"], state["dy"] = dx, dy
        time.sleep(secs)
        state["dx"] = state["dy"] = 0
        if hold: g.key_up(hold)
        time.sleep(0.4)
        if mod: mod(False)
        el = time.perf_counter() - t0
        a1 = acc(); pos1 = g.hero_pos()
        counts = max(1, abs(dx or dy) * secs * 1000)
        walk = math.degrees(math.atan2(pos1[2] - pos0[2], pos1[0] - pos0[0])) if hold else float("nan")
        print("%-14s posted %5d  acc dx %+8.0f dy %+8.0f  47 %+7.1f  view %+7.1f  (%.4f / %.4f deg per count)  fps %.0f"
              "  walk dir %s view %+.1f 47 %+.1f pitch %+.1f" % (tag, state["posted"], a1[0] - a0[0], a1[1] - a0[1],
              wrap(g.hero_yaw() - h0), wrap(vyaw() - v0), abs(wrap(g.hero_yaw() - h0)) / counts,
              abs(wrap(vyaw() - v0)) / counts, (fv()[12] - f0) / el,
              ("%+.1f" % walk) if hold else "-", vyaw(), g.hero_yaw(), math.degrees(math.asin(max(-1, min(1, fv()[1]))))))
    phase("classic +x", CPM, 0, 1.5); phase("classic -x", -CPM, 0, 1.5); phase("classic +y", 0, CPM, 1.0)
    phase("cl slow +x", CPM, 0, 1.5, mod=slow); phase("cl slow +y", 0, -CPM, 1.0, mod=slow)
    phase("cl inoff +x", CPM, 0, 1.5, mod=inoff); time.sleep(1.0); print("   after input on again: view %+.1f 47 %+.1f" % (vyaw(), g.hero_yaw()))
    for _ in range(2): g.key_down("v"); time.sleep(0.1); g.key_up("v"); time.sleep(0.4)
    time.sleep(1.5)
    x, y, n, _, l, t, r, b_, on = rd()
    print("FP: cursor (%d,%d) calls %d clip %d (%d,%d)-(%d,%d)" % (x, y, n, on, l, t, r, b_))
    phase("FP +x", CPM, 0, 1.5); phase("FP -x", -CPM, 0, 1.5); phase("FP +y", 0, CPM, 1.0); phase("FP -y", 0, -CPM, 1.0)
    phase("FP walk", 0, 0, 2.0, hold="forward")
    phase("FP walk +x", CPM, 0, 2.0, hold="forward")
    phase("FP slow +x", CPM, 0, 1.5, mod=slow); phase("FP slow +y", 0, CPM, 1.0, mod=slow); phase("FP slow -y", 0, -CPM, 1.0, mod=slow)
    phase("FP inoff +x", CPM, 0, 1.5, mod=inoff); time.sleep(1.0); print("   after input on again: view %+.1f 47 %+.1f" % (vyaw(), g.hero_yaw()))
    time.sleep(8); phase("FP 8s later +x", CPM, 0, 1.5)
    g.shot(os.path.join(ROOT, "scratch", "cam_real_mouse_fp.png"))
    if os.environ.get("FP_DIST"):                       # experiment: a non-zero first-person follow distance
        mods = {k.lower(): v for k, v in p.modules().items()}; dlc = mods["hitmandlc.dlc"]
        d = float(os.environ["FP_DIST"])
        for va_, k in ((0x0fce7152, 1.0), (0x0fce715b, 100 / 150)):
            p.write(dlc + va_ - 0x0fcc0000, struct.pack("<f", d * k))
        time.sleep(1.5)
        phase("FPd +x", CPM, 0, 1.5); phase("FPd -x", -CPM, 0, 1.5); phase("FPd walk", 0, 0, 2.0, hold="forward")
finally:
    try: state["run"] = False
    except NameError: pass
    g.close()
