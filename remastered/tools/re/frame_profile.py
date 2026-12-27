"""Where does a plugin spend the game thread's time in a level? (perf lane 2026-12-20: C4_1 ran at 45-100 fps with
c47menu vs 165 stock.) Real-time run (lock=False), the game thread sampled every 2 ms (re/thread_sampler.py), each
sample attributed to plugin functions by a linker map.

    python re/frame_profile.py LEVEL ASI MAP [--secs 6] [--walk] [--with c47gfx,c47hud,c47turn] [-Section:Key=value ...]

ASI: the plugin build to load (its .ini beside it is used if present, else the test install's scripts/<name>.ini);
MAP: the linker map of exactly that build, e.g. from
    cd plugins/c47menu && cargo rustc --release -- -C link-arg=-Map=<path>
Prints: share of samples whose innermost plugin frame is each function ("self"), and of samples with the function
anywhere on the stack ("incl", return-address heuristic: stale stack words can over-count a little).
"""
import bisect, collections, os, re, shutil, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import headless, thread_sampler

def load_map(path):
    syms = []
    for l in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"^([0-9a-f]{8}) 00000000\s+0\s+(\S.*)$", l)
        if m: syms.append((int(m.group(1), 16), m.group(2).strip()))
    syms.sort(); return [a for a, _ in syms], [n for _, n in syms]

def short(n):
    n = re.sub(r"^__RNvNt\S*?7c47menu", "c47menu", n)
    return n[:90]

def main():
    a = [x for x in sys.argv[1:] if not x.startswith("-")]
    level, asi, mp = a[0], a[1], a[2]
    secs = float(sys.argv[sys.argv.index("--secs") + 1]) if "--secs" in sys.argv else 6.0
    name = os.path.splitext(os.path.basename(asi))[0]
    d = tempfile.mkdtemp(prefix="fprof_", dir=os.path.join(TOOLS, "test-results"))
    shutil.copy2(asi, os.path.join(d, name + ".asi"))
    ini = os.path.splitext(asi)[0] + ".ini"
    if not os.path.exists(ini): ini = os.path.join(headless.GAME, "scripts", name + ".ini")
    if os.path.exists(ini): shutil.copy2(ini, os.path.join(d, name + ".ini"))
    for o in [x[1:] for x in sys.argv[1:] if x.startswith("-") and not x.startswith("--") and ":" in x]:
        sec, kv = o.split(":", 1); k = kv.split("=", 1)[0]; p = os.path.join(d, name + ".ini")
        lines = [l for l in open(p).read().splitlines() if not l.startswith(k + "=")]
        if "[%s]" % sec not in lines: lines.append("[%s]" % sec)
        lines.insert(lines.index("[%s]" % sec) + 1, kv); open(p, "w").write("\n".join(lines) + "\n")
    addrs, names = load_map(mp)
    extra = []
    if "--with" in sys.argv:                          # other shipped plugins too (test install scripts/, inis copied beside)
        for o in sys.argv[sys.argv.index("--with") + 1].split(","):
            for ext in (".asi", ".ini"):
                f = os.path.join(headless.GAME, "scripts", o + ext)
                if os.path.exists(f): shutil.copy2(f, d)
            extra.append(os.path.join(d, o + ".asi"))
    g = headless.Game(level, cmds=["god 1"], plugins=extra + [os.path.join(d, name + ".asi")], timeout=120)
    try:
        time.sleep(1.0); g.press("esc"); time.sleep(2.0)
        base = g.p.modules()[name + ".asi"]
        tid = thread_sampler.threads(g.pid)[0]
        s = thread_sampler.Sampler(g.p, tid); s.start(); s.on.set()
        if "--walk" in sys.argv: g.key_down("forward")
        time.sleep(secs); s.on.clear(); s.stop()
        if "--walk" in sys.argv: g.key_up("forward")
    finally:
        g.close(); shutil.rmtree(d, ignore_errors=True)
    size = 0x200000
    def fn(v):
        o = v - base
        if not (0x1000 <= o < size): return None
        i = bisect.bisect_right(addrs, o) - 1
        return names[i] if i >= 0 else None
    selfc = collections.Counter(); incl = collections.Counter(); n = len(s.samples); inplug = 0
    for eip, stk in s.samples:
        chain = [f for f in [fn(eip)] + [fn(v) for v in stk] if f]
        if not chain: continue
        inplug += 1; selfc[chain[0]] += 1
        for f in set(chain): incl[f] += 1
    print("%d samples of the game thread, %d (%.0f%%) with %s code on the stack" % (n, inplug, 100.0 * inplug / max(n, 1), name))
    print("-- innermost plugin function (self):")
    for f, c in selfc.most_common(15): print("  %5.1f%%  %s" % (100.0 * c / n, short(f)))
    print("-- anywhere on the stack (incl):")
    for f, c in incl.most_common(25): print("  %5.1f%%  %s" % (100.0 * c / n, short(f)))

if __name__ == "__main__":
    main()
