"""Automated headless test: the owner's headline save test - the C1_4 poison dinner (whole-gamestate proof).

Test copy of C1_4 (tools/test_dinner_copy.py --clear 0 --soup --dz -900), put into the TEST install's C1_4.zip for the
run (the original is put back afterwards): Lee Hong and Tzun go to dinner 3 s in, the test switches the chef to RRTestSoup
once: the soup bowl into 47's hand (what his poison cut sequence ends with), 47 starts 9 m from Lee Hong's chair. Real route (level list row
4, so a load restarts the game's way), Easy, god mode. 47 is dressed as a waiter (vfunc 0x504, as the checkpoint
replay dresses him).
  1. Lee Hong and Tzun seated (SittingIdle), the soup in 47's inventory -> F5. Every character's state and spot
     is recorded.
  2. 47 walks off for a few seconds -> F9 (through the restart; the load powers the briefing laptop).
  3. Checks after the load: 47 back within 1 m, waiter suit, the soup in his inventory; Lee Hong and Tzun seated;
     every character in his saved state; those that stood still at the save (seated, guards on post) within 1.5 m.
  4. 47 is put at the table (inside Tzun's check zone): Tzun's DinnerCheck sees a waiter with the soup and plays
     the poison cut. Within 60 s: RRCUT start, ZunPoisonCut 1L + 2Z, RRCUT end; no script error, no new "Unable to
     locate actor" (the cut's one-actor lines log some by design: counted, compared with --baseline), the game
     lives, nobody missing, nobody left in a cut state.
--curtain: the load curtain on (a plugin copy with [Menu] LoadScreen=1, test_saves_c1_4.plugin_copy).
--baseline: no F5 / F9 - step 4 straight away (what the cut logs without a load).
--keep-copy: leave the test copy installed.
"""
import glob, os, re, shutil, struct, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
import numpy as np
import test_checkpoint as tc
import test_saves as ts
import test_saves_alert as ta
import test_saves_c1_4 as t14

RUN_ALONE = True
# mutate.py: SV_SKIP 2 = the load leaves the characters' states + members out (saves.rs sv_place_living,
# c47menu_sv_skip) -> red at "every character in his saved state"; saves off = F5 / F9 take the old checkpoint route
# (no _99.sav, no saves.rs load counted) -> red at "saved" / "load done"
MUTATE = [("const", "SV_SKIP", 2), ("feature_off", "saves")]
SV_SKIP = 4096 if "--pathreq" in sys.argv else 0       # --pathreq: as before 12-25, the walk asked for before the load carries Tzun off his chair
LVL = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
ORIG = os.path.join(TOOLS, "test-results", "c1_4_original.zip")
COPY = os.path.join(TOOLS, "test-results", "c1_4_soup.zip")
SUIT = "AsianWaiter_Green"
DRESS_PATH = 0x0fee4f04                                 # "AllLevels/HitmanDress.zip\HitmanDress" (checkpoint.rs)
SEATED = ("TriadLeader", "ZunTheBodyguard")             # Lee Hong, Tzun
CUT = ("C1_4_Zun.PlayCutSeq", "CutSeq")
BASE_ACTOR = 5                                          # the cut's one-actor lines without a load (--baseline, 2026-12-03)
BOX = (-1125.0, 300.0, 5449.0)                          # CheckInsideBoxes/BoxPoisonZun (world, from the level)

def install_copy():
    os.makedirs(os.path.dirname(ORIG), exist_ok=True)
    if not os.path.exists(ORIG): shutil.copy2(LVL, ORIG)
    subprocess.run([sys.executable, os.path.join(TOOLS, "test_dinner_copy.py"), "--clear", "0", "--soup", "--dz", "-900",
                    "--out", COPY], cwd=TOOLS, check=True, capture_output=True)
    shutil.copy2(COPY, LVL)

def restore():
    if os.path.exists(ORIG): shutil.copy2(ORIG, LVL); os.remove(ORIG)

