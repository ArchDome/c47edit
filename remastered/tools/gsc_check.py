"""Static checks of a built level's scripts (.sdl) against what the level, the locale and the plugins really have.
No game. Used by tests/test_script_refs.py; the parser is gsc_parse.py.

    lv = gsc_check.Level("build/release/C1_HongKong/C1_4.zip", locale=gsc_check.locale_ids(".../Setup/locale.zip"))
    for p in gsc_check.check(lv, vocab): print(p)      # p.key() = (kind, file, where, detail), p.line = source line

The stock game has faults of its own; the caller compares with the same check of the clean level and keeps what is new.
"""
import os, re, struct, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gsc_parse as G

base = lambda n: n.replace(chr(92), "/").split("/")[-1].lower()


class Problem:
    def __init__(self, kind, file, where, detail, line): self.kind, self.file, self.where, self.detail, self.line = kind, file, where, detail, line
    def key(self): return (self.kind, self.file, self.where.lower(), self.detail.lower())
    def __str__(self): return "%-10s %s:%s  %s: %s" % (self.kind, self.file, self.line, self.where, self.detail)


# ---------------------------------------------------------------- what the level has
def locale_ids(path):
    """{resource path lower: has a voice file} of a locale.zip."""
    x = zipfile.ZipFile(path).read("resources.xml").decode("latin-1"); out = {}; stack = []
    for m in re.finditer(r'<folder id="([^"]*)">|</folder>|<resource id="([^"]*)"[^>]*>(.*?)</resource>', x, re.S):
        if m.group(0).startswith("<folder"): stack.append(m.group(1))
        elif m.group(0) == "</folder>": stack and stack.pop()
        else: out["/".join(stack + [m.group(2)]).lower()] = "<file" in m.group(3)
    return out


class Level:
    """scripts: {basename: File}; sounds / anims: name sets, None when not read (assets=False)."""
    def __init__(self, zpath, locale=None, assets=True, repeat_dir=None, texts=None):
        self.tag = os.path.basename(zpath)[:-4]; self.locale = locale; self.sounds = self.anims = None
        if texts is None:
            z = zipfile.ZipFile(zpath)
            texts = {n: z.read(n).decode("latin-1") for n in z.namelist() if n.lower().endswith(".sdl")}; z.close()
        self.load({base(n): t.replace("\r\n", "\n") for n, t in texts.items()})
        if assets: self._assets(zpath, repeat_dir)

    def load(self, texts, reuse=None, changed=None):
        """Parse the scripts. reuse, changed: take every file but `changed` from another Level."""
        self.texts = texts; self.files = {}
        for b, t in texts.items():
            if not re.search(r"(?mi)^\s*(script|inevent|type|nativetypealias)\b", t): continue      # a piece #included inside a script
            self.files[b] = reuse.files[b] if reuse and b != changed else G.parse(t, b, lambda n: self.texts.get(base(n)))
        self.env = {b: Env(self, b) for b in self.files}

    def _assets(self, zpath, repeat_dir):
        import c47spk as S, rr_sd_sounds as R, rr_extra_sounds as X, anm_decode as A, anm_expand as E
        lv = S.Level(zpath); _, types, _ = R.audio(lv)
        self.sounds = {n.lower() for i, n, m in R.parse(types["SNDC"], 5)}
        if "SETC" in types: self.sounds |= {n.lower() for o, i, n, p in X.sets_of(types["SETC"])}
        z = zipfile.ZipFile(zpath); names = z.namelist(); self.anims = {}
        if "Pack.ANM" in names: a = z.read("Pack.ANM")
        elif "PackRepeat.ANM" in names: a = E.expand_anm(z.read("PackRepeat.ANM"), open(os.path.join(repeat_dir, "Repeat.ANM"), "rb").read())
        else: a = None
        if a is not None:
            c = A.Anm(a)
            for i in range(len(c.sets)): self.anims[c.set_name(i)] = {nm.lower() for nm, _ in c.records(i)}
        # scripts the level's objects run
        self.used = set()
        for o in lv.objects:
            for e in o.dbl.entries:
                if e[0] == S.T_SCRIPT and e[2].entries and isinstance(e[2].entries[0][2], str): self.used.add(base(e[2].entries[0][2]))


