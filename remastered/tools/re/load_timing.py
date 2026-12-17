"""Load-speed lane (playtest 019): wall-clock timing of a REAL menu -> level load, split into the engine's own phases.

python re/load_timing.py --level C1_4 [--game DIR] [--plugins DIR|none] [--only a,b] [--runs 2] [--json out.json]
         [--ini "Key value" ...] [--drop-ini Key ...] [--env K=V ...]

  --game DIR      the install to run (default: this worktree's build/Hitman Codename 47 TEST). Set before headless loads.
  --plugins DIR   folder with c47gfx/c47hud/c47turn/c47menu.asi (+ their .ini) to load like the ASI loader does
                  (default: DIR/scripts of the game; "none" = no plugins: the stock game)
  --only a,b      load only these plugins (names without .asi), in the shipped order
  --ini / --drop-ini  extra / removed Hitman.ini lines for this run (e.g. --drop-ini DisablePAL)

Every engine log line is stamped with perf_counter() the moment it arrives (ZSysCom::LogMessage SendMessage's it to our
listener window from the game thread, so the stamp is when the engine printed it). Phases of a level push:
  push -> VTX textures -> LGT textures -> PAL textures -> "Loading pathfinder info." -> Alloc Sequence ok (engine's own
  timer) -> the next scene (laptop) push.  A watchdog thread sends WM_NULL with SendMessageTimeout every 100 ms and
  records the longest stretch the window did not answer (Windows shows "Not responding" after 5 s).
Muted (headless default sound=False + muteaudio), hidden desktop, cursor calls stubbed (headless.py).
"""
import json, os, sys, time, threading, ctypes
from ctypes import wintypes

def arg(name, default=None, many=False):
    vals = [sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == name]
    return vals if many else (vals[-1] if vals else default)

if arg("--game"): os.environ["C47_GAME"] = os.path.abspath(arg("--game"))
for kv in arg("--env", many=True): k, v = kv.split("=", 1); os.environ[k] = v
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import headless

u32 = ctypes.windll.user32
u32.SendMessageTimeoutW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM, wintypes.UINT,
                                    wintypes.UINT, ctypes.POINTER(ctypes.c_size_t)]
ORDER = ("c47gfx", "c47hud", "c47turn", "c47menu")        # c47menu last (harness loader lock, menu_smoke --shipped)

class Stamped(str):
    pass

class TList(list):
    """g.log replacement: every appended engine line gets .t = perf_counter() at arrival. on_line(line) is called too
    (the sampler switch: on at the mission's Push Scene, off at its Alloc Sequence ok)."""
    on_line = None
    def append(self, s):
        x = Stamped(s); x.t = time.perf_counter(); super().append(x)
        if self.on_line: self.on_line(x)

def watchdog(g, out, stop):
    """Longest time the game window did not answer WM_NULL (SMTO_ABORTIFHUNG off, 100 ms timeout)."""
    last_ok = time.perf_counter(); worst = 0.0; worst_at = None
    while not stop.is_set():
        if g.hwnd:
            r = ctypes.c_size_t()
            ok = u32.SendMessageTimeoutW(g.hwnd, 0, 0, 0, 0, 100, ctypes.byref(r))
            now = time.perf_counter()
            if ok: last_ok = now
            elif now - last_ok > worst: worst = now - last_ok; worst_at = last_ok
        time.sleep(0.05)
    out["hang_max_s"] = round(worst, 2); out["hang_from"] = worst_at

def phases(lines, level):
    """Split the log into level pushes: [{scene, push, vtx, lgt, pal, path, alloc, alloc_engine, pal_mb, ...}]."""
    scenes = []; cur = None
    for l in lines:
        s = str(l)
        if "Execute Push Scene" in s:
            cur = {"scene": s.split("Push Scene", 1)[1].strip(), "push": l.t}; scenes.append(cur); continue
        if cur is None: continue
        if "VTX textures" in s: cur["vtx"] = l.t
        elif "LGT textures" in s: cur["lgt"] = l.t
        elif "PAL textures" in s:
            cur["pal"] = l.t
            try: cur["pal_mb"] = float(s.split("Loaded", 1)[1].split("Mb")[0]); cur["pal_n"] = int(s.split(" in ")[1].split()[0])
            except Exception: pass
        elif "pathfinder" in s.lower() and "path" not in cur: cur["path"] = l.t
        elif "Alloc Sequence ok" in s:
            cur["alloc"] = l.t
            try: cur["alloc_engine"] = float(s.rsplit(" ", 1)[1])
            except Exception: pass
    return scenes

def summarize(sc, nxt):
    """Durations (s) between the phase stamps of one scene push."""
    t = lambda k: sc.get(k)
    keys = ["push", "vtx", "lgt", "pal", "path", "alloc"]
    have = [(k, t(k)) for k in keys if t(k) is not None]
    d = {}
    for (a, ta), (b, tb) in zip(have, have[1:]): d["%s>%s" % (a, b)] = round(tb - ta, 3)
    if sc.get("alloc") is not None: d["total"] = round(sc["alloc"] - sc["push"], 3)
    if nxt is not None and sc.get("alloc") is not None: d["alloc>next_push"] = round(nxt["push"] - sc["alloc"], 3)
    for k in ("alloc_engine", "pal_mb", "pal_n"):
        if k in sc: d[k] = sc[k]
    return d

