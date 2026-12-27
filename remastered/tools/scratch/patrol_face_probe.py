"""Research (patrol-face, 2026-12-21): C2_2's loop walkers (Enemy.sdl sPatrol) after a save / load.

1. C2_2 (row 10), Easy, god 1. 12 s in: every character in a *.sPatrol state, his spot every 0.5 s for 20 s and the
   member words (small ints) that change meanwhile (nCurPointIx: the patrol index).
2. Re-entry: for one walker, on the game thread: copy his member block, c47menu_sv_set_state(him, his state), copy
   again - prints the words the switch changed (is the state's entry run inside the switch?).
3. F5 with the walkers mid-route (travel direction over the 2 s before), F9, travel direction over the 2 s after.
Prints only; no checks.
"""
import glob, math, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_all_levels as al

ASI = tc.ASI

def block(g, t):
    vm = g.p.u32(t + 0xa43); b, e = g.p.u32(vm + 0xe0), g.p.u32(vm + 0xe4)
    return b, np.frombuffer(g.p.read(b, e - b), dtype="<u4").copy()

def walkers(g):
    return {nm: t for nm, t in tc.chars(g).items() if (ta.state(g, t) or "").endswith(".sPatrol") and not al.dead(g, t)}

def track(g, ws, secs, dt=0.5):
    out = {nm: [] for nm in ws}
    for _ in range(int(secs / dt)):
        for nm, t in ws.items():
            p = al.pos(g, t); out[nm].append(None if p is None else p.copy())
        tc.run(g, dt)
    return out

def heading(ps):
    ps = [p for p in ps if p is not None]
    if len(ps) < 2: return None, 0.0
    d = ps[-1] - ps[0]
    return math.degrees(math.atan2(d[2], d[0])), float(np.linalg.norm(d[[0, 2]]))

def main():
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[ASI])
    call = lambda name, *a: g.plugin_call(ASI, name, a)
    try:
        al.to_level(g, 10, al.has_laptop("C2_2"))
        call("c47menu_sv_set_difficulty", 0)
        for i in range(6):
            if not (call("c47menu_sv_state") >> 1) & 1: break
            g.press("esc"); tc.run(g, 5.0)
        tc.run(g, 12.0)
        ws = walkers(g)
        print("walkers (sPatrol): %d" % len(ws), {nm: ta.state(g, t) for nm, t in ws.items()})
        print("states:", sorted({ta.state(g, t) for t in tc.chars(g).values()}, key=str))
        b0 = {nm: block(g, t)[1] for nm, t in ws.items()}
        hist = {nm: [b0[nm]] for nm in ws}
        tr = {nm: [] for nm in ws}
        for k in range(40):
            tc.run(g, 0.5)
            for nm, t in ws.items():
                tr[nm].append(al.pos(g, t)); hist[nm].append(block(g, t)[1])
        for nm in ws:
            h = np.array(hist[nm]); ch = [k for k in range(h.shape[1]) if len(set(h[:, k])) > 1 and h[:, k].max() < 0x100]
            print("  %-28s small-int words that changed: %s" % (nm, {hex(4 * k): sorted(set(int(v) for v in h[:, k])) for k in ch}))
            print("     size %#x, heading %s" % (4 * h.shape[1], heading(tr[nm][-4:])))
        # 2. re-entry inside one game-thread call
        nm, t = sorted(ws.items())[0]
        k32 = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        fn = g.remote.call(k32, (g.plugin_handles[ASI], g.remote.alloc(b"c47menu_sv_set_state\0")))
        b, a0 = block(g, t); n = 4 * len(a0)
        A = g.remote.alloc(bytes(n)); B = g.remote.alloc(bytes(n)); name = g.remote.alloc(ta.state(g, t).encode() + b"\0")
        P = lambda v: struct.pack("<I", v)
        cp = lambda dst: b"\xbe" + P(b) + b"\xbf" + P(dst) + b"\xb9" + P(n) + b"\xf3\xa4"
        code = b"\x60" + cp(A) + b"\x68" + P(name) + b"\x68" + P(t) + b"\xb8" + P(fn) + b"\xff\xd0" + cp(B) + b"\x61\xc2\x04\x00"
        g.game_thread_call(g.remote.alloc(code), 0)
        x = np.frombuffer(g.p.read(A, n), dtype="<u4"); y = np.frombuffer(g.p.read(B, n), dtype="<u4")
        print("re-entry of %s (%s): words changed inside the call: %s" % (nm, ta.state(g, t), {hex(4 * k): (int(x[k]), int(y[k])) for k in np.nonzero(x != y)[0]}))
        tc.run(g, 0.2)
        z = block(g, t)[1]
        print("   and a frame later: %s" % {hex(4 * k): (int(y[k]), int(z[k])) for k in np.nonzero(y != z)[0] if z[k] < 0x100 or y[k] < 0x100})
        # state table: record words
        vm = g.p.u32(t + 0xa43); tab = g.p.u32(vm + 0x5d); cnt = g.p.u32(vm + 0x65)
        for i in range(cnt):
            rec = g.p.u32(tab + 4 * i)
            try: snm = g.p.cstr(g.p.u32(rec + 8), 96)
            except OSError: continue
            if snm.endswith("sPatrol") or snm.endswith(".Wait") :
                ws_ = struct.unpack("<8I", g.p.read(rec, 32))
                print("   state rec %s: %s" % (snm, [hex(v) for v in ws_]))
                for v in ws_[1:8]:
                    try: print("      %#x -> %s" % (v, g.p.read(v, 48).hex()))
                    except OSError: pass
        tc.run(g, 6.0)
        # 3. save / load
        for rnd in range(int(os.environ.get("ROUNDS", "2"))):
            ws = walkers(g)
            pre = track(g, ws, 2.0, 0.25)
            g.press("f5"); tc.run(g, 1.5)
            mem = {nm: block(g, t)[1] for nm, t in ws.items()}
            print("round %d: saved: %s" % (rnd, glob.glob(os.path.join(ts.SAVES, "**", "*_99.sav"), recursive=True)[:1]))
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            g.take_log(); g.press("f9"); tc.run(g, 0.3)
            ok = al.wait_load(g, call, loads0, "C2_2", True, [0])
            print("  load done", ok)
            tc.run(g, 0.3)
            ws2 = {nm: t for nm, t in tc.chars(g).items() if nm in ws}
            post = track(g, ws2, 3.0, 0.25)
            for nm in sorted(ws):
                h0, d0 = heading(pre[nm]); h1, d1 = heading(post.get(nm, [])[:9])
                dd = None if h0 is None or h1 is None else (h1 - h0 + 180) % 360 - 180
                print("  %-28s before %s (%.0f cm) after %s (%.0f cm) diff %s state now %s" % (nm, None if h0 is None else round(h0), d0,
                      None if h1 is None else round(h1), d1, None if dd is None else round(dd), ta.state(g, ws2[nm]) if nm in ws2 else None))
            tc.run(g, 10.0)
    finally:
        try: g.close()
        except Exception: pass
        shutil.rmtree(ts.SAVES, ignore_errors=True)

if __name__ == "__main__":
    main()
