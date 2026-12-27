"""Shared rig for the detection warning / blend-in / jungle camo tests and GIFs (c47menu spotting.rs + suspicion.rs;
tasks/notes/detection-warning.md). Not a script: imported by tools/tests/test_detection_warning.py,
tools/tests/test_blend_in.py, tools/tests/test_foliage_camo.py and tools/capture_detection_gifs.py.

A game: the TEST install's level (C4_1 has jungle_suit_hostile + hunt_ai built in), the worktree's c47menu.asi in a
private folder with its own c47menu.ini (Suspicion=1, Normal, meter on + the [Spotting] keys the caller gives),
headless, lockstep, muted, god 1.
"""
import math, os, shutil, struct, sys
TOOLS = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

ASI = os.environ.get("C47_SUS_ASI") or os.path.join(C47, "mod", "assets", "plugins", "c47menu.asi")
C4_1 = "C4_ColombianRainForest/C4_1.zip"
C5_1 = "C5_Sanitarium/C5_1.zip"
C1_4 = "C1_HongKong/C1_4.zip"
# the [Spotting] curve the plugin has built in (spotting.rs SP / build_mod.py [Spotting]); tests restate it in their ini
CURVE = {200: 0.3, 500: 0.9, 1000: 1.8, 2000: 3.5, 3000: 6.0}
INSTANT_CM = 150

def curve_secs(d_cm, curve=CURVE, instant=INSTANT_CM):
    """The same interpolation as spotting.rs sp_secs()."""
    pts = sorted(curve.items())
    if d_cm <= instant: return 0.0
    if d_cm <= pts[0][0]: return pts[0][1]
    for (d0, s0), (d1, s1) in zip(pts, pts[1:]):
        if d_cm <= d1: return s0 + (d_cm - d0) / (d1 - d0) * (s1 - s0)
    (d0, s0), (d1, s1) = pts[-2], pts[-1]
    return min(120.0, s1 + (s1 - s0) / (d1 - d0) * (d_cm - d1))

def spotting_ini(extra=None):
    keys = {"Enabled": 1, "InstantCm": INSTANT_CM, "Ms2m": 300, "Ms5m": 900, "Ms10m": 1800, "Ms20m": 3500, "Ms30m": 6000}
    keys.update(extra or {})
    return "[Spotting]\n" + "".join("%s=%s\n" % kv for kv in keys.items())

def plugin_dir(tag, spotting=None, menu_extra=""):
    d = os.path.join(TOOLS, "test-results", "spotting_%s" % tag); os.makedirs(d, exist_ok=True)
    shutil.copy2(ASI, os.path.join(d, "c47menu.asi"))
    with open(os.path.join(d, "c47menu.ini"), "w") as f:
        f.write("[Menu]\nSuspicion=1\nSuspicionMeter=1\nDifficulty=1\nDifficultyFromProfile=0\nCrouchKey=17\n" + menu_extra
                + spotting_ini(spotting))
    return os.path.join(d, "c47menu.asi")

def sym(g, asi, name):
    k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
    return g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(name.encode() + b"\0")))

class Rig:
    def __init__(self, level, tag, spotting=None, cmds=("god 1",), deterministic=None):
        self.asi = plugin_dir(tag, spotting)
        self.g = headless.Game(level, cmds=list(cmds), lock=True, timeout=180, plugins=[self.asi], deterministic=deterministic)
        g = self.g
        self.a_sus = sym(g, self.asi, "c47menu_sus"); self.a_spot = sym(g, self.asi, "c47menu_spot")
        self.a_met = sym(g, self.asi, "c47menu_meter")
    def sus(self): return struct.unpack("<16I", self.g.p.read(self.a_sus, 64))
    def spot(self): return struct.unpack("<20I", self.g.p.read(self.a_spot, 80))   # c47menu_spot[20] (spotting.rs)
    def meter(self): return struct.unpack("<8i", self.g.p.read(self.a_met, 32))
    def close(self): self.g.close()

def name_of(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)
    except OSError: return None

def outfit(g, o):
    r = g.remote.call(g.p.u32(g.p.u32(o) + 0x508), (), this=o)
    return g.p.cstr(r, 80) if r else None

def state(g, t):
    try: return g.p.cstr(g.p.u32(g.p.u32(t + 0xa43) + 0xb9), 96)
    except OSError: return "?"

def place(g, pos, deg=None):
    """Put 47 at pos; deg = world facing in x/z (0 = +x, 90 = +z) or None to keep his matrix (test_suspicion.place)."""
    h = g.hero()
    if deg is None: m = g.p.read(h + 0x8c4, 36)
    else:
        yaw = math.radians(deg - 180.0); c, s = math.cos(yaw), math.sin(yaw)
        m = struct.pack("<9f", c, 0, s, 0, 1, 0, s, 0, -c)   # mirrored (det -1) like the game's own; -s,0,c stood 47 on his head
    g.remote.call(g.p.u32(g.p.u32(h) + 0x5a0), (g.remote.alloc(m + bytes(16)), g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))), this=h)

def view_dir(g, tlo):
    """The watcher's view direction in x/z, as suspicion.rs gets it: minus tlo[1] through tlo vfunc 0x1a0."""
    vd = g.p.u32(tlo + 4)
    buf = g.remote.alloc(g.p.read(vd, 12) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(tlo) + 0x1a0), (buf,), this=tlo)
    x, _y, z = struct.unpack("<3f", g.p.read(buf, 12)); l = math.hypot(x, z) or 1.0
    return -x / l, -z / l                     # (that vector points behind him: see suspicion.rs rate())

def hdist(a, b): return math.hypot(a[0] - b[0], a[2] - b[2])

def chars_by_name(g):
    out = {}
    for t in g.characters():
        if t == g.hero(): continue
        n = name_of(g, t)
        if n: out.setdefault(n, t)
    return out

def keep_keys(g, keys):
    """Lockstep frames don't repeat held keys: post them again (capture_gif.Run.hold)."""
    for kk in keys:
        vk, sc = headless.Game.KEYS[kk]
        headless.u32.PostMessageW(g.hwnd, 0x0100, vk, 1 | (sc << 16) | (1 << 30))

def foliage(rig, kind):
    """The plugin's foliage table (spotting.rs; 0 = trees, 1 = undergrowth): world positions."""
    g = rig.g
    n = g.plugin_call(rig.asi, "c47menu_sp_foliage", (kind, 0, 0))
    if not n: return []
    buf = g.remote.alloc(bytes(12 * n))
    g.plugin_call(rig.asi, "c47menu_sp_foliage", (kind, n, buf))
    raw = g.p.read(buf, 12 * n)
    return [struct.unpack_from("<3f", raw, 12 * i) for i in range(n)]
