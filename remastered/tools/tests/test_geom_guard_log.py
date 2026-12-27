"""Headless test (Q44 / J4, 2026-12-24): GeomGuard writes its state and each level teardown's counts to the session log.

Playtest 042's log had no "guard" line at all, and a quiet log could not tell "the guard checked N geoms and dropped
none" from "the guard was not installed" (tasks/notes/a3-q44.md). c47menu geom_guard.rs gg_tick now writes
  {"e":"guard","d":"geom guard: installed"}       (or NOT installed / off) once the log is on, and
  {"e":"guard","d":"geom guard: level teardown checked N geoms with an extension, dropped D stale links"}
after each teardown (a burst of >= 50 gg_check calls or a drop, then 1.5 s quiet).
Route: C1_2 by the real menu (level list -> laptop power), a private c47menu copy (the TEST install's ini plus
PlaytestDebug=1, so the session log is on). One static ZSTDOBJ of the live scene gets a stale extension block (the
041 record's controller value 46.0, as test_c2_2_dog_death), then F11 F11 (QuickRestart) ends the mission: the scene
is torn down and C1_2 pushed again.
PASS = the "installed" line before the restart; after it exactly one teardown line with a drop, D = 1, the lines'
N summed > 0 and >= the export's count (c47menu_geom_guard); the game alive with C1_2 pushed again.
RUN_ALONE: it empties and reads the shared TEST install's Feedback folder (as test_playtest_level_label).
mutate: [Menu] GeomGuard=0 -> the "off" line, no teardown line (and the game dies at the teardown: the owner's crash).
--stock: main's c47menu (J:\\GameDev\\C47\\mod\\assets\\plugins, before this change) - no guard lines (expected FAIL).
usage: python test_geom_guard_log.py [--stock]       exit 0 = pass
"""
import glob, json, os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
os.environ.setdefault("C47_CRASHLOG", "1")
import headless
from test_c2_2_dog_death import victim, STALE
from test_quick_restart import f10, ORDER

RUN_ALONE = True
STOCK = "--stock" in sys.argv
MUTATE = [("ini", "c47menu", "Menu", "GeomGuard", "0")]
LEVEL = "C1_2"
PLUG = os.path.join(TOOLS, "test-results", "geom_guard_log_plugin")
MAIN_ASI = r"J:\GameDev\C47\mod\assets\plugins\c47menu.asi"

def plugin():
    src = MAIN_ASI if STOCK else os.path.join(ROOT, "mod", "assets", "plugins", "c47menu.asi")
    shutil.rmtree(PLUG, ignore_errors=True); os.makedirs(PLUG)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(src, asi)
    ini = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    lines = open(ini, encoding="latin-1").read().splitlines() if os.path.exists(ini) else []
    lines = [l for l in lines if not l.startswith("PlaytestDebug=")]
    if "[Menu]" not in lines: lines.append("[Menu]")
    lines.insert(lines.index("[Menu]") + 1, "PlaytestDebug=1")
    with open(os.path.join(PLUG, "c47menu.ini"), "w", encoding="latin-1") as f: f.write("\n".join(lines) + "\n")
    print("plugin:", src)
    return asi

def guard_lines(feed):
    out = []
    for p in glob.glob(os.path.join(feed, "session_*.jsonl")):
        for l in open(p, encoding="latin-1"):
            try: e = json.loads(l)
            except ValueError: continue
            if e.get("e") == "guard": out.append(e.get("d", ""))
    return out

def main():
    asi = plugin()
    feed = os.path.join(headless.GAME, "Feedback")
    if os.path.isdir(feed): shutil.rmtree(feed)
    g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=[asi])
    res = {}; seen = []
    log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log() if "cene" in l]
    try:
        g.capture_log()
        g.menu_start_level(LEVEL); g.menu_click(503, 413); g.advance(10)
        for _ in range(2):                                   # a mission intro: skip it
            try: pos = [round(v) for v in g.hero_pos()]
            except Exception: pos = [0, 0, 0]
            if pos != [0, 0, 0]: break
            g.press("esc"); g.advance(4)
        # the log's lines so far, once they stop changing (the menu -> level teardown's line can come a few s late)
        t0 = time.time(); last = None; still = time.time()
        while time.time() - t0 < 45:
            g.advance(0.5); time.sleep(0.1); cur = guard_lines(feed)
            if cur != last: last = cur; still = time.time()
            elif cur and time.time() - still > 5: break
        before = guard_lines(feed)
        gg = lambda: g.plugin_call(asi, "c47menu_geom_guard") & 0xffffffff
        s0 = gg()
        print("guard lines before the restart: %s; export %#x (on %d, drops %d, checks %d)" % (before, s0, s0 & 1, s0 >> 8 & 0xff, s0 >> 16))
        res["'geom guard: installed' in the log before the end"] = before[:1] == ["geom guard: installed"]
        o, nm = victim(g)
        fake = g.remote.alloc(struct.pack("<8I", 0, 0, 0, STALE, 0, 0, 0, 0))
        if o: g.p.write(o + 0x50, struct.pack("<I", fake))
        print("planted a stale link on ZSTDOBJ %#x %r: +0x50 -> %#x ([+0xc] = %#x)" % (o, nm, fake, STALE))
        res["a victim geom found"] = o != 0
        log()
        pushed = None; t0 = time.time(); lost = False
        try:                                                 # (the unguarded teardown can kill the game right after F11)
            f10(g); g.advance(1.0); f10(g)
            while time.time() - t0 < 240:
                g.advance(0.25); time.sleep(0.2); seen += log()
                if pushed is None and any("Prescene push" in s and LEVEL in s for s in seen): pushed = time.time()
                if pushed and time.time() - pushed > 6: break     # GG_QUIET 1.5 s + the worker's tick
        except Exception as e:
            print("game lost during the restart: %s: %s" % (type(e).__name__, e)); lost = True
        alive = not lost and g.alive()
        after = guard_lines(feed)[len(before):]
        s1 = 0
        if alive:
            try: s1 = gg()
            except Exception as e: print("guard counter unreadable (game dying?):", e); alive = False
        print("scenes: %s" % seen[-6:])
        print("guard lines after the restart: %s; export %#x (drops %d, checks %d); alive %s" % (after, s1, s1 >> 8 & 0xff, s1 >> 16, alive))
        tear = []
        for l in after:
            if l.startswith("geom guard: level teardown checked "):
                w = l.split()
                try: tear.append((int(w[5]), int(w[11])))
                except (IndexError, ValueError): tear.append((-1, -1))
        drop = [t for t in tear if t[1] != 0]
        n = sum(t[0] for t in tear) if tear else -1; d = drop[0][1] if len(drop) == 1 else -1
        res["the game survived, %s pushed again" % LEVEL] = alive and pushed is not None
        res["one teardown line with a drop"] = len(drop) == 1
        res["it counts > 0 geoms and 1 dropped link"] = n > 0 and d == 1
        # (n may also hold a few in-play deletions from before s0 that were under the 50-check burst floor)
        res["its counts match the export's"] = alive and n >= (s1 >> 16) - (s0 >> 16) > 0 and d == (s1 >> 8 & 0xff) - (s0 >> 8 & 0xff)
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
    ok = all(res.values())
    for k, v in res.items(): print("%-4s %s" % ("ok" if v else "FAIL", k))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
