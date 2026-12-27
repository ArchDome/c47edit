"""Static test (no game): the switches in mod/features.ini and what the installer window says about them.

 1. every switch has a name and a one-line help in tools/installer/c47rr_labels.py, once, and no label is left over from
    a removed switch; no name twice; plain words: no switch names, file names or test names in what players read;
 2. every yes/no switch also has its note in features.ini, and "Needs X" there names a switch that exists;
 3. a switch that is on by default says neither "not yet tried in game" nor "work in progress" (open-items-1224:
    smooth_head, on in every playtest, still said so);
 4. hidden switches (squid_head) are not in the window, and package_nexus.player_ini takes them and their notes out;
 5. build_mod.load_features keeps the numbers of number switches (jungle_radio_range was read as "off");
 6. a player's old features.ini that still names a switch the mod no longer has is read, shown and saved like any other, and the
    build takes no notice of it.
And tools/detection_rig.place, the test_suspicion.py matrix: mirrored like the game's own rotations (47 upside down
otherwise); checked here because the detection tests that use it all need the game.
--stock: the same checks on a small bad example: expected FAIL.  exit 0 = pass
"""
import math, os, re, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "installer")); sys.path.insert(0, os.path.join(TOOLS, "re"))
import build_mod, c47rr_gui, c47rr_labels, detection_rig, package_nexus

STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]
BAD = "[levels]\n; EXPERIMENTAL (not yet tried in game): x. Needs no_such_switch\na_switch = yes\nb_switch = no\n"
UNTRIED = re.compile(r"not (?:yet )?(?:tried|checked|tested|heard)(?: yet)?(?: in game)?|untested|work in progress", re.I)

def problems(path):
    rows = [(k, v.lower(), d or "") for _, k, v, d in c47rr_gui.parse_ini(path)]
    names = {r[0] for r in rows}; out = []
    for k, v, d in rows:
        if v in ("yes", "no") and not d.strip(): out.append("%s: no help text" % k)
        for m in re.finditer(r"\bneeds (?:the )?([a-z][a-z0-9]*(?:_[a-z0-9]+)+|[a-z0-9_]+(?= = (?:yes|no)\b))", d, re.I):
            if m.group(1) not in names: out.append("%s: needs %s, which is no switch" % (k, m.group(1)))
        if v == "yes" and UNTRIED.search(d): out.append("%s is on but its help says '%s'" % (k, UNTRIED.search(d).group(0)))
    return rows, out

class FakeGame:
    """Just enough of headless.Game for detection_rig.place: keeps the matrix it is given."""
    def __init__(self): self.p = self; self.remote = self; self.bufs = []
    def hero(self): return 0x1000
    def u32(self, a): return 0
    def alloc(self, b): self.bufs.append(b); return 0
    def call(self, *a, **k): pass

def det_up(deg):
    g = FakeGame(); detection_rig.place(g, (0, 0, 0), deg); m = struct.unpack("<9f", g.bufs[0][:36])
    return (m[0] * (m[4] * m[8] - m[5] * m[7]) - m[1] * (m[3] * m[8] - m[5] * m[6]) + m[2] * (m[3] * m[7] - m[4] * m[6])), m[4]

JARGON = re.compile(r"[a-z0-9]+_[a-z0-9_]+|\.(?:rs|py|md|asi)\b|playtest \d|owner|headless", re.I)

def label_problems(path):
    items = c47rr_gui.parse_ini(path); ini = {k for _, k, _, _ in items}; out = []
    rows = [r for _, rs in c47rr_labels.GROUPS for r in rs]; keys = [r[0] for r in rows]
    out += ["%s: no name in c47rr_labels.py" % k for k in sorted(ini - set(keys) - c47rr_labels.HIDDEN)]
    out += ["%s: has a name but is no switch" % k for k in sorted(set(keys) - ini)]
    for what, vals in (("switch", keys), ("name", [r[1] for r in rows])):
        out += ["%s twice: %s" % (what, x) for x in sorted({x for x in vals if vals.count(x) > 1})]
    for k, name, hint in rows:
        if not name.strip() or not hint.strip(): out.append("%s: empty name or help" % k)
        if len(name) > 45 or len(hint) > 130: out.append("%s: name or help too long" % k)
        m = JARGON.search(name + " " + hint)
        if m and k != "skip_levels": out.append("%s: '%s' is not for players" % (k, m.group(0)))
    shown = {r[1] for r in c47rr_gui.window_rows(items)}
    if shown != ini - c47rr_labels.HIDDEN: out.append("window shows the wrong switches: %s" % sorted(shown ^ (ini - c47rr_labels.HIDDEN)))
    text = open(path, encoding="utf-8").read(); cut = package_nexus.player_ini(text)
    for h in c47rr_labels.HIDDEN & ini:
        if h in cut: out.append("%s is still in the players' features.ini" % h)
    if not c47rr_labels.HIDDEN & ini: out.append("hidden switches are gone from features.ini")
    if len(re.findall(r"(?m)^\w+ *=", text)) - len(re.findall(r"(?m)^\w+ *=", cut)) != len(c47rr_labels.HIDDEN & ini): out.append("player_ini takes out other switches too")
    f = build_mod.load_features(path)
    out += ["%s = %s is read as %r" % (k, v, f[k]) for _, k, v, _ in items if v.isdigit() and f[k] != v]
    return out

GONE = ("door_notice", "patrol_checkin", "garrote_drag")                      # cut by the owner; old files still name them

def old_ini_problems(path):
    text = open(path, encoding="utf-8").read(); fd, old = tempfile.mkstemp(suffix=".ini"); os.close(fd); out = []
    try:
        open(old, "w", encoding="utf-8").write(text.rstrip("\n") + "\n" + "".join("; an old switch\n%s = yes\n" % k for k in GONE))
        now, was = build_mod.load_features(path), build_mod.load_features(old)
        if {k: v for k, v in was.items() if k not in GONE} != now: out.append("an old features.ini reads differently")
        rows = c47rr_gui.window_rows(c47rr_gui.parse_ini(old)); c47rr_gui.save_ini(old, {r[1]: r[2] for r in rows})
        if build_mod.load_features(old) != was: out.append("an old features.ini does not survive Save")
    except Exception as e: out.append("an old features.ini stops the installer: %r" % e)
    finally: os.remove(old)
    src = open(os.path.join(TOOLS, "build_mod.py"), encoding="utf-8").read()
    return out + ["build_mod.py still asks for %s" % k for k in GONE if 'on("%s")' % k in src] + ["%s is back in features.ini" % k for k in GONE if k in build_mod.load_features(path)]

def main():
    path = os.path.join(C47, "mod", "features.ini"); tmp = None
    if STOCK:
        fd, tmp = tempfile.mkstemp(suffix=".ini"); os.write(fd, BAD.encode()); os.close(fd); path = tmp
    try: rows, bad = problems(path); bad += label_problems(path) + old_ini_problems(path)
    finally:
        if tmp: os.remove(tmp)
    if len(rows) < 100: bad.append("only %d switches read" % len(rows))
    for deg in (0, 40, 90, 200):
        d, up = det_up(deg)
        if abs(d + 1) > 1e-4 or up != 1: bad.append("detection_rig.place(%d): determinant %.3f, up %.1f" % (deg, d, up))
    print("%d switches read" % len(rows))
    for b in bad: print("  " + b)
    print("PASS" if not bad else "FAIL: %d problems" % len(bad)); return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
