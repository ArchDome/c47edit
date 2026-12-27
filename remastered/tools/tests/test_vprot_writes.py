"""Static test (no game, ~3 s): every plugin patch of game code or read-only data goes through plugins/common/vprot.rs.

Why: "VirtualProtect(RWX); write; VirtualProtect(old)" crashed the game at start-up (tasks/notes/startup-death-1224.md):
two patchers on one page, or the loader / a third-party plugin taking the page back between the two steps, and the plain
write faults. vprot.rs (write_code / write_nofault / write_slot) is the one safe way: safe_vp never takes write access
away and the write goes through WriteProcessMemory, which can't fault. This test keeps every other way out.

What it scans: every .rs file under <root>/plugins (root = this checkout, or --root DIR), comments left out, except
plugins/common/vprot.rs itself and the EXCLUDED files. A hit is one source line of one of these kinds:
  vp-lookup    the real VirtualProtect / WriteProcessMemory / NtProtectVirtualMemory by name (an export string, an
               import), or a FnVirtualProtect made by transmute
  vp-helper    vprot's insides used by hand: safe_vp, vp_fn, race_loop, REAL_VP
  wpm          WriteProcessMemory by type (FnWpm / FnWPM ...)
  vp-call      a protection change: a 4-argument call shaped VirtualProtect(addr, size, prot, &mut old), whatever the
               function pointer is called, or a call of a small helper of the same plugin that does one on its argument
  vp-write     a raw write in a function that also changes page protection: write_volatile / write_unaligned / .write( /
               ptr::write / copy_nonoverlapping / ptr::copy / write_bytes / from_raw_parts_mut / `*target = value` (also
               `op=`), or a call of a small helper of the same plugin that does one through its argument (put32)
Each hit must be covered by exactly one entry of ALLOW (a line fragment + why it is safe) or KNOWN_OPEN (a function that
still does "protect; plain write"; printed as OPEN). An entry names its file, kind and a code fragment (never a line
number) and how many hits it covers; a different count is a FAIL, and so is an entry that matches nothing (stale: the
code changed, take the entry out). So a new "VirtualProtect; write" anywhere in a plugin is a new hit: FAIL.
KNOWN_OPEN: real unguarded writes waiting for a fix; printed on every run, and with OPEN_FAILS they fail the test. Empty since
the eight found 2026-12-24 (tasks/notes/a3-vprot-test.md) go through vprot.rs.
PASS when: no uncovered hit, every entry's count right, at least MIN_FILES files scanned.
--stock (and MUTATE): the same scan of a copy of the plugins (in test-results/vprot_writes/) with one more
"VirtualProtect; write" site added to a copy of doors.rs: expected FAIL.
python tests/test_vprot_writes.py [--root DIR] [--stock] [--hits]   (--hits: print every hit with what covers it)
Heuristic, not a proof: a protection change and a write in two different functions (not through a small helper), or a
write through a reference the code got some other way, is not seen. Not covered: plugins/c47menu/src/throw_any.rs,
disarm.rs, takedown.rs (EXCLUDED).
"""
import os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)

STOCK = "--stock" in sys.argv          # an extra "protect; write" site in a copy: must FAIL (a module switch for mutate.py)
MUTATE = [("const", "STOCK", True)]
MIN_FILES = 100
OPEN_FAILS = True                      # True = every KNOWN_OPEN entry fails the test too
SELF = "plugins/common/vprot.rs"
EXCLUDED = {                           # path -> reason (not even read)
    "plugins/c47menu/src/throw_any.rs": "owned by an A/B test, not reviewed here",
    "plugins/c47menu/src/disarm.rs": "owned by an A/B test, not reviewed here",
    "plugins/c47menu/src/takedown.rs": "owned by an A/B test, not reviewed here",
}

