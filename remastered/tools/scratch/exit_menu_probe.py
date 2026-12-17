"""Crash-exit lane probe (playtest 018 crash on Exit to main menu; tasks/notes/crash-018-exit.md). NOT a test.
Real menu route (or direct start) -> C1_4 -> an action -> Esc -> Exit to main menu -> alive?
usage: exit_menu_probe.py MODE [flags] [exit_x exit_y]
  MODE: plain | secure (Secure=1) | secure0 (Secure=0 + the same throw) | aqua (shoot the restaurant fish tank) |
        bottle (shoot the C1-4_Bar1 shelf)
  flags: own = the owner's 018 c47menu.ini (read-only copy, Secure per mode); load = F5 + F9 first; take = 47 takes
         the stored gun; kill = 47 dies first; early = exit 3 s after the guard's ack; nolos = SecLos=0; notell =
         SecTell=0 (both need experimental switches in secure_gun.rs that are NOT in main); direct = start C1_4
         directly (no menu); sound = keep Sound.dll (the harness drops it by default; still muted); free = real time
         instead of lockstep; stock = a clean GOG copy at <repo>/tmp/stock_game (Hitman.ini: RenderOpenGL +
         enableconsole, Hitman.cfg from the test install), no plugins; withmenu = stock + c47menu.
  CAUTION: without `sound` a shot on the fish tank kills the game (HitmanDlc+0x170ae6, see the notes): that is the
  harness, not the mod. With `sound`, F9 never finished in this harness (lockstep or free).
  Exit route: Esc, "Exit to main menu" (200, 333), "Are you sure?" Yes (298, 257). Muted."""
import math, os, shutil, struct, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # tools/
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, T); sys.path.insert(0, os.path.join(T, "tests"))
os.environ.setdefault("C47_CRASHLOG", "1")
STOCK = "stock" in sys.argv
WITHMENU = "withmenu" in sys.argv
if STOCK: os.environ["C47_GAME"] = os.path.join(os.path.dirname(T), "tmp", "stock_game")
import headless, watch
watch.catch_crash.__defaults__ = (7200.0, 600) + watch.catch_crash.__defaults__[2:]
from headless import u32
import numpy as np
from test_quick_items import settle, click
from test_checkpoint import move
import test_throw_secure_c1_4 as ts

mode = sys.argv[1] if len(sys.argv) > 1 else "plain"
xy = [int(a) for a in sys.argv[2:] if a.isdigit()] or [320, 325]
OUT = os.path.join(T, "test-results", "exit_probe_" + mode + ("_stock" if STOCK else "") + ("_snd" if "sound" in sys.argv else "") + ("_menu" if WITHMENU else "") + ("_own" if "own" in sys.argv else "") + ("_load" if "load" in sys.argv else "") + ("_take" if "take" in sys.argv else "") + ("_kill" if "kill" in sys.argv else "") + ("_nolos" if "nolos" in sys.argv else "") + ("_early" if "early" in sys.argv else "") + ("_notell" if "notell" in sys.argv else ""))
os.makedirs(OUT, exist_ok=True)
ASI = os.path.join(os.path.dirname(T), "mod", "assets", "plugins", "c47menu.asi")
shutil.copy2(ASI, os.path.join(OUT, "c47menu.asi"))
sec = 1 if mode == "secure" else 0
with open(os.path.join(OUT, "c47menu.ini"), "w") as f:
    f.write("[Throw]\nEnabled=1\nSecure=%d\nTapMs=150\nChargeMs=800\nMinCm=300\nMaxCm=1500\nNoiseCm=0\n" % sec
            + "[Menu]\nQuickItems=1\nQuickTake=1\nQuick2Key=50\nQuick2=GunBeretta92*,GunHardBaller,-GunSawnOff*,Gun*\n")
if "own" in sys.argv:          # the owner's 018 ini (read-only copy), Secure per mode
    import re
    src = os.path.join(os.path.dirname(T), "playtests", "018 2026-12-07 Throwing gun storage grades Beretta slid", "scripts", "c47menu.ini")
    t = open(src, encoding="latin-1").read()
    t = re.sub(r"(?m)^Secure=\d+", "Secure=%d" % sec + ("\nSecLos=0" if "nolos" in sys.argv else "") + ("\nSecTell=0" if "notell" in sys.argv else ""), t)
    open(os.path.join(OUT, "c47menu.ini"), "w", encoding="latin-1").write(t)
    print("owner ini, Secure=%d" % sec)
