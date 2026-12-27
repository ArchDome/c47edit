"""Real-time frame pacing of a level (owner 2026-12-20: "jitteriness in Find the Uwa Tribe"; the laptop is the
minimum-spec target). NOT lockstep: the game runs on the wall clock (lock=False) on the hidden desktop, and every
presented frame is timestamped at RenderOpenGL's SwapBuffers (headless Game.frame_clock: QueryPerformanceCounter +
the frame's camera yaw).

    python re/frame_pacing.py C4_1 [C1_2 ...] [--stock] [--secs 6] [--res 640x480] [--only c47menu,c47turn]
                              [-sec:Key=value ...] [--csv DIR] [--tag NAME] [--asi PATH]

Phases (each --secs long, after the level is up and Esc skipped any intro): stand (no input), walk (W held, key
repeat), turn (a steady mouse turn: one posted move of DX px from the window centre every 2 ms, from a Python thread,
never the real cursor), latency (single 40 px mouse moves, each followed by a re-centre; the time from the post to the
first presented frame whose camera yaw changed).
--stock: no plugins. Default: the test install's shipped plugins (scripts/*.asi with the inis beside them).
--only: load just these of the shipped plugins (bisect). -sec:Key=value: an ini override in c47menu.ini
(e.g. -Menu:LiveStats=1); the plugins and inis are copied to a temp folder first.
--sound: with Sound.dll (muted), as a player has it: the guards' hearing costs time too.
Prints per phase: fps, frame time median / p99 / max (ms), hitches (frames > 2x the median) and where they fall,
and for the turn: yaw step per frame (median, rel sd), angular speed per frame rel sd (judder), zero-yaw frames.
Writes test-results/frame_pacing_<tag>.json (+ per-frame CSV with --csv).
"""
import glob, json, math, os, shutil, statistics, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import headless
from headless import u32, wintypes, ctypes

def arg(name, default=None):
    for i, a in enumerate(sys.argv):
        if a == name and i + 1 < len(sys.argv): return sys.argv[i + 1]
    return default

def plugin_set(only, overrides):
    src = os.path.join(headless.GAME, "scripts")
    names = ["c47gfx", "c47hud", "c47turn", "c47menu"]                 # the order the ASI loader would not care about
    names = [n for n in names if os.path.exists(os.path.join(src, n + ".asi"))]
    if only is not None: names = [n for n in names if n in only]
    d = tempfile.mkdtemp(prefix="fpace_", dir=os.path.join(TOOLS, "test-results"))
    for n in names:
        for ext in (".asi", ".ini"):
            if os.path.exists(os.path.join(src, n + ext)): shutil.copy2(os.path.join(src, n + ext), d)
    swap = arg("--asi")                                                   # --asi PATH: this build instead of the installed one (same name)
    if swap: shutil.copy2(swap, os.path.join(d, os.path.splitext(os.path.basename(swap))[0].split(".")[0] + ".asi"))
    for o in overrides:                                                   # Section:Key=value in c47menu.ini
        sec, kv = o.split(":", 1); k = kv.split("=", 1)[0]
        ini = os.path.join(d, "c47menu.ini"); lines = open(ini).read().splitlines() if os.path.exists(ini) else []
        lines = [l for l in lines if not l.startswith(k + "=")]
        if "[%s]" % sec not in lines: lines.append("[%s]" % sec)
        lines.insert(lines.index("[%s]" % sec) + 1, kv)
        open(ini, "w").write("\n".join(lines) + "\n")
    return [os.path.join(d, n + ".asi") for n in names], d

def pct(s, p): return s[min(len(s) - 1, int(p * len(s)))]