# (file, kind, fragment, hits covered, why it is safe). The fragment must be on the hit's line (comments left out).
ALLOW = [
    # the real VirtualProtect / WriteProcessMemory handed to vprot at start (vprot::init), never called here
    ("plugins/c47gfx/src/lib.rs", "vp-lookup", 'f(b"VirtualProtect")', 1, "handed to vprot::init (the next lines); c47gfx keeps only vp_fn()"),
    ("plugins/c47gfx/src/lib.rs", "vp-lookup", 'vprot::init(vp, f(b"WriteProcessMemory")', 1, "WriteProcessMemory handed to vprot::init: vprot's own fault-free writer"),
    ("plugins/c47gfx/src/lib.rs", "vp-helper", "VPROT = Some(vprot::vp_fn())", 1, "VPROT is safe_vp (never takes write access away); every use is listed below"),
    ("plugins/c47menu/src/lib.rs", "vp-lookup", 'export(k, b"VirtualProtect")', 1, "handed to vprot::init (the next lines); the worker keeps only vp_fn()"),
    ("plugins/c47menu/src/lib.rs", "vp-lookup", 'vprot::init(vp, export(k, b"WriteProcessMemory")', 1, "WriteProcessMemory handed to vprot::init"),
    ("plugins/c47menu/src/lib.rs", "vp-helper", "let vprot: FnVirtualProtect = vprot::vp_fn()", 1, "the vprot every feature gets is safe_vp; features patch through crate::write = vprot::write_code"),
    ("plugins/c47turn/src/lib.rs", "vp-lookup", 'export(k, b"VirtualProtect")', 1, "handed to vprot::init (below); c47turn keeps only vp_fn()"),
    ("plugins/c47turn/src/lib.rs", "vp-lookup", 'vprot::init(vp, export(k, b"WriteProcessMemory")', 1, "WriteProcessMemory handed to vprot::init"),
    ("plugins/c47turn/src/lib.rs", "vp-helper", "let vprot: FnVirtualProtect = vprot::vp_fn()", 1, "safe_vp; c47turn's patches go through put_jmp = vprot::write_nofault"),
    # c47menu: the real VirtualProtect passed on to crate::write (vprot::ensure + write_code), never called
    ("plugins/c47menu/src/saves.rs", "vp-lookup", 'let vp = k32(b"VirtualProtect");\n    if vp == 0 { return false; }', 1, "time_hook: only passed to crate::write, which patches through vprot::write_code"),
    ("plugins/c47menu/src/elevator.rs", "vp-lookup", "let vprot: FnVirtualProtect = core::mem::transmute(vp)", 1, "box_switch: the stored vp_fn() value back as a fn, only passed to crate::write (vprot::write_code)"),
    # data_heal (jade-fable): the real VirtualProtect, only to lift DataTrap's read-only and put it back
    ("plugins/c47menu/src/data_heal.rs", "vp-lookup", 'let vp = export(k, b"VirtualProtect")', 1, "look(): the real VirtualProtect kept for heal_tick (below)"),
    ("plugins/c47menu/src/data_heal.rs", "vp-lookup", "let f: FnVirtualProtect = core::mem::transmute(HL_VP)", 1, "heal_tick: the real one on purpose - safe_vp would leave DataTrap's read-only page writable"),
    ("plugins/c47menu/src/data_heal.rs", "vp-call", "if f(a as *mut u8, clean.len(), 0x04, &mut old) == 0 && f(a as *mut u8, clean.len(), 0x40, &mut old) == 0", 1,
     "lifts the trap's read-only; the repair itself is vprot::write_nofault (can't fault)"),
    ("plugins/c47menu/src/data_heal.rs", "vp-call", "f(a as *mut u8, clean.len(), old, &mut tmp)", 1, "puts DataTrap's read-only back after the write_nofault repair; no plain write in between"),
    # data_trap: makes two HitmanDlc data pages read-only on purpose (to catch the Jade writer); writes only its own statics
    ("plugins/c47menu/src/data_trap.rs", "vp-lookup", 'export(k, b"VirtualProtect")', 1, "install(): the real VirtualProtect, so the trap pages really become read-only (safe_vp would refuse)"),
    ("plugins/c47menu/src/data_trap.rs", "vp-lookup", "let f: FnVirtualProtect = core::mem::transmute(f)", 1, "protect(): the real one, see above"),
    ("plugins/c47menu/src/data_trap.rs", "vp-call", "f(page as *mut u8, 4096, prot, &mut old) != 0", 1, "protect(): sets / lifts the trap's read-only; the trap never writes game memory (the engine's own write retries)"),
    ("plugins/c47menu/src/data_trap.rs", "vp-call", "if !protect(page, 0x04) && !protect(page, 0x40)", 1, "trap_veh: opens the page for the ENGINE's faulting write, which then runs again; no write of ours"),
    ("plugins/c47menu/src/data_trap.rs", "vp-call", "let done = protect(base + TRAP_PAGES[p], 0x02)", 1, "arm: makes the trap page read-only on purpose (then only reads it)"),
    # c47menu hints.rs: WriteProcessMemory as a fault-free writer for game heap text, no protection change anywhere
    ("plugins/c47menu/src/hints.rs", "vp-lookup", 'WPM = export(k, b"WriteProcessMemory")', 1, "kh_init: WriteProcessMemory itself is the safe writer (an error, not a fault)"),
    ("plugins/c47menu/src/hints.rs", "wpm", "type FnWPM", 1, "the type for the line above"),
    ("plugins/c47menu/src/hints.rs", "wpm", "let f: FnWPM = core::mem::transmute(WPM)", 1, "wr(): writes the keyhole hint text into game heap, no protection change"),
    # c47gfx: stubs built in the plugin's OWN static buffers (nobody else changes their protection); game code via patch()
    ("plugins/c47gfx/src/cloud.rs", "vp-call", "vp(code, 32, 0x40, &mut old)", 1, "cloud_install: makes the plugin's own CODE buffer executable"),
    ("plugins/c47gfx/src/cloud.rs", "vp-write", "addr_of_mut!(SCALE).write_volatile(", 1, "cloud_install: the plugin's own SCALE static"),
    ("plugins/c47gfx/src/cloud.rs", "vp-write", "*code.add(i) = c[i]", 1, "the stub into the plugin's own CODE buffer; the game site goes through patch() = vprot::write_code"),
    ("plugins/c47gfx/src/rast.rs", "vp-call", "vp(tr as *mut u8, 32, 0x40, &mut old)", 1, "shprobe_install: makes the plugin's own TRAMP buffer executable"),
    ("plugins/c47gfx/src/rast.rs", "vp-write", "*((tr + i) as *mut u8) = want[i]", 1, "the trampoline into the plugin's own TRAMP buffer"),
    ("plugins/c47gfx/src/rast.rs", "vp-write", "*((tr + 8) as *mut u8) = 0xe9; put32(tr + 9", 1, "the trampoline's jmp back, own TRAMP buffer (the game site goes through patch())"),
    ("plugins/c47gfx/src/sway.rs", "vp-call", "vp(code, 192, 0x40, &mut old)", 1, "sway install: makes the plugin's own CODE buffer executable"),
    ("plugins/c47gfx/src/sway.rs", "vp-write", "*code.add(at + i) = c[i]", 1, "the stub into the plugin's own CODE buffer; the game site goes through patch()"),
    # c47gfx trace.rs: dev aid, only with env C47GFX_TRACE=1 (never in a player's or a normal test's game)
    ("plugins/c47gfx/src/trace.rs", "vp-call", "if vp(vt as *mut u8, SLOTS * 4, 0x40, &mut old) == 0", 1, "dev aid (C47GFX_TRACE=1 only), RenderOpenGL's vtable long after start-up"),
    ("plugins/c47gfx/src/trace.rs", "vp-call", "vp(vt as *mut u8, SLOTS * 4, old, &mut old)", 1, "dev aid; the put-back is skipped by safe_vp anyway"),
    ("plugins/c47gfx/src/trace.rs", "vp-write", "o.add(s).write(u32at(vt + s * 4))", 1, "dev aid: the original slots into the plugin's own ORIG array"),
    ("plugins/c47gfx/src/trace.rs", "vp-write", "st.add(k).write(*v)", 1, "dev aid: stubs into the plugin's own VirtualAlloc'd page"),
    ("plugins/c47gfx/src/trace.rs", "vp-write", "((vt + s * 4) as *mut u32).write_volatile(st as u32)", 1,
     "dev aid only (C47GFX_TRACE=1): a plain vtable write, not converted (startup-death-1224 left it out on purpose)"),
    # the Q28 race test export: "protect; write; put back" on its own VirtualAlloc'd page, ON PURPOSE (test_vp_race)
    ("plugins/c47gfx/src/lib.rs", "vp-helper", "vprot::race_loop(RACE_PAGE.load(SeqCst) as *mut u8", 1, "c47gfx_vp_race test export: its own private page, proves safe_vp (red under C47_RAW_VP=1)"),
    ("plugins/c47gfx/src/lib.rs", "vp-helper", "let mine = vprot::race_loop(page, iters, 1)", 1, "the same test export, second thread"),
]

