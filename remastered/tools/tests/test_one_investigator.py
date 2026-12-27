"""Automated headless test: one investigator per thrown-item sound (owner FIXES: "one thrown knife drew ~4 guards. A
sound in range: nearby guards turn their heads to look, only ONE investigates"; tasks/notes/one-investigator.md).

C1_4 test copy (the release build's C1_4 with Guard.sdl re-patched by the current rr_lure CLAIM + rr_coin: claim,
RRGlance, case 28), "invisible 1" (the AI can't see 47), muted, lockstep. c47menu with its own ini: [Throw] Enabled=1
NoiseCm=1500 OneInvestigator=1 GlanceMs=4000. The landing noise of a thrown knife is fired through the test export
c47menu_throw_test_noise at a spot among the guard-quarters guards on the 8th floor (RedDragonMemberGuardQ5..Q9: five
posts within 4 m of the spot) - the same noise_frame path a real throw takes when the knife lands (impact sound,
then Msg_Sound 21 to everyone within NoiseCm).
Pass:
  - >= 3 characters within 10 m of the spot were told;
  - over 14 s (every character's position sampled each 0.5 s) exactly ONE character walks to the spot (>= 150 cm closer,
    ends within 250 cm) and exactly one script logs RRCOIN; nobody else gets within 250 cm of it unless he started there;
  - the others turned their heads (RRGLANCE logs == c47menu_lure glancers >= 1: c47menu read RR_Glanced back after
    each post, so the post runs the script handler at once), and GlanceMs later each got "stop looking" (type 28).
  - the knife-victim rule (noise.rs victim_drop, through c47menu_noise_victim_rule): with the farthest listener as the
    item's victim, his pain / die records are dropped right after the hit and not 14 s later; another character's
    die record and the victim's shots are not (the stub is installed by [Throw] alone, [Noise] Enabled=0).
  - informational: whether the walker is the nearest character told.
--stock: [Throw] OneInvestigator=0 (object order, no head turn) -> expected FAIL (no glances).
"""
import os, re, shutil, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless, testcopy
import numpy as np
import rr_lure, rr_coin

RUN_ALONE = False
MUTATE = [("ini", "c47menu", "Throw", "OneInvestigator", "0")]    # coin.rs:194 = its --stock (object order, no glances; no victim rule)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
PLUG = os.path.join(TOOLS, "test-results", "one_investigator_plugins")
POSTS = [(-4646, 801, 2844), (-4344, 801, 2841), (-4674, 801, 3075), (-4413, 801, 3589), (-4333, 801, 3548)]

def fresh_claim(t):
    """The level's Guard.sdl with any older RRLureFree / RRGlance removed, so rr_coin adds the current ones."""
    for head in ("\t// R&R lure: 1 = this sound is free", "\t// R&R lure: a thrown item's sound another guard took"):
        while head in t:
            i = t.index(head); j = t.index("{", t.index("function", i)); depth = 0
            for k in range(j, len(t)):
                if t[k] == "{": depth += 1
                elif t[k] == "}":
                    depth -= 1
                    if depth == 0: break
            t = t[:i] + t[k + 1:]
    return t

def build_level():
    def build(p):
        src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
        z = zipfile.ZipFile(src); m = [n for n in z.namelist() if n.lower().endswith("std/guard.sdl")][0]
        t = z.read(m).decode("latin-1"); z.close()
        t = fresh_claim(t)
        t = rr_coin.patch_guard(t)
        assert "function RRGlance" in t and "case 28:" in t and "R&R coin" in t
        testcopy.make(src, p, drop=("",), scripts={m: t.encode("latin-1")})
    src = os.path.join(headless.GAME, "C1_HongKong", "C1_4.zip")
    return headless.cached_level("C1_HongKong", build, key=("one-investigator", rr_coin.COIN, rr_lure.CLAIM),
        depends=[src, os.path.join(TOOLS, "rr_coin.py"), os.path.join(TOOLS, "rr_lure.py"), os.path.abspath(__file__)])