def stats(fr, t0, t1):
    """Frame-time stats over frames presented in [t0, t1)."""
    ts = [t for t, _ in fr if t0 <= t < t1]
    dts = [(b - a) * 1000 for a, b in zip(ts, ts[1:])]
    if len(dts) < 10: return {"frames": len(dts)}
    s = sorted(dts); med = statistics.median(dts)
    hitch_at = [round(ts[i + 1] - t0, 3) for i, d in enumerate(dts) if d > 2 * med]
    worst1 = s[-max(1, len(s) // 100):]                                     # 1% low fps = 1000 / mean of the worst 1%
    gaps = [round(b - a, 3) for a, b in zip(hitch_at, hitch_at[1:])]
    return {"frames": len(dts), "fps": round(len(dts) / (ts[-1] - ts[0]), 1), "med": round(med, 2),
            "p99": round(pct(s, 0.99), 2), "max": round(s[-1], 2), "low1": round(1000 / (sum(worst1) / len(worst1)), 1),
            "sd": round(statistics.pstdev(dts), 2), "hitches": len(hitch_at), "hitch_at": hitch_at[:40],
            "hitch_ms": [round(d, 1) for d in dts if d > 2 * med][:40], "hitch_gaps": gaps[:40]}

def yaw_stats(fr, t0, t1):
    rows = [(t, y) for t, y in fr if t0 <= t < t1 and y is not None]
    st = []; om = []; zero = 0
    for (ta, ya), (tb, yb) in zip(rows, rows[1:]):
        d = abs((yb - ya + 180) % 360 - 180); st.append(d)
        if d < 1e-4: zero += 1
        if tb > ta: om.append(d / (tb - ta))
    if len(st) < 10: return {}
    m = statistics.mean(om) or 1
    sm = statistics.median(st) or 1e-6
    return {"step_med": round(statistics.median(st), 3), "step_max": round(max(st), 3),
            "step_rel_sd": round(statistics.pstdev(st) / (statistics.mean(st) or 1), 3),
            "speed_deg_s": round(m, 1), "speed_rel_sd": round(statistics.pstdev(om) / m, 3),
            "spike": round(max(st) / sm, 2), "zero_frames": zero, "frames": len(st)}

def machine_load():
    """Free RAM (GB), GPU use % (nvidia-smi, if any) and the processes that skew real-time numbers."""
    class MS(ctypes.Structure):
        _fields_ = [("len", wintypes.DWORD), ("load", wintypes.DWORD), ("total", ctypes.c_uint64), ("avail", ctypes.c_uint64),
                    ("a", ctypes.c_uint64), ("b", ctypes.c_uint64), ("c", ctypes.c_uint64), ("d", ctypes.c_uint64), ("e", ctypes.c_uint64)]
    m = MS(); m.len = ctypes.sizeof(m); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    out = {"ram_free_gb": round(m.avail / 2 ** 30, 1)}
    import subprocess
    try:
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=10)
        out["gpu"] = r.stdout.strip()
    except Exception: pass
    try:
        t = subprocess.run(["tasklist"], capture_output=True, text=True, timeout=10).stdout.lower()
        out["others"] = sorted({n for n in ("llama-server.exe", "ollama.exe", "hitman.exe", "hitmancontracts.exe", "hitman2.exe", "hitmanbloodmoney.exe") if n in t})
        out["hitman_count"] = t.count("hitman.exe")
    except Exception: pass
    return out

def run(level, stock, secs, res, only, overrides, csvdir, tag):
    plugins, tmp = ([], None) if stock else plugin_set(only, overrides)
    if "--sound" in sys.argv:              # Sound.dll brings the ASI loader, which loads the shipped plugins too (the copies above stand in for theirs)
        if stock or only: sys.exit("--sound loads all of the install's plugins: not with --stock / --only")
    load0 = machine_load()
    g = headless.Game(level, cmds=["god 1"], res=res, plugins=plugins, timeout=120, sound="--sound" in sys.argv)
    out = {"level": level, "stock": stock, "plugins": [os.path.basename(p) for p in plugins], "res": res,
           "overrides": overrides, "low_prio": os.environ.get("C47_LOW_PRIO") == "1", "host": os.environ.get("COMPUTERNAME"),
           "load": load0}
    try:
        mods = g.p.modules()
        out["gl_icd"] = sorted(m for m in mods if any(k in m for k in ("nvogl", "ig9icd", "ig7icd", "igxelp", "amdxc", "atioglxx", "ig11", "ig12", "opengl32sw", "igd")))
        time.sleep(1.0); g.press("esc"); time.sleep(2.0)                   # any intro / briefing text away
        g.frame_clock(); g.frames()
        menu_asi = [p for p in plugins if os.path.basename(p).lower() == "c47menu.asi"]
        def ptr_scans():                                                   # c47menu_ptr_scans: full scans (bits 0-15), sweep slices (16-27)
            try: return g.plugin_call(menu_asi[0], "c47menu_ptr_scans", ()) if menu_asi else None
            except Exception: return None
        scans0 = ptr_scans()
        r = wintypes.RECT(); u32.GetClientRect(g.hwnd, ctypes.byref(r)); cx, cy = r.right // 2, r.bottom // 2
        post = lambda x: u32.PostMessageW(g.hwnd, 0x0200, 0, (cy << 16) | (x & 0xFFFF))
        u32.PostMessageW(g.hwnd, 0x001C, 1, 0); u32.PostMessageW(g.hwnd, 0x0006, 1, 0)   # active: the mouse is read
        fr = []; marks = {}
        def phase(name, body):
            t0 = g.now(); body(); fr.extend(g.frames()); marks[name] = (t0, g.now())
        def stand():
            end = time.time() + secs
            while time.time() < end: time.sleep(0.2); fr.extend(g.frames())
        def walk():
            vk, sc = g.KEYS["forward"]; g.key_down("forward"); end = time.time() + secs
            while time.time() < end:
                time.sleep(0.03); u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30)); fr.extend(g.frames())
            g.key_up("forward"); time.sleep(0.5)
        dx = int(arg("--dx", "4"))
        def turn():
            stop = []
            def pump():
                while not stop: post(cx + dx); time.sleep(0.002)
            th = threading.Thread(target=pump, daemon=True); th.start(); end = time.time() + secs
            while time.time() < end: time.sleep(0.2); fr.extend(g.frames())
            stop.append(1); th.join(); post(cx); time.sleep(0.5)
        lat = []
        def latency():
            for k in range(12):
                fr.extend(g.frames()); time.sleep(0.25); fr.extend(g.frames())
                t = g.now(); post(cx + (40 if k % 2 == 0 else -40)); time.sleep(0.03); post(cx); time.sleep(0.25)
                new = g.frames(); fr.extend(new)
                prev = None
                for tf, y in [(a, b) for a, b in fr if a < t][-1:] + new:
                    if prev is not None and y is not None and tf > t and abs((y - prev + 180) % 360 - 180) > 0.01:
                        lat.append(round((tf - t) * 1000, 1)); break
                    prev = y
        phase("stand", stand); phase("walk", walk); phase("turn", turn); phase("latency", latency)
        fr.sort()
        for name, (t0, t1) in marks.items():
            if name == "latency": continue
            s = stats(fr, t0 + 0.3, t1); out[name] = s
            if name == "turn": s["yaw"] = yaw_stats(fr, t0 + 0.3, t1)
        out["input_to_present_ms"] = sorted(lat)
        scans1 = ptr_scans()
        if scans0 is not None and scans1 is not None:                      # menu pointer look-ups over the phases (Q7)
            out["ptr_scans"] = {"full": (scans1 & 0xffff) - (scans0 & 0xffff), "sweep_slices": ((scans1 >> 16) - (scans0 >> 16)) & 0xfff,
                                "secs": round(g.now() - marks["stand"][0], 1)}
        out["alive"] = g.alive()
        if plugins:
            try:                                                           # save thumbnails grabbed (c47menu_sv_shots low 16 bits)
                m = [p for p in plugins if os.path.basename(p).lower() == "c47menu.asi"]
                if m: out["thumbs"] = g.plugin_call(m[0], "c47menu_sv_shots", ()) & 0xffff
            except Exception as e: out["thumbs"] = "? %s" % e
        if csvdir:
            os.makedirs(csvdir, exist_ok=True)
            with open(os.path.join(csvdir, "frames_%s.csv" % tag), "w") as f:
                f.write("t_s,dt_ms,cam_yaw_deg,phase\n")
                for (a, y), (b, _) in zip(fr, fr[1:] + [(None, None)]):
                    ph = next((n for n, (t0, t1) in marks.items() if t0 <= a < t1), "")
                    f.write("%.6f,%s,%s,%s\n" % (a, "%.3f" % ((b - a) * 1000) if b else "", "%.4f" % y if y is not None else "", ph))
    finally:
        g.close()
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
    return out

