"""Second test machine: the owner's laptop runs headless tests for tools/tests/run_all.py (4 more game slots).
Details: tools/re/HEADLESS.md, "Second machine (the laptop)".

  - ssh host alias c47laptop (env C47_REMOTE_HOST), a locked-down standard account with key login only. The laptop
    holds the runner bundle (tools/make_runner_bundle.py) at C:\\GameDev\\C47 with its own Python (python\\python.exe).
  - Every checkout (main, each worktree) gets its own folder there, C:\\GameDev\\C47-slots\\<checkout folder name>:
    sync() sends only the files that differ (size + whole-second mtime) in ONE tar stream over ssh; a new folder
    starts as a copy of the bundle made on the laptop itself. A sync with nothing to send takes about a second.
  - Laptop games are limited across every session on this PC by named mutexes Local\\C47LaptopSlot0..3 (one per
    test; env C47_REMOTE_SLOTS). On the laptop itself headless.py's own slots cap the games (a test with two games
    waits there for its second).
  - env C47_REMOTE=0: never use the laptop. Unreachable laptop = local only, silently.
  - tools/remote_agent.py is the laptop half; it is sent with every call, never installed there. It keeps
    C:\\GameDev\\C47-slots\\status.json current (busy slots, last 20 results) for the owner's window on the laptop
    (tools/laptop_viewer, copied to C47-slots\\viewer by every sync) and obeys its pause flag: Paused.
    env C47_SESSION: the sender name that window shows (default: the checkout folder name).

python remote.py sync          push this checkout's changed files to its laptop folder
python remote.py run tests/test_lockstep.py [args]   one test on the laptop (output, exit code, test-results back)
python remote.py list          checkout folders on the laptop (last sync)
python remote.py drop <name>   delete a checkout's laptop folder (e.g. after its worktree was removed)
python remote.py runner-install   put laptop_jobs.py in the test account's Startup (runs tests in its signed-in session)
python remote.py caps          is the signed-in job runner up? ({"session_runner": <session id> or null})
"""
import ctypes, io, json, os, re, shutil, subprocess, sys, tarfile, time
from ctypes import wintypes
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import remote_agent
from make_runner_bundle import PARTS, SKIP_DIRS

