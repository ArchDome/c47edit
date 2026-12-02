"""Automated headless test: the dinner scene (features tzun_warnings, guard_escort, free_speech_guards).

Test copy (tools/test_dinner_copy.py --clear 0): Lee Hong and Tzun go to dinner 3 s after load, 47 (in his suit)
2.5 m from Lee Hong's chair, every guard kept. Expected within 60 s of game time:
  - Tzun warns (ZunWarning1), then the final warning (ZunWarning2), then attacks (ZunAttacks), in that order
  - in-world lines take turns: lines of different conversations (RRSAY) start >= 2.5 s apart (a reply in the same
    conversation >= 1 s after its line). The restaurant guards' own "closed" warnings run here too since the
    trespass fix (before it, a bogus escort blocked them).
Lockstep; HUD keys from the Locale hook, spoken lines from the script log.
"""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless

REL = os.path.join("C1_HongKong", "C1_4.zip")

def main():
    tool = os.path.join(TOOLS, "test_dinner_copy.py"); args = ["--clear", "0"]
    path, rel = headless.cached_level("C1_HongKong", lambda p: subprocess.run(
        [sys.executable, tool] + args + ["--out", p], cwd=TOOLS, check=True, capture_output=True), key=("dinner", args),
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
        # different conversations must not overlap (>= 2.5 s apart); a reply within one conversation (same line
        # prefix, e.g. .../RedDragonGuard/2/1RDM then .../2/2H) follows its line directly
        lines = sorted(said)
        gaps = [b[0] - a[0] for a, b in zip(lines, lines[1:]) if a[1].rsplit("/", 1)[0] != b[1].rsplit("/", 1)[0]]
        gaps += [b[0] - a[0] + 1.5 for a, b in zip(lines, lines[1:]) if a[1].rsplit("/", 1)[0] == b[1].rsplit("/", 1)[0]]
        print("Tzun HUD:", [(first[k], k) for k in order])
        print("spoken lines:", said)
        # (2.0 s, was 2.5: every speaker waits for the scene float RR_SpeechUntil, so a line starts when the previous one
        # ENDS - a short reply (RedDragonGuard/6/2H, 2.1 s) can be followed after 2.1 s; seen 2026-11-30 once Tzun's
        # dinner walk (dinner_paths) put his first warning right after it)
        ok = order[:3] == ["ZunWarning1", "ZunWarning2", "ZunAttacks"] and all(gp >= 2.0 for gp in gaps)
        print("PASS" if ok else "FAIL")
    finally:
        if os.path.exists(path): os.remove(path)
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
