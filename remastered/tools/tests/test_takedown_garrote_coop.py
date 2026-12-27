"""Test: c47menu's takedown unlock-frame rewrite (takedown.rs, [Takedowns] Enabled=1) and c47turn's PlayThrough (c47turn.ini
[Garrote] PlayThrough=1) both want the strangle end-frame `push imm` at 0xfde817b / 0xfde8198.  PlayThrough turns them into
jumps through `push dword [c47turn_ge_end + 4 k]`; takedown.rs then sets that exported float for the length of a strike
(and puts the old value back).  Both features on, BOTH install orders (c47turn.ini [Turn] / c47menu.ini [Menu] InstallDelayMs
= 1500, tests only).  Each run: takedown installed (c47menu_takedown() bit 31), c47turn's end-frame hooks in (c47turn_garrote_end[0]
== 1), c47menu_td_unlock(wire / syringe, 25.0) puts 25.0 into c47turn_ge_end[0] / [2] (the site is a jump), and the end frames
read back to their old values after the restore path.   exit 0 = pass.   (The real strike swap needs the Contracts clips: not run here.)
"""
import os, shutil, struct, sys, uuid, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
from inject import Remote
from pe_util import Bin

RUN_ALONE = True
# tests/mutate.py: c47turn lib.rs:1620 [Garrote] PlayThrough=0 (no end-frame hooks: garrote_end 0) and c47menu takedown.rs:198
# [Takedowns] Enabled=0 (takedown bit 31 clear). no_plugin would crash (Bin(g.plugins[...]) / modules()).
MUTATE = [("ini", "c47turn", "Garrote", "PlayThrough", "0"), ("ini", "c47menu", "Takedowns", "Enabled", "0")]
PL =os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins")

def plugins(turn_delay, menu_delay):
    d = os.path.join(headless.RUNS, "tdcoop_" + uuid.uuid4().hex[:6]); os.makedirs(d, exist_ok=True)
    for n in ("c47turn.asi", "c47menu.asi"): shutil.copy2(os.path.join(PL, n), d)
    src = open(os.path.join(headless.GAME, "scripts", "c47menu.ini"), encoding="latin-1").read().splitlines()
    src = [l for l in src if l.split("=")[0].strip().lower() not in ("installdelayms",)]
    i = next(k for k, l in enumerate(src) if l.strip() == "[Menu]")
    src.insert(i + 1, "InstallDelayMs=%d" % menu_delay)
    if not any(l.strip() == "[Takedowns]" for l in src): src.append("[Takedowns]")
    j = next(k for k, l in enumerate(src) if l.strip() == "[Takedowns]")
    k2 = j + 1
    while k2 < len(src) and not src[k2].startswith("["): k2 += 1
    src = src[:j + 1] + ["Enabled=1", "Knife=0"] + [l for l in src[j + 1:k2] if l.split("=")[0].strip().lower() not in ("enabled", "knife")] + src[k2:]
    open(os.path.join(d, "c47menu.ini"), "w", encoding="latin-1", newline="\r\n").write("\n".join(src) + "\n")
    open(os.path.join(d, "c47turn.ini"), "w").write("[Turn]\nInstallDelayMs=%d\n[Garrote]\nPlayThrough=1\n" % turn_delay)
    return [os.path.join(d, "c47turn.asi"), os.path.join(d, "c47menu.asi")]

def run(tag, turn_delay, menu_delay):
    g = headless.Game("C1_HongKong/C1_2.zip", lock=True, cmds=["god 1", "invisible 1"], plugins=plugins(turn_delay, menu_delay))
    try:
        g.advance(3); time.sleep(5); g.advance(2)
        mb = Bin(g.plugins[-1]); mbase = g.p.modules()["c47menu.asi"] - mb.base
        tb = Bin(g.plugins[0]); tbase = g.p.modules()["c47turn.asi"] - tb.base
        return g, mb, mbase, tb, tbase
    except Exception:
        g.close(); raise

def main():
    ok = True
    for tag, td, md in (("c47turn first", 0, 1500), ("c47menu first", 1500, 0)):
        g, mb, mbase, tb, tbase = run(tag, td, md)
        try:
            ge = lambda: struct.unpack("<3f", g.p.read(tbase + tb.exports["c47turn_ge_end"], 12))
            hook = struct.unpack("<I", g.p.read(tbase + tb.exports["c47turn_garrote_end"], 4))[0]
            rem = Remote(g.p); before = ge()
            r = []
            for kind in (1, 0):
                r.append(rem.call(mbase + mb.exports["c47menu_td_unlock"], (kind, struct.unpack("<I", struct.pack("<f", 25.0))[0])))
            after = ge()
            on = rem.call(mbase + mb.exports["c47menu_takedown"]) >> 31 & 1
            good = on == 1 and hook == 1 and [x & 0xffffffff for x in r] == [1, 1] and after[0] == 25.0 and after[2] == 25.0
            print("%-14s takedown on %d, c47turn end-frame hooks %d, unlock writes saw a jump %s, end frames %s -> %s -> %s" %
                  (tag, on, hook, r, [round(x, 1) for x in before], [round(x, 1) for x in after], "ok" if good else "BAD"))
            ok &= good
        finally:
            g.close()
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
