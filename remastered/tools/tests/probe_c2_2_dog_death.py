"""Probe (Q27, playtest 041 crash_121419): C2_2, 47 dies (a Doberman's bites, or at once), then the failed end runs
(Terminatelevel -> Pop Scene). Does the game survive the scene pop?

usage: python probe_c2_2_dog_death.py [--stock] [--kill] [--shots N] [--after S] [--set Sec.Key=Val ...] [--hp N]
  --stock     no plugins at all (the plugin-less game; its own ~19 s death camera, then Terminatelevel)
  --kill      end 47 at once (health 0 + vfunc 0x920(1)) instead of letting the dog do it
  --shots N   47 fires N pistol shots first (casings on the floor), then the death comes --after S seconds later
  --set       ini override in the private plugin folder (a copy of the TEST install's scripts/: the owner's inis)
"""
import os, shutil, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); ROOT = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, HERE)
import headless
from test_c2_2_water_walk import place
import geom_ext_check

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
def args(name): return [sys.argv[i + 1] for i, a in enumerate(sys.argv) if a == name]

STOCK = "--stock" in sys.argv
HP = int(arg("--hp", "28"))
SHOTS = int(arg("--shots", "0"))
SPOT = (-4214.8, 830.0, 20575.3)      # 47 stood here when Doberman2 went Idle > AttackHitman (041 session log gt 395-397)
PISTOLS = ("beretta92", "hardballer", "deserteagle")

def priv_plugins():
    src = os.path.join(headless.GAME, "scripts")
    d = os.path.join(TOOLS, "test-results", "probe_c22_plugins"); shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
    for f in os.listdir(src):
        if f.lower().endswith((".asi", ".ini")) and f.lower() not in ("h1w.asi", "h47.ini"): shutil.copy2(os.path.join(src, f), d)
    for s in args("--set"):
        sk, v = s.split("="); sec, k = sk.split(".")
        p = os.path.join(d, "c47menu.ini"); t = open(p, encoding="latin-1").read().split("\n"); cur = None; done = False
        for i, l in enumerate(t):
            ls = l.strip()
            if ls.startswith("["): cur = ls[1:-1]
            elif cur == sec and ls.split("=")[0].strip() == k: t[i] = "%s=%s" % (k, v); done = True
        print("ini %s.%s=%s %s" % (sec, k, v, "set" if done else "NOT FOUND"))
        open(p, "w", encoding="latin-1").write("\n".join(t))
    return [os.path.join(d, n + ".asi") for n in ("c47menu", "c47turn", "c47hud", "c47gfx")]

def kill(g):
    h = g.hero(); P = lambda v: struct.pack("<I", v)
    code = b"\x60" + b"\xb9" + P(h) + b"\xc7\x81" + P(0x3024) + P(0) + b"\x6a\x01" + b"\x8b\x01" + b"\xff\x90" + P(0x920) + b"\x61\xc2\x04\x00"
    g.game_thread_call(g.remote.alloc(code), 0)

def click(g):
    u32 = headless.u32
    u32.PostMessageW(g.hwnd, 0x0201, 1, (240 << 16) | 320); g.step(3); u32.PostMessageW(g.hwnd, 0x0202, 0, (240 << 16) | 320)

def fire(g, n):
    import test_quick_items as Q
    held = None
    for k in range(60):
        g.press("pagedown"); g.step(3)
        try: held = Q.bar_row(g)[1]
        except Exception: held = None
        if held and any(p in held.lower() for p in PISTOLS) and "silen" not in held.lower(): break
    click(g); g.advance(2.0)
    try: hand = Q.in_hand(g, g.hero())
    except OSError: hand = "?"
    print("bar on %s, in hand %s" % (held, hand))
    for _ in range(n): click(g); g.advance(0.4)