# (file, "fn NAME", hits covered, what is wrong): functions that still do "safe_vp / VirtualProtect; plain write".
# Each covers every hit in that function. Fix: vprot::write_slot / write_nofault (as startup-death-1224 did elsewhere).
KNOWN_OPEN = []                        # the eight of 12-24 (dsmute, first_person, npc_collide, saves, playtest) were moved to vprot.rs that day

KIND_RE = {
    "vp-lookup": re.compile(r'"(?:VirtualProtect(?:Ex)?|WriteProcessMemory|NtProtectVirtualMemory|ZwProtectVirtualMemory|'
                            r'NtWriteVirtualMemory)(?:\\0)?"|\b(?:VirtualProtect(?:Ex)?|WriteProcessMemory|NtProtectVirtualMemory|'
                            r'ZwProtectVirtualMemory|NtWriteVirtualMemory)\b|transmute[^;\n]*\bFn(?:VirtualProtect|Vp)\b|'
                            r'\bFn(?:VirtualProtect|Vp)\b[^;\n]*=\s*(?:core::mem::|mem::)?transmute\b'),
    "vp-helper": re.compile(r"\b(?:safe_vp|vp_fn|race_loop|REAL_VP)\b"),
    "wpm": re.compile(r"\bFn(?:W(?:rite)?P(?:rocess)?M(?:em(?:ory)?)?|Wpm|WPM)\b", re.I),
}
RAW_WRITE = re.compile(r"\.(?:write|write_volatile|write_unaligned|write_bytes|copy_from|copy_from_nonoverlapping|copy_to|"
                       r"copy_to_nonoverlapping)\s*\(|\b(?:ptr::)?(?:write|write_volatile|write_unaligned|write_bytes|copy|"
                       r"copy_nonoverlapping)\s*\((?=[^)])|\bfrom_raw_parts_mut\s*\(")
