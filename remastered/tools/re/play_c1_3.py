"""A REAL play-through of C1_3 (The Massacre at Cheung Chau Fish Restaurant), recorded as a video.

Same walk data as walk_c1_3.py (re/walks/C1_3.ini, re/walklib.py) but EVERY leg walked (teleport_legs forced to 0:
no placement, no writes to the game at all - real input only, the driver only reads memory to steer and aim), with
the mod's plugins loaded, and a video of the game's own frames with a caption strip (re/playrec.py).

python re/play_c1_3.py [--until STEP] [--tag NAME] [--every N] [--no-video] [--probe] [--keep-saves] [--from STEP]
  --until STEP  stop after that step        --tag NAME  added to the video / log file names
  --keep-saves  F5 after each step from SAVE_AFTER on, copy the quicksave to re/headless_runs/play_c13/saves/<step>.*
  --from STEP   (development only, the video says so) start the level, put <step>.* back as the quicksave, F9, go on
                with the step after it - to work on the late steps without replaying the ambush each time
  --every N     one video frame per N game frames (default 2 = 15 fps of game time at the lockstep's 30)
  --probe       start the level, print where 47 and everyone are, record 20 s, stop
Video + log: <main checkout>/tools/test-results/playthrough/C1_3_<date>_<time>[_tag].mp4 / .log (git-ignored, local).
Hidden desktop, muted, C47_LOW_PRIO=1, posted window messages only (headless.py).
"""
import datetime, math, os, shutil, sys, time, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("C47_LOW_PRIO", "1")
import numpy as np
import walklib, playrec

WATCH = ("RedDragonMember", "PoliceChief", "FrontDoorGuard", "BlueLotusMember", "StreetGuard1", "StreetGuard2", "PatrolGuard1", "PatrolGuard2")
MAIN = r"J:\GameDev\C47"
OUT = os.path.join(MAIN, "tools", "test-results", "playthrough")


def arg(k, d=None):
    return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d


SAVES = os.path.join(HERE, "headless_runs", "play_c13", "saves")   # git-ignored
SAVE_AFTER = ("red", "suit", "hide", "enter", "chief", "amulet_drop")   # red: drag experiments start from the kill
SOFT = ("amulet", "suit")    # a miss here doesn't stop the play-through (the rest still films)