def show(o):
    print("== %s %s on %s, %s%s, plugins %s, GL %s" % (o["level"], "STOCK" if o["stock"] else "MOD", o["host"], o["res"],
          " (low prio)" if o["low_prio"] else "", ",".join(o["plugins"]) or "-", ",".join(o.get("gl_icd", [])) or "?"))
    print("  load before the run:", o.get("load"))
    for ph in ("stand", "walk", "turn"):
        s = o.get(ph)
        if not s or "fps" not in s: print("  %-6s no frames" % ph); continue
        print("  %-6s %6.1f fps  med %5.2f  p99 %6.2f  max %7.2f ms  1%%low %6.1f  hitches %3d  at %s" % (
              ph, s["fps"], s["med"], s["p99"], s["max"], s["low1"], s["hitches"], s["hitch_at"][:12]))
        if ph == "turn" and s.get("yaw"):
            y = s["yaw"]
            print("         yaw/frame med %.3f max %.3f deg (rel sd %.3f, spike x%.1f), %.0f deg/s rel sd %.3f, zero-yaw frames %d/%d" % (
                  y["step_med"], y["step_max"], y["step_rel_sd"], y["spike"], y["speed_deg_s"], y["speed_rel_sd"], y["zero_frames"], y["frames"]))
    print("  input -> present (ms):", o.get("input_to_present_ms"))
    if "thumbs" in o: print("  save thumbnails grabbed:", o["thumbs"])
    if "ptr_scans" in o:
        ps = o["ptr_scans"]
        print("  menu pointer: %d full object-table scans, %d sweep slices in %.0f s (old build: a full scan every 300 ms)" % (
              ps["full"], ps["sweep_slices"], ps["secs"]))

