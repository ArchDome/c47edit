"""One-off: split plugins/c47menu/src/lib.rs into feature modules (no behaviour change).
Sections are cut at their '// ----...---- Title' headers; every top-level item becomes pub(crate) and lib.rs
glob-re-exports each module, so all names stay visible crate-wide exactly as before."""
import os, re, sys
SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "plugins", "c47menu", "src")
lib = open(os.path.join(SRC, "lib.rs"), encoding="utf-8").read()
lines = lib.split("\n")

def find(prefix):
    hits = [i for i, l in enumerate(lines) if l.startswith(prefix)]
    assert len(hits) == 1, (prefix, hits)
    return hits[0]

H = "// ---------------------------------------------------------------- "
cut = {
    "menu": find(H + "MenuKeys"),
    "items": find(H + "QuickItems"),
    "shot": find(H + "FirstShotAccurate"),
    "ffwd": find(H + "FastForward"),
    "wheel": find(H + "WheelItems"),
    "first_person": find(H + "FirstPerson"),
    "damage": find(H + "DamageMul"),
    "restart": find(H + "QuickRestart"),
    "window": find('unsafe extern "system" fn menu_proc'),
    "overlay": find(H + "Messages"),
    "worker": find('unsafe extern "system" fn worker'),
}
# the laptop stub + laptop_up live inside the core section: from build_laptop's doc comment to the end of laptop_up
lap_start = find("unsafe fn build_laptop")
while lines[lap_start - 1].startswith("///"): lap_start -= 1
lap_end = find("unsafe fn laptop_up")
while lines[lap_end] != "}": lap_end += 1
lap_end += 1
assert lap_start < lap_end < cut["menu"]
# the window hook statics (OLD_PROC, find_cb ...) stay in core; menu_proc + Win + hook_window go to window.rs
order = sorted(cut.items(), key=lambda kv: kv[1])
bounds = {}
for (name, start), nxt in zip(order, order[1:] + [("end", len(lines))]):
    bounds[name] = (start, nxt[1])
# a comment block right before a cut belongs to the next section (doc comments of menu_proc etc.)
def back(i):
    while i > 0 and (lines[i - 1].startswith("///") or lines[i - 1].startswith("// ")) and not lines[i - 1].startswith(H): i -= 1
    return i
for name in list(bounds):
    s, e = bounds[name]
    bounds[name] = (back(s) if name == "window" else s, e)
# re-derive ends after moving starts
names = sorted(bounds, key=lambda n: bounds[n][0])
for a, b in zip(names, names[1:]): bounds[a] = (bounds[a][0], bounds[b][0])
modules = {
    "laptop": [(lap_start, lap_end)],
    "menu": [bounds["menu"]],
    "items": [bounds["items"], bounds["wheel"]],
    "shot": [bounds["shot"]],
    "ffwd": [bounds["ffwd"]],
    "first_person": [bounds["first_person"]],
    "damage": [bounds["damage"]],
    "restart": [bounds["restart"]],
    "window": [bounds["window"]],
    "overlay": [bounds["overlay"]],
}
taken = sorted(r for rs in modules.values() for r in rs)
for (a, b), (c, d) in zip(taken, taken[1:]): assert b <= c, "overlap"

ITEM = re.compile(r'^(unsafe fn |fn |static |const |struct |type |unsafe extern "system" fn |unsafe extern "thiscall" fn |unsafe extern "C" fn )')
def publicize(text):
    out, in_struct = [], False
    for l in text.split("\n"):
        if ITEM.match(l): l = "pub(crate) " + l
        m = re.match(r"^pub\(crate\) struct \w+ \{(.*)\}(.*)$", l)
        if m:      # one-line struct
            body = re.sub(r"(^\s*|,\s*)([a-z_][a-z0-9_]*)\s*:(?!:)", r"\1pub(crate) \2:", m.group(1))
            l = l[:l.index("{") + 1] + body + "}" + m.group(2)
        elif re.match(r"^pub\(crate\) struct \w+ \{\s*$", l): in_struct = True
        elif in_struct:
            if l.startswith("}"): in_struct = False
            else: l = re.sub(r"(^\s+|,\s*)([a-z_][a-z0-9_]*)\s*:(?!:)", r"\1pub(crate) \2:", l)
        if re.match(r"^    fn (put|u32)\(", l): l = "    pub(crate) " + l.lstrip()
        out.append(l)
    return "\n".join(out)

HEAD = ("//! c47menu: {what} (split out of lib.rs - see lib.rs for the feature list).\n"
        "#![allow(unused_imports)]\nuse crate::*;\nuse core::sync::atomic::{{AtomicIsize, AtomicUsize, Ordering::SeqCst}};\n\n")
WHAT = {"laptop": "LaptopKeys - the laptop's per-frame stub and 'laptop is up'", "menu": "MenuKeys - arrows + Enter in every menu",
        "items": "QuickItems (number keys) and WheelItems (mouse wheel)", "shot": "FirstShotAccurate",
        "ffwd": "FastForward (hold T)", "first_person": "FirstPerson camera (V)", "damage": "DamageMul at every range",
        "restart": "QuickRestart (F9 twice)", "window": "the game-window hook: every key / mouse message",
        "overlay": "Messages overlay (SwapBuffers) and anisotropic filtering (glTexParameteri)"}
keep = [True] * len(lines)
for name, ranges in modules.items():
    body = "\n".join("\n".join(lines[a:b]).strip("\n") for a, b in ranges)
    open(os.path.join(SRC, name + ".rs"), "w", encoding="utf-8").write(HEAD.format(what=WHAT[name]) + publicize(body) + "\n")
    for a, b in ranges:
        for i in range(a, b): keep[i] = False
core = "\n".join(l for i, l in enumerate(lines) if keep[i])
mods = "\n".join("mod %s;\npub(crate) use %s::*;" % (n, n) for n in modules)
core = publicize(core)
anchor = "use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};"
assert core.count(anchor) == 1
core = core.replace(anchor, anchor + "\n\n// feature modules (each `use crate::*`; everything is pub(crate) and re-exported here)\n" + mods)
open(os.path.join(SRC, "lib.rs"), "w", encoding="utf-8").write(core)
total = sum(b - a for rs in modules.values() for a, b in rs)
print("moved %d of %d lines into %d modules; lib.rs keeps %d" % (total, len(lines), len(modules), sum(keep)))
