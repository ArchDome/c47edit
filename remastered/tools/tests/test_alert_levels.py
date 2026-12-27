"""Automated test: alert levels + blown-disguise memory (feature alert_levels; c47menu alert.rs + tools/rr_alert_levels.py;
tasks/notes/alert.md).

--static (no game): the guard-script patch on the clean C1_2 (after small talk, alone and with enforcers_all): polls
   placed, RRAlertPoll defined before its first use, the poll reads RR_AlertRange / RR_AlertSpotMs and sets RR_DressSeen.
Headless (default; RUN_ALONE): test copy of the built C1_2 with the alert poll, 47 2.5 m in front of the door guard
   (RedDragonMember#door0), the poll's suit line replaced by the guard's own outfit (test only: 47 counts as disguised).
   c47menu with its own ini ([Alert] Enabled=1, Level1Range=500, Level1SpotMs=3000, Messages=1).
   1. level 0 (calm): 20 s, no RRALERT line (RR_AlertRange is 0: the stock behaviour).
   2. c47menu_alert_force(1): within 40 s the hint (RRALERT doubt) then RRALERT spotted, in that order; the plugin then
      reports level >= 1 (c47menu_alert [1]) and RR_DressSeen was consumed (blown count [4] stays 0 here because 47's
      real outfit is his own suit - informational).
`--stock`: the main checkout's c47menu.asi (no alert module): step 2 prints nothing -> FAIL.
"""
import os, shutil, struct, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import rr_small_talk, rr_enforcers_all, rr_alert_levels

MUTATE = [("ini", "c47menu", "Alert", "Enabled", "0")]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
RUN_ALONE = True
POST = "RedDragonMember#door0"
PLUG = os.path.join(TOOLS, "test-results", "alert_plugin")
STOCK_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"
INI = "[Alert]\nEnabled=1\nLevel1Range=500\nLevel1SpotMs=3000\nLevel2Range=800\nLevel2SpotMs=1500\nMessages=1\n"

def static():
    fresh = os.path.join(os.path.dirname(TOOLS), "Hitman Codename 47 GOG FRESH")
    if not os.path.isdir(fresh): fresh = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
    z = zipfile.ZipFile(os.path.join(fresh, "C1_HongKong", "C1_2.zip"))
    out = rr_small_talk.patch("C1_2", z.read, z.namelist())
    texts = {n: b.decode("latin-1") for n, b in out.items()}
    a = rr_alert_levels.patch_texts(texts)
    g = [n for n in a if n.lower().endswith("/guard.sdl")]
    checks = {"patched": bool(a) and bool(g)}
    if g:
        t = a[g[0]]
        checks["polls placed"] = sum(x.count("RRAlertPoll();") for x in a.values()) > 5
        checks["defined before use"] = t.index("function RRAlertPoll()") < t.index("RRAlertPoll();")
        checks["reads range / spot, sets seen"] = all(k in t for k in ('"RR_AlertRange"', '"RR_AlertSpotMs"', '"RR_DressSeen"'))
    e = rr_enforcers_all.patch_texts(texts); t2 = dict(texts); t2.update(e)
    b = rr_alert_levels.patch_texts({n: t2[n] for n in out})
    checks["stacks with enforcers_all"] = any("RRAlertPoll(); RRColleaguePoll();" in x for x in b.values())
    return checks

def build(p):
    import testcopy
    subprocess.run([sys.executable, os.path.join(TOOLS, "re", "place_near_post.py"), "C1_HongKong/C1_2.zip", POST,
                    "--dist", "250", "--dx", "0", "--dz", "-1", "--out", p], check=True, capture_output=True)
    z = zipfile.ZipFile(p)
    texts = {n: z.read(n).decode("latin-1") for n in z.namelist()
             if n.lower().endswith(".sdl") and "RRBarkPoll" in z.read(n).decode("latin-1")}
    z.close()
    out = rr_alert_levels.patch_texts(texts)
    out.update({n: t for n, t in texts.items() if "RRAlertPoll" in t and n not in out})
    assert out, "no small-talk guard scripts to patch (build C1_2 with guard_small_talk)"
    for n, t in out.items():
        out[n] = t.replace(rr_alert_levels.SUIT_LINE, "string sRRA47 = sGuardDress;")
    testcopy.make(p, p, drop=("",), scripts={n: t.encode("latin-1") for n, t in out.items()})

def headless_run(stock):
    import headless
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(STOCK_ASI if stock else os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi"),
                 os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write(INI)
    asi = os.path.join(PLUG, "c47menu.asi")
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
    path, rel = headless.cached_level("C1_HongKong", build, key=("alert_levels", POST, rr_alert_levels.FUNCTION),
        depends=[src, os.path.join(TOOLS, "rr_alert_levels.py"), os.path.join(TOOLS, "re", "place_near_post.py")])
    calm, alert, dbg = [], [], None
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True, plugins=[asi])
        def call(name, *a):
            try: return g.plugin_call(asi, name, a)
            except KeyError: return None
        try:
            g.capture_log(); g.advance(1.0)
            for _ in range(20):
                g.advance(1.0); calm += [l for l in g.take_log() if "RRALERT" in l]
            call("c47menu_alert_force", 1)
            for _ in range(40):
                g.advance(1.0); alert += [l for l in g.take_log() if "RRALERT" in l]
                if any("spotted" in l for l in alert): break
            g.advance(1.0)
            if not stock:
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(b"c47menu_alert\x00")))
                if base: dbg = struct.unpack("<12i", g.p.read(base, 48))
            print("scripts compiled:", g.scripts)
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    return calm, alert, dbg

def main():
    checks = {"static: " + k: v for k, v in static().items()}
    if "--static" not in sys.argv:
        calm, alert, dbg = headless_run("--stock" in sys.argv)
        for l in alert: print("alert:", l.strip()[-40:])
        print("calm: %d lines; plugin dbg %r" % (len(calm), dbg))
        hint = next((i for i, l in enumerate(alert) if "doubt" in l), None)
        spot = next((i for i, l in enumerate(alert) if "spotted" in l), None)
        checks["calm: nothing"] = not calm
        checks["level 1: doubt then spotted"] = hint is not None and spot is not None and hint < spot
        checks["plugin level >= 1"] = bool(dbg) and dbg[1] >= 1
    for k, v in checks.items(): print("%-44s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
