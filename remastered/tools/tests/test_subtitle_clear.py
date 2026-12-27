"""Automated headless test: no subtitle stays up for good (playtest 004: 'the trespass subtitle "leave immediately"
never went away').

Cause: in-world lines are Dialog.ShowText ... sleep ... Dialog.RemoveText in one state; a state switch in between
(the guard cut off by an event: attacked, alerted, turned hostile) skips the RemoveText and the subtitle stays.
Two fixes, two parts:
  1. c47menu subtitles.rs (safety net for every level and script): the HUD's "SubTitles" window showing the same text
     for 15 s is hidden. Test: C1_4 DefaultScene boot with c47menu; a line is written to the HUD the way RemoveText's
     counterpart does (IngameDisplay vfunc 0x64(text), found by scratch/osd_subtitle_probe.py) and never removed.
     Pass = up at first, down 17 s later, the plugin counted 1. `--stock` = without the plugin (expected FAIL).
  2. scripts (rr_trespass.py RRStopSaying + rr_door_guard.py + rr_free_speech.py): the speaker keeps his ref in scene
     int RR_SubOwner and C1_4's guard family takes the line off in the hooks the base states call on the way out
     (OnDead, OnStrangulate, OnAttackTarget, OnHuntTarget, OnBeginGuard) and at his next ValidateAttack once the line
     has run its time. Test (regression: lines still show and end): like test_door_guard, a copy of the BUILT C1_4
     with 47 in the warning box of AsianBodyguard_YoungGardenNearMeetingRoom; 47 walks out and back in -> his
     "NoEntrance" line (RRSAY) -> subtitle up -> the guard is killed at once (Die native) -> down within 4 s (the Die native runs no hooks: line time 1.9 s + the 1.5 s hold; real kills clear it at once).
     (Measured: the Die native does NOT cut the line short - the stock scripts clear it too, at 1.9 s - so part 2
     cannot fail on stock; the interrupting events need a real fight.)
"""
import os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy, zipfile
import numpy as np
from test_door_guard import GUARD, BOX, DOOR, Walker

DIE = 0xfe009c0
SHOWN = 0x100000
# tests/mutate.py: part 1 without c47menu (subtitles.rs has no ini switch of its own; Subtitles=0 hides every line).
# no_plugin would crash in plugin_call(c47menu_subtitles); STOCK skips that read. Part 2 is not under any switch (it
# cannot fail on stock: see the docstring).
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]

def stock_scripts(zpath):
    """The built sources with the RR_SubOwner marks removed: lines end with a plain RemoveText as before."""
    z = zipfile.ZipFile(zpath); out = {}
    for n in z.namelist():
        if not n.lower().endswith(".sdl"): continue
        t = z.read(n).decode("latin-1")
        if "RR_SubOwner" not in t: continue
        t2 = re.sub(r"[ \t]*Com\.SetSceneInt\(\"RR_SubOwner\", iRefThis\);[^\r\n]*\r?\n", "", t)
        t2 = re.sub(r"(sleep\(fR?R?Time\);\r?\n\t*)RRStopSaying\(\);", r"\1Dialog.RemoveText();", t2)
        if t2 != t: out[n] = t2.encode("latin-1")
    z.close()
    return out

def build(p, stock):
    tool = os.path.join(TOOLS, "re", "place_near_post.py")      # (168, 116) = post -> centre of his warning box
    r = subprocess.run([sys.executable, tool, "C1_HongKong/C1_4.zip", GUARD, "--dist", "204", "--dx", "168", "--dz", "116",
                        "--out", p], capture_output=True, text=True)
    if r.returncode: raise SystemExit(r.stdout + r.stderr)
    testcopy.make(p, p, drop=("",), scripts=stock_scripts(p) if stock else None)

def subtitle_window(g):
    raw = np.frombuffer(g.p.read(g.p.u32(g._sysmem() + 0xd), 0x40000 * 4), dtype="<u4")
    for p in raw[(raw != 0) & (raw != 0xffffffff)]:
        p = int(p)
        try:
            if g.p.cstr(g.p.u32(p + 0x34), 12) == "SubTitles": return p
        except OSError: pass
    return 0

def guard_obj(g):
    for t in g.characters():
        try:
            if g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60) == GUARD: return t
        except OSError: pass
    return 0