def main():
    levels = [a for a in sys.argv[1:] if not a.startswith("-") and a not in sys.argv[1:][:0]]
    flags_with_value = {"--secs", "--res", "--only", "--csv", "--tag", "--dx", "--asi"}
    levels = [a for i, a in enumerate(sys.argv[1:]) if not a.startswith("-") and sys.argv[i] not in flags_with_value]
    stock = "--stock" in sys.argv; secs = float(arg("--secs", "6")); res = arg("--res", "640x480")
    only = arg("--only"); only = only.split(",") if only else None
    overrides = [a[1:] for a in sys.argv[1:] if a.startswith("-") and ":" in a and "=" in a and not a.startswith("--")]
    csvdir = arg("--csv"); tag0 = arg("--tag", "")
    res_dir = os.path.join(TOOLS, "test-results"); os.makedirs(res_dir, exist_ok=True)
    for lv in levels or ["C4_1"]:
        tag = "%s_%s_%s%s" % (lv, "stock" if stock else ("only-" + "-".join(only) if only else "mod"), os.environ.get("COMPUTERNAME", "pc").lower(), "_" + tag0 if tag0 else "")
        o = run(lv, stock, secs, res, only, overrides, csvdir, tag)
        show(o)
        json.dump(o, open(os.path.join(res_dir, "frame_pacing_%s.json" % tag), "w"), indent=1)

if __name__ == "__main__":
    main()
