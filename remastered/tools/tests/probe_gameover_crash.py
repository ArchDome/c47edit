"""Probe (not a test): the crash at hitmandlc.dlc+0xe5254 (47's item-message handler) seen twice in test_game_over at a
kill after a "Restart mission". C1_2 Professional: kill -> game-over page -> Restart mission (click) -> new mission,
ROUNDS times. The crash catcher keeps 4096 stack dwords; on a crash every return address inside c47menu.asi is printed
with the nearest COFF symbol of the built DLL (who sent 47 that message)."""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ["C47_CRASHLOG"] = "1"
import watch
d = list(watch.catch_crash.__defaults__); d[1] = 4096; watch.catch_crash.__defaults__ = tuple(d)
import headless
import test_checkpoint as tc
from test_death_wait import kill
from test_game_over import wait_laptop, wait_restart

ROUNDS = int(os.environ.get("PROBE_ROUNDS", "5"))
DLL = os.path.join(os.path.dirname(TOOLS), "plugins", "c47menu", "target", "i686-pc-windows-gnu", "release", "c47menu.dll")

def coff_symbols(path):
    """(rva, name) of the DLL's COFF function symbols, sorted."""
    b = open(path, "rb").read()
    pe = struct.unpack_from("<I", b, 0x3c)[0]
    nsec = struct.unpack_from("<H", b, pe + 6)[0]; symp, nsym = struct.unpack_from("<II", b, pe + 12)
    opt = struct.unpack_from("<H", b, pe + 20)[0]; secs = pe + 24 + opt
    va = [struct.unpack_from("<I", b, secs + 40 * i + 12)[0] for i in range(nsec)]
    strtab = symp + 18 * nsym; out = []; i = 0
    while i < nsym:
        e = b[symp + 18 * i: symp + 18 * i + 18]
        name = e[:8]; val, sec, typ, cls, aux = struct.unpack_from("<IhHBB", e, 8)
        if name[:4] == b"\0\0\0\0":
            o = struct.unpack_from("<I", name, 4)[0]; name = b[strtab + o: b.index(b"\0", strtab + o)]
        else: name = name.rstrip(b"\0")
        if sec > 0 and cls in (2, 3) and typ & 0x20: out.append((va[sec - 1] + val, name.decode("latin-1")))
        i += 1 + aux
    return sorted(out)

def demangle(n):
    if n.startswith("__ZN") or n.startswith("_ZN"):
        s = n[n.index("ZN") + 2:]; parts = []
        while s and s[0].isdigit():
            j = 0
            while s[j].isdigit(): j += 1
            k = int(s[:j]); parts.append(s[j:j + k]); s = s[j + k:]
        return "::".join(p for p in parts if not p.startswith("h") or len(p) != 17)
    return n

def main():
    g = headless.Game(None, lock=True, timeout=600, own_profile=True, plugins=[tc.ASI])
    call = lambda name, *a: g.plugin_call(tc.ASI, name, a)
    def rect_centre(i):
        a, b = call("c47menu_gameover_rect", 2 * i), call("c47menu_gameover_rect", 2 * i + 1)
        return ((a & 0xffff) + (b & 0xffff)) / 2.0, ((a >> 16) + (b >> 16)) / 2.0
    try:
        tc.to_mission(g); tc.wait_limo(g)
        call("c47menu_sv_set_difficulty", 2); tc.run(g, 2.0)
        for r in range(ROUNDS):
            g.take_log(); kill(g)
            lap = wait_laptop(g, 12.0, key_at=1.0 if os.environ.get("PROBE_ENTER") else None)
            for i in range(40):
                tc.run(g, 0.25)
                if call("c47menu_gameover") & 0xf == 2 and call("c47menu_gameover_fail_ms"): break
            tc.run(g, 0.5)
            cx, cy = rect_centre(1); g.take_log(); g.menu_click(cx, cy)
            pre, alive = wait_restart(g)
            ids = call("c47menu_gameover_ids")
            print("round %d: laptop %s, restart %s, 47 %s; colliding ends %d" % (r, lap, pre, alive, ids), flush=True)
            if not alive: break
            tc.wait_limo(g); tc.run(g, 1.0)
        print("no crash in %d rounds" % ROUNDS)
    except OSError as e:
        print("game gone:", e)
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
    ev = getattr(g, "_crash", None) or []
    mods = getattr(g, "_modmap", None) or {}
    bad = headless.crash_verdict(ev, mods) if ev else None
    if not bad: return
    base = next((b for n, b in mods.items() if n.lower().startswith("c47menu")), None)
    print("crash at %08x; c47menu base %s" % (bad["addr"], hex(base) if base else None))
    syms = coff_symbols(DLL)
    import bisect
    keys = [s[0] for s in syms]
    for k, v in enumerate(bad.get("stack", [])):
        if base and base <= v < base + 0x400000:
            rva = v - base; j = bisect.bisect_right(keys, rva) - 1
            print("  esp+%04x  c47menu+%06x  %s+0x%x" % (4 * k, rva, demangle(syms[j][1]) if j >= 0 else "?", rva - keys[j] if j >= 0 else 0))
        elif k < 160 and any(b <= v < b + 0x400000 for b in mods.values()):
            print("  esp+%04x  %s" % (4 * k, headless.crash_text({"code": 0, "addr": v, "stack": []}, mods).split(" at ")[1].split(",")[0]))

if __name__ == "__main__":
    main()