class Env:
    """What a file sees: its includes' events / types / scripts, in order."""
    def __init__(self, lv, b):
        self.files = []; self._add(lv, b, set())
        self.events = {}; self.types = {}; self.aliases = {}; self.scripts = {}
        for f in self.files:
            self.events.update(f.events); self.types.update(f.types); self.aliases.update(f.aliases)
            for s in f.scripts: s.file = f.name; self.scripts[s.name.lower()] = s
    def _add(self, lv, b, seen):
        if b in seen or b not in lv.files: return
        seen.add(b)
        for n, _ in lv.files[b].includes: self._add(lv, base(n), seen)
        self.files.append(lv.files[b])
    def chain(self, s):
        out = []
        while s is not None and s not in out: out.append(s); s = self.scripts.get((s.parent or "").lower())
        return out


# ---------------------------------------------------------------- the language
KEYWORD_CALLS = {"sleep": (1, 1), "waitforcondition": (1, 1), "waitforevent": (1, 2), "waitfornifevent": (2, 2), "parenthandler": (0, 1),
                 "inheritedhandler": (0, 1), "switchstate": (1, 1), "switchabsderivedstate": (1, 1), "switchvarstate": (1, 1),
                 "setstartstate": (1, 1), "stateref": (1, 1), "terminate": (0, 0)}
SWITCH = {"switchstate", "switchabsderivedstate", "setstartstate", "stateref"}
WORDS = {"true", "false", "handled", "unhandled", "null"}
STRING_METHODS = {"contains", "length", "substr", "tolower"}
ANIM_CALLS = {"playanim", "playanimloop", "playanimwait", "playanimsegment", "playanimsegmentwait", "checkplayanim", "checkplayanimwait",
              "checkplayanimloop", "checkplayanimsegment"}
WAITS = {"sleep", "waitforcondition", "waitforevent", "waitfornifevent"}
SIDE = re.compile(r"^(set|send|play|show|walk|run|remove|add|display|become|stop|pull|holster|fire|hide|attach|detach)", re.I)


def dotted(e):
    if e[0] == "id": return e[1]
    if e[0] == "dot":
        a = dotted(e[1]); return a + "." + e[2] if a else None
    return None


def callee(e): return dotted(e[1]) if e[0] == "call" else None
def is_native(name): return bool(name) and "." in name


class Vocabulary:
    """Native calls of the stock scripts: {'object.method': {argument counts}}, plus the names inside the game's DLLs."""
    def __init__(self, levels, dll_bytes=b"", plugin_text=""):
        self.calls = {}; self.dll = dll_bytes; self.plugins = plugin_text; self.commands = set(); self.natives = {}
        for lv in levels:
            for b, f in lv.files.items():
                for s in f.scripts:
                    for _, _, body, _ in G.bodies(s):
                        for e in G.exprs(body):
                            n = callee(e)
                            if not is_native(n): continue
                            self.calls.setdefault(n.lower(), set()).add(len(e[2]))
                            if n.lower().split(".")[-1].startswith("sendcommand") and len(e[2]) > 1 and e[2][1][0] == "str": self.commands.add(e[2][1][1].lower())
        self.words = {w.lower() for w in re.findall(rb"[A-Za-z_][A-Za-z0-9_]*", dll_bytes)}
    def in_dll(self, name): return name.encode("latin-1").lower() in self.words


SUFFIX = {"i": {"int", "bool", "ref"}, "f": {"float"}, "sz": {"string"}}

def signature(method):
    """'SendScriptCommand_ii' -> ['i','i']; no suffix -> []."""
    m = re.match(r"(?i)send(?:script)?command(?:_(\w+))?$", method)
    if not m: return None
    s = (m.group(1) or "").lower(); out = []
    while s:
        if s.startswith("_"): s = s[1:]; continue
        k = "sz" if s.startswith("sz") else s[0]
        if k not in SUFFIX: return None
        out.append(k); s = s[len(k):]
    return out