VK = {"1": (0x31, 0x02), "2": (0x32, 0x03), "3": (0x33, 0x04), "4": (0x34, 0x05), "5": (0x35, 0x06), "9": (0x39, 0x0A),
      "0": (0x30, 0x0B)}
def keys(g, spec):
    """--keys "9:2,4:0.4,3:0.5,click:1": post each key (WM_KEYDOWN/UP, as the owner's typing) then advance that long."""
    u32 = headless.u32
    for part in spec.split(","):
        k, w = part.split(":")
        if k == "click": click(g)
        else:
            vk, sc = VK[k]
            u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16)); g.step(2)
            u32.PostMessageW(g.hwnd, 0x0101, vk, 1 | (sc << 16) | (3 << 30))
        g.advance(float(w))
        print("  key %s" % k)

def main():
    plugins = [] if STOCK else priv_plugins()
    print("plugins:", [os.path.basename(p) for p in plugins])
    g = headless.Game(None, lock=True, timeout=300, own_profile=True, plugins=plugins, cmds=["giveall"] if (SHOTS or "--giveall" in sys.argv) else [])
    out = {"died": None, "ended": None, "alive_after": None}
    try:
        g.capture_log()
        log = lambda: [l.split(")", 1)[-1].strip() for l in g.take_log()]
        g.menu_start_level("C2_2"); g.menu_click(503, 413); g.advance(10); log()
        if SHOTS or "--giveall" in sys.argv: g.cmd("giveall"); g.advance(1.0)
        h = g.hero(); hp = lambda: struct.unpack("<i", g.p.read(g.hero() + 0x3024, 4))[0]
        print("in C2_2 at", [round(v) for v in g.hero_pos()], "hp", hp())
        if SHOTS:
            fire(g, SHOTS); g.advance(float(arg("--after", "2")))
        r = geom_ext_check.check(g); print("geom check at the start:", {k: v for k, v in r.items() if k != "problems"})
        for pr in r["problems"]: print("   PROBLEM", pr)
        if "--keys" in sys.argv: keys(g, arg("--keys", ""))
        if "--kill" not in sys.argv:
            for _ in range(10): place(g, SPOT, 0.0); g.advance(0.2)
            g.p.write(h + 0x3024, struct.pack("<i", HP))
            print("placed at", [round(v) for v in g.hero_pos()], "hp", hp())
        else: kill(g)
        t = 0.0
        while t < float(arg("--wait", "90")) and g.alive():
            g.advance(0.5); t += 0.5
            for l in log():
                if any(k in l for k in ("Doberman", "Hitman died", "RRSAY", "Terminatelevel", "Pop Scene", "Room ID")):
                    if "Unresolvable" not in l: print("  %5.1f %s" % (t, l[:120]))
            if hp() <= 0: out["died"] = t; break
        print("died at %s s" % out["died"])
        if g.alive():
            r = geom_ext_check.check(g); print("geom check after the death:", {k: v for k, v in r.items() if k != "problems"})
            for pr in r["problems"]: print("   PROBLEM", pr)
        if out["died"] is not None:
            t = 0.0
            while t < 45.0 and g.alive():
                g.advance(0.5); t += 0.5
                if not STOCK and t in (1.0, 2.0, 3.0): g.press("enter")      # cut the camera, then Accept the held end
                ls = log()
                for l in ls:
                    if any(k in l for k in ("Terminatelevel", "Pop Scene", "Push Scene", "rror")) and "Unresolvable" not in l:
                        print("  +%4.1f %s" % (t, l[:120]))
                if any("Terminatelevel" in l for l in ls) and out["ended"] is None: out["ended"] = t
                if out["ended"] is not None and t > out["ended"] + 8: break
        out["alive_after"] = g.alive()
    finally:
        try: g.close()
        except Exception as e: print("close:", e)
    print("RESULT", out)
    ok = out["died"] is not None and out["ended"] is not None and out["alive_after"]
    print("SURVIVED" if ok else "CRASHED/INCOMPLETE")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
