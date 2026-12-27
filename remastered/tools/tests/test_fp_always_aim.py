"""Automated headless test: first person always aims (c47menu fp_hands.rs, ini [Menu] FirstPersonAlwaysAim=1).

C1_4 (private copy), giveall, god 1, c47menu with the test install's c47menu.ini + Suspicion=1 (Normal). Two runs: aim on
(the default) and -iFirstPersonAlwaysAim=0. Each run:
  aim      the Uzi (quick key 3) in first person (F1) at 47's start, 3 s: the engine's aim bit (hero+0x75e 0x20, set by
           its AimAt) must be on in >= 80 % of the samples from 0.5 s on (off run: in none);
  holster  Q: the aim bit is off within 2 s (the engine's blend-out after fp_hands writes now - 2 into hero+0x2f80);
  wire     the fibre wire (quick key 1): no aim;
  guards   the Uzi again, 47 put on test_suspicion's spot (1.5 m from a guard in a trespass zone): the suspicion rate
           (c47menu_sus[7]), its reason [6] and action factor [13] and the time to the guard's warning / alarm (HUD
           RRTrespass / NearByGuardsAlarmed) must match the off run (rate within 10 %, same reason and factor, time within
           2 s (the guard's idle turn spreads it ~1.5 s run to run); since the range gates a gun out this close fills the meter at once, so rate / factor are compared only
           when neither run hit that) - the raised gun must not make guards react differently. (Measured 2026-12-06: with the Uzi out both runs
           alarm the guard - reason 2, factor x2.5 - at the same moment: the gun in hand alarms, the pose adds nothing.)
`--stock` is not offered (the feature is the plugin's).   exit 0 = pass
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from test_quick_items import settle, click
from test_suspicion import place, sym, SPOT

RUN_ALONE = True
MUTATE = [("ini", "c47menu", "Menu", "FirstPersonAlwaysAim", "0")]   # tests/mutate.py (batch 4 proofs: tasks/notes/test-audit-antigravity.md)   (forced in both runs: the "on" run must lose the aim pose)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS.update({"1": (0x31, 0x02), "3": (0x33, 0x04)})

def plugin_dir(tag, extra):
    d = os.path.join(TOOLS, "test-results", "fp_aim_%s" % tag); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, d)
    src = os.path.join(headless.GAME, "scripts", "c47menu.ini")
    lines = open(src).read().splitlines() if os.path.exists(src) else ["[Menu]"]
    over = dict([("Suspicion", "1"), ("Difficulty", "1"), ("DifficultyFromProfile", "0")] + extra)
    lines = [l for l in lines if l.split("=", 1)[0] not in over]
    i = lines.index("[Menu]") if "[Menu]" in lines else 0
    for k, v in over.items(): lines.insert(i + 1, "%s=%s" % (k, v))
    open(os.path.join(d, "c47menu.ini"), "w").write("\n".join(lines) + "\n")
    return os.path.join(d, "c47menu.asi")

def run(tag, extra):
    path, rel = headless.private_level("C1_HongKong")
    shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip"), path)
    asi = plugin_dir(tag, extra); res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), cmds=["god 1", "giveall"], lock=True, text=True, plugins=[asi])
        try:
            sus = sym(g, asi, "c47menu_sus"); hands = sym(g, asi, "c47menu_hands")
            rd = lambda a, n, f: struct.unpack("<%d%s" % (n, f), g.p.read(a, 4 * n))
            h = g.hero(); aim = lambda: bool(g.p.u32(h + 0x75e) & 0x20)
            g.advance(3.0); g.take_text(); p0 = g.hero_pos()
            g.press("3"); settle(g, 2.0); click(g); g.advance(1.5)
            g.press("f1"); g.advance(1.0)
            on = []
            for i in range(12):
                g.advance(0.25)
                if i >= 2: on.append(aim())
            res["aim"] = sum(on) / len(on)
            g.press("holster"); settle(g, 1.0)
            off_at = None; t0 = g.time()
            while g.time() - t0 < 3.0:
                g.advance(0.1)
                if off_at is None and not aim(): off_at = g.time() - t0
            res["holster_off"] = off_at
            g.press("1"); settle(g, 2.0); click(g); g.advance(2.0)
            res["wire_aim"] = aim()
            g.press("3"); settle(g, 2.0); click(g); g.advance(1.5)
            res["hands"] = [round(v, 1) for v in rd(hands, 8, "f")]
            place(g, SPOT); g.take_text(); t0 = g.time(); warned = None; hud = []
            while g.time() - t0 < 10.0 and warned is None:
                g.advance(0.1)
                hud.extend(k for _, k, _ in g.take_text())
                if any("RRTrespass" in k or "GuardsAlarmed" in k for k in hud): warned = g.time() - t0
            res["rate"] = rd(sus, 16, "I")[7] / 1000.0; res["warned"] = warned; res["aim_at_guard"] = aim(); sv = rd(sus, 16, "I"); res["reason"] = sv[6]; res["action"] = sv[13]
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print("  %s: %s" % (tag, res))
    return res

def main():
    a = run("on", [])
    b = run("off", [("FirstPersonAlwaysAim", "0")])
    ok = a["aim"] >= 0.8 and b["aim"] == 0.0
    ok &= a["holster_off"] is not None and a["holster_off"] <= 2.0
    ok &= not a["wire_aim"]
    # (since the range gates, suspicion-port-plan step 2, a gun out within 5 m fills the meter at once: then the last
    # sampled rate / factor say nothing - the same reason and reaction time are the check)
    instant = max(a["rate"], b["rate"]) >= 999.0 or max(a["action"], b["action"]) >= 998
    ok &= a["reason"] == b["reason"] and (instant or (abs(a["rate"] - b["rate"]) <= 0.1 * max(b["rate"], 0.01) and a["action"] == b["action"]))
    ok &= (a["warned"] is None) == (b["warned"] is None) and (a["warned"] is None or abs(a["warned"] - b["warned"]) <= 2.0)   # (2.0 s: the guard's idle turn alone spreads the warning 4.9 - 6.4 s run to run, 2026-12-19; see test_suspicion's 1.8 s)
    print("aim held %.0f %% (off run %.0f %%), off %s s after Q, wire aims %s; suspicion rate %.3f vs %.3f, reason %d vs %d, action x%.2f vs x%.2f, guard warning / alarm %s vs %s s" % (
        100 * a["aim"], 100 * b["aim"], a["holster_off"], a["wire_aim"], a["rate"], b["rate"], a["reason"], b["reason"], a["action"] / 100, b["action"] / 100, a["warned"], b["warned"]))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