# ---------------------------------------------------------------- the checks
def check(lv, vocab, only=None):
    """[Problem] of a level. only: basenames to report on (default all files)."""
    out = []
    handled = {}                                       # event -> scripts of this level that handle it
    declared = {}
    writes, reads = scene_names(lv)
    for b, f in lv.files.items():
        for k, v in f.events.items(): declared.setdefault(k, v)
        for s in f.scripts:
            for h in [s.handlers] + [st.handlers for st in G.all_states(s.states)]:
                for k in h or {}: handled.setdefault(k, set()).add(b)
    for b, f in lv.files.items():
        if only is not None and b not in only: continue
        add = lambda kind, where, detail, line: out.append(Problem(kind, getattr(line, "file", b).lower(), where, detail, line))
        for line, msg in f.errors: add("syntax", "file", msg, line)
        for n, line in f.includes:
            if base(n) not in lv.texts: add("include", "file", "%s is not in the level" % n, line)
        env = lv.env[b]
        for s in f.scripts:
            if s.parent and s.parent.lower() not in env.scripts: add("parent", s.name, "extends unknown script %s" % s.parent, s.line)
            for line, what in s.dups: add("twice", s.name, what, line)
            for st in G.all_states(s.states):
                if getattr(st, "late", None): add("order", "state " + st.path, "a statement after the state's handleEvent / nested states", st.late)
            ScriptCheck(lv, vocab, env, s, add, declared, handled, writes).run()
    return out


def scene_names(lv):
    """({scene name written by a script}, {name read}) - literal names only; a name built with # gives its prefix + '*'."""
    w, r = set(), set()
    for f in lv.files.values():
        for s in f.scripts:
            for _, _, body, _ in G.bodies(s):
                for e in G.exprs(body):
                    n = (callee(e) or "").lower()
                    if n.startswith(("com.setscene", "com.getscene")) and e[2]:
                        (w if ".set" in n else r).add(name_pattern(e[2][0]))
    return w, r


def name_pattern(e):
    """'RR_X' for a literal, 'RRSed*' for "RRSed" # iRef, '*' for a variable."""
    if e[0] == "str": return e[1].lower()
    if e[0] == "bin" and e[1] == "#": return re.sub(r"\*+", "*", name_pattern(e[2]) + name_pattern(e[3]))
    return "*"


