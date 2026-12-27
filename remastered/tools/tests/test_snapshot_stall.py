"""Automated headless test: PlaytestDebug's frame grabs no longer freeze the game - the periodic 2 s grab (playtest 042:
219 hitches, "aim judder", with PlaytestDebug=1) and the F12 snapshot (a deep "roar" at the 12:33:21 F12) - and the
snapshot JSON carries the whole c47menu.ini.

playtest.rs used to grab the frame AND write the PNG (stored deflate, CRC + Adler over every byte: 11 MB at 2560x1440)
and the JSON on the game thread, inside the SwapBuffers hook; meanwhile DirectSound looped its old buffers (the drone).
Now the game thread copies the frame and builds the JSON, and a one-shot thread writes the files. The periodic grab
(the "last clean frame" kept for an F12 over a menu) was a glReadPixels on the game thread every 2 s too; now it reads
into a pixel pack buffer and a thread converts it (playtest.rs pb_step). And ini_lines read
only the first 6144 bytes of c47menu.ini, all comments in the shipped 60 KB file, so the JSON listed none of its settings.

C1_2 in REAL TIME at 2560x1440 with the test install's c47menu.ini (PlaytestDebug=1), every presented frame timestamped
(headless frame_clock):
  1. 12 s of frames without a snapshot (6 periodic grabs): frame time median / p99 / max and the spikes (a frame over
     twice the median and over median + 20 ms); c47menu_pt_grabs says how many grabs went through the PBO
  2. F12: the longest frame gap in the 2 s after it; the snapshot's PNG (valid; its size is printed, not compared
     with the window's) and JSON appear
  3. pass: at least 4 PBO grabs, at most 2 spikes in the 12 s, the F12 gap at most the 12 s max + 40 ms, and the
     JSON's c47menu_ini lists over 200 setting lines (PlaytestDebug among them)
`--asi PATH`: run another c47menu.asi (the old build: expected to FAIL on both counts). c47menu_pt_snap_ms (game-thread ms
of the snapshot, new build only) is printed.
MUTATE: PlaytestDebug=0 (no snapshot at all -> FAIL). headless.mutate_plugins forces it in the test's private plugin
folder's c47menu.ini AFTER this test wrote PlaytestDebug=1 there (the plugin reads the ini next to its DLL); the value the
game ran with is read back and printed.
Feedback/: only the files this run made there are removed (the folder is shared with other runs).
"""
import os, sys, json, glob, shutil, struct, time, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True      # wall-clock frame times
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "snapshot_stall_plugin")
OUT = os.path.join(TOOLS, "test-results", "snapshot_stall")
RES = (2560, 1440)
MAX_SPIKES = 2
MIN_PBO_GRABS = 4
MAX_EXTRA_MS = 40.0
MIN_INI_LINES = 200
headless.Game.KEYS["f12"] = (0x7B, 0x58)

def png_size(path):
    d = open(path, "rb").read()
    if d[:8] != b"\x89PNG\r\n\x1a\n": return None
    pos = 8; idat = b""; w = h = 0
    while pos < len(d):
        n = struct.unpack(">I", d[pos:pos + 4])[0]; t = d[pos + 4:pos + 8]; body = d[pos + 8:pos + 8 + n]
        if zlib.crc32(t + body) & 0xffffffff != struct.unpack(">I", d[pos + 8 + n:pos + 12 + n])[0]: return None
        if t == b"IHDR": w, h = struct.unpack(">II", body[:8])
        if t == b"IDAT": idat += body
        pos += 12 + n
    return (w, h) if len(zlib.decompress(idat)) == h * (1 + 3 * w) else None