asi = os.path.join(OUT, "c47menu.asi")
CRASH = []
HOOK = []
def hook(pid, rec):
    d = (rec.get("modules") or {}).get("hitmandlc.dlc", 0)
    sd = (rec.get("modules") or {}).get("system.dll", 0)
    a_ = rec.get("addr", 0)
    in_dlc = d <= a_ < d + 0x300000; in_sys = sd and sd <= a_ < sd + 0x100000
    if rec.get("code") not in (0xc0000005, 0x80000003) or not (in_dlc or in_sys): return None
    from mem import Proc
    p = Proc(pid); r = rec.get("regs", {})
    def nm(o):
        try:
            v = p.cstr(p.u32(o + 0x34), 60)
            return v if v and v.isprintable() else None
        except Exception: return None
    def desc(o):
        out = []
        for _ in range(8):
            try: out.append("%#x vt=%#x %r" % (o, p.u32(o) - d + 0x0fcc0000, nm(o))); o = p.u32(o + 0x44)
            except Exception: break
            if not o: break
        return out
    o = r.get("Esi", 0)
    res = {"addr": "HitmanDlc+%#x" % (rec.get("addr", 0) - d), "esi chain": desc(o)}
    try:
        res["esi+0x40..0x58"] = [hex(p.u32(o + k)) for k in range(0x40, 0x5c, 4)]
        res["esi+0x50 block"] = [hex(p.u32(p.u32(o + 0x50) + k)) for k in range(0, 0x20, 4)]
    except Exception as ex: res["err"] = str(ex)
    res["stack objs"] = [(hex(v), nm(v), hex(p.u32(v) - d + 0x0fcc0000), nm(p.u32(v + 0x44))) for v in rec.get("stack", [])[:600] if isinstance(v, int) and nm(v)][:40]
    res["code refs"] = ["+%#x" % (v - d) for v in rec.get("stack", []) if isinstance(v, int) and d <= v < d + 0x300000][:16]
    HOOK.append(res)
    return res
DIRECT = STOCK or "direct" in sys.argv
g = headless.Game("C1_4" if DIRECT else None, sound="sound" in sys.argv, lock="free" not in sys.argv, timeout=300, own_profile=True, plugins=([] if STOCK and not WITHMENU else [asi]), cmds=["invisible 1", "giveall"] + (["god 1"] if mode == "aqua" else []), crash=CRASH, crash_hook=hook)
lines = []
def log():
    for l in g.take_log():
        l = l.split(")", 1)[-1].strip()
        if any(k in l for k in ("Scene", "RRSEC", "rror", "Aqua")): lines.append(l); print("   log:", l[:110])
def rr_states(g):
    import numpy as np
    p = g.p; d = p.modules()["hitmandlc.dlc"]; vt = d + (0x0feca998 - 0x0fcc0000)
    raw = np.frombuffer(p.read(p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = []
    for o in (int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)]):
        try:
            if p.u32(o) != vt: continue
            vm = p.u32(o + 0xa43)
            if not vm: continue
            s = p.cstr(p.u32(vm + 0xb9), 60)
            if "RR" in s or "Alert" in s:
                gg = p.u32(o + 0x44); out.append((hex(o), s, tuple(round(v) for v in struct.unpack("<3f", p.read(gg + 8, 12))), hex(p.u32(o + 0x8c5)), p.read(o + 0x7db, 1)[0]))
        except Exception: pass
    return out