HOST = os.environ.get("C47_REMOTE_HOST", "c47laptop")
BASE = r"C:\GameDev\C47"                                  # the runner bundle on the laptop (and its Python)
PY = BASE + r"\python\python.exe"
SLOTS_DIR = r"C:\GameDev\C47-slots"
NAME = os.path.basename(os.path.normpath(C47))            # "C47" for the main checkout, else the worktree's name
ROOT = SLOTS_DIR + "\\" + NAME
N = int(os.environ.get("C47_REMOTE_SLOTS", "4"))
SESSION = os.environ.get("C47_SESSION", NAME)            # who sent a test, as the laptop window shows it
# runs the agent sent on stdin; no & | < > ^ or nested quotes, so cmd.exe (the laptop's ssh shell) passes it as is
BOOT = PY + " -c \"import sys;b=sys.stdin.buffer;n=int(b.readline());exec(compile(b.read(n),'c47agent','exec'))\""
# environment a test may depend on (headless / plugin switches); paths of this PC (C47_GAME) are left out
ENV_PREFIXES = ("C47_", "RR_", "C47GFX_")
ENV_SKIP = {"C47_GAME", "C47_REMOTE", "C47_REMOTE_HOST", "C47_REMOTE_SLOTS", "C47_SESSION", "C47_REMOTE_CRASHLOG"}
# synced on top of the runner bundle's parts: tests read build/release (test_dinner, re/place_near_post.py copies a
# release level into the TEST install) - the first ship over the laptop, 2026-12-01, failed 3 tests without it
SYNC_PARTS = PARTS + [os.path.join("build", "release"), os.path.join("mod", "levels")]   # mod/levels: the street-civilian
# journal (test_street_civilians*, 2026-12-20 rerun: FileNotFoundError on the laptop)
# files from beside the checkout, synced into C47-slots itself at the same relative place: re/testcopy.py imports
# c47_to_glb from <checkout>/../mind palace/tools (5 tests failed without it on the laptop, 2026-11-30)
SHARED = ["mind palace/tools/c47_to_glb.py"]
# files outside git that only the MAIN checkout holds (worktrees read them there too): synced into this checkout's
# laptop folder at the same relative place, from this checkout when it has them, else from the main checkout. The
# music previews are C47's own music rendered from its .sgt files (tools/render_sgt.py): test_fight_music copies
# Mellow Fighting, build_mod's load_theme Main (2026-12-21 nightly: "Mellow Fighting.wav not found" on the laptop)
FROM_MAIN = ["music-preview/Romania/Mellow Fighting.wav", "music-preview/Main/Main.wav"]
# a laptop test gets at most this long (the laptop agent shortens it further to 3x the test's last passing time
# there); a hung laptop test then costs minutes, not run_all's 15 (three 870 s timeouts in the 2026-12-01 ship)
REMOTE_TIMEOUT = int(os.environ.get("C47_REMOTE_TIMEOUT", "300"))
# tests that stay on this PC whatever their RUN_ALONE says (with the reason)
LOCAL_ONLY = {
    "test_remote_agent.py": "tests this PC's link to the laptop (with a fake laptop)",
    "test_testdeps.py": "needs the git checkout (the laptop's copy has no .git)",
    # the laptop's Python has numpy/pillow/capstone/pefile only, and nothing is installed there without the owner's
    # OK: c47_transplant.slide_cover (cKDTree) and levelmap.compute_bounds (ndimage) need scipy (2026-12-21 nightly:
    # ModuleNotFoundError on the laptop)
    "test_female_guard_slide.py": "needs scipy (c47_transplant.slide_cover; not on the laptop's Python)",
    "test_sign_choices.py": "needs scipy, the upscaled pack and the extracted textures (none of them on the laptop)",
    "test_pistol_slides.py": "needs scipy (c47_transplant.slide_cover; not on the laptop's Python)",
    "test_levelmap.py": "needs scipy (levelmap.compute_bounds; not on the laptop's Python)",
    # sounds taken from other Hitman games (editors/HitmanAudioTool_v1.0.1: Contracts voices, Hitman 2 / Contracts
    # exports) never go to the laptop; without them these tests fail there (2026-12-21 nightly)
    "test_leehong_voice.py": "needs the Contracts voice files (rr_voice; never synced to the laptop)",
    "test_extra_sounds.py": "needs Hitman 2 / Contracts sound exports (rr_extra_sounds; never synced to the laptop)",
    "test_weapon_sounds.py": "needs the Derringer's Hitman 2 sound export (rr_extra_sounds; never synced to the laptop)",
    # pixel judgments whose limits were set on this PC's GPU: the laptop's GPU/driver renders them differently
    # (2026-12-21 nightly, all pass here): MSAA gave no smoothing there (fine detail x1.056, limit <= x0.97), bloom
    # darkened 1.4 % of pixels (limit 0.5 %), the HUD differed 7.9 at present (post_fx), game vs offline grade 99.5 %
    # error 74-114 (post_grade_match)
    "test_msaa.py": "judges MSAA smoothing on this PC's GPU (the laptop's driver gives none)",
    "test_post_bloom.py": "pixel limits set on this PC's GPU (the laptop's renders differ)",
    "test_post_fx.py": "pixel limits set on this PC's GPU (the laptop's renders differ)",
    "test_post_grade_match.py": "pixel limits set on this PC's GPU (the laptop's renders differ)",
    # flake audit 12-23 (tasks/notes/flake-audit-1223.md): failed on the laptop, passed alone on this PC - pixfmt 2 of 2
    # laptop runs (12-22 nightly, 12-22 11:33 ship), post_ao_bands 12-22 nightly
    "test_pixfmt.py": "pixel judgment set on this PC's GPU (failed on the laptop 2 of 2, passes here)",
    "test_post_ao_bands.py": "pixel limits set on this PC's GPU (the laptop's renders differ)",
    # wall-clock rules under the slower laptop's load (2026-12-21 nightly; both pass there alone): subtitles.rs hides a
    # line after 15 s of GetTickCount while the lockstep game runs slower, so a game line counted too (took off 2,
    # not 1); the load-curtain shots came out black (mean 1.8 / 2.2 with the art drawing, 55 alone)
    "test_subtitle_clear.py": "wall-clock 15 s rule (GetTickCount): the loaded laptop's slower games count an extra line",
    "test_saves_load_theme.py": "its load-curtain shots come out black on the loaded laptop (wall-clock curtain)",
    # they run re/anm_crouch_port.py as a program, which reads Hitman: Contracts' C02-1 (2026-12-24 full run:
    # FileNotFoundError "other ioi games\\Hitman Contracts" there, 11 min of re-runs here)
    "test_walk_feet.py": "needs Hitman: Contracts data (through anm_crouch_port.py)",
    "test_walk_directions.py": "needs Hitman: Contracts data (through anm_crouch_port.py)",
    "test_minigun_walk.py": "needs Hitman: Contracts data (through anm_crouch_port.py)",
}
# Python modules the laptop's Python does not have (nothing is installed there without the owner's OK). A test that
# imports one when it starts, itself or through a module of ours, can only fail there (2026-12-24: crouch_pose,
# strafe_pose, footstep_audibility, hrtf_switch).
LACKS = ("matplotlib", "tkinter", "scipy", "comtypes")
# a laptop failure that says the laptop could not run the test at all, not that the mod is wrong: run_all then takes
# the Windows run as the test's only result (a test that fails there too is still a FAIL)
SETUP_FAIL = [r"ModuleNotFoundError: No module named '(?:%s)\b" % "|".join(LACKS),
              r"FileNotFoundError: .*other ioi games", r"\bNO GOLDEN at ",
              r"^laptop run (?:gave no result|failed)", r"^laptop job runner could not start the test"]