def main():
    stock = "--stock" in sys.argv
    path, rel = build_level()
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(ASI, os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f:
        f.write("[Throw]\nEnabled=1\nNoiseCm=1500\nNoiseType=21\nSound=1\nSecure=0\nOneInvestigator=%d\nGlanceMs=4000\n" % (0 if stock else 1))
    asi = os.path.join(PLUG, "c47menu.asi")
    res = {}
    try:
        g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["invisible 1"], plugins=[asi], timeout=180)
        try:
            def arr(name, n):
                k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
                base = g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name + b"\x00")))
                return struct.unpack("<%dI" % n, g.p.read(base, 4 * n)) if base else (0,) * n
            lure = lambda: arr(b"c47menu_lure", 8)
            ta = lambda: arr(b"c47menu_throw", 40)
            def name(t):
                try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
                except OSError: return "?"
            g.capture_log(); g.advance(3.0); g.take_log()
            hero = g.hero()
            chars = [t for t in g.characters() if t != hero]
            pc = np.array(POSTS, float).mean(axis=0)
            near = [t for t in chars if float(np.linalg.norm((np.array(g.char_pos(t)) - pc)[[0, 2]])) < 800 and abs(g.char_pos(t)[1] - pc[1]) < 300]
            spot = np.array([g.char_pos(t) for t in near]).mean(axis=0) if near else pc
            spot[1] = min(g.char_pos(t)[1] for t in near) if near else pc[1]
            dist = lambda t: float(np.linalg.norm((np.array(g.char_pos(t)) - spot)[[0, 2]]))
            inr = sorted([t for t in chars if dist(t) < 1500 and abs(g.char_pos(t)[1] - spot[1]) < 400], key=dist)
            print("spot %s; installed throw %d, lure ini %s" % (np.round(spot).tolist(), ta()[8], lure()[6:8]))
            for t in inr: print("   %-45s %5.0f cm" % (name(t), dist(t)))
            res["installed"] = ta()[8] == 1 and lure()[6] == (0 if stock else 1)
            a = lure(); a_ta = ta()
            f = lambda v: struct.unpack("<I", struct.pack("<f", float(v)))[0]
            victim = inr[-1]                                   # as if the knife had hit him (noise.rs victim rule)
            g.plugin_call(asi, "c47menu_throw_test_noise", (f(spot[0]), f(spot[1]), f(spot[2]), victim))
            c0 = {t: dist(t) for t in inr}; cmin = dict(c0); trace = []
            logs = []
            take = lambda: logs.extend(l.strip() for l in g.take_log() if "RRCOIN" in l or "RRGLANCE" in l or "rror" in l)
            g.step(2); take()
            vr = lambda typ, who: g.plugin_call(asi, "c47menu_noise_victim_rule", (typ, who, 0))
            v_now = {"die": vr(7, victim), "pain": vr(3, victim), "other's die": vr(7, inr[0]), "victim's shot": vr(1, victim)}
            print("victim rule right after the hit (bit0 dropped, bit1 stub, bit2 rule on):", v_now)
            b = lure(); b_ta = ta()
            told = b_ta[34] if b_ta[32] > a_ta[32] else 0
            print("noise: +%d, told %d (lure: sounds +%d, told %d, glancers %d, nearest %d cm)"
                  % (b_ta[32] - a_ta[32], told, b[0] - a[0], b[1], b[2], b[4]))
            for i in range(28):
                g.advance(0.5); take()
                row = []
                for t in inr:
                    d = dist(t); cmin[t] = min(cmin[t], d); row.append(round(d))
                trace.append(row)
            print("distance to the spot (cm) every 0.5 s, columns as listed above:")
            for i in range(0, len(trace), 2): print("   t=%4.1f %s" % ((i + 1) * 0.5, trace[i]))
            for l in logs: print("   log:", l)
            end = lure()
            v_late = vr(7, victim)
            print("victim rule 14 s later: die %d" % v_late)
            res["victim's screams dropped for 3 s, nothing else (noise.rs)"] = (v_now["die"] == 7 and v_now["pain"] == 7
                and v_now["other's die"] == 6 and v_now["victim's shot"] == 6 and v_late == 6)
            print("lure after %ds: glancers %d (all %d), stop-looking sent %d" % (14, end[2], end[3] - a[3], end[5] - a[5]))
            g.shot(os.path.join(TOOLS, "test-results", "one_investigator.png"))
            walkers = [t for t in inr if c0[t] - cmin[t] >= 150 and cmin[t] <= 250]
            crowd = [t for t in inr if t not in walkers and cmin[t] <= 250 and c0[t] > 250]
            print("walked to the spot: %s; within 250 cm at some point (started further): %s"
                  % ([name(t) for t in walkers], [name(t) for t in crowd]))
            within10 = sum(1 for t in inr if c0[t] < 1000)
            res[">= 3 characters within 10 m told"] = within10 >= 3 and told >= 3
            ncoin = sum(1 for l in logs if l.endswith("RRCOIN"))
            nglance = sum(1 for l in logs if l.endswith("RRGLANCE"))
            res["exactly one walks to the spot (RRCOIN once)"] = len(walkers) == 1 and not crowd and ncoin == 1
            res["the others glance (RRGLANCE == plugin glancers >= 1)"] = nglance >= 1 and nglance == end[3] - a[3]
            res["they stop looking GlanceMs later (type 28 per glancer)"] = end[5] - a[5] == end[3] - a[3] and end[3] > a[3]
            if walkers: print("walker is the nearest told: %s (%s at %.0f cm; nearest %s at %.0f cm)"
                              % (walkers[0] == inr[0], name(walkers[0]), c0[walkers[0]], name(inr[0]), c0[inr[0]]))
            res["alive"] = g.alive()
        finally:
            g.close()
    finally:
        if os.path.exists(path): os.remove(path)
    print(res)
    ok = all(res.values()) and len(res) >= 7
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