def dress(g, name):
    """47 into outfit `name` on the game thread (vfunc 0x504(name, HitmanDress path))."""
    h = g.hero(); fn = g.p.u32(g.p.u32(h) + 0x504)
    path = g.p.modules()["hitmandlc.dlc"] + (DRESS_PATH - 0x0fcc0000)
    nm = g.remote.alloc(name.encode() + b"\0")
    code = (b"\x68" + struct.pack("<I", path) + b"\x68" + struct.pack("<I", nm) + b"\xb9" + struct.pack("<I", h)
            + b"\xb8" + struct.pack("<I", fn) + b"\xff\xd0" + b"\xc2\x04\x00")
    g.game_thread_call(g.remote.alloc(code), 0); g.step(1)

def soup(g):
    try: return [n for _, n, _ in tc.inventory(g) if n and ("soup" in n.lower() or "bowl" in n.lower())]
    except Exception as e: return ["? %s" % e]

def snapshot(g):
    return {nm: (ta.state(g, t), np.array(g.char_pos(t), dtype=float), bool(g.p.read(t + 0x76e, 1)[0]))
            for nm, t in tc.chars(g).items() if g.p.u32(t + 0x1f6)}

LOG = []
def pump(g, secs, ev, errs, actor):
    end = time.time() + secs
    while time.time() < end:
        tc.run(g, 0.25)
        for l in g.take_log():
            LOG.append(l.rstrip())
            m = re.search(r"(RRCUT \w+|RRSAY \S*ZunPoisonCut\S*|RRTEST \w+)", l)
            if m: ev.append(m.group(1))
            if "Unable to locate actor" in l: actor.append(l.strip()[-90:])
            elif re.search(r"rror", l) and "sysfilewintel" not in l.lower(): errs.append(l.strip()[-120:])

