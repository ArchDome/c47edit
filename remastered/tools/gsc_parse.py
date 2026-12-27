"""A small parser for the game's level scripts (.sdl, the GSC language), for static checks without a game.

    import gsc_parse as G
    f = G.parse(text, "Guard.sdl")     # File: includes, events, types, scripts; f.errors = [(line, message)]
    f = G.parse(text, name, inline)    # inline(include path) -> text: for an #include INSIDE a script (stock's
                                       # "CarUtils.sdl", "ValidateAttack.sdl": the file's text lands in the script)

It reads the language as the stock scripts use it (gsc.dll's real grammar is looser in places); every stock .sdl of the
game parses without an error (tests/test_script_refs.py checks that). A backslash in a string is a plain character. Names are case-insensitive in GSC: `.key` /
dict keys are lower case, `.name` keeps the source spelling. Nodes are plain tuples:
  expressions  ("num", s) ("str", s) ("id", name) ("call", target, [args]) ("dot", expr, name) ("idx", expr, expr)
               ("un", op, e) ("bin", op, a, b) ("post", op, e) ("assign", op, a, b); each wrapped as Node(line, *t)
  statements   ("decl", type, [(name, init, size)]) ("expr", e) ("if", c, a, b) ("while", c, body) ("do", body, c)
               ("for", init, c, step, body) ("switch", e, [(label, body)]) ("dist", e, [(limit, body)]) ("return", e)
               ("break",) ("continue",) ("block", [stmts]) ("handler", [stmts])
"""
import re

TOK = re.compile(r'''(?P<ws>[ \t\r\f\v]+)|(?P<nl>\n)|(?P<lc>//[^\n]*)|(?P<bc>/\*.*?\*/)|(?P<str>"[^"\n]*")
|(?P<num>0[xX][0-9a-fA-F]+|\d+\.\d*(?:[eE][-+]?\d+)?f?|\.\d+f?|\d+)|(?P<id>[A-Za-z_]\w*)
|(?P<op>\+\+|--|<=|>=|==|!=|&&|\|\||\+=|-=|\*=|/=|<<|>>|[-+*/%<>=!&|^~\#.,;:(){}\[\]?])|(?P<bad>.)''', re.S | re.X)


class ParseError(Exception):
    def __init__(self, line, msg): super().__init__("line %d: %s" % (line, msg)); self.line, self.msg = line, msg


class Node(tuple):
    """tuple with a source line: Node(line, kind, ...)."""
    def __new__(cls, line, *t):
        o = tuple.__new__(cls, t); o.line = line; return o


class Line(int):
    """A line number in an inlined file (.file = that file's name)."""
    def __str__(self): return "%d (%s)" % (int(self), self.file)


class Tok:
    __slots__ = ("k", "s", "line")
    def __init__(self, k, s, line): self.k, self.s, self.line = k, s, line
    def __repr__(self): return "%s:%r@%d" % (self.k, self.s, self.line)


def tokens(text):
    out = []; line = 1
    for m in TOK.finditer(text):
        k = m.lastgroup; s = m.group(0)
        if k == "nl": line += 1
        elif k == "bc": line += s.count("\n")
        elif k in ("ws", "lc"): pass
        elif k == "bad":
            if s != "`": raise ParseError(line, "unexpected character %r" % s)       # (stock C5_1 SP_Guard.sdl line 88 has a stray `)
        else: out.append(Tok(k, s, line))
    out.append(Tok("eof", "", line))
    return out


class Func:
    def __init__(self, name, ret, params, body, line): self.name, self.ret, self.params, self.body, self.line = name, ret, params, body, line


class State:
    """params: [(type, name)]; body: statements; states: nested {key: State}; handlers: None or {event key: Handler}."""
    def __init__(self, name, line, path): self.name, self.line, self.path = name, line, path; self.params = []; self.body = []; self.states = {}; self.handlers = None


class Handler:
    def __init__(self, name, body, line): self.name, self.body, self.line = name, body, line


