"""Automated headless test: the dinner scene (features tzun_warnings, guard_escort, free_speech_guards).

Test copy (tools/test_dinner_copy.py --clear 0): Lee Hong and Tzun go to dinner 3 s after load, 47 (in his suit)
2.5 m from Lee Hong's chair, every guard kept. Expected within 60 s of game time:
  - Tzun warns (ZunWarning1), then the final warning (ZunWarning2), then attacks (ZunAttacks), in that order
  - in-world lines take turns: lines of different conversations (RRSAY) start >= 2.0 s apart (a reply in the same
    conversation >= 1.0 s after its line). (2.0, was 2.5 until 2026-11-30: a line starts when the previous one ENDS,
    and the shortest guard reply is 2.1 s long - see MIN_TURN_GAP_S.) The restaurant guards' own "closed" warnings run here too since the
    trespass fix (before it, a bogus escort blocked them).
Lockstep; HUD keys from the Locale hook, spoken lines from the script log.
"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_4.zip")
# Turn gaps (s). MIN_TURN_GAP_S: lines of DIFFERENT conversations. 2.0, was 2.5: every speaker waits for the scene float
# RR_SpeechUntil, so a line starts when the previous one ENDS - a short reply (RedDragonGuard/6/2H, 2.1 s) can be
# followed after 2.1 s; seen 2026-11-30 once Tzun's dinner walk (dinner_paths) put his first warning right after it.
# MIN_REPLY_GAP_S: a reply after its own line in the SAME conversation (1.0 s, unchanged since the test was written;
# the 2.5 -> 2.0 change had loosened it to 0.5 s by accident through the old "+ 1.5" offset).
MIN_TURN_GAP_S = 2.0
MIN_REPLY_GAP_S = 1.0
# STOCK (the module switch): Tzun's script back to the clean install's (tzun_warnings off: no ZunWarning lines);
# the two gap consts only prove the limits bite (a feature-off needs its own entry)
STOCK = "--stock" in sys.argv
ZUN = "Scripts/C1_HongKong/C1_4_Zun.sdl"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip")
MUTATE = [("const", "MIN_TURN_GAP_S", 30.0), ("const", "MIN_REPLY_GAP_S", 30.0), ("const", "STOCK", True)]

def main():
    tool = os.path.join(TOOLS, "test_dinner_copy.py"); args = ["--clear", "0"]
    def build(p):
        subprocess.run([sys.executable, tool] + args + ["--out", p], cwd=TOOLS, check=True, capture_output=True)
        if STOCK:
            import zipfile, testcopy
            testcopy.make(p, p, drop=("C1_4_Zun.sdl",), scripts={ZUN: zipfile.ZipFile(FRESH).read(ZUN)})
    path, rel = headless.cached_level("C1_HongKong", build, key=("dinner", args, STOCK),
        depends=[os.path.join(C47, "build", "release", REL), tool, os.path.join(TOOLS, "rr_free_speech.py"),
                 os.path.join(TOOLS, "c47spk.py")])
    said = []; hud = []; ok = False
    try:
        g = headless.Game(rel, cmds=["god 1"], text=True, lock=True)
        try:
            g.capture_log()
            for _ in range(120):                                  # up to 60 s of game time
                g.advance(0.5)
                for l in g.take_log():
                    m = re.search(r"\[\s*([\d.]+)\] : RRSAY (\S+)", l)
                    if m and not m.group(2).startswith("AllLevels/Hitman/"):   # 47's own quips (hitman_oneliners) are not guard turns
                        said.append((float(m.group(1)), m.group(2)))
                for tm, key, txt in g.take_text():
                    k = key.rsplit("/", 1)[-1]
                    if k.startswith("Zun"): hud.append((round(tm, 1), k))
                if any(k == "ZunAttacks" for _, k in hud): break
        finally:
            g.close()
        first = {}
        for tm, k in hud: first.setdefault(k, tm)
        order = sorted(first, key=first.get)
        # different conversations must not overlap; a reply within one conversation (same line prefix, e.g.
        # .../RedDragonGuard/2/1RDM then .../2/2H) follows its line directly
        lines = sorted(said)
        pairs = [(b[0] - a[0], a[1].rsplit("/", 1)[0] == b[1].rsplit("/", 1)[0], b[1]) for a, b in zip(lines, lines[1:])]
        turn = [gp for gp, same, _ in pairs if not same]; reply = [gp for gp, same, _ in pairs if same]
        short = [(round(gp, 2), k) for gp, same, k in pairs if gp < (MIN_REPLY_GAP_S if same else MIN_TURN_GAP_S)]
        print("Tzun HUD:", [(first[k], k) for k in order])
        print("spoken lines:", said)
        print("gaps: between conversations min %s s (limit %.1f), replies min %s s (limit %.1f); too short: %s" % (
              round(min(turn), 2) if turn else "-", MIN_TURN_GAP_S, round(min(reply), 2) if reply else "-", MIN_REPLY_GAP_S, short))
        ok = order[:3] == ["ZunWarning1", "ZunWarning2", "ZunAttacks"] and not short
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
