"""Probe (playtest 004): real fibre-wire strangle (test_garrote_camera set-up), the action list scrolled with the
mouse wheel mid-strangle (sysinterface +0xa9d += delta: RenderOpenGL adds each WM_MOUSEWHEEL delta there, system.dll
0xffa1dc0 turns the change into MW_UP / MW_DOWN), then action. Prints the strangle length, the texts shown, whether
47 ends up holding something, the c47turn counters.
python tools/scratch/mv_wire_pick.py [--stock] [--notches -1] [--at 20] [--act 30]"""
import os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "tests")); sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import test_garrote_camera as C
import test_garrote_action as A

def arg(name, d): return type(d)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else d

def main():
    stock = "--stock" in sys.argv
    notches, at, act = arg("--notches", -1), arg("--at", 20), arg("--act", 30)
    info = {"texts": {}, "hold": []}
    def f(g, fr, state):
        if fr == 2: g.take_text(dedupe=0)
        if fr == at:
            si = g.sysinterface()
            for k in range(abs(notches)):
                v = struct.unpack("<f", g.p.read(si + 0xa9d, 4))[0]
                g.p.write(si + 0xa9d, struct.pack("<f", v + 120.0 * (1 if notches > 0 else -1))); g.step(2)
        if at - 4 <= fr <= act + 2 and fr % 2 == 0:
            info["texts"][fr] = sorted({x[2] or x[1] for x in g.take_text(dedupe=0) if "Door" not in x[1]})
        if fr == act: g.key_down("action")
        if fr == act + 5: g.key_up("action")
        if fr % 10 == 0: info["hold"].append((fr, hex(state())))
        if fr == 150 and not stock: info["cnt"] = A.counters(g)
    start, s, lines = C.strangle(stock, f, frames=200, text=True)
    print("strangle start %s, length %d" % (start, sum(1 for x in s if x[2])))
    for k, v in sorted(info["texts"].items()): print("  f%3d %s" % (k, v))
    print("state words", info["hold"])
    print("counters", info.get("cnt"))
    for l in lines: print("  ", l)

if __name__ == "__main__":
    main()