class ScriptCheck:
    def __init__(self, lv, vocab, env, s, add, declared, handled, writes):
        self.lv, self.v, self.env, self.s, self.add, self.declared, self.handled, self.writes = lv, vocab, env, s, add, declared, handled, writes
        self.chain = env.chain(s)
        self.vars = {}; self.imports = {}; self.funcs = {}; self.states = set(); self.owner = {}
        for sc in reversed(self.chain):                # derived last: it wins
            for k, d in sc.vars.items(): self.vars[k] = d
            for k, d in sc.imports.items(): self.vars[k] = d; self.imports[k] = d
            for k, fn in sc.funcs.items(): self.funcs[k] = fn; self.owner[k] = sc
            for st in G.all_states(sc.states): self.states.add(st.path.lower())
        self.waity = None

    def run(self):
        # a local lives from its declaration to the end of its function / state (handlers included) / handleEvent, not
        # just to the end of its block: stock reads locals of an earlier sibling block (TeamCtrl's `i`, Madman's rItem)
        units = {}
        for where, kind, body, ob in G.bodies(self.s):
            unit = id(ob) if kind == "func" else kind if kind == "ctor" else id(ob) if kind == "state" else id(ob[0]) if ob[0] is not None else "main"
            scope = {}; ev = None; self.unit = units.setdefault(unit, {})
            if kind == "func": scope = {n.lower(): (t, n) for t, n in ob.params}
            if kind == "state": scope = {n.lower(): (t, n) for t, n in ob.params}
            if kind == "handler":
                h = ob[1]; k = h.name.lower(); ev = self.env.events.get(k)
                if k != "unknownevent" and ev is None: self.add("event", where, "handles %s, which no included file declares" % h.name, h.line)
                scope["ev"] = ("event", "ev")
            self.line_of = {}
            self.block(body, where, kind, [scope], ev, ob)
            self.loops(body, where); self.paths(body, where)
            if kind in ("state", "func"): self.speaker(body, where)
            if kind == "handler":                      # a parse error in an event handler only (pt018-fixes.md); every shipped one has them
                for s in G.stmts(body):
                    if s[0] == "if" and s.bare: self.add("braces", where, "an if / else without braces in an event handler", s.line)
        for st in G.all_states(self.s.states): self.way_out(st)
        self.pathfinder()

    # ---- names
    def block(self, body, where, kind, scopes, ev, ob):
        scopes = scopes + [{}]
        for st in body:
            k = st[0]
            if k == "decl":
                for ty, n, init, size, line in st[1]:
                    self.type_name(ty, where, line)
                    if init is not None: self.expr(init, where, kind, scopes, ev, ob)
                    if n.lower() in scopes[-1]: self.add("twice", where, "local %s declared twice in one block" % n, line)
                    scopes[-1][n.lower()] = self.unit[n.lower()] = (ty, n)
                continue
            for e in G.own_exprs(st): self.expr(e, where, kind, scopes, ev, ob)
            if k == "if":
                self.block(st[2], where, kind, scopes, ev, ob)
                if st[3]: self.block(st[3], where, kind, scopes, ev, ob)
            elif k == "while": self.block(st[2], where, kind, scopes, ev, ob)
            elif k == "do": self.block(st[1], where, kind, scopes, ev, ob)
            elif k == "for": self.block(st[4], where, kind, scopes, ev, ob)
            elif k in ("switch", "dist"):
                seen = set()
                for lb, b in st[2]:                    # gsc.dll's switch jumps at the first entry that fits (0xfc190ba): a second one never runs
                    if k == "switch" and lb is not None and lb[0] == "num":
                        if lb[1] in seen: self.add("twice", where, "case %s twice in one switch - only the first runs" % lb[1], lb.line)
                        seen.add(lb[1])
                    self.block(b, where, kind, scopes, ev, ob)
            elif k in ("block", "handler"): self.block(st[1], where, kind, scopes, ev, ob)
            elif k == "return" and kind == "func":
                if st[1] is not None and ob.ret is None: self.add("return", where, "returns a value but has no return type", st.line)
                if st[1] is None and ob.ret is not None: self.add("return", where, "bare return in a function that returns %s" % ob.ret, st.line)

    BASIC = {"int", "float", "string", "bool", "ref", "stateref"}
    def type_name(self, ty, where, line):
        t = ty.lower()
        if t not in self.BASIC and t not in self.env.types and t not in self.env.aliases and t not in self.env.events:
            self.add("type", where, "unknown type %s" % ty, line)

    def lookup(self, n, scopes):
        n = n.lower()
        for sc in reversed(scopes):
            if n in sc: return sc[n]
        return self.unit.get(n) or self.vars.get(n)

    def expr(self, e, where, kind, scopes, ev, ob):
        k = e[0]
        if k == "id":
            if e[1].lower() in WORDS or self.lookup(e[1], scopes) is not None: return
            self.add("name", where, "%s is not declared" % e[1], e.line); return
        if k == "dot":
            if e[1][0] == "id" and e[1][1].lower() == "ev" and "ev" in scopes[0]:
                if ev is None or e[2].lower() not in [n.lower() for _, n in ev[1]]:
                    self.add("event", where, "ev.%s is not a field of %s" % (e[2], ev[0] if ev else where.split(" on ")[-1]), e.line)
                return
            d = self.lookup(e[1][1], scopes) if e[1][0] == "id" else None
            if d is not None:
                t = self.env.types.get(d[0].lower()) or self.env.events.get(d[0].lower())
                if t and e[2].lower() not in [n.lower() for _, n in t[1]]: self.add("name", where, "%s has no field %s" % (dotted(e), e[2]), e.line)
            self.expr(e[1], where, kind, scopes, ev, ob); return
        if k == "call":
            self.call(e, where, kind, scopes, ev, ob); return
        if k in ("un", "post"): self.expr(e[2], where, kind, scopes, ev, ob); return
        if k in ("bin", "assign"):
            if k == "bin" and e[1] in ("&&", "||"): self.shortcut(e, where)
            if k == "bin" and e[1] in ("<", ">", "<=", ">="): self.metres(e, where)
            if k == "assign" and e[1] == "=" and e[2][0] == "id" and e[3][0] == "id":     # "Cannot convert non-(float|int) in assignment"
                a, b = (self.lookup(x[1], scopes) for x in (e[2], e[3]))
                if a is not None and b is not None and a[0].lower() == b[0].lower() == "bool": self.add("args", where, "bool variable %s = bool variable %s does not compile" % (e[2][1], e[3][1]), e.line)
            self.expr(e[2], where, kind, scopes, ev, ob); self.expr(e[3], where, kind, scopes, ev, ob); return
        if k == "idx": self.expr(e[1], where, kind, scopes, ev, ob); self.expr(e[2], where, kind, scopes, ev, ob)

    # ---- calls
    def call(self, e, where, kind, scopes, ev, ob):
        name = dotted(e[1]); args = e[2]; low = (name or "").lower(); L = e.line
        if low in KEYWORD_CALLS:
            lo, hi = KEYWORD_CALLS[low]
            if not lo <= len(args) <= hi: self.add("args", where, "%s takes %d-%d arguments, gets %d" % (name, lo, hi, len(args)), L)
            if low in SWITCH and args:
                t = dotted(args[0]); self.state_target(low, t, where, L, ob)
                return
            if low in ("waitforevent", "waitfornifevent") and args:
                t = dotted(args[0])
                if t is None or t.lower() not in self.env.events: self.add("event", where, "%s waits for unknown event %s" % (name, t), L)
                args = args[1:]
            for a in args: self.expr(a, where, kind, scopes, ev, ob)
            return
        if "." not in low and name is not None:
            fn = self.funcs.get(low)
            if fn is None: self.add("function", where, "%s() is not defined in this script or its parents" % name, L)
            else:
                if len(args) != len(fn.params): self.add("args", where, "%s takes %d arguments, gets %d" % (name, len(fn.params), len(args)), L)
                # one pass compiler: a value of a function further down the same file (c5-swat.md, "Pitfalls found")
                here = self.s.funcs.get(low)
                if here is fn and fn.ret and not isinstance(L, G.Line) and not isinstance(fn.line, G.Line) and fn.line > L and not any(low in p.funcs for p in self.chain[1:]):
                    self.add("order", where, "%s() returns a value and is defined further down" % name, L)
                if low in ANIM_CALLS and args: self.anim(args[0], where, L)
                for a in args:                         # "MyFunc(-750.0)" is a parse error (SCRIPTS_RESEARCH.md)
                    if a[0] == "un" and a[1] == "-": self.add("args", where, "a negative number as an argument of the script function %s" % name, L)
                    elif a[0] not in ("id", "dot", "num", "str"): self.add("args", where, "an expression as an argument of the script function %s" % name, L)   # script-rules.md
        elif name is not None: self.native(e, name, args, where, scopes, ob)
        else: self.expr(e[1], where, kind, scopes, ev, ob)
        for a in args: self.expr(a, where, kind, scopes, ev, ob)

    def state_target(self, how, t, where, L, ob):
        if t is None: self.add("state", where, "%s needs a state name" % how, L); return
        t = t.lower()
        if t in self.states: return
        if how == "switchstate" and any(p.endswith("." + t) for p in self.states): return      # relative to the state it stands in
        self.add("state", where, "%s(%s): no such state in this script or its parents" % (how, t), L)

    def native(self, e, name, args, where, scopes, ob):
        low = name.lower(); o, m = low.rsplit(".", 1); L = e.line; d = self.lookup(o, scopes)
        if d is not None:
            t = d[0].lower()
            if t == "string":
                if m not in STRING_METHODS: self.add("native", where, "string has no %s()" % name, L)
                return
            low = t + "." + m if t in self.env.aliases else low
        n = len(args)
        # stock spelling: any object with that method (TrackLinkObj / GeomObj / a TLO variable share them)
        seen = self.v.calls.get(low) or set().union(set(), *(c for k, c in self.v.calls.items() if k.endswith("." + m)))
        if not seen:
            if not self.v.in_dll(m): self.add("native", where, "%s is not a name in any stock script or game DLL" % name, L)
        elif n not in seen: self.add("args", where, "%s gets %d arguments, stock gives it %s" % (name, n, "/".join(map(str, sorted(seen)))), L)
        want = [self.kind(a, scopes) for a in args]; have = self.built(e, scopes)
        if len(have) != len(want) or any(a and b and a != b for a, b in zip(have, want)):
            self.add("nested", where, "%s: a native call among its arguments spoils its signature" % name, L)
        if m.startswith("sendscriptcommand"): self.script_command(e, name, m, args, where, L)
        elif m.startswith("sendcommand") and len(args) > 1 and args[1][0] == "str":
            c = args[1][1]
            if c.lower() not in self.v.commands and not self.v.in_dll(c) and c.lower() not in self.declared:
                self.add("event", where, "%s sends %s, which nothing knows" % (name, c), L)
        if m in ("getsceneint", "getscenefloat", "getscenestring") and args: self.scene_read(args[0], where, L)
        if o == "dialog" and m in ("showtext", "oneliner", "getresource"): self.resource(args, where, L)
        if m == "displayinfo" or m == "displaywarning": self.resource(args, where, L)
        if m in ANIM_CALLS and args: self.anim(args[0], where, L)
        if m == "playsound" and args: self.sound(args[0], where, L)

    def is_string_call(self, e, scopes):
        o = dotted(e[1]).rsplit(".", 1)[0]; d = self.lookup(o, scopes); return d is not None and d[0].lower() == "string"

    def metres(self, e, where):
        """The distance calls answer in metres (stock compares them with 0.1 to 40), positions are in cm."""
        for a, b in ((e[2], e[3]), (e[3], e[2])):
            n = (callee(a) or "").lower().split(".")[-1]
            if n in ("getdistancetoobject", "getobjectdist") and b[0] == "num" and float(b[1].rstrip("f")) >= 100:
                self.add("metres", where, "%s compared with %s: it answers in metres, not cm" % (callee(a), b[1]), e.line)

    # ---- a native call inside a native call: "Signature mismatch for NIF call", and the whole script is dropped (Q62)
    # What fits every case seen (stock lines that work, our lines that failed): the compiler keeps ONE signature under
    # construction. An inner call starts it afresh; when it is done its own argument types stay, and the result is added.
    #   Item.SetOwner(TrackLinkObj.Ref(), x)            () + i, i  = the (i,i) it needs          works (stock)
    #   Com.SetSceneInt(s, Com.GetSceneInt(s) + 1)      (s) + i    = the (s,i) it needs          works (rr_stats.py)
    #   Com.SetSceneFloat("x", System.GetTime() + 1.0)  () + f     where (s,f) is needed         fails (Q62)
    def built(self, e, scopes):
        sig = []
        for a in e[2]:
            inner = self.last_native(a, scopes)
            if inner is not None: sig = self.built(inner, scopes)
            sig = sig + [self.kind(a, scopes)]
        return sig

    def last_native(self, a, scopes):
        """The native call of an argument that ends last (outermost before the ones inside it)."""
        if a[0] == "call" and is_native(callee(a)) and not self.is_string_call(a, scopes): return a
        out = None
        for x in a[1:]:
            for y in (x if isinstance(x, list) else [x]):
                if isinstance(y, tuple): out = self.last_native(y, scopes) or out
        return out

    KIND = {"int": "i", "bool": "i", "ref": "i", "float": "f", "string": "s"}
    def kind(self, e, scopes):
        """'i' / 'f' / 's' of an expression, None when not sure (fits anything)."""
        k = e[0]
        if k == "str": return "s"
        if k == "num": return "f" if "." in str(e[1]) else "i"
        if k == "id":
            if e[1].lower() in ("true", "false"): return "i"
            d = self.lookup(e[1], scopes); return self.KIND.get(d[0].lower()) if d else None
        if k == "bin":
            if e[1] == "#": return "s"
            if e[1] not in ("+", "-", "*", "/", "%"): return "i"
            a, b = self.kind(e[2], scopes), self.kind(e[3], scopes)
            return "f" if "f" in (a, b) else a if a == b else None
        if k == "un": return "i" if e[1] == "!" else self.kind(e[2], scopes)
        if k == "call" and dotted(e[1]) and "." not in dotted(e[1]):
            f = self.funcs.get(dotted(e[1]).lower()); return self.KIND.get((f.ret or "").lower()) if f else None
        return None

    def script_command(self, e, name, m, args, where, L):
        if len(args) < 2 or args[1][0] != "str": return
        c = args[1][1]; d = self.declared.get(c.lower())
        if d is None: self.add("event", where, "%s sends %s, which no script of the level declares" % (name, c), L); return
        if c.lower() not in self.handled: self.add("event", where, "%s sends %s, which no script of the level handles" % (name, c), L)
        sig = signature(m)
        if sig is not None and (len(sig) != len(d[1]) or any(t.lower() not in SUFFIX[k] for k, (t, _) in zip(sig, d[1]))):
            self.add("args", where, "%s sends %s as (%s), it is declared (%s)" % (name, c, ",".join(sig), ",".join(t for t, _ in d[1])), L)

    def scene_read(self, a, where, L):
        p = name_pattern(a)
        if "*" in p: return
        for w in self.writes:
            if w == p or ("*" in w and w != "*" and re.fullmatch(re.escape(w).replace(r"\*", ".*"), p)): return
        if re.search(re.escape(p), self.v.plugins, re.I) or self.v.in_dll(p): return
        self.add("scene", where, "reads scene value %s, which no script of the level, plugin or DLL writes" % a[1], L)

    def resource(self, args, where, L):
        if self.lv.locale is None or not args: return
        p = name_pattern(args[0])
        if p in ("*", "") or "/" not in p: return
        if "*" not in p: ok = p in self.lv.locale
        else: r = re.compile(re.escape(p).replace(r"\*", ".*")); ok = any(r.fullmatch(k) for k in self.lv.locale)
        if not ok: self.add("line", where, "%s is not in the locale" % (args[0][1] if args[0][0] == "str" else p), L)

    def anim(self, a, where, L):
        if not self.lv.anims: return
        p = name_pattern(a)
        if p.strip("*") == "": return
        r = re.compile(re.escape(p).replace(r"\*", ".*"))
        if re.fullmatch(r"special\d\d", p): return               # slots an object fills in itself, not clip names
        if not any(r.fullmatch(k) for c in self.lv.anims.values() for k in c): self.add("anim", where, "%s: no character set of the level has it" % p, L)

    def sound(self, a, where, L):
        if self.lv.sounds is None: return
        p = name_pattern(a)
        if p.strip("*") == "": return
        r = re.compile(re.escape(p).replace(r"\*", ".*"))
        if not any(r.fullmatch(k) for k in self.lv.sounds): self.add("sound", where, "%s: no such sound in the level" % p, L)

    PATH = re.compile(r"/?(C\d_\d|AllLevels)/[\w /*]+$", re.I)
    def paths(self, body, where):
        """DialogPrefix = "C3_1/Dialog/Dentist/2/": some line must start like that (the rest is added at run time)."""
        if self.lv.locale is None: return
        for e in G.exprs(body):
            if e[0] != "assign" or not (dotted(e[2]) or "").lower().endswith("prefix"): continue
            p = name_pattern(e[3]).lstrip("/")
            if not self.PATH.match(p): continue
            r = re.compile(re.escape(p).replace(r"\*", ".*"))
            if not any(r.match(k) for k in self.lv.locale): self.add("line", where, "no line of the locale starts with %s" % p, e.line)

    # ---- && and || run every operand
    def shortcut(self, e, where):
        for side in (e[2], e[3]):
            for x in G.subexprs(side):
                n = callee(x)
                if n and "." not in n and self.acts(n.lower(), set()):
                    self.add("shortcut", where, "%s() acts and stands in a %s: it runs whatever the other side says" % (n, e[1]), x.line)

    def acts(self, fn, seen):
        """Does the script function change the state / send / move? (directly or through what it calls)"""
        f = self.funcs.get(fn)
        if f is None or fn in seen: return False
        seen.add(fn)
        for x in G.exprs(f.body):
            n = (callee(x) or "").lower()
            if n in ("switchstate", "switchabsderivedstate", "switchvarstate"): return True
            if "." in n and SIDE.match(n.split(".")[-1]): return True
            if n and "." not in n and self.acts(n, seen): return True
        return False

    # ---- states
    def names_called(self, body, seen=None):
        """Lower-case names of everything a body calls, through the script's own functions too."""
        seen = set() if seen is None else seen; out = set()
        for x in G.exprs(body):
            n = (callee(x) or "").lower()
            if not n: continue
            out.add(n)
            if "." not in n and n in self.funcs and n not in seen: seen.add(n); out |= self.names_called(self.funcs[n].body, seen)
        return out

    def way_out(self, st):
        """A state nobody leaves by itself: no switch in its body or its own handlers (a hit or a sound may still end it)."""
        if not st.body: return
        calls = self.names_called(st.body)
        for h in (st.handlers or {}).values(): calls |= self.names_called(h.body)
        if not calls & {"switchstate", "switchabsderivedstate", "switchvarstate", "terminate"}:
            self.add("stuck", "state " + st.path, "no way out in its body or its own handlers", st.line)

    def speaker(self, body, where):
        """An in-world line is spoken by the last dialog actor set, whoever that was: ShowText needs a SetActor first."""
        calls = [((callee(x) or "").lower(), x.line) for x in G.exprs(body)]
        if any(n == "dialog.enter" for n, _ in calls): return
        for n, line in calls:
            if n.startswith("dialog.setactor"): return
            if n == "dialog.showtext": self.add("speaker", where, "Dialog.ShowText before any Dialog.SetActorA / B", line); return

    MOVES = re.compile(r"(walkto|runto)\w*location\w*$|waitforpathresult$")
    def pathfinder(self):
        """A script that turns the pathfinder off for a straight run (Guard.sdl, rr_hunt_ai.py): whatever ends the run half way
        lands in an Alert state; one that walks "...Wait" with the pathfinder still off goes into the next wall and never ends."""
        off = lambda b, v: any((callee(x) or "").lower().endswith(".enablepathfinder") and x[2] and x[2][0][0] == "num" and x[2][0][1] == v for x in G.exprs(b))
        if not any(off(f.body, "0") for f in self.s.funcs.values()): return
        for st in G.all_states(self.s.states):
            if not st.path.lower().startswith("alert."): continue
            if any(self.MOVES.match((callee(x) or "").lower()) for x in G.exprs(st.body)) and not off(st.body, "1"):
                self.add("pathfinder", "state " + st.path, "walks, but does not turn the pathfinder on first", st.line)

    # ---- loops that never give the game its frame back
    def loops(self, body, where):
        for st in G.stmts(body):
            if st[0] == "while" and st[1][0] == "num" and float(st[1][1]) != 0 or st[0] == "while" and st[1][0] == "id" and st[1][1].lower() == "true":
                if not self.gives_way(st[2]): self.add("loop", where, "endless loop without a sleep / wait, break or return", st.line)

    def gives_way(self, body, seen=None):
        seen = set() if seen is None else seen
        for s in G.stmts(body):
            if s[0] in ("break", "return"): return True
        for x in G.exprs(body):
            n = (callee(x) or "").lower()
            if n in WAITS or n in ("switchstate", "switchabsderivedstate", "switchvarstate"): return True
            if n in self.funcs and n not in seen:
                seen.add(n)
                if self.gives_way([s for s in self.funcs[n].body if s[0] != "return"], seen): return True
        return False