def do_secure():
    arr = lambda name, n: struct.unpack("<%dI" % n, g.p.read(g.remote.call(g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"], (g.plugin_handles[asi], g.remote.alloc(name + b"\x00"))), 4 * n))
    sg = lambda: arr(b"c47menu_secure", 24)
    in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
    move(g, g.hero(), ts.guard_point() + np.array([-float(ts.DIST), 20.0, 0.0])); g.advance(1.5)
    for _ in range(3):
        if in_hand(): break
        g.press("two"); settle(g, 2.0); click(g); g.advance(1.5)
    print("pistol in hand %#x, secure installed %d" % (in_hand(), sg()[0]))
    h = np.array(g.hero_pos())
    others = [t for t in g.characters() if np.linalg.norm(np.array(g.char_pos(t)) - h) > 100]
    guard = min(others, key=lambda t: abs(float(np.linalg.norm((np.array(g.char_pos(t)) - h)[[0, 2]])) - ts.DIST))
    act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
    p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
    off = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
    def herr():
        hh = np.array(g.hero_pos()); gp = np.array(g.char_pos(guard))
        return (math.degrees(math.atan2(gp[2] - hh[2], gp[0] - hh[0])) - (g.hero_yaw() + off) + 180) % 360 - 180
    for _ in range(40):
        e = herr()
        if abs(e) < 2: break
        act(); g.turn(-e * 4, 0); g.step(4)
        if abs(herr()) > abs(e): g.turn(e * 8, 0); g.step(4)
    g.plugin_call(asi, "c47menu_throw_test_lat", (300,))
    print("death before throw %#x" % g.plugin_call(asi, "c47menu_death")); g.hold("g", 0.32); g.advance(1.0); print("death after throw %#x" % g.plugin_call(asi, "c47menu_death"))
    for i in range(300):
        g.advance(0.5); log(); s = sg()
        if i % 10 == 0: print("  RR", rr_states(g))
        if i % 10 == 0 and s[7]:
            gt = s[7]; gg = g.p.u32(gt + 0x44); nm_ = g.p.cstr(g.p.u32(gt + 0x34), 40)
            vm_ = g.p.u32(gt + 0xa43); st_ = g.p.cstr(g.p.u32(vm_ + 0xb9), 60) if vm_ else "?"; pa_ = g.p.u32(gt + 0x8c5)
            print("  state %s path %#x cnt %d wait7db %#x 941 %#x" % (st_, pa_, g.p.u32(pa_ + 8) if pa_ else -1, g.p.read(gt + 0x7db, 1)[0], g.p.u32(gt + 0x941)))
            print("  guard %s %#x pos %s gun %s" % (nm_, gt, struct.unpack("<3f", g.p.read(gg + 8, 12)), [struct.unpack("<f", struct.pack("<I", v))[0] for v in s[17:20]]))
        if i % 20 == 0: print("  t=%.0f offers %d acks %d picks %d puts %d death %#x" % (i * 0.5, s[1], s[2], s[3], s[4], g.plugin_call(asi, "c47menu_death")))
        if s[4] > 0: break
        if "early" in sys.argv and s[2] > 0:
            g.advance(3.0); print("early exit while he walks: picks %d" % sg()[3]); break
    s = sg(); print("secure: offers %d acks %d picks %d puts %d" % (s[1], s[2], s[3], s[4]))
    if "take" in sys.argv and s[4] > 0:
        g.advance(3.0)
        buf = g.remote.alloc(bytes(16))
        par0 = g.plugin_call(asi, "c47menu_secure_item", (buf,))
        g.plugin_call(asi, "c47menu_throw_test_pickup"); g.advance(2.0)
        par1 = g.plugin_call(asi, "c47menu_secure_item", (buf,))
        print("47 takes the stored gun: parent %#x -> %#x (hero group %#x)" % (par0, par1, g.p.u32(g.hero() + 0x44)))
        g.advance(30.0)
    g.advance(3.0)

def objs_named(prefix):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    out = []
    for o in (int(x) for x in raw[(raw != 0) & (raw != 0xffffffff)]):
        try:
            n = g.p.cstr(g.p.u32(o + 0x34), 48)
            if n.startswith(prefix): out.append((o, n))
        except Exception: pass
    return out, len(raw[(raw != 0) & (raw != 0xffffffff)])
def wpos(o):
    s = np.zeros(3); k = 0
    while o and k < 30:
        try: s += np.array(struct.unpack("<3f", g.p.read(o + 8, 12)))
        except Exception: break
        o = g.p.u32(o + 0x44); k += 1
    return s
def do_bottle():
    glass, n0 = objs_named("DynShatterBottle")
    print("aqua glass:", [(hex(o), n, np.round(wpos(o))) for o, n in glass][:12], "objects", n0)
    in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
    act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
    import ctypes
    from ctypes import wintypes as _wt
    rc = _wt.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(rc)); c = ((rc.bottom // 2) << 16) | (rc.right // 2)
    fire = lambda: (u32.PostMessageW(g.hwnd, 0x0201, 1, c), g.step(3), u32.PostMessageW(g.hwnd, 0x0202, 0, c))
    bf0, _ = objs_named("Bottle"); fb0 = {o: g.p.u32(o + 0x3c) for o, n in bf0}; print("bottle objects", len(bf0))
    shots = 0
    for spot, tgt in (([-1450.0, 114.0, 3800.0], np.array([-1780.0, 330.0, 3810.0])), ([-1450.0, 114.0, 3950.0], np.array([-1780.0, 330.0, 3810.0]))):
        g._hero = 0
        move(g, g.hero(), np.array(spot)); g.advance(1.5); print("  at", np.round(g.hero_pos()), "death %#x" % g.plugin_call(asi, "c47menu_death"))
        if STOCK and not WITHMENU:
            if spot[0] == -1450.0:
                for _ in range(3): g.press("pagedown"); g.step(3)
                fire(); g.advance(1.5); g.shot(os.path.join(OUT, "gun.png"))
        else:
          if spot[1] == 114.0 and spot[2] == 3800.0:
            g.press("two"); settle(g, 2.0); click(g); g.advance(1.5); g.shot(os.path.join(OUT, "drawn.png"))
        print("  gun in hand %#x" % in_hand())
        p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
        off_ = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
        def herr():
            hh = np.array(g.hero_pos())
            return (math.degrees(math.atan2(tgt[2] - hh[2], tgt[0] - hh[0])) - (g.hero_yaw() + off_) + 180) % 360 - 180
        for _ in range(30):
            e = herr()
            if abs(e) < 2: break
            act(); g.turn(-e * 4, 0); g.step(4)
            if abs(herr()) > abs(e): g.turn(e * 8, 0); g.step(4)
        for k in range(6):
            fire(); g.advance(0.7); shots += 1
            if k == 2: act(); g.turn(int(os.environ.get("AQ_DX", "40")), 0); g.step(4)
        g.shot(os.path.join(OUT, "shots_%d.png" % int(spot[0])))
        _, n1 = objs_named("~"); log(); print("  from %s: objects %d (was %d), err %.1f" % (spot, n1, n0, herr()))
    bf1, _ = objs_named("Bottle"); ch = [n for o, n in bf1 if fb0.get(o) != g.p.u32(o + 0x3c)]; print("bottle objects after", len(bf1), "changed", len(ch), ch[:12])
    g.advance(5.0)

def do_aqua():
    glass, n0 = objs_named("Aqua_Glass")
    print("aqua glass:", [(hex(o), n, np.round(wpos(o))) for o, n in glass][:12], "objects", n0)
    in_hand = lambda: g.plugin_call(asi, "c47menu_throw_held")
    act = lambda: (u32.PostMessageW(g.hwnd, 0x001C, 1, 0), u32.PostMessageW(g.hwnd, 0x0006, 1, 0), g.step(2))
    import ctypes
    from ctypes import wintypes as _wt
    rc = _wt.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(rc)); c = ((rc.bottom // 2) << 16) | (rc.right // 2)
    fire = lambda: (u32.PostMessageW(g.hwnd, 0x0201, 1, c), g.step(3), u32.PostMessageW(g.hwnd, 0x0202, 0, c))
    aq0, _ = objs_named("Aqua"); fl0 = {o: g.p.u32(o + 0x3c) for o, n in aq0}; print("aqua objects", len(aq0))
    shots = 0
    for spot, tgt in (([430.0, 114.0, 4700.0], np.array([375.0, 250.0, 4206.0])), ([380.0, 114.0, 4650.0], np.array([375.0, 250.0, 4206.0]))):
        g._hero = 0
        move(g, g.hero(), np.array(spot)); g.advance(1.5); print("  at", np.round(g.hero_pos()), "death %#x" % g.plugin_call(asi, "c47menu_death"))
        if STOCK and not WITHMENU:
            if spot[0] == 430.0:
                for _ in range(3): g.press("pagedown"); g.step(3)
                fire(); g.advance(1.5); g.shot(os.path.join(OUT, "gun.png"))
        else:
          for _ in range(3):
            if in_hand(): break
            g.press("two"); settle(g, 2.0); click(g); g.advance(1.5)
        print("  gun in hand %#x" % in_hand())
        p0 = np.array(g.hero_pos()); g.hold("forward", 0.3); d = np.array(g.hero_pos()) - p0
        off_ = math.degrees(math.atan2(d[2], d[0])) - g.hero_yaw()
        def herr():
            hh = np.array(g.hero_pos())
            return (math.degrees(math.atan2(tgt[2] - hh[2], tgt[0] - hh[0])) - (g.hero_yaw() + off_) + 180) % 360 - 180
        for _ in range(30):
            e = herr()
            if abs(e) < 2: break
            act(); g.turn(-e * 4, 0); g.step(4)
            if abs(herr()) > abs(e): g.turn(e * 8, 0); g.step(4)
        for k in range(6):
            fire(); g.advance(0.7); shots += 1
            if k == 2: act(); g.turn(int(os.environ.get("AQ_DX", "40")), 0); g.step(4)
        g.shot(os.path.join(OUT, "shots_%d.png" % int(spot[0])))
        _, n1 = objs_named("~"); log(); print("  from %s: objects %d (was %d), err %.1f" % (spot, n1, n0, herr()))
    aq1, _ = objs_named("Aqua"); print("aqua objects after", len(aq1), "flag changes", [(n, hex(fl0.get(o, 0)), hex(g.p.u32(o + 0x3c))) for o, n in aq1 if fl0.get(o) != g.p.u32(o + 0x3c)][:20])
    g.advance(5.0)
    _, n1 = objs_named("~"); print("aqua: %d shots, objects %d -> %d" % (shots, n0, n1))

try:
    g.capture_log()
    if "free" in sys.argv:
        import time as _tt
        g.step = lambda frames=1, timeout=60: _tt.sleep(frames / 60.0)
        g.advance = lambda secs: _tt.sleep(secs)
    if STOCK and not WITHMENU: g.plugin_call = lambda *a, **k: 0
    if DIRECT: g.advance(10); log()
    else: g.menu_start_level("C1_4"); g.menu_click(503, 413); g.advance(8); log()
    print("in mission: hero %#x at %s" % (g.hero(), np.round(g.hero_pos()) if g.hero() else None))
    g.advance(5.0)
    log()
    if "load" in sys.argv:                 # F5 quicksave, F9 quickload (saves.rs), then play on in the reloaded copy
        import test_saves_c1_4 as tsc
        call = lambda name, *a: g.plugin_call(asi, name, a)
        g.press("f5"); g.advance(1.5); log()
        loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
        g.take_log(); g.press("f9")
        h0 = g.hero(); import time as _t; t0 = _t.time(); hn = 0
        while _t.time() - t0 < 200:
            g.advance(0.5); g._hero = 0
            try: hn = g.hero()
            except RuntimeError: hn = 0
            if hn and hn != h0:
                try:
                    if abs(g.hero_pos()[0]) + abs(g.hero_pos()[2]) > 1 and (call("c47menu_sv_state") >> 28) == 0: break
                except Exception: pass
                g.advance(1.5)
        print("new hero %#x placed after %.0f s, sv_state %#x" % (hn, _t.time() - t0, call("c47menu_sv_state")))
        print("death after placement %#x" % call("c47menu_death"))
        import scene_tree_check as treecheck, pprint; print('TREE after load:'); pprint.pprint(treecheck.check(g), width=160)
        g.cmd("invisible 1"); g.step(2); g.cmd("god 1"); g.step(2)
        g.advance(12.0)
        g.advance(2.0); g._hero = 0
        g.cmd("invisible 1"); g.step(2); g.cmd("god 1"); g.step(2)
        print("after load: hero %#x at %s; sv_items %#x" % (g.hero(), np.round(g.hero_pos()), call("c47menu_sv_items")))
        g.advance(10); log()
    if mode.startswith("secure"): do_secure()
    if mode == "aqua": do_aqua()
    if mode == "bottle": do_bottle()
    if "kill" in sys.argv:
        from test_death_wait import kill
        kill(g)
        for _ in range(30):
            g.advance(1.0)
            if (g.plugin_call(asi, "c47menu_death") >> 8) & 1: break
    import scene_tree_check as treecheck, pprint; pprint.pprint(treecheck.check(g), width=160)
    print("death state before Esc: %#x" % g.plugin_call(asi, "c47menu_death"))
    g.press("esc"); g.advance(2); log(); g.shot(os.path.join(OUT, "pause.png"))
    g.menu_click(xy[0], xy[1]); g.advance(2); log(); g.shot(os.path.join(OUT, "confirm.png"))
    try:
        g.menu_click(298, 257); g.advance(10); log()
    except OSError as ex:
        print("game gone after Yes:", ex); import time; time.sleep(8)                  # "Are you sure?" -> Yes
        HOOK.append("GONE")
    gone = "GONE" in HOOK
    if not gone: g.shot(os.path.join(OUT, "after.png"))
    print("RESULT", "DIED" if gone or not g.alive() else "ALIVE")
finally:
    dead = not g.alive()
    import ctypes as _c; _ec = _c.c_ulong(); _c.windll.kernel32.GetExitCodeProcess(int(g.hproc), _c.byref(_ec)); print('exit code %#x' % _ec.value)
    try: mods = g.p.modules()
    except Exception: mods = getattr(g, "_modmap", {}) or {}
    g.close()
    for e in CRASH:
        if isinstance(e, dict) and "addr" in e:
            ms = (e.get("modules") or {})
            d = ms.get("hitmandlc.dlc", 0)
            print("EXCEPTION %#x at %#x (HitmanDlc+%#x) regs %s" % (e.get("code", 0), e["addr"], e["addr"] - d if d else 0,
                  repr(e.get("regs"))[:300]))
            print("  stack:", [hex(v - d) for v in e.get("stack", []) if isinstance(v, int) and d and d <= v < d + 0x300000][:16], "keys", list(e.keys()))
    import pprint
    for h_ in HOOK: pprint.pprint(h_, width=150)
    print("game dead at the end:", dead, "; debug events", len(CRASH))