def plugins_for(game):
    p = arg("--plugins")
    if p == "none": return []
    d = p or os.path.join(game, "scripts")
    only = arg("--only")
    names = [n for n in ORDER if (not only or n in only.split(","))]
    return [os.path.join(d, n + ".asi") for n in names if os.path.exists(os.path.join(d, n + ".asi"))]

def one(level):
    game = headless.GAME; plugs = plugins_for(game)
    extra = arg("--ini", many=True); drop = arg("--drop-ini", many=True)
    t0 = time.perf_counter()
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, unique_class=True, plugins=plugs,
                      extra_ini=extra, drop_ini=drop)
    res = {"level": level, "game": game, "plugins": [os.path.basename(p) for p in plugs], "boot_s": round(time.perf_counter() - t0, 2)}
    stop = threading.Event(); wd = threading.Thread(target=watchdog, args=(g, res, stop), daemon=True)
    try:
        g.log = TList(); g.capture_log(); wd.start()
        smp = None
        if "--sample" in sys.argv:                 # where the game thread spends the mission load (thread_sampler.py)
            import thread_sampler
            smp = thread_sampler.Sampler(g.p, thread_sampler.threads(g.pid)[0]); smp.start()
            lv = level.lower()
            def sw(l, smp=smp, lv=lv):
                s = str(l).lower().replace("\\", "/")
                if "push scene" in s: (smp.on.set() if s.rstrip().endswith("/" + lv) else smp.on.clear())
                elif "alloc sequence ok" in s: smp.on.clear()
            g.log.on_line = sw
        g.menu_start_level(level)
        g.advance(2)
        lines = g.take_log(); sc = phases(lines, level)
        res["scenes"] = []
        for i, s in enumerate(sc):
            res["scenes"].append(dict(scene=s["scene"], **summarize(s, sc[i + 1] if i + 1 < len(sc) else None)))
        mission = [s for s in sc if s["scene"].lower().replace("\\", "/").split("/")[-1] in (level.lower(), level.lower() + ".zip")]
        if mission:
            m = mission[-1]; i = sc.index(m)
            res["mission_total"] = round(m.get("alloc", m["push"]) - m["push"], 3)
            res["pre_to_laptop_done"] = round(sc[min(i + 1, len(sc) - 1)].get("alloc", 0) - sc[max(i - 1, 0)]["push"], 3)
        res["alive"] = g.alive()
        if smp:
            smp.stop(); res["sample"] = smp.report(g.p.modules()); print(res["sample"], flush=True)
        gfx = next((p for p in plugs if os.path.basename(p).lower() == "c47gfx.asi"), None)
        if gfx:                                    # texrep.rs load timers (QPC ticks, 22 = frequency)
            try:
                v = {i: g.plugin_call(gfx, "c47gfx_texrep", (i,)) for i in (1, 2, 3, 13, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 28)}
                f = float(v[22] or 1)
                res["texrep"] = {"seen": v[1], "wseen": v[13], "replaced": v[2], "bad": v[3], "miss": v[23],
                                 "png_mb": round(v[21] / 1e6, 1), "file_s": round(v[16] / f, 2), "decode_s": round(v[17] / f, 2),
                                 "engine_upload_s": round(v[18] / f, 2), "gl_s": round(v[19] / f, 2), "engine_world_s": round(v[20] / f, 2),
                                 "cache_hits": v[24], "cache_writes": v[25], "cache_s": round(v[26] / f, 2), "no_ghost": v[28]}
            except Exception as e:
                res["texrep"] = {"error": str(e)[:80]}
    finally:
        stop.set(); wd.join(2); g.close()
    return res

def main():
    level = arg("--level", "C1_4"); runs = int(arg("--runs", "1")); out = []
    for r in range(runs):
        res = one(level); res["run"] = r + 1; out.append(res)
        m = next((s for s in res.get("scenes", []) if s["scene"].lower().endswith(level.lower()) or s["scene"].lower().endswith(level.lower() + ".zip")), {})
        print("run %d %s: mission %.2f s (engine %.2f) %s | hang max %.2f s | %s" % (
            r + 1, level, res.get("mission_total", -1), m.get("alloc_engine", -1),
            " ".join("%s=%.2f" % (k, v) for k, v in m.items() if ">" in k), res.get("hang_max_s", -1),
            ",".join(res["plugins"]) or "no plugins"), flush=True)
        if res.get("texrep"): print("   texrep (whole run): %s" % res["texrep"], flush=True)
    if arg("--json"):
        os.makedirs(os.path.dirname(os.path.abspath(arg("--json"))), exist_ok=True)
        json.dump(out, open(arg("--json"), "w"), indent=1)

if __name__ == "__main__":
    main()
