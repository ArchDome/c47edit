"""Static test, no game: Lee Hong and his guards find back to their places after whatever took them away (feature mansion_patrols,
tools/rr_mansion_patrols.py; Antigravity's review of 663c6057: he stood wherever a failed path had left him).

The patched scripts' own functions and round states are turned into Python (gsc below knows just the few forms they use) and run
on a made-up clock and floor: a walk takes its time, or fails at once, or stops half way. Every man is put 5 m aside in many seconds of the
round, the script is told nothing, and his next one to three walks fail. Judged: he is on his spot again in time,
no loop runs without time passing, and he asks for a standing movement again and again while he stands. `--old FILE`: the same with another rr_mansion_patrols.py, e.g. the one of 663c6057: must FAIL.
"""
import math, os, re, sys, types, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
ROOT = os.path.dirname(TOOLS)
SPEED, P = 119.0, 80.0


def load():
    if "--old" not in sys.argv:
        import rr_mansion_patrols as R; return R
    import importlib.util
    s = importlib.util.spec_from_file_location("old_patrols", sys.argv[sys.argv.index("--old") + 1]); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


# ---------------------------------------------------------------- the scripts' language, as far as these functions use it
TYPES = r"(?:int|float|bool|Vector|Position|string)"
def gsc(src, names):
    """{function or state name: python source} for `names`."""
    src = re.sub(r"//[^\n]*", "", src.replace("\r", "")); src = re.sub(r"/\*.*?\*/", "", src, flags=re.S); out = {}
    members = re.findall(r"^\t%s\s+(\w+)\s*(?:=[^;]*)?;" % TYPES, src[:re.search(r"\bconstructor\s*\(", src, re.I).start()], re.M | re.I)
    for n in names:
        m = re.search(r"\n\t(?:function(?:\s+%s)?|state)\s+%s\s*\(([^)]*)\)\s*\{" % (TYPES, n), src); assert m, n
        args = [a.split()[-1] for a in m.group(1).split(",") if a.strip()]; tok = re.findall(r'"[^"]*"|[\w.]+|&&|\|\||[<>=!]=|\S', src[m.end():])
        if n == "RRIdle": tok = re.findall(r'"[^"]*"|[\w.]+|&&|\|\||[<>=!]=|\S', re.sub(r"switchDist\(.*?\n\t\t\t\}", "", src[m.end():], count=1, flags=re.S))
        code = []; i = 0
        def expr(a, b): return " ".join({"&&": "and", "||": "or", "!": "not"}.get(x, x) for x in tok[a:b])
        def close(k):
            d = 0
            while True:
                d += (tok[k] == "(") - (tok[k] == ")"); k += 1
                if d == 0: return k
        def stmt(k, ind):
            pad = "    " * ind
            if tok[k] == "{":
                k += 1; code.append(pad + "pass")
                while tok[k] != "}": k = stmt(k, ind)
                return k + 1
            if tok[k] == "if":
                e = close(k + 1); code.append(pad + "if " + expr(k + 1, e) + ":"); k = stmt(e, ind + 1)
                if tok[k] == "else": code.append(pad + "else:"); k = stmt(k + 1, ind + 1)
                return k
            e = tok.index(";", k); a = k; cast = ""
            if re.fullmatch(TYPES, tok[a]) and re.fullmatch(r"\w+", tok[a + 1]): cast = tok[a]; a += 1
            s = expr(a, e)
            if cast == "int" and "=" in s: x, y = s.split("=", 1); s = "%s = int(%s)" % (x, y)
            if not (cast and "=" not in s): code.append(pad + s)
            return e + 1
        while tok[i] != "}": i = stmt(i, 1)
        used = sorted(set(re.findall(r"\w+", "\n".join(code))) & set(members))
        out[n] = "def %s(%s):\n%s%s" % (n, ", ".join(args), "    global %s\n" % ", ".join(used) if used else "", "\n".join(code) or "    pass")
    init = {m: 0 for m in members}; body = src[re.search(r"\bconstructor\s*\(", src, re.I).start():]; body = body[:body.index("\n\t}")]
    return out, init, body


class Xyz:
    def __init__(self, p=(0.0, 0.0, 0.0)): self.fx, self.fy, self.fz = map(float, p)
class Stuck(Exception): pass


class Man:
    """A man with his script. marks: {ref name: (x, y, z)}."""
    def __init__(self, text, funcs, state, marks, name=None):
        code, init, body = gsc(text, funcs + [state]); self.state = state; self.t = 0.0; self.fail = []; self.anim = []; self.zero = 0; self.pos = [0.0, 0.0, 0.0]
        e = self.e = dict(init); e.update({m: Xyz() for m in re.findall(r"^\tPosition\s+(\w+)", text.replace("\r", ""), re.M)}); e.update({k: k for k in marks}); self.marks = marks; e["iRefThis"] = "me"
        for blk, inner in re.findall(r'if \(szNameThis\.contains\("(\w+)"\)\) \{(.*?)\n\t\t\}', body, re.S):
            if name and blk == name: self.assign(inner)
        if not name: self.assign("\n".join(l for l in body.split("\n") if "tRR" in l))
        tl = types.SimpleNamespace(GetObjectPos=lambda r: Xyz(self.pos if r == "me" else marks[r]), EnablePathFinder=lambda a: None, SetStopDistance=lambda a: None,
            PlayAnim=lambda a: 0, GetDistanceToObject=lambda r: math.dist(self.pos, marks[r]) / 100)
        go = lambda p: self.walk(p); ref = lambda r: self.walk(marks[r]); xyz = lambda x, y, z: self.walk((x, y, z))
        e.update(TrackLinkObj=tl, System=types.SimpleNamespace(GetTime=lambda: self.t), sleep=self.sleep, PlayAnim=self.play, checkPlayAnim=self.play,
            WalkToRefLocationWait=ref, RunToRefLocationWait=ref, WalkToAbsLocationWait=xyz, RREnforcerPoll=lambda: None)
        for c in code.values(): exec(c, e)
    def assign(self, s):
        for k, a, v in re.findall(r"(\w+)(?:\.(\w+))? = ([-\d.]+);", s):
            if a: setattr(self.e[k], a, float(v))
            else: self.e[k] = float(v) if "." in v else int(v)
    def play(self, a): self.anim.append(self.t); return 1
    def sleep(self, s): self.t += s; self.zero = 0
    def walk(self, p):
        self.zero += 1
        if self.zero > 50: raise Stuck("50 walks without time passing")
        f = self.fail.pop(0) if self.fail else 1.0                   # the share of the way he gets
        d = math.dist(self.pos, p); self.pos = [a + (b - a) * f for a, b in zip(self.pos, p)]; self.t += d * f / SPEED
        if d * f > 1: self.zero = 0
        return 1 if f == 1.0 else -1
    def tick(self): self.e[self.state]()