PROT = re.compile(r"^(?:0x[0-9a-fA-F_]+|\d+|PAGE_\w+(?:\s*\|\s*PAGE_\w+)*|[a-z_]\w*)$")
DIRECT_PC = re.compile(r"\b(?:VirtualProtect(?:Ex)?|NtProtectVirtualMemory|ZwProtectVirtualMemory|safe_vp)\s*\(|\bvp_fn\s*\(\s*\)\s*\(")


def lex(src):
    """(code, blank): comments -> spaces in both; string / char literal contents -> spaces in blank. Same length."""
    code = list(src); blank = list(src); i = 0; n = len(src)
    def wipe(a, b, both):
        for k in range(a, b):
            if src[k] != "\n":
                blank[k] = " "
                if both: code[k] = " "
    while i < n:
        c = src[i]
        if src.startswith("//", i):
            j = src.find("\n", i); j = n if j < 0 else j; wipe(i, j, True); i = j
        elif src.startswith("/*", i):
            d = 0; j = i
            while j < n:
                if src.startswith("/*", j): d += 1; j += 2
                elif src.startswith("*/", j):
                    d -= 1; j += 2
                    if d == 0: break
                else: j += 1
            wipe(i, j, True); i = j
        elif re.match(r'b?r(#*)"', src[i:i + 40]) and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] == "_")):
            m = re.match(r'b?r(#*)"', src[i:]); end = '"' + m.group(1)
            j = src.find(end, i + m.end()); j = n if j < 0 else j + len(end)
            wipe(i + m.end(), j - len(end), False); i = j
        elif c == '"':
            j = i + 1
            while j < n and src[j] != '"': j += 2 if src[j] == "\\" else 1
            wipe(i + 1, j, False); i = j + 1
        elif c == "'":
            if i + 1 < n and src[i + 1] == "\\":
                j = src.find("'", i + 2); wipe(i + 1, j, False); i = j + 1
            elif i + 2 < n and src[i + 2] == "'":
                wipe(i + 1, i + 2, False); i += 3
            else: i += 1                                         # a lifetime
        else: i += 1
    return "".join(code), "".join(blank)


