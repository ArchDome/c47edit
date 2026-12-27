"""Automated headless test: the level label of F12 snapshots / the session log follows the level that is loaded
(c47menu playtest.rs; playtest 030: C2_2 was labelled "C2_1").

The real menu route (level list -> level -> laptop power button), so the engine pushes the level scenes; private
c47menu copy with PlaytestDebug=1. For C2_2 and then (a second game) C1_4: F12, then the snapshot JSON "level" and the
session log's "lvl" / "level" event must name that level.
--stock: the unfixed ASI is not available here; this flag only runs with PlaytestDebug=0 (expected FAIL, no files).  exit 0 = pass
"""
import os, sys, json, glob, shutil, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "PlaytestDebug", "0")]    # no files (the label fix itself has no switch)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "playtest_level_plugin")
POWER = (503, 413)                                   # laptop power button (re/menu_smoke.py)
headless.Game.KEYS["f12"] = (0x7B, 0x58)


def settle(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.015)


def run_level(level, stock):
    os.makedirs(PLUG, exist_ok=True)
    asi = os.path.join(PLUG, "c47menu.asi"); shutil.copy2(ASI, asi)
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nPlaytestDebug=%d\n" % (0 if stock else 1))
    feed = os.path.join(headless.GAME, "Feedback")
    if os.path.isdir(feed): shutil.rmtree(feed)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, unique_class=True, plugins=[asi])
    res = {}
    try:
        g.advance(3)
        g.menu_start_level(level)
        g.menu_click(*POWER); g.advance(10)
        for _ in range(2):                               # a mission intro cut sequence: skip it
            try: pos = [round(v) for v in g.hero_pos()]
            except Exception: pos = [0, 0, 0]
            if pos != [0, 0, 0]: break
            g.press("esc"); g.advance(4)
        settle(g, 4.0)                                   # the plugin's scan runs about once a second
        g.press("f12"); settle(g, 1.5)
        js = sorted(p for p in glob.glob(os.path.join(feed, "001_*.json")) if "_save." not in os.path.basename(p))   # not the save copy
        res["json_level"] = json.load(open(js[-1]))["level"] if js else None
        res["json_name"] = os.path.basename(js[-1]) if js else None
        logs = glob.glob(os.path.join(feed, "session_*.jsonl"))
        lines = [json.loads(l) for l in open(logs[0], encoding="latin-1")] if logs else []
        res["pos_lvls"] = sorted({l.get("lvl") for l in lines if l.get("e") == "pos"})
        res["level_events"] = [l.get("d") for l in lines if l.get("e") == "level"]
    finally:
        g.close()
    return res


def main():
    stock = "--stock" in sys.argv
    checks = {}
    for level in ("C2_2", "C1_4"):
        try:
            r = run_level(level, stock)
        except Exception as e:
            import traceback; traceback.print_exc(); r = {}
        print("  %s: %s" % (level, r))
        checks["%s: snapshot JSON level" % level] = r.get("json_level") == level
        checks["%s: snapshot file name" % level] = (r.get("json_name") or "").startswith("001_%s_" % level)
        checks["%s: position log lvl (never another level)" % level] = r.get("pos_lvls") in ([level], ["", level])
        checks["%s: level event" % level] = bool(r.get("level_events")) and r["level_events"][-1] == level
    bad = [k for k, v in checks.items() if not v]
    for k, v in checks.items(): print("  %-60s %s" % (k, "ok" if v else "FAIL"))
    print("PASS" if not bad else "FAIL: " + "; ".join(bad))
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