def setup_failure(text):
    """The first line of a laptop test's output that shows a gap in the laptop's own setup (SETUP_FAIL), or None."""
    return next((l.strip() for l in text.splitlines() if any(re.search(p, l.strip()) for p in SETUP_FAIL)), None)

_starts = {}
def _start_imports(path):
    """Module names a file imports as it starts: import lines at its top level (also inside if / with there), not those
    in functions or in a try (the file copes without those)."""
    if path not in _starts:
        import ast
        names = set()
        def visit(body):
            for n in body:
                if isinstance(n, ast.Import): names.update(a.name.split(".")[0] for a in n.names)
                elif isinstance(n, ast.ImportFrom) and n.module and not n.level: names.add(n.module.split(".")[0])
                elif isinstance(n, ast.If) and "__name__" not in ast.dump(n.test): visit(n.body); visit(n.orelse)
                elif isinstance(n, ast.With): visit(n.body)
        try: visit(ast.parse(open(path, encoding="utf-8", errors="replace").read()).body)
        except (OSError, SyntaxError): pass
        _starts[path] = names
    return _starts[path]

def start_modules(test_rel):
    """Every module name loaded when the test starts, through our own modules (tests/, re/, tools/, mind palace)."""
    dirs = [os.path.join(HERE, "tests"), os.path.join(HERE, "re"), HERE] + \
           [os.path.join(os.path.dirname(r), "mind palace", "tools") for r in (C47, _main_checkout())]
    seen = set(); todo = [os.path.join(HERE, test_rel)]; done = set()
    while todo:
        p = todo.pop()
        if p in done: continue
        done.add(p)
        for n in _start_imports(p):
            if n in seen: continue
            seen.add(n)
            q = next((os.path.join(d, n + ".py") for d in dirs if os.path.isfile(os.path.join(d, n + ".py"))), None)
            if q: todo.append(q)
    return seen
# ... and every test that takes screenshots: over ssh the laptop's games run in a non-interactive window station and
# their captures come out empty (973-byte PNGs on 2026-11-30, test_anisotropy's shot missing on 2026-12-01)
SHOT_MARKS = (".shot(", "screenshot(", "menu_px(", "menu_cursor(", "PrintWindow")
k32 = ctypes.windll.kernel32
k32.CreateMutexW.restype = wintypes.HANDLE
k32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.ReleaseMutex.argtypes = [wintypes.HANDLE]