def close_of(blank, i):
    """Index of the bracket closing the one at i."""
    pairs = {"(": ")", "[": "]", "{": "}"}; stack = []
    for j in range(i, len(blank)):
        ch = blank[j]
        if ch in pairs: stack.append(pairs[ch])
        elif ch in ")]}":
            if not stack: return j
            stack.pop()
            if not stack: return j
    return len(blank)


def split_args(code, blank, a, b):
    """Top-level comma-separated pieces of code[a:b] (bracket depth taken from blank)."""
    out = []; d = 0; s = a
    for j in range(a, b):
        ch = blank[j]
        if ch in "([{": d += 1
        elif ch in ")]}": d -= 1
        elif ch == "," and d == 0: out.append(code[s:j].strip()); s = j + 1
    last = code[s:b].strip()
    if last or out: out.append(last)
    return out


def functions(code, blank):
    """[(name, params, start, body_open, body_end)] for every fn with a body."""
    out = []
    for m in re.finditer(r"\bfn\s+(\w+)\s*(?:<[^{;(]*>)?\s*\(", blank):
        po = m.end() - 1; pc = close_of(blank, po)
        params = [p.split(":")[0].strip().replace("mut ", "") for p in split_args(code, blank, po + 1, pc)]
        j = pc + 1; d = 0
        while j < len(blank):
            ch = blank[j]
            if ch in "([": d += 1
            elif ch in ")]": d -= 1
            elif d == 0 and ch in "{;": break
            j += 1
        if j < len(blank) and blank[j] == "{":
            out.append((m.group(1), [p for p in params if re.fullmatch(r"\w+", p)], m.start(), j, close_of(blank, j)))
    return out


def calls(code, blank):
    """[(pos, callee, args)] for every call: NAME(...) or (...)(...)."""
    out = []
    for m in re.finditer(r"(\b[A-Za-z_]\w*|\))\s*\(", blank):
        if m.group(1) in ("if", "while", "match", "for", "return", "in", "fn", "as", "loop"): continue
        if re.search(r"\bfn\s*$", blank[:m.start()][-20:]): continue          # a definition, not a call
        o = m.end() - 1; e = close_of(blank, o)
        out.append((o, m.group(1), split_args(code, blank, o + 1, e)))
    return out


def starts_with_param(expr, params):
    e = re.sub(r"^[\s(*&]+", "", expr)
    w = re.match(r"\w+", e)
    return bool(w) and w.group(0) in params


def deref_writes(blank):
    """Positions of `*target = value` / `*target op= value` statements."""
    out = []
    for m in re.finditer(r"\*", blank):
        k = m.start() - 1
        while k >= 0 and blank[k] in " \t\r\n": k -= 1
        if k >= 0 and not (blank[k] in ";{}" or blank[k - 1:k + 1] == "=>"): continue
        j = m.end(); d = 0
        while j < len(blank):
            ch = blank[j]
            if ch in "([{": d += 1
            elif ch in ")]}":
                if d == 0: break
                d -= 1
            elif d == 0 and ch in ";,": break
            elif d == 0 and ch == "=":
                prev, nxt = blank[j - 1], blank[j + 1] if j + 1 < len(blank) else ""
                if nxt in "=>" or prev in "=!": j += 2; continue
                if prev in "<>" and blank[j - 2] != prev: j += 1; continue
                out.append(m.start()); break
            j += 1
    return out


def line_at(code, pos):
    a = code.rfind("\n", 0, pos) + 1; b = code.find("\n", pos); b = len(code) if b < 0 else b
    return a, code[a:b].strip()


class Hit:
    def __init__(self, path, kind, line_no, text, fn):
        self.path, self.kind, self.line_no, self.text, self.fn = path, kind, line_no, text, fn
        self.by = None
    def __repr__(self):
        return "%s:%d [%s] in %s: %s" % (self.path, self.line_no, self.kind, self.fn or "-", self.text[:150])