def main():
    baseline = "--baseline" in sys.argv
    shutil.rmtree(ts.SAVES, ignore_errors=True)
    install_copy()
    asi = t14.plugin_copy() if "--curtain" in sys.argv else tc.ASI
    ta.ASI = asi
    checks = {}; ev = []; errs = []; actor = []
    g = None
    try:
        g = headless.Game(None, cmds=["god 1"], lock=True, timeout=240, own_profile=True, plugins=[asi])
        call = lambda name, *a: g.plugin_call(asi, name, a)
        t14.to_level(g)
        g.capture_log()                                       # (script prints: the flag is set again in the level)
        call("c47menu_sv_set_difficulty", 0)
        dress(g, SUIT); tc.run(g, 1.0)
        tc.run(g, 3.0)                                         # (after the herb shop's ServeSoupPosition to the chef)
        ta.set_state(g, tc.chars(g)["AsianChef"], "C1_4_Chef.RRTestSoup")   # the soup into 47's hand, once
        print("47 wears:", tc.dress(g))
        # Lee Hong and Tzun seated, the soup in hand
        for i in range(120):
            pump(g, 1.0, ev, errs, actor)
            cs = tc.chars(g); st = {n: ta.state(g, cs[n]) for n in SEATED if n in cs}
            if all((st.get(n) or "").endswith("SittingIdle") for n in SEATED) and "RRTEST soup" in ev: break
        print("after %d s: %s, soup %s, events %s" % (i + 1, st, soup(g), ev))
        for l in [l for l in LOG if re.search(r"CHEF|RRTEST|Chef|rror", l)][:12]: print("  log:", l[-110:])
        checks["seated, soup in hand before the save"] = all((st.get(n) or "").endswith("SittingIdle") for n in SEATED) and bool(soup(g))
        checks["no cut before the save"] = not any(e.startswith("RRCUT") for e in ev)
        g.shot(os.path.join(TOOLS, "test-results", "poison_dinner_save.png"))
        before = snapshot(g); tc.run(g, 2.0); at = snapshot(g)
        still = [n for n in at if n in before and not at[n][2] and np.linalg.norm(at[n][1] - before[n][1]) < 10]
        print("%d characters, %d standing still (seated / on post)" % (len(at), len(still)))
        if not baseline:
            g.press("f5"); tc.run(g, 1.5)
            checks["saved"] = len(ts.quick_saves()) >= 1
            save_pos = np.array(g.hero_pos()); at = snapshot(g); soup_at = soup(g)
            for k in ("back", "left"):                         # 47 walks off
                g.hold(k, 2.5); tc.run(g, 0.5)
            print("47 walked %.0f cm off" % np.linalg.norm(np.array(g.hero_pos()) - save_pos))
            loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff
            if SV_SKIP: call("c47menu_sv_skip", SV_SKIP)
            g.take_log(); g.press("f9")
            checks["load done"] = t14.wait_load(g, call, loads0, "F9")
            checks["game alive after the load"] = g.alive()
            if not g.alive(): raise RuntimeError("the game died in the load")
            tc.run(g, 2.0); g._hero = 0
            for _ in range(10):
                if np.linalg.norm(np.array(g.hero_pos())) > 1: break
                tc.run(g, 0.5); g._hero = 0
            if "--curtain" in sys.argv:
                ls = call("c47menu_ls")
                checks["curtain drawn, then down"] = ls & 1 == 0 and (ls >> 8) & 0xffff > 30
                print("curtain: %d frames" % ((ls >> 8) & 0xffff))
            g.shot(os.path.join(TOOLS, "test-results", "poison_dinner_loaded.png"))
            d47 = float(np.linalg.norm(np.array(g.hero_pos()) - save_pos))
            print("47 %.0f cm from his saved spot, wears %s, soup %s (at the save: %s)" % (d47, tc.dress(g), soup(g), soup_at))
            checks["47 back"] = d47 < 100
            checks["waiter suit back"] = (tc.dress(g) or "") == SUIT
            checks["soup in the inventory back"] = bool(soup(g))
            buf = g.remote.alloc(bytes(48)); names = []
            for i in range(16):
                if not call("c47menu_ck_item_name", i, buf): break
                names.append(g.p.cstr(buf, 48))
            ld = call("c47menu_sv_level_dbg")
            print("the save's items (templates): %s; after the template adds: inventory %d, missing %d, level item wrappers %d" % (names, ld & 0xff, (ld >> 8) & 0xff, ld >> 16))
            ci = call("c47menu_ck_items")
            print("the load's items: %d saved, %d added from templates, %d removed, %d level items taken; inventory now %s" % (
                ci & 0xff, (ci >> 8) & 0xff, (ci >> 16) & 0xff, call("c47menu_sv_level_items"), [n for _, n, _ in tc.inventory(g)]))
            now = snapshot(g)
            missing = [n for n in at if n not in now]
            checks["nobody missing"] = not missing
            if missing: print("missing after the load:", missing)
            sdiff = {n: (at[n][0], now[n][0]) for n in at if n in now and at[n][0] != now[n][0] and not at[n][2]}
            print("states that differ from the save (%d of %d):" % (len(sdiff), len(at)))
            for n, (a, b) in sorted(sdiff.items()): print("  %-40s %s -> %s" % (n, a, b))
            checks["every character in his saved state"] = not sdiff
            moved = {n: float(np.linalg.norm(now[n][1] - at[n][1])) for n in still if n in now}
            # 1.5 m: a waiter NPC idling by a table came back 101 cm off once (state unchanged); seated / posted
            # characters are otherwise within a few cm
            far = {n: (round(d), now[n][0]) for n, d in moved.items() if d > 150 and not now[n][0].endswith('.Patrol')}   # a patrol standing at a waypoint at the save walks on
            print("  the largest offsets:", sorted(((round(d), n) for n, d in moved.items()), reverse=True)[:4])
            print("standing still at the save: %d, more than 1 m off after the load: %s" % (len(moved), far))
            checks["seated / posted characters in their places"] = not far
            tc.run(g, 3.0); z = snapshot(g)["ZunTheBodyguard"][1]; off = float(np.linalg.norm(z - at["ZunTheBodyguard"][1]))
            print("Tzun %.0f cm from his chair 3 s later" % off)                # sliding: 95 cm/s (12-25)
            checks["Tzun stays on his chair"] = off < 60
            checks["Lee Hong and Tzun seated"] = all((now.get(n, ("",))[0] or "").endswith("SittingIdle") for n in SEATED)
            ev.clear(); errs.clear(); actor.clear()
        # serve: 47 into Tzun's check zone (the level's CheckInsideBoxes/BoxPoisonZun, by the table): its enter event
        # runs DinnerCheck (waiter suit + SoupBowl -> PlayCutSeq_PoisonZun)
        y = float(np.array(g.hero_pos())[1])
        for k in range(3):
            tc.move(g, g.hero(), np.array([BOX[0], y, BOX[2] - 400.0])); pump(g, 1.0, ev, errs, actor)
            tc.move(g, g.hero(), np.array([BOX[0], y, BOX[2]])); pump(g, 2.0, ev, errs, actor)
            if "RRCUT start" in ev: break
        print("47 put into BoxPoisonZun (%d tries), %.0f cm from Tzun" % (k + 1, np.linalg.norm(np.array(g.hero_pos()) - np.array(g.char_pos(tc.chars(g)["ZunTheBodyguard"])))))
        for _ in range(60):
            pump(g, 1.0, ev, errs, actor)
            if any(e.startswith("RRCUT end") for e in ev): break
        pump(g, 6.0, ev, errs, actor)
        g.shot(os.path.join(TOOLS, "test-results", "poison_dinner_after_cut.png"))
        print("cut events:", ev)
        checks["the poison cut started"] = "RRCUT start" in ev
        left = soup(g); print("after serving: soup in the inventory %s" % left)
        checks["no soup left with 47 after serving"] = not left
        checks["its lines (1L, 2Z)"] = any(e.endswith("/1L") for e in ev) and any(e.endswith("/2Z") for e in ev)
        checks["the cut ended"] = any(e.startswith("RRCUT end") for e in ev)
        checks["no script error"] = not errs
        for e in errs[:8]: print("  error:", e)
        print("'Unable to locate actor' lines: %d (without a load: %d)" % (len(actor), BASE_ACTOR))
        checks["no more 'Unable to locate actor' than without a load"] = len(actor) <= BASE_ACTOR
        for a in sorted(set(actor))[:8]: print("  ", a)
        checks["game alive at the end"] = g.alive()
        cs = tc.chars(g)
        stuck = [(n, ta.state(g, t)) for n, t in cs.items() if any(c in (ta.state(g, t) or "") for c in CUT)]
        print("after the cut: Lee Hong %s, Tzun %s; in a cut state: %s" % (ta.state(g, cs["TriadLeader"]) if "TriadLeader" in cs else None,
              ta.state(g, cs["ZunTheBodyguard"]) if "ZunTheBodyguard" in cs else None, stuck))
        checks["nobody left in a cut state"] = not stuck
        zt = cs.get("ZunTheBodyguard")
        checks["Tzun poisoned (dead)"] = bool(zt) and (bool(g.p.read(zt + 0x76e, 1)[0]) or (ta.state(g, zt) or "").endswith("SleepForEver"))
        if not baseline:
            print("load error %d, members not restored %d, states restored %d, by name only %d" % (
                call("c47menu_sv_err"), call("c47menu_sv_mem_fail"), call("c47menu_sv_states"), call("c47menu_sv_state_suffix")))
    except (OSError, RuntimeError, TimeoutError, KeyError, IndexError) as e:
        import traceback; traceback.print_exc()
        print("stopped early:", e, "- game alive:", g.alive() if g else None); checks["ran to the end"] = False
        for l in LOG[-15:]: print("  log:", l[-120:])
    finally:
        try:
            if g: g.close()
        except Exception: pass
        if "--keep-copy" not in sys.argv: restore()
        shutil.rmtree(ts.SAVES, ignore_errors=True)
    for k, v in checks.items(): print("  %-44s %s" % (k, "ok" if v else "FAIL"))
    ok = bool(checks) and all(checks.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