def run(rel):
    g = headless.Game(rel.replace("\\", "/"), cmds=["god 1"], lock=True)
    res = {"said": None, "up": None, "after": []}
    try:
        g.capture_log(); g.advance(1.0)
        sub = subtitle_window(g); guard = guard_obj(g)
        res["found"] = (hex(sub), hex(guard))
        w = Walker(g)
        w.face(BOX + (BOX - DOOR) * 3); g.hold("forward", 2.5); g.advance(1.5); w.face(BOX)
        for k in range(60):
            if not w.said("NoEntrance"): g.hold("forward", 0.2) if k < 15 else None
            g.step(3); w.pump()
            if w.said("NoEntrance"): break
        if not w.said("NoEntrance"): return res
        res["said"] = w.said("NoEntrance")[0][1]
        g.step(2); res["up"] = bool(g.p.u32(sub + 0x3c) & SHOWN)
        die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
        g.remote.call(die, (), this=guard); t0 = g.time()
        for _ in range(24):
            g.advance(0.25)
            res["after"].append((round(g.time() - t0, 2), bool(g.p.u32(sub + 0x3c) & SHOWN)))
        w.pump(); res["log"] = w.log
    finally:
        g.close()
    return res

def stuck_line(stock):
    """Part 1: a HUD line nobody removes."""
    import test_checkpoint as tc, mem
    g = headless.Game("C1_HongKong/C1_4.zip", lock=True, plugins=[] if stock else [tc.ASI])
    try:
        g.advance(3)
        mid, a1, a2 = tc._msg(g, "MSG_WRITESUBTITLE"), tc._msg(g, "MSG_OSDADDOWNER"), tc._msg(g, "MSG_OSDREMOWNER")
        osd = 0
        for base, size, typ in mem.regions(g.p):            # IngameDisplay: ids at +0x150 / +0x154 / +0x164
            if osd or typ != 0x20000 or size > 64 << 20: continue
            try: buf = np.frombuffer(g.p.read(base, size), dtype="<u4")
            except OSError: continue
            for i in np.nonzero(buf == a1)[0]:
                if i + 5 < len(buf) and buf[i + 1] == a2 and buf[i + 5] == mid: osd = base + 4 * int(i) - 0x150; break
        sub = subtitle_window(g)
        g.remote.call(g.p.u32(g.p.u32(osd) + 0x64), (g.remote.alloc(b"Leave immediately!\0"),), this=osd)
        seen = []; t0 = time.time()                         # the plugin's clock is the wall clock (GetTickCount)
        for t in (0.5, 10.0, 17.0, 20.0):
            tc.run(g, t - (time.time() - t0)); seen.append((t, bool(g.p.u32(sub + 0x3c) & SHOWN)))
        n = 0 if stock else g.plugin_call(tc.ASI, "c47menu_subtitles")
    finally:
        g.close()
    print("part 1 (%s): HUD line nobody removes - up at (s, up) %s; plugin took off %d" % ("stock" if stock else "c47menu", seen, n))
    return seen[0][1] and seen[1][1] and not seen[2][1] and not seen[3][1] and n == 1

def main():
    stock = STOCK
    ok1 = stuck_line(stock)
    if stock:
        print("PASS" if ok1 else "FAIL"); sys.exit(0 if ok1 else 1)
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    path, rel = headless.cached_level("C1_HongKong", lambda p: build(p, stock), key=("subtitle_clear", stock),
        depends=[src, os.path.join(TOOLS, "re", "place_near_post.py"), os.path.abspath(__file__)])
    try:
        r = run(rel)
    finally:
        if os.path.exists(path): os.remove(path)
    print("part 2 %s: windows %s; line %s; subtitle up at the kill %s" % ("stock" if stock else "fixed", r.get("found"), r["said"], r["up"]))
    print("   after the kill (s, subtitle up): %s" % r["after"])
    down2 = [u for t, u in r["after"] if t >= 4.0]   # Die does not run the hooks: the line runs its time (1.9 s) + the 1.5 s hold
    ok2 = bool(r["said"]) and r["up"] is True and len(down2) > 0 and not any(down2)
    print("part 2: line shown %s, down after the kill %s" % (r["up"], ok2))
    ok = ok1 and ok2
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