class Script:
    def __init__(self, name, parent, line):
        self.name, self.parent, self.line = name, parent, line
        self.imports = {}; self.vars = {}; self.funcs = {}; self.states = {}; self.handlers = None; self.ctor = None; self.ctor_line = 0
        self.dups = []                 # (line, what) defined twice in this script


class File:
    def __init__(self, name):
        self.name = name; self.includes = []; self.events = {}; self.types = {}; self.aliases = {}; self.scripts = []; self.errors = []; self.inlined = []


class P:
    def __init__(self, text, name, inline=None): self.t = tokens(text); self.i = 0; self.f = File(name); self.inline = inline
    # ---- token helpers
    @property
    def c(self): return self.t[self.i]
    def peek(self, n=1): return self.t[min(self.i + n, len(self.t) - 1)]
    def low(self): return self.c.s.lower() if self.c.k == "id" else self.c.s
    def next(self): t = self.c; self.i += 1; return t
    def at(self, *s): return self.c.k != "str" and self.low() in s
    def accept(self, *s):
        if self.at(*s): return self.next()
        return None
    def expect(self, s):
        if not self.at(s): raise ParseError(self.c.line, "expected %r, found %r" % (s, self.c.s or "end of file"))
        return self.next()
    def ident(self):
        if self.c.k != "id": raise ParseError(self.c.line, "expected a name, found %r" % (self.c.s or "end of file"))
        return self.next()

    # ---- top level
    def file(self):
        while self.c.k != "eof":
            if self.accept("#"):
                self.ident()
                self.f.includes.append((self.next().s.strip('"').replace("\\", "/"), self.t[self.i - 1].line))
                self.accept(";")
            elif self.at("inevent"): self.event()
            elif self.at("type"): self.type_()
            elif self.at("nativetypealias"): self.alias()
            elif self.at("script"): self.script()
            elif self.accept(";"): pass
            else: raise ParseError(self.c.line, "unexpected %r at top level" % self.c.s)
        return self.f

    def fields(self):
        out = []; self.expect("{")
        while not self.accept("}"):
            ty = self.ident().s
            while True:
                out.append((ty, self.ident().s))
                if not self.accept(","): break
            self.accept(";")
        return out

    def event(self):
        self.next()
        while True:
            n = self.ident(); fl = []
            if self.at("{"): fl = self.fields()
            self.f.events[n.s.lower()] = (n.s, fl, n.line)
            if not self.accept(","): break
        self.accept(";")

    def type_(self):
        self.next(); n = self.ident(); self.f.types[n.s.lower()] = (n.s, self.fields(), n.line); self.accept(";")

    def alias(self):
        self.next(); self.expect("{")
        while not self.accept("}"):
            n = self.ident().s
            kind = self.ident().s; self.expect("("); a = []
            while not self.accept(")"): a.append(self.next().s)
            self.accept(";"); self.f.aliases[n.lower()] = (n, kind.lower(), [x.strip('"') for x in a if x != ","])

    def script(self):
        self.next(); n = self.ident(); par = None
        if self.accept("extends"): par = self.ident().s
        s = Script(n.s, par, n.line); self.f.scripts.append(s); self.expect("{")
        while not self.accept("}"):
            if self.accept(";"): continue
            if self.at("#"):                                      # the included file's text, right here
                L = self.next().line; self.ident(); nm = self.next().s.strip('"').replace("\\", "/")
                tx = self.inline(nm) if self.inline else None
                if tx is None: raise ParseError(L, "#include \"%s\" inside the script: file not found" % nm)
                add = tokens(tx)[:-1]
                for x in add: x.line = Line(x.line); x.line.file = nm.split("/")[-1]
                self.t[self.i:self.i] = add; self.f.inlined.append(nm.split("/")[-1].lower())
                continue
            if self.at("nativeimport"):
                self.next(); self.expect("{")
                while not self.accept("}"):
                    for v in self.decl(): s.imports[v[1].lower()] = v
            elif self.at("constructor"):
                s.ctor_line = self.next().line; self.expect("("); self.expect(")"); s.ctor = self.block()
            elif self.at("function"):
                f = self.func()
                if f.name.lower() in s.funcs: s.dups.append((f.line, "function %s" % f.name))
                s.funcs[f.name.lower()] = f
            elif self.at("state"): self.state(s, s.states, "")
            elif self.at("handleevent"):
                if s.handlers is not None: s.dups.append((self.c.line, "handleEvent"))
                s.handlers = self.handlers(s)
            else:
                for v in self.decl():
                    if v[1].lower() in s.vars: s.dups.append((v[4], "variable %s" % v[1]))
                    s.vars[v[1].lower()] = v
        self.accept(";")

    def decl(self):
        """type name [= expr | [n]] {, name ...} ;  -> [(type, name, init, size, line)]"""
        ty = self.ident().s; out = []
        while True:
            n = self.ident(); init = size = None
            if self.accept("["): size = self.expr(); self.expect("]")
            if self.accept("="): init = self.expr()
            out.append((ty, n.s, init, size, n.line))
            if not self.accept(","): break
        self.expect(";")
        return out

    def params(self):
        out = []; self.expect("(")
        while not self.accept(")"):
            ty = self.ident().s; out.append((ty, self.ident().s))
            if self.accept("["): self.next(); self.expect("]")
            if not self.at(")"): self.expect(",")
        return out

    def func(self):
        line = self.next().line; ret = None
        n = self.ident()
        if not self.at("("): ret = n.s; n = self.ident()
        pa = self.params()
        return Func(n.s, ret, pa, self.block(), line)

    def state(self, s, into, path):
        self.next(); n = self.ident()
        while self.accept("."):                                   # "state Alert.StandDown()": overrides a parent's nested state
            o = into.get(n.s.lower())
            if o is None: o = into[n.s.lower()] = State(n.s, n.line, (path + "." if path else "") + n.s); o.group = True
            into = o.states; path = o.path; n = self.ident()
        st = State(n.s, n.line, (path + "." if path else "") + n.s)
        if self.at("("): st.params = self.params()
        if n.s.lower() in into: s.dups.append((n.line, "state %s" % st.path))
        into[n.s.lower()] = st
        self.expect("{")
        while not self.accept("}"):
            if self.at("state") and self.peek().k == "id": self.state(s, st.states, st.path)
            elif self.at("handleevent"):
                if st.handlers is not None: s.dups.append((self.c.line, "handleEvent in state %s" % st.path))
                st.handlers = self.handlers(s)
            elif self.accept(";"): pass
            else:
                if st.states or st.handlers is not None: st.late = self.c.line   # a statement after the handler / a nested state
                st.body.append(self.stmt())

    def handlers(self, s):
        self.next(); self.expect("("); self.ident(); self.ident(); self.expect(")"); self.expect("{"); out = {}
        while not self.accept("}"):
            if self.accept(";"): continue
            names = [self.ident()]; self.expect(":")
            while self.c.k == "id" and self.peek().s == ":": names.append(self.ident()); self.expect(":")
            b = self.block()
            for n in names:
                if n.s.lower() in out: s.dups.append((n.line, "event %s in one handleEvent" % n.s))
                out[n.s.lower()] = Handler(n.s, b, n.line)
        return out

    # ---- statements
    def block(self):
        self.expect("{"); out = []
        while not self.accept("}"):
            if self.accept(";"): continue
            out.append(self.stmt())
        return out

    def body(self):
        if self.at("{"): return self.block()
        if self.accept(";"): return []
        return [self.stmt()]

    def stmt(self):
        t = self.c; L = t.line; k = self.low() if t.k == "id" else t.s
        if t.k == "eof": raise ParseError(L, "end of file inside a block")
        if t.k == "op" and k == "{": return Node(L, "block", self.block())
        if t.k == "id":
            nx = self.peek().s
            if k == "if":
                self.next(); self.expect("("); c = self.expr(); self.expect(")"); bare = not self.at("{"); a = self.body(); b = None
                if self.accept("else"): bare = bare or not self.at("{", "if"); b = self.body()
                n = Node(L, "if", c, a, b); n.bare = bare; return n          # .bare: a branch without braces
            if k == "while":
                self.next(); self.expect("("); c = self.expr(); self.expect(")"); return Node(L, "while", c, self.body())
            if k == "do":
                self.next(); b = self.body(); self.expect("while"); self.expect("("); c = self.expr(); self.expect(")"); self.accept(";")
                return Node(L, "do", b, c)
            if k == "for":
                self.next(); self.expect("("); a = self.expr() if not self.at(";") else None; self.expect(";")
                c = self.expr() if not self.at(";") else None; self.expect(";"); st = self.expr() if not self.at(")") else None
                self.expect(")"); return Node(L, "for", a, c, st, self.body())
            if k == "switch" and nx == "(":
                self.next(); self.expect("("); e = self.expr(); self.expect(")"); self.expect("{"); cs = []
                while not self.accept("}"):
                    if self.accept("default"): lb = None
                    else: self.expect("case"); lb = self.expr()
                    self.expect(":"); b = []
                    while not (self.at("}") or self.at("default") or (self.at("case") and self.peek().s != "(")): b += self.block() if self.at("{") else [] if self.accept(";") else [self.stmt()]
                    cs.append((lb, b))
                return Node(L, "switch", e, cs)
            if k == "switchdist" and nx == "(":
                self.next(); self.expect("("); e = self.expr(); self.expect(")"); self.expect("{"); cs = []
                while not self.accept("}"):
                    if self.accept(";"): continue
                    if self.accept("default"): lb = None
                    else: self.expect("upto"); lb = self.expr()
                    self.expect(":"); cs.append((lb, self.block()))
                return Node(L, "dist", e, cs)
            if k == "return":
                self.next(); e = None
                if not self.at(";"): e = self.expr()
                self.expect(";"); return Node(L, "return", e)
            if k in ("break", "continue") and nx == ";": self.next(); self.next(); return Node(L, k)
            if k == "handler" and nx == "{": self.next(); return Node(L, "handler", self.block())
            if k == "local" and nx == "{":
                self.next(); self.next(); ds = []
                while not self.accept("}"): ds += self.decl()
                return Node(L, "decl", ds)
            if self.peek().k == "id": return Node(L, "decl", self.decl())
        e = self.expr(); self.expect(";")
        return Node(L, "expr", e)

    # ---- expressions (GSC's precedence as in C; `#` joins strings, looser than + -)
    LEVELS = [("||",), ("&&",), ("|",), ("^",), ("&",), ("==", "!="), ("<", ">", "<=", ">="), ("#",), ("<<", ">>"), ("+", "-"), ("*", "/", "%")]
    def expr(self):
        a = self.binary(0)
        if self.c.k == "op" and self.c.s in ("=", "+=", "-=", "*=", "/="):
            o = self.next(); return Node(o.line, "assign", o.s, a, self.expr())
        return a

    def binary(self, lv):
        if lv == len(self.LEVELS): return self.unary()
        a = self.binary(lv + 1)
        while self.c.k == "op" and self.c.s in self.LEVELS[lv]:
            o = self.next(); a = Node(o.line, "bin", o.s, a, self.binary(lv + 1))
        return a

    def unary(self):
        if self.c.k == "op" and self.c.s in ("-", "!", "~", "+", "++", "--"):
            o = self.next(); return Node(o.line, "un", o.s, self.unary())
        return self.postfix()

    def postfix(self):
        t = self.next()
        if t.k == "num": e = Node(t.line, "num", t.s)
        elif t.k == "str": e = Node(t.line, "str", t.s[1:-1])
        elif t.k == "id": e = Node(t.line, "id", t.s)
        elif t.s == "(": e = self.expr(); self.expect(")")
        else: raise ParseError(t.line, "unexpected %r in an expression" % (t.s or "end of file"))
        while self.c.k == "op":
            if self.c.s == ".": self.next(); n = self.ident(); e = Node(n.line, "dot", e, n.s)
            elif self.c.s == "[": L = self.next().line; x = self.expr(); self.expect("]"); e = Node(L, "idx", e, x)
            elif self.c.s == "(":
                L = self.next().line; a = []
                while not self.accept(")"):
                    a.append(self.expr())
                    if not self.at(")"): self.expect(",")
                e = Node(L, "call", e, a)
            elif self.c.s in ("++", "--"): o = self.next(); e = Node(o.line, "post", o.s, e)
            elif self.c.s == "-" and self.peek().s == "-" and self.peek(2).s == ";":   # "idx- -;" (stock CenCtrl.sdl)
                o = self.next(); self.next(); e = Node(o.line, "post", "--", e)
            else: break
        return e