def stats(fr):
    ts = [t for t, _ in fr]; dt = sorted((b - a) * 1000.0 for a, b in zip(ts, ts[1:]))
    if not dt: return None
    med = dt[len(dt) // 2]; p99 = dt[min(len(dt) - 1, int(len(dt) * 0.99))]
    spikes = sum(1 for x in dt if x > 2 * med and x > med + 20.0)
    return {"frames": len(ts), "median_ms": round(med, 2), "p99_ms": round(p99, 1), "max_ms": round(dt[-1], 1), "spikes": spikes}

def max_gap_ms(fr):
    ts = [t for t, _ in fr]
    return max((b - a for a, b in zip(ts, ts[1:])), default=0.0) * 1000.0, len(ts)

def main():
    asi = sys.argv[sys.argv.index("--asi") + 1] if "--asi" in sys.argv else ASI
    os.makedirs(PLUG, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    pasi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(asi, pasi)
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), "rb").read().decode("latin-1")
    lines = [l for l in src.replace("\r\n", "\n").split("\n") if not l.strip().lower().startswith("playtestdebug=")]
    i = next(k for k, l in enumerate(lines) if l.strip().lower() == "[menu]")
    lines.insert(i + 1, "PlaytestDebug=1")
    open(os.path.join(PLUG, "c47menu.ini"), "wb").write("\r\n".join(lines).encode("latin-1"))
    print("c47menu.ini: %d bytes (test install's, PlaytestDebug=1)" % len(src))
    feed = os.path.join(headless.GAME, "Feedback")
    had_feed = os.path.isdir(feed)
    before = set(os.listdir(feed)) if had_feed else set()
    new = lambda pat: sorted(f for f in glob.glob(os.path.join(feed, pat)) if os.path.basename(f) not in before)
    g = headless.Game("C1_HongKong/C1_2.zip", cmds=["god 1", "invisible 1"], lock=False, res="%dx%d" % RES, timeout=150, plugins=[pasi])
    ok = False
    pdv = [l.split("=", 1)[1].strip() for l in open(os.path.join(PLUG, "c47menu.ini"), encoding="latin-1").read().splitlines()
           if l.strip().lower().startswith("playtestdebug=")]
    print("c47menu.ini the game runs with: PlaytestDebug=%s" % ",".join(pdv))
    try:
        time.sleep(15.0)                                     # the limo scene; the periodic grab has run
        g.frame_clock(); time.sleep(1.0); g.frames()
        print("window client: %s" % (g.client_size() if hasattr(g, "client_size") else "?"))
        try: gr0 = g.plugin_call(pasi, "c47menu_pt_grabs")
        except Exception: gr0 = None
        time.sleep(12.0); st = stats(g.frames()) or {"max_ms": 0.0, "spikes": 99}
        try: gr1 = g.plugin_call(pasi, "c47menu_pt_grabs")
        except Exception: gr1 = None
        pbo = (gr1 & 0xffff) - (gr0 & 0xffff) if gr0 is not None and gr1 is not None else 0
        print("12 s without a snapshot: %s; grabs through the PBO %d (export %s)" % (st, pbo, "0x%x" % gr1 if gr1 is not None else "none"))
        base = st["max_ms"]
        g.press("f12"); time.sleep(2.0); snap, ns = max_gap_ms(g.frames())
        print("after F12: %d frames in 2 s, longest gap %.1f ms" % (ns, snap))
        try: print("c47menu_pt_snap_ms: 0x%x" % g.plugin_call(pasi, "c47menu_pt_snap_ms"))
        except Exception as e: print("c47menu_pt_snap_ms: none (%s)" % type(e).__name__)
        end = time.time() + 20; pj = pp = None
        while time.time() < end and not (pj and pp):
            time.sleep(0.5)
            pj = (new("*.json") or [None])[-1]
            pp = (new("*.png") or [None])[-1]
        size = png_size(pp) if pp else None
        nini, has_pd = 0, False
        if pj:
            shutil.copy2(pj, os.path.join(OUT, "snapshot.json"))
            j = json.load(open(pj, encoding="utf-8", errors="replace"))
            ini = j.get("mods", {}).get("c47menu_ini", [])
            nini, has_pd = len(ini), any(s.lower().startswith("playtestdebug") for s in ini)
        print("snapshot files: png %s (%s), json %s; c47menu_ini lines %d, PlaytestDebug listed %s"
              % (bool(pp), size, bool(pj), nini, has_pd))
        checks = {"snapshot PNG valid (%s)" % (size,): bool(size),
                  "periodic grabs through the PBO >= %d" % MIN_PBO_GRABS: pbo >= MIN_PBO_GRABS,
                  "frame spikes in 12 s <= %d" % MAX_SPIKES: st["spikes"] <= MAX_SPIKES,
                  "F12 frame gap <= baseline + %.0f ms" % MAX_EXTRA_MS: ns > 0 and snap <= base + MAX_EXTRA_MS,
                  "JSON lists > %d c47menu.ini lines" % MIN_INI_LINES: nini > MIN_INI_LINES and has_pd}
        for k, v in checks.items(): print("  %s %s" % ("ok  " if v else "FAIL", k))
        ok = all(checks.values()) and g.alive()
    finally:
        g.close()
        made = sorted(set(os.listdir(feed)) - before) if os.path.isdir(feed) else []
        for f in made:
            try: os.remove(os.path.join(feed, f))
            except OSError as e: print("Feedback: %s not removed (%s)" % (f, e))
        if not had_feed and os.path.isdir(feed) and not os.listdir(feed): os.rmdir(feed)
        print("Feedback: removed this run's %d file(s): %s" % (len(made), ", ".join(made)))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
