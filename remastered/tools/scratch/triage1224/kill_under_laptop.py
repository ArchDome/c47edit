"""Is the crash at hitmandlc+0xe5254 just "47 ended by a direct call while the briefing laptop covers the mission"?
(startup-death helper, 12-24.) Menu -> level list -> C1_2; then the test's kill (health 0 + vfunc 0x920(1) on the game
thread) either with the briefing laptop still up, or after Esc took it down.
    python tools/scratch/triage1224/kill_under_laptop.py new|base|none up|down
new = this checkout's c47menu, base = triage1224/basepl (the plugin from before the branch), none = no plugin."""
import os, sys, struct
D = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(os.path.dirname(D))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, os.path.join(T, "tests"))
os.environ["C47_CRASHLOG"] = "1"; RUN_ALONE = True
import headless, test_death_wait as W
which, where = sys.argv[1], sys.argv[2]
asi = {"new": os.path.join(os.path.dirname(T), "mod", "assets", "plugins", "c47menu.asi"), "base": os.path.join(D, "basepl", "c47menu.asi"), "none": None}[which]
g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=[asi] if asi else [])
res = "?"
try:
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(8); lines = [l for l in g.take_log() if "Scene" in l]
    if where == "down": g.press("esc"); g.advance(10); lines += [l for l in g.take_log() if "Scene" in l]
    print("scene lines:", [l.split(")", 1)[-1].strip() for l in lines][-5:])
    g._hero = 0; h = g.hero(); print("47 at %08x, health %d" % (h, struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]), flush=True)
    slot = g.p.modules()["hitmandlc.dlc"] + 0x1f000c; m = g.p.u32(g.p.u32(g.p.u32(slot)) + 0x59)
    ask = lambda n: g.remote.call(g.p.u32(g.p.u32(m) + 0xf8), (g.remote.alloc(n + b"\0"), g.remote.alloc(b"probe\0"), 0), this=m)
    print("47's item ids %s; the manager says MSG_PUSHBUTTON = %x, ActorDeadRef = %x" % (
        " ".join("%x" % v for v in struct.unpack("<8I", g.p.read(h + 0x2f8, 32))), ask(b"MSG_PUSHBUTTON"), ask(b"ActorDeadRef")), flush=True)
    W.kill(g); g.advance(3)
    print("health after the kill: %d" % struct.unpack("<i", g.p.read(h + 0x3024, 4))[0])
    res = "the game lives 3 s after the kill" if g.alive() else "the game is gone"
except Exception as e:
    res = "the game ended: %r" % (e,)
finally:
    ev = [e for e in (g._crash or []) if isinstance(e, dict) and e.get("code") == 0xC0000005 and not e.get("first_chance", True)]
    mm = getattr(g, "_modmap", {}) or {}
    def nm(a):
        b = max(((v, k) for k, v in mm.items() if v <= a), default=None); return "%s+0x%x" % (b[1], a - b[0]) if b else "%x" % a
    print("RESULT plugin %s, laptop %s: %s%s" % (which, where, res, "; unhandled access violation at " + nm(ev[-1]["addr"]) if ev else ""), flush=True)
    g.close()