def parse(text, name="?", inline=None):
    """File for the text. A syntax error stops it: the error is in .errors and what was read before it is kept."""
    try: p = P(text, name, inline)
    except ParseError as e:
        f = File(name); f.errors.append((e.line, e.msg)); return f
    try: p.file()
    except ParseError as e: p.f.errors.append((e.line, e.msg))
    return p.f


def subexprs(e):
    """e and every expression node inside it."""
    yield e
    k = e[0]
    if k == "call":
        yield from subexprs(e[1])
        for a in e[2]: yield from subexprs(a)
    elif k == "dot": yield from subexprs(e[1])
    elif k == "idx": yield from subexprs(e[1]); yield from subexprs(e[2])
    elif k in ("un", "post"): yield from subexprs(e[2])
    elif k in ("bin", "assign"): yield from subexprs(e[2]); yield from subexprs(e[3])


def stmts(body):
    """Every statement in body, nested ones too, in source order."""
    for s in body:
        yield s
        k = s[0]
        if k == "if":
            yield from stmts(s[2])
            if s[3]: yield from stmts(s[3])
        elif k == "while": yield from stmts(s[2])
        elif k == "do": yield from stmts(s[1])
        elif k == "for": yield from stmts(s[4])
        elif k in ("switch", "dist"):
            for _, b in s[2]: yield from stmts(b)
        elif k in ("block", "handler"): yield from stmts(s[1])