def main():
    walklib.S["teleport_legs"] = 0                    # cheat-free: every leg walked
    lv = walklib.Level("C1_3")
    until = arg("--until"); tag = arg("--tag", ""); every = int(arg("--every", "2"))
    os.makedirs(OUT, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y-%m-%d_%H%M")
    base = os.path.join(OUT, "C1_3_%s%s" % (stamp, "_" + tag if tag else ""))
    logf = open(base + ".log", "w", encoding="utf-8")
    t_wall = time.time()

    def log(*a):
        s = " ".join(str(x) for x in a); print(s, flush=True); logf.write(s + "\n"); logf.flush()

    g, call = walklib.start_game(lv.name)
    w = walklib.Walk(g, call, lv.zip, log=log)
    w.lv = lv
    rec = None

    def info():
        c = w.cap
        try: p = w.pos()
        except Exception: p = None
        l1 = "%s   [%s]  %s" % (lv.name, c.get("step") or "-", c.get("op") or "")
        l2 = c.get("note") or ""
        l3 = ""
        if p is not None:
            l3 = "47 at (%.0f, %.0f)" % (p[0], p[2])
            tg = c.get("target")
            if tg is not None: l3 += "   next point %.1f m away" % (w.dist(tg) / 100.0)
            try: l3 += "   outfit %s   hand %s" % (w.dress(), w.held())
            except Exception: pass
        l4 = "game time %d:%02d" % (int(w.t()) // 60, int(w.t()) % 60)
        if w.t() - world_log[0] >= 10.0:                  # what the people that matter do, every 10 s of game time
            world_log[0] = w.t(); parts = []
            for n in WATCH:
                try:
                    q = w.cpos(n); parts.append("%s (%d, %d) %s%s" % (n, q[0], q[2], w.state(n).split(".")[-1], " DEAD" if w.dead(n) else ""))
                except Exception: pass
            if parts: log("      [%d s] %s" % (w.t(), "; ".join(parts)))
        return [l1, l2, l3, l4]

    ok = False; last = None; world_log = [0.0]
    try:
        if "--no-video" not in sys.argv:
            rec = playrec.Recorder(g, base + ".mp4", every=every, info=info)
            rec.card(["Hitman: Codename 47 - Remastered and Restored", "C1_3 The Massacre at Cheung Chau Fish Restaurant",
                      "played by a bot through real keyboard / mouse input only", stamp.replace("_", " ")]
                     + (["development run: starts from the save made after step '%s'" % arg("--from")] if arg("--from") else []), 3.0)
        if "--probe" in sys.argv:
            log("47 at", np.round(w.pos()), "room", w.nav.room_of(w.pos()), "outfit", w.dress(), "yaw %.1f" % g.hero_yaw())
            log("inventory:", w.inventory()); log("objectives:", w.objectives())
            for n, t in sorted(w.chars().items()):
                try: log("  %-22s %s %s  view %s" % (n, np.round(g.char_pos(t)), w.state(n), w.view_dir(n)))
                except Exception as e: log("  %s: %s" % (n, e))
            w.cap.update(step="probe", op="standing still", note="looking at the start")
            g.advance(20.0); ok = True; return
        inv = w.inventory(); log("start: 47 at %s, inventory %s" % (np.round(w.pos()), inv))
        missing = [i for i in lv.needs if not any(walklib.same_item(i, n) for n in inv)]
        if missing: raise walklib.Fail("start loadout lacks %s" % missing)
        frm = arg("--from"); steps = list(lv.steps)
        if frm:
            w.cap.update(step=frm, op="loading the save made after %s (development run)" % frm, note="")
            walklib.restore(w, call, SAVES, frm); steps = steps[steps.index(frm) + 1:]
            log("from %s: loaded; 47 at %s, outfit %s, inventory %s, objectives %s" % (frm, np.round(w.pos()), w.dress(), w.inventory(), w.objectives()))
        for s in steps:
            try: walklib.play(w, lv, s)
            except walklib.Fail as e:
                if s not in SOFT: raise
                log("   %s FAILED (%s) - carrying on without it, for the rest of the footage" % (s, e))
            last = s
            c = walklib.checks(w, lv, s)
            bad = [k for k, v in c.items() if not v]
            log("   after %s: %d/%d checks%s" % (s, len(c) - len(bad), len(c), (" NOT: " + "; ".join(bad)) if bad else ""))
            if "--keep-saves" in sys.argv and s in SAVE_AFTER:
                try:
                    os.makedirs(SAVES, exist_ok=True)
                    for f in walklib.save(w, call): shutil.copy2(f, os.path.join(SAVES, s + os.path.splitext(f)[1]))
                    log("   saved after %s" % s)
                except Exception as e: log("   save after %s: %s" % (s, e))
            if s == until: break
        if not until and hasattr(w, "finish"): w.finish()
        ok = True
    except walklib.Fail as e:
        cur = w.cap.get("step")
        if cur == "exit" and "gone" in str(e).lower() or cur == "exit" and "not a number" in str(e):
            ok = True; last = "exit"; log("the level ended at the escape car (%s)" % e); w.cap["note"] = "mission over: 47 reached the escape car"
        else:
            log("FAILED at %s: %s" % (cur, e)); w.cap["note"] = "FAILED: %s" % e
        try: g.advance(3.0)
        except Exception: pass
    except Exception as e:
        log("ERROR: %s" % e); log(traceback.format_exc()); w.cap["note"] = "ERROR: %s" % e
    finally:
        log("result: %s, last step %s, %.0f s game time, %.0f s wall" % ("ok" if ok else "stopped", last, w.t() if g.alive() else -1, time.time() - t_wall))
        if rec:
            try: rec.card(["done" if ok else "stopped", "last step: %s" % last, (w.cap.get("note") or "")[:70]], 3.0)
            except Exception: pass
            rec.finish()
        try: g.close()
        except Exception: pass
        logf.close()


if __name__ == "__main__":
    main()