def run(make, want, late, aside, first):
    """[faults]: want(phase) -> where he belongs (None = on the way). Put aside at second `first` of the third round."""
    out = []
    for fails in ([], [0.0], [0.0, 0.0, 0.0], [0.4], [0.0, 0.5]):
        for k in range(16):
            m = make(); hit = 2 * P + first + 5.0 * k; done = False; off = 0.0; last = None
            try:
                while m.t < hit + 170:
                    if not done and m.t >= hit: m.pos = [m.pos[0] + aside[0], m.pos[1] + aside[1], m.pos[2] + aside[2]]; m.fail = list(fails); done = True; hitat = m.t
                    a = m.t; m.tick(); w = want(m.t % P)
                    ok = w is None or math.hypot(m.pos[0] - w[0], m.pos[2] - w[2]) < 80 and abs(m.pos[1] - w[1]) < 100
                    off = 0.0 if ok else off + m.t - a
                    if m.t > P and off > late: out.append("aside at s %.0f, walks %s: still %.1f m off after %.0f s (s %.0f)" % (hit % P, fails, math.dist(m.pos, w) / 100, off, m.t % P)); break
                    if ok and w is not None and m.t > P:
                        last = max(m.anim) if m.anim else -99
                        if m.t - last > 25 + 22: out.append("no standing movement for %.0f s" % (m.t - last)); break
            except Stuck as x: out.append("aside at s %.0f, walks %s: %s" % (hit % P, fails, x))
    return out


def main():
    R = load(); FR = os.path.join(ROOT, "Hitman Codename 47 GOG FRESH", "C1_HongKong", "C1_4.zip"); z = zipfile.ZipFile(FR); checks = {}
    new = {n: b.decode("latin-1") for n, b in R.patch(z.read).items()}; old = "--old" in sys.argv
    HQ = {"refPosHQ_1": (-200.0, 700.0, 12600.0), "refPosHQ_2": (400.0, 700.0, 12600.0), "refPosHQ_3": (-536.0, 700.0, 12000.0)}; way = R.LEE["way"][-1]
    F = ["RRPhase"] + ([] if old else ["RRFar", "RROff", "RRStand", "RRArrived"])
    def lee():
        m = Man(new[R.LEE_MEMBER], F, "Idle", HQ); m.pos = list(HQ["refPosHQ_1"]); return m
    su, of = R.LEE["sun_until"], R.LEE["office_until"]
    bad = run(lee, lambda p: way if su + 1 < p < of else HQ["refPosHQ_3"], 30.0, (300.0, -400.0, -400.0), 0.0)
    checks["Lee Hong is back at the window the clock wants within 30 s"] = bad
    post = (0.0, 0.0, 0.0); G = ["RRPhase", "RRAway", "RRPoint", "RRStop", "RRGoStop", "RRIdle"]; G = G if old else ["RRPhase", "RRFar", "RRAway", "RROffPost", "RROff", "RRPoint", "RRStop", "RRGoStop", "RRIdle", "RRArrived"]
    for name, (leave, back, w, free) in sorted(R.rounds().items()):
        p0 = tuple(a + b for a, b in zip(w[0], (-250.0, 0.0, 0.0)))               # a made-up post 2.5 m from the first point: only distances count
        def guard():
            m = Man(new[R.MEMBER], G, "RRPatrol", {"GuardPoint": p0}, name); m.pos = list(p0); return m
        away = lambda p: (leave <= p or p < back) if leave > back else leave <= p < back
        checks["%s is back where the clock wants him within 45 s" % name] = run(guard, lambda p: w[-1] if away(p) else p0, 45.0, (300.0, 0.0, 400.0), 0.0)
    dock = (-1070.0, -578.0, 11480.0); stops = sorted((s[0], s[2]) for s in R.STOPS)
    def dockman():
        m = Man(new[R.MEMBER], G, "RRPatrol", {"GuardPoint": dock}, R.DOCK); m.pos = list(dock); return m
    at = lambda p: ([s for t, s in stops if t <= p] or [stops[-1][1]])[-1]
    for lab, aside in (("on the dock", (100.0, 0.0, 250.0)), ("up in the house", (300.0, 678.0, 0.0))):
        checks["the dock guard, left %s, is back at his stop within 30 s" % lab] = run(dockman, at, 30.0, aside, 0.0)
    for k, v in checks.items(): print("  %-72s %s" % (k, "FAIL (%d of 80) %s" % (len(v), v[0]) if v else "ok"))
    good = bool(checks) and not any(checks.values()); print("PASS" if good else "FAIL"); return 0 if good else 1


if __name__ == "__main__": sys.exit(main())