def own_exprs(s):
    """The expressions a statement holds itself (not those of nested statements)."""
    k = s[0]
    if k == "decl":
        for d in s[1]:
            if d[2] is not None: yield d[2]
            if d[3] is not None: yield d[3]
    elif k == "expr": yield s[1]
    elif k == "if" or k == "while": yield s[1]
    elif k == "do": yield s[2]
    elif k == "for": yield from (x for x in s[1:4] if x is not None)
    elif k in ("switch", "dist"):
        yield s[1]
        yield from (lb for lb, _ in s[2] if lb is not None)
    elif k == "return" and s[1] is not None: yield s[1]


def exprs(body):
    """Every expression node (subexpressions included) in the statements of body."""
    for s in stmts(body):
        for e in own_exprs(s): yield from subexprs(e)


def all_states(states):
    for st in states.values():
        yield st
        yield from all_states(st.states)


def bodies(sc):
    """(where, kind, statements, object) for each code body of a Script; kind: ctor / func / state / handler."""
    if sc.ctor is not None: yield "constructor", "ctor", sc.ctor, None
    for f in sc.funcs.values(): yield "function " + f.name, "func", f.body, f
    for st in all_states(sc.states):
        yield "state " + st.path, "state", st.body, st
        for h in (st.handlers or {}).values(): yield "state %s on %s" % (st.path, h.name), "handler", h.body, (st, h)
    for h in (sc.handlers or {}).values(): yield "on " + h.name, "handler", h.body, (None, h)