def _ssh(*extra, timeout_connect=5):
    return [shutil.which("ssh") or "ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=%d" % timeout_connect,
            "-o", "LogLevel=ERROR", "-o", "ServerAliveInterval=30", "-o", "ServerAliveCountMax=4", HOST] + list(extra)

_agent_src = None
def _agent_header(args):
    global _agent_src
    if _agent_src is None: _agent_src = open(os.path.join(HERE, "remote_agent.py"), "rb").read()
    a = dict(args); a.setdefault("root", ROOT)
    return b"%d\n" % len(_agent_src) + _agent_src + json.dumps(a).encode() + b"\n"

def _call(args, payload=None, timeout=120):
    """One agent call: returns its raw stdout. payload(stdin) may stream more input after the header."""
    p = subprocess.Popen(_ssh(BOOT), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    import threading
    box = {}
    def reader():
        box["out"] = p.stdout.read(); box["err"] = p.stderr.read()
    th = threading.Thread(target=reader, daemon=True); th.start()
    try:
        p.stdin.write(_agent_header(args))
        if payload: payload(p.stdin)
        p.stdin.close()
    except OSError: pass
    th.join(timeout)
    if th.is_alive():
        p.kill(); th.join(5)
        raise RuntimeError("laptop call %s timed out after %d s" % (args.get("mode"), timeout))
    p.wait()
    if p.returncode != 0 and not box.get("out"):
        raise RuntimeError("laptop call %s failed (ssh %d): %s" % (args.get("mode"), p.returncode,
                                                                  (box.get("err") or b"").decode("utf-8", "replace").strip()[-400:]))
    return box["out"], p.returncode

_avail = None
def enabled():
    """True when the laptop may be used: not switched off (C47_REMOTE=0) and it answers ssh within 3 s."""
    global _avail
    if os.environ.get("C47_REMOTE", "1") == "0": return False
    if _avail is None:
        try:
            r = subprocess.run(_ssh("exit", timeout_connect=3), stdin=subprocess.DEVNULL, capture_output=True, timeout=8)
            _avail = r.returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            _avail = False
    return _avail

_session = (None, 0.0)
def session_runner():
    """True while the laptop's signed-in job runner (tools/laptop_jobs.py) is up: its tests then run in a real desktop
    session and screenshots work. Asked at most once a minute."""
    global _session
    if time.time() - _session[1] > 60:
        try: _session = (json.loads(_call({"mode": "caps"}, timeout=20)[0]).get("session_runner") is not None, time.time())
        except Exception: _session = (False, time.time())
    return _session[0]

def ship_locked():
    """True while a ship holds tools/test-results/ship.lock in the main checkout and this process is not one of its
    tests (C47_SHIP_RUN=1) - the same rule as headless.py's _Slots.acquire: nothing else sends games anywhere then."""
    lock = os.environ.get("C47_SHIP_LOCK", "J:/GameDev/C47/tools/test-results/ship.lock")
    return os.path.exists(lock) and not os.environ.get("C47_SHIP_RUN") and not os.environ.get("C47_IGNORE_SHIP_LOCK")

def local_only(test_rel, alone_ok=False):
    """Why a test must run on this PC (None = the laptop may run it): RUN_ALONE tests, the LOCAL_ONLY list and tests
    that take screenshots (SHOT_MARKS in their source) unless the laptop's signed-in job runner is up.
    alone_ok=True: RUN_ALONE is no reason (the caller sends it holding ALL the laptop's slots, Slots.take_all - the
    laptop is then a second "alone" lane, 2026-12-22 test-throughput)."""
    base = os.path.basename(test_rel)
    if base in LOCAL_ONLY: return LOCAL_ONLY[base]
    try: src = open(os.path.join(HERE, test_rel), encoding="utf-8").read()
    except OSError: return "not a file"
    alone = any(l.startswith(("RUN_ALONE = True", "RUN_ALONE = \"")) for l in src.splitlines())
    if alone and not alone_ok: return "RUN_ALONE"
    # (RUN_ALONE save/load tests were kept off the laptop from 12-23, when 4 of 4 games were gone right after a save or load.
    # 12-24: 23 of 23 runs of those four tests passed there, 12 with the hints.rs crash fix a46100e9 and 11 without, so the
    # rule is lifted; the cause of the 12-23 deaths was never shown. If they come back: C47_CRASHLOG's address first.)
    # Hitman: Contracts data never goes to the laptop (licence; not synced), so tests that port or compare with it
    # only skip there - run_all's NORUN showed 3 of them "passing" on the laptop (2026-12-20)
    if re.search(r"\bCONTRACTS\b|other ioi games|Hitman: Contracts install", src): return "needs Hitman: Contracts data (PC only)"
    # golden pictures (tools/re/golden.py) are blessed per machine: another GPU renders other pixels (2026-12-21)
    # (also "import headless, golden" and through another module: game_over, key_presets went there on 12-24)
    starts = start_modules(test_rel)
    if re.search(r"^\s*import .*\bgolden\b|^\s*from golden import", src, re.M) or "golden" in starts:
        return "golden pictures are blessed on this PC"
    lack = [m for m in LACKS if m in starts or re.search(r"^\s*(?:import|from) %s\b" % m, src, re.M)]
    if lack: return "needs %s (not on the laptop's Python)" % ", ".join(lack)
    if any(m in src for m in SHOT_MARKS) and not (enabled() and session_runner()):
        return "takes screenshots (empty over ssh without the laptop's signed-in job runner)"
    return None

_main = None
def _main_checkout():
    """The main checkout (for a worktree: the folder that holds git's common dir), else this checkout."""
    global _main
    if _main is None:
        _main = C47
        try:
            r = subprocess.run(["git", "-C", C47, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                               capture_output=True, text=True, timeout=20)
            if r.returncode == 0 and r.stdout.strip(): _main = os.path.dirname(os.path.normpath(r.stdout.strip()))
        except (OSError, subprocess.TimeoutExpired): pass
    return _main

def _shared_local(rel):
    """A SHARED file on this PC: beside this checkout, else beside the main checkout (a worktree under
    C47\\.claude\\worktrees has no 'mind palace' beside it - its syncs used to DELETE c47_to_glb.py from C47-slots,
    and test_sprint_modifier then failed in a helper's slot)."""
    for top in (os.path.dirname(C47), os.path.dirname(_main_checkout())):
        p = os.path.join(top, *rel.split("/"))
        if os.path.isfile(p): return p
    return None

def _from_main_local(rel):
    for top in (C47, _main_checkout()):
        p = os.path.join(top, *rel.split("/"))
        if os.path.isfile(p): return p
    return None

def _named_mutex(name):
    return k32.CreateMutexW(None, False, name)

# files a RUNNING test makes inside the synced parts on the laptop (in the TEST install): never deleted by a sync.
# headless.private_level / cached_level copy a level to <chapter>\rrtest_<hex>.zip and start a game on it; a sync of
# the same checkout from another test or session in between deleted that copy before the game opened it, and the game
# then sat on a modal "ERROR: Game Release only supports packed scenes" box on the hidden desktop ("no first frame",
# test_hunt_ai / test_garrote_camera with 4 laptop tests at once, 2026-12-21). own_profile's rr<hex>.sav likewise.
# Leftovers are swept by headless.private_level after 12 h and removed by the tests themselves.
MADE_BY_TESTS = ("rrtest_*.zip", "rr????.sav")
def made_by_tests(rel):
    import fnmatch
    return any(fnmatch.fnmatch(rel.rsplit("/", 1)[-1].lower(), p) for p in MADE_BY_TESTS)

def sync(verbose=True):
    """Make this checkout's laptop folder match it (synced parts only). One sync at a time per checkout.
    Returns a short status line; raises RuntimeError when the laptop could not be brought up to date."""
    lock = _named_mutex("Local\\C47LaptopSync_" + NAME)
    k32.WaitForSingleObject(lock, 600000)
    try:
        t0 = time.time()
        skip = sorted(SKIP_DIRS)
        mine = remote_agent.walk(C47, SYNC_PARTS, set(skip)); src = {}
        keep = set()                        # shared files this PC can't find: left alone there, never deleted
        for rel in SHARED:
            p = _shared_local(rel); k = remote_agent.SHARED + rel
            if p:
                st = os.stat(p); mine[k] = [st.st_size, int(st.st_mtime)]; src[k] = p
            else: keep.add(k)
        for rel in FROM_MAIN:
            p = _from_main_local(rel)
            if p:
                st = os.stat(p); mine[rel] = [st.st_size, int(st.st_mtime)]; src[rel] = p
        raw, _ = _call({"mode": "manifest", "base": BASE, "parts": SYNC_PARTS + FROM_MAIN, "skip": skip,
                        "shared": SHARED}, timeout=600)
        r = json.loads(raw)
        if r.get("paused"): raise Paused("laptop paused by its owner (lid closing): this PC only")
        theirs = r["files"]
        send = sorted(k for k, v in mine.items() if theirs.get(k) != v)
        delete = sorted(k for k in theirs if k not in mine and k not in keep and not made_by_tests(k))
        nbytes = sum(mine[k][0] for k in send)
        if send or delete:
            def payload(w):
                with tarfile.open(fileobj=w, mode="w|") as tf:
                    for k in send: tf.add(src.get(k) or os.path.join(C47, k), k, recursive=False)
            raw, _ = _call({"mode": "extract", "delete": delete}, payload, timeout=900)
            res = json.loads(raw)
            if res["errors"]:
                raise RuntimeError("laptop sync: %d file(s) not written, e.g. %s" % (len(res["errors"]), res["errors"][0]))
        msg = "laptop sync %s: %d file(s) sent (%.1f MB), %d deleted%s in %.1f s" % (
            NAME, len(send), nbytes / 1e6, len(delete), ", folder seeded from the bundle" if r.get("seeded") else "", time.time() - t0)
        if verbose: print(msg, flush=True)
        return msg
    finally:
        k32.ReleaseMutex(lock)

def remote_env():
    e = {k: v for k, v in os.environ.items() if k.startswith(ENV_PREFIXES) and k not in ENV_SKIP}
    # NO crash catcher on the laptop (C47_REMOTE_CRASHLOG=1 to force it): with headless.py's debugger thread
    # (watch.catch_crash) attached, laptop games sometimes never open their window - a lockstep game then waits for
    # frame 1 until the test times out. Found 2026-12-01 with tools/scratch/laptop_diag_lock.py: a normal game then a
    # lockstep game in one process, C47_CRASHLOG=1 -> the 2nd stalled (45 s "granting a frame", no window);
    # C47_CRASHLOG=0 -> both started in 5 s. Every "stall since ~22:00" run had it on. A laptop failure is re-run on
    # this PC, with the crash catcher, so crash reports aren't lost.
    e["C47_CRASHLOG"] = "1" if os.environ.get("C47_REMOTE_CRASHLOG") == "1" else "0"
    e["C47_AUTO_LAPTOP"] = "0"           # a test already on the laptop never tries to hand itself on (headless.py)
    return e

class Paused(RuntimeError):
    """The owner pressed "Pause, I'm closing the laptop" in the laptop window: no new syncs or tests go there."""

class Busy(RuntimeError):
    """The laptop's own game slots are all taken by something remote.py didn't send (e.g. a run_all started there):
    nothing ran; try this PC."""

class Skip(RuntimeError):
    """This test failed or hung on the laptop within the last C47_REMOTE_BAD_FOR seconds (6 h; status.json "bad"):
    nothing ran; it belongs on this PC for now. A pass on the laptop clears it."""

def test_budget(test_rel):
    """A test's own laptop time limit: one line `REMOTE_TIMEOUT = 600` in its source (a long test that passes here in
    ~200 s needs more than REMOTE_TIMEOUT on the slower laptop: test_hunt_move / test_jungle_chase hit 270 s there in
    the 2026-12-21 nightly). None = REMOTE_TIMEOUT."""
    try:
        for l in open(os.path.join(HERE, test_rel), encoding="utf-8"):
            if l.startswith("REMOTE_TIMEOUT = "): return int(l.split("=", 1)[1].split("#")[0].strip())
    except (OSError, ValueError): pass
    return None

def time_limit(test_rel, timeout, expect=None):
    """Seconds of its own a laptop test may take: REMOTE_TIMEOUT, or its own REMOTE_TIMEOUT line, or 2.5x what it takes on
    this PC (`expect`; the laptop needs up to 1.9x) when that is more; never more than `timeout`. 2026-12-24: four tests of
    185-430 s here were cut at 270 s there, then run again on this PC alone (32 min)."""
    return max(60, min(timeout, max(test_budget(test_rel) or REMOTE_TIMEOUT, 2.5 * (expect or 0))) - 30)

def run_test(argv, timeout=900, slot="?", alone=False, expect=None):
    """Run one test (argv relative to tools/, e.g. ["tests/test_lockstep.py"]) in this checkout's laptop folder.
    Returns (exit code, output text). Its new files under tools/test-results are copied back here. `slot` (the
    Slots index) is what the laptop window shows it under. Raises Paused when the laptop is paused, Busy when its
    game slots are held by something else (nothing ran in both cases). The test gets at most REMOTE_TIMEOUT there (or its own, test_budget).
    alone=True: a RUN_ALONE test; the caller holds ALL laptop slots (Slots.take_all) and the laptop starts it only
    when all its own headless slots are free (else Busy).
    The limit is the test's OWN time there: time its games queue for a laptop slot is left out (remote_agent.run_own),
    up to C47_TEST_CAP (3 h) in all."""
    t = time_limit(argv[0], timeout, expect)
    cap = max(t, float(os.environ.get("C47_TEST_CAP", "10800")) - 30)
    argv = [a.replace("/", "\\") for a in argv]
    env = remote_env(); env.setdefault("C47_SLOT_WAIT", "60")    # never sit 600 s on a laptop slot
    raw, ssh_rc = _call({"mode": "run", "argv": argv, "env": env, "timeout": t, "cap": cap, "need": N if alone else 1,
                         "slot": slot, "checkout": NAME, "session": SESSION}, timeout=cap + 90)
    if raw.startswith(b"C47AGENT-PAUSED"): raise Paused("laptop paused by its owner (lid closing)")
    if raw.startswith(b"C47AGENT-BUSY"): raise Busy("laptop game slots held by another run there")
    if raw.startswith(b"C47AGENT-SKIP"): raise Skip("failed on the laptop lately: runs on this PC")
    nl = raw.find(b"\n")
    if not raw.startswith(b"C47AGENT ") or nl < 0:
        return 125, "laptop run gave no result (ssh exit %d): %s" % (ssh_rc, raw[:400].decode("utf-8", "replace"))
    rc, n = (int(x) for x in raw[9:nl].split())
    text = raw[nl + 1:nl + 1 + n].decode("utf-8", "replace")
    try:
        with tarfile.open(fileobj=io.BytesIO(raw[nl + 1 + n:]), mode="r:") as tf:
            for m in tf:
                if not m.isfile(): continue
                t = remote_agent._inside(HERE, m.name)
                os.makedirs(os.path.dirname(t), exist_ok=True)
                with open(t, "wb") as f: f.write(tf.extractfile(m).read())
                os.utime(t, (m.mtime, m.mtime))
    except (tarfile.TarError, OSError, ValueError) as e:
        text += "\n(laptop results not copied back: %s)" % e
    return rc, text.replace("\r\n", "\n")

class Slots:
    """The laptop's game slots as named mutexes on THIS PC (shared by every session and worktree here). A mutex
    belongs to the thread that took it: take and give back on the same thread. A dead holder's slot frees itself.
    A RUN_ALONE test takes ALL of them (take_all / try_take_all); the gate mutex Local\\C47LaptopGate, held while it
    collects them, keeps single-slot takers off meanwhile so it is not starved (as headless.py's slot gate)."""
    _h = None; _gate = None
    @classmethod
    def _init(cls):
        if cls._h is None:
            cls._h = [_named_mutex("Local\\C47LaptopSlot%d" % i) for i in range(N)]
            cls._gate = _named_mutex("Local\\C47LaptopGate")
    @classmethod
    def _gate_free(cls):
        if k32.WaitForSingleObject(cls._gate, 0) in (0, 0x80): k32.ReleaseMutex(cls._gate); return True
        return False
    @classmethod
    def try_take(cls):
        """Index of a slot now held by this thread, or None when all are busy (or an exclusive taker is collecting)."""
        cls._init()
        if not cls._gate_free(): return None
        for i, h in enumerate(cls._h):
            if k32.WaitForSingleObject(h, 0) in (0, 0x80): return i
        return None
    @classmethod
    def give(cls, i):
        if i is not None: k32.ReleaseMutex(cls._h[i])
    @classmethod
    def give_all(cls, got):
        for i in got or []: k32.ReleaseMutex(cls._h[i])
    @classmethod
    def try_take_all(cls):
        """All N slots held by this thread if they are ALL free right now (and no exclusive taker is collecting),
        else None (nothing held)."""
        cls._init()
        if not cls._gate_free(): return None
        got = []
        for i, h in enumerate(cls._h):
            if k32.WaitForSingleObject(h, 0) in (0, 0x80): got.append(i)
            else: cls.give_all(got); return None
        return got
    @classmethod
    def take_all(cls, stop=lambda: False):
        """All N slots for one exclusive test, held by this thread: waits at the gate, then collects slots as they
        come free. Returns their indices, or None as soon as stop() is true (nothing held then)."""
        cls._init(); got = []
        while k32.WaitForSingleObject(cls._gate, 500) not in (0, 0x80):
            if stop(): return None
        try:
            while len(got) < N:
                for i, h in enumerate(cls._h):
                    if i not in got and k32.WaitForSingleObject(h, 0) in (0, 0x80): got.append(i)
                if len(got) < N:
                    if stop(): cls.give_all(got); return None
                    time.sleep(0.2)
        finally: k32.ReleaseMutex(cls._gate)
        return got

def local_free_slots():
    """How many of this PC's headless game slots (headless.py _Slots, Local\\C47HeadlessPlace%d) are free right now
    (a quick take-and-give-back of each)."""
    n = int(os.environ.get("C47_SLOTS", "4")); free = 0
    for i in range(n):
        h = _named_mutex("Local\\C47HeadlessPlace%d" % i)
        if k32.WaitForSingleObject(h, 0) in (0, 0x80): free += 1; k32.ReleaseMutex(h)
        k32.CloseHandle(h)
    return free

def main():
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    try:
        if a[0] == "sync": sync(); return
        if a[0] == "run" and len(a) > 1:
            sync()
            alone = local_only(a[1]) == "RUN_ALONE"            # all the laptop's slots, like headless.py does here
            if alone: got = Slots.take_all(); i = got[0]
            else:
                i = None
                while i is None:
                    i = Slots.try_take()
                    if i is None: time.sleep(0.5)
                got = [i]
            try: rc, text = run_test(a[1:], slot=i, alone=alone)
            finally: Slots.give_all(got)
            print(text); sys.exit(rc)
    except (Paused, Busy, Skip) as e: sys.exit(str(e))
    if a[0] == "forget":                    # clear the "failed on the laptop lately" marks (after fixing the cause)
        raw, _ = _call({"mode": "forget", "tests": a[1:]}); print(raw.decode()); return
    if a[0] == "list":
        raw, _ = _call({"mode": "list", "root": SLOTS_DIR})
        for n, t in sorted(json.loads(raw).items()): print("%-30s %s" % (n, time.strftime("%Y-%m-%d %H:%M", time.localtime(t))))
    elif a[0] == "caps":
        print(_call({"mode": "caps"})[0].decode())
    elif a[0] == "runner-install":         # after a sync: the Startup .vbs that starts laptop_jobs.py at sign-in
        src = open(os.path.join(HERE, "laptop_jobs.py"), encoding="utf-8").read()     # no sync needed (works paused)
        print(_call({"mode": "runner-install", "source": src})[0].decode())
    elif a[0] == "drop" and len(a) == 2:
        _call({"mode": "drop", "root": SLOTS_DIR + "\\" + a[1]}); print("dropped", a[1])
    else: sys.exit(__doc__)

if __name__ == "__main__":
    main()