def scan_files(root):
    """{rel path: (src, code, blank, fns)} of every .rs under root/plugins except vprot.rs and EXCLUDED."""
    files = {}
    for d, _, names in os.walk(os.path.join(root, "plugins")):
        for nm in names:
            if not nm.endswith(".rs"): continue
            rel = os.path.relpath(os.path.join(d, nm), root).replace("\\", "/")
            if rel == SELF or rel in EXCLUDED or "/target/" in rel: continue
            src = open(os.path.join(d, nm), encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
            code, blank = lex(src)
            files[rel] = (src, code, blank, functions(code, blank))
    return files


def crate_of(rel):
    p = rel.split("/")
    return p[1]                                                   # plugins/<crate>/... ("common" counts for every crate)


def helpers(files):
    """{crate: (pc_helpers, write_helpers)}: small functions that change protection / write raw through a parameter."""
    pc, wr = {}, {}
    for rel, (src, code, blank, fns) in files.items():
        cr = crate_of(rel)
        for name, params, s, bo, be in fns:
            body_c, body_b = code[bo:be], blank[bo:be]
            for pos, callee, args in calls(body_c, body_b):
                if pc_shape(args) and starts_with_param(args[0], params): pc.setdefault(cr, set()).add(name)
            if len(re.sub(r"\s+", "", body_b)) <= 160:
                for m in RAW_WRITE.finditer(body_b):
                    k = body_b.rfind("\n", 0, m.start()) + 1
                    if starts_with_param(body_c[k:m.start()].split("{")[-1], params): wr.setdefault(cr, set()).add(name)
                for p in deref_writes(body_b):
                    if starts_with_param(body_c[p + 1:p + 60], params): wr.setdefault(cr, set()).add(name)
    out = {}
    for rel in files:
        cr = crate_of(rel)
        out[cr] = (pc.get(cr, set()) | pc.get("common", set()), wr.get(cr, set()) | wr.get("common", set()))
    return out


def prot_value(a):
    """A page protection: PAGE_* names, a name (old / prot), or a number that is one (low byte one bit, + 0x100-0x400)."""
    if not PROT.match(a): return False
    if not re.match(r"\d", a): return True
    v = int(a.replace("_", ""), 0)
    return (v & 0xff) in (1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80) and v & ~0x7ff == 0


def pc_shape(args):
    """VirtualProtect(addr, size, prot, &mut old): addr is no reference / literal, prot a protection value."""
    return (len(args) == 4 and args[3].startswith("&mut") and prot_value(args[2])
            and not re.match(r'[&"\d-]', args[0]))


def scan(root):
    files = scan_files(root); hl = helpers(files); hits = []
    for rel, (src, code, blank, fns) in sorted(files.items()):
        pc_h, wr_h = hl[crate_of(rel)]
        def fn_at(pos):
            best = None
            for f in fns:
                if f[3] <= pos < f[4] and (best is None or f[3] > best[3]): best = f
            return best
        seen = set()
        def add(kind, pos):
            a, text = line_at(code, pos)
            f = fn_at(pos)
            key = (kind, a)
            if key in seen: return
            seen.add(key)
            hits.append(Hit(rel, kind, src.count("\n", 0, a) + 1, text, f[0] if f else None))
        for kind, rx in KIND_RE.items():
            for m in rx.finditer(code):
                # an identifier inside some other string is no code: the export name must be the whole string
                if code[m.start()] != '"' and blank[m.start()] == " ": continue
                add(kind, m.start())
        pc_fns = set()
        for pos, callee, args in calls(code, blank):
            if pc_shape(args) or callee in pc_h or DIRECT_PC.match(callee + "(") \
                    or (callee == ")" and re.search(r"\bvp_fn\s*\(\s*\)$", blank[:pos].rstrip())):
                add("vp-call", pos); f = fn_at(pos)
                if f: pc_fns.add(f[2])
        for f in fns:
            if f[2] not in pc_fns: continue
            name, params, s, bo, be = f
            body_c, body_b = code[bo:be], blank[bo:be]
            for m in RAW_WRITE.finditer(body_b):
                if fn_at(bo + m.start()) is f: add("vp-write", bo + m.start())
            for p in deref_writes(body_b):
                if fn_at(bo + p) is f: add("vp-write", bo + p)
            for pos, callee, args in calls(body_c, body_b):
                if callee in wr_h and fn_at(bo + pos) is f: add("vp-write", bo + pos)
    return files, hits


def judge(files, hits):
    """[problems], [open lines]: every hit covered once, every entry's count right."""
    bad, opened = [], []
    for path, scope, n, why in KNOWN_OPEN:
        fn = scope.split()[1]
        got = [h for h in hits if h.path == path and h.fn == fn and h.by is None]
        for h in got: h.by = ("OPEN", path, scope)
        if not got: bad.append("stale KNOWN_OPEN entry (matches nothing - fixed? take it out): %s %s" % (path, scope))
        elif len(got) != n: bad.append("KNOWN_OPEN %s %s covers %d hits, the entry says %d:\n      %s"
                                       % (path, scope, len(got), n, "\n      ".join(map(repr, got))))
        else: opened.append("OPEN: %s %s: %s (%d hits)" % (path, scope, why, n))
    for path, kind, frag, n, why in ALLOW:
        lines = [l.strip() for l in frag.split("\n")]
        def match(h):
            if h.path != path or h.kind != kind or h.by is not None: return False
            if len(lines) == 1: return lines[0] in h.text
            src = files[path][1].split("\n")                       # a 2-line fragment: this line and the next
            i = h.line_no - 1
            return lines[0] in src[i] and i + 1 < len(src) and lines[1] in src[i + 1]
        got = [h for h in hits if match(h)]
        for h in got: h.by = ("ALLOW", path, frag)
        if not got: bad.append("stale ALLOW entry (matches nothing - take it out): %s [%s] %r" % (path, kind, frag))
        elif len(got) != n: bad.append("ALLOW %s [%s] %r covers %d hits, the entry says %d:\n      %s"
                                       % (path, kind, frag, len(got), n, "\n      ".join(map(repr, got))))
    for h in hits:
        if h.by is None: bad.append("NOT ALLOWED: %r" % h)
    return bad, opened


MUT_FILE = "plugins/c47menu/src/doors.rs"
MUT_CODE = """
unsafe fn vprot_test_mutant(dlc: usize, vprot: FnVirtualProtect) {
    let site = (dlc + 0x1234) as *mut u8;
    let mut old = 0u32;
    if vprot(site, 1, 0x40, &mut old) == 0 { return; }
    *site = 0xeb;
    vprot(site, 1, old, &mut old);
}
"""


def stock_root():
    """A copy of the plugins with one "protect; write" site more (MUT_CODE at the end of a copy of MUT_FILE)."""
    out = os.path.join(TOOLS, "test-results", "vprot_writes")
    shutil.rmtree(out, ignore_errors=True)
    shutil.copytree(os.path.join(C47, "plugins"), os.path.join(out, "plugins"),
                    ignore=lambda d, names: [n for n in names if n == "target" or
                                             os.path.relpath(os.path.join(d, n), C47).replace("\\", "/") in EXCLUDED])
    with open(os.path.join(out, MUT_FILE), "a", encoding="utf-8") as f: f.write(MUT_CODE)
    return out


def main():
    root = C47
    if "--root" in sys.argv: root = os.path.abspath(sys.argv[sys.argv.index("--root") + 1])
    tmp = None
    if STOCK: tmp = root = stock_root()
    try:
        files, hits = scan(root)
        bad, opened = judge(files, hits)
    finally:
        if tmp: shutil.rmtree(tmp, ignore_errors=True)
    if len(files) < MIN_FILES: bad.append("only %d .rs files scanned under %s (at least %d)" % (len(files), root, MIN_FILES))
    print("%s: %d .rs files scanned (%s and %d excluded files left out), %d hits, %d allowed, %d in KNOWN_OPEN"
          % (root, len(files), SELF, len(EXCLUDED), len(hits), sum(1 for h in hits if h.by and h.by[0] == "ALLOW"),
             sum(1 for h in hits if h.by and h.by[0] == "OPEN")))
    if "--hits" in sys.argv:
        for h in hits: print("  %r\n      <- %s" % (h, h.by[0] + " " + h.by[2] if h.by else "NOTHING"))
    for o in opened: print("  " + o)
    for b in bad: print("  " + b)
    fail = bad or (opened and OPEN_FAILS)
    if fail: print("FAIL: %d problems%s" % (len(bad), ", %d OPEN" % len(opened) if OPEN_FAILS and opened else ""))
    else: print("PASS" + (" (%d KNOWN_OPEN printed above; OPEN_FAILS = False)" % len(opened) if opened else ""))
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
