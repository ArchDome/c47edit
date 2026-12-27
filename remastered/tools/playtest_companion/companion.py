"""Playtest companion: a window that sits next to the game during a playtest.

Right side: a live event log built by reading (never writing) the newest playtest's Feedback folder
(session_*.jsonl, F12 snapshots, crash_/startup_/load_diff_ files, focus_log.txt) plus a read-only look at
which hitman.exe processes are running from that playtest folder (crash = it vanished without a normal quit).
Left side: voice notes. A local Whisper model (faster-whisper) turns the microphone into text; "hey, new issue"
starts a numbered issue and "issue closed" ends it. The text box stays editable, and its contents are saved
continuously to Feedback/voice_notes_<date>.md - the only file this tool ever writes.

It never touches the game: no injection, no window moves, no mouse, no closing processes.
Run it with the launcher (Playtest Companion.bat); see README.md.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import datetime as dt
import json
import os
import queue
import re
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from exitkind import exit_kind  # noqa: E402

HERE = Path(__file__).resolve().parent
ENV_DIR = Path(os.environ.get("PLAYTEST_COMPANION_ENV", r"J:\Tools\playtest_companion_env"))
# Keep every cache and temp file of the speech libraries on J: (nothing on C:).
for var, sub in (("HF_HOME", "hf"), ("TMP", "tmp"), ("TEMP", "tmp")):
    os.environ[var] = str(ENV_DIR / sub)
    (ENV_DIR / sub).mkdir(parents=True, exist_ok=True)
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("HF_HUB_OFFLINE", "0")


def find_playtests_root(arg):
    if arg:
        return Path(arg)
    # tools/playtest_companion -> repo root; worktrees have no playtests/, so fall back to the main checkout.
    for cand in (HERE.parents[1] / "playtests", Path(r"J:\GameDev\C47\playtests")):
        if cand.is_dir():
            return cand
    return Path(r"J:\GameDev\C47\playtests")


def newest_playtest(root):
    best = None
    try:
        for p in root.iterdir():
            m = re.match(r"(\d{3})\s", p.name)
            if p.is_dir() and m and (best is None or int(m.group(1)) > best[0]):
                best = (int(m.group(1)), p)
    except OSError:
        return None
    return best[1] if best else None


# ---------------------------------------------------------------- events
class Event:
    __slots__ = ("when", "kind", "text", "path", "key", "live")

    def __init__(self, when, kind, text, path=None, key=None, live=False):
        self.when, self.kind, self.text, self.path, self.key, self.live = when, kind, text, path, key, live


def merge_event(evs, ev):
    """Adds ev to the list unless it repeats one already there (the jsonl line and the file for the same
    snapshot / crash). Returns (index, is_new)."""
    for i, old in enumerate(evs):
        same = (ev.key and old.key == ev.key) or (
            ev.kind == old.kind == "crash" and abs((ev.when - old.when).total_seconds()) <= 5)
        if same:
            if ev.path and not old.path:
                old.path = ev.path
            if "uptime" in ev.text and "uptime" not in old.text:
                old.text = ev.text
            return i, False
    evs.append(ev)
    return len(evs) - 1, True


def hhmmss_on(day, s):
    """'193909' or '19:39:09' on the given date -> datetime."""
    s = s.replace(":", "")[:6]
    try:
        return dt.datetime.combine(day, dt.time(int(s[0:2]), int(s[2:4]), int(s[4:6])))
    except ValueError:
        return None


def file_when(p, hhmmss):
    """The time in a file name ('193909') on the file's day; a name that is no time (Antigravity 12-25: hhmmss_on gave
    None and the event broke) -> the file's own modified time."""
    t = hhmmss_on(file_day(p), hhmmss)
    if t is None:
        try:
            t = dt.datetime.fromtimestamp(p.stat().st_mtime)
        except OSError:
            t = dt.datetime.now()
    return t


def file_day(p):
    try:
        return dt.date.fromtimestamp(p.stat().st_mtime)
    except OSError:
        return dt.date.today()


# ---------------------------------------------------------------- read-only process look (ctypes)
class _PE32(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD),
                ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wt.DWORD),
                ("szExeFile", wt.WCHAR * 260)]


_k32 = ctypes.WinDLL("kernel32", use_last_error=True) if sys.platform == "win32" else None
if _k32:
    _k32.CreateToolhelp32Snapshot.restype = wt.HANDLE
    _k32.OpenProcess.restype = wt.HANDLE


def hitman_processes(folder):
    """{pid: start datetime} of hitman.exe processes whose exe lives in `folder`. Query-only access."""
    out = {}
    if not _k32:
        return out
    snap = _k32.CreateToolhelp32Snapshot(2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return out
    try:
        pe = _PE32()
        pe.dwSize = ctypes.sizeof(pe)
        ok = _k32.Process32FirstW(snap, ctypes.byref(pe))
        want = str(folder).lower().rstrip("\\")
        while ok:
            if pe.szExeFile.lower() == "hitman.exe":
                h = _k32.OpenProcess(0x1000, False, pe.th32ProcessID)  # PROCESS_QUERY_LIMITED_INFORMATION
                if h:
                    try:
                        buf = ctypes.create_unicode_buffer(1024)
                        n = wt.DWORD(1024)
                        if _k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
                            if os.path.dirname(buf.value).lower().rstrip("\\") == want:
                                ft = [wt.FILETIME() for _ in range(4)]
                                start = None
                                if _k32.GetProcessTimes(h, *[ctypes.byref(f) for f in ft]):
                                    ticks = (ft[0].dwHighDateTime << 32) | ft[0].dwLowDateTime
                                    start = dt.datetime.fromtimestamp((ticks - 116444736000000000) / 1e7)
                                out[pe.th32ProcessID] = start or dt.datetime.now()
                    finally:
                        _k32.CloseHandle(h)
            ok = _k32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        _k32.CloseHandle(snap)
    return out


def fmt_dur(seconds):
    seconds = int(max(0, seconds))
    return "%02d:%02d:%02d" % (seconds // 3600, seconds // 60 % 60, seconds % 60)


# ---------------------------------------------------------------- Feedback folder watcher
class FeedbackWatcher(threading.Thread):
    """Polls the Feedback folder once a second and pushes Event objects to `out`."""

    def __init__(self, root, out, fixed_playtest=None):
        super().__init__(daemon=True)
        self.root, self.out, self.fixed = root, out, fixed_playtest
        self.playtest = None
        self.level = ""
        self.last_close = None  # last WM_CLOSE/WM_DESTROY seen in focus_log.txt
        self._reset()

    def _reset(self):
        self.seen_files = set()
        self.offsets = {}  # text file -> (offset, leftover)
        self.procs = {}
        self.first = True

    @property
    def feedback(self):
        return self.playtest / "Feedback" if self.playtest else None

    def emit(self, ev):
        ev.live = not self.first
        self.out.put(("event", ev))

    def run(self):
        last_pick = 0
        while True:
            try:
                if time.time() - last_pick > 10 or self.playtest is None:
                    last_pick = time.time()
                    pt = self.fixed or newest_playtest(self.root)
                    if pt and pt != self.playtest:
                        self.playtest = pt
                        self._reset()
                        self.out.put(("playtest", pt))
                if self.feedback and self.feedback.is_dir():
                    self.scan()
                    self.watch_processes()
                    if self.first:
                        self.first = False
                        self.out.put(("history_done", None))
            except Exception as e:  # keep watching whatever happens
                self.out.put(("status", "watcher error: %s" % e))
            time.sleep(1.0)

    def tail_lines(self, p):
        off, rest = self.offsets.get(p, (0, b""))
        try:
            size = p.stat().st_size
            if size < off:
                off, rest = 0, b""
            if size == off:
                return []
            with open(p, "rb") as f:
                f.seek(off)
                data = f.read()
        except OSError:
            return []
        data = rest + data
        lines = data.split(b"\n")
        self.offsets[p] = (off + len(data) - len(rest), lines[-1])
        return [l.decode("utf-8", "replace").rstrip("\r") for l in lines[:-1]]

    def scan(self):
        fb = self.feedback
        try:
            names = sorted(os.listdir(fb))
        except OSError:
            return
        for name in names:
            p = fb / name
            if name.startswith("session_") and name.endswith(".jsonl"):
                m = re.match(r"session_(\d{4})-(\d\d)-(\d\d)", name)
                day = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else file_day(p)
                for line in self.tail_lines(p):
                    self.session_line(day, line)
                continue
            if name == "focus_log.txt":
                for line in self.tail_lines(p):
                    if " WM_CLOSE " in line or " WM_DESTROY " in line:
                        t = hhmmss_on(file_day(p), line[:8])
                        if t:
                            self.last_close = t
                            self.emit(Event(t, "quit", "Game closed (normal quit)", key="quit:" + line[:8]))
                continue
            if name in self.seen_files:
                continue
            m = re.match(r"(\d{3})_(.+)_(\d{6})\.png$", name)
            if m:
                self.seen_files.add(name)
                when = file_when(p, m.group(3))
                self.emit(Event(when, "snapshot", "Screenshot %s taken (%s)" % (m.group(1), m.group(2)), p,
                                key="snap:" + name[:-4]))
                continue
            m = re.match(r"(crash|startup|load_diff)_(\d{6})\.txt$", name)
            if m:
                self.seen_files.add(name)
                when = file_when(p, m.group(2))
                kind = m.group(1)
                if kind == "startup":
                    self.emit(Event(when, "launch", "Game launched", p, key="start:" + m.group(2)))
                elif kind == "load_diff":
                    # written 8 s after a save load (see the file's first line)
                    detail = ""
                    try:
                        lines = p.read_text("utf-8", "replace").splitlines()
                        diffs = [l for l in lines[1:] if l.strip() and not l.startswith("differences")]
                        if diffs:
                            detail = " - " + diffs[0][:80]
                    except OSError:
                        pass
                    self.emit(Event(when - dt.timedelta(seconds=8), "load", "Game loaded (save load)" + detail, p,
                                    key="load:" + m.group(2)))
                else:
                    self.crash_file(p, when)

    def crash_file(self, p, when):
        text = "Game crashed"
        try:
            head = p.read_text("utf-8", "replace").splitlines()[:2]
            m = re.search(r"exception (\S+) at (\S+)", head[0]) if head else None
            if m:
                text += " (%s at %s)" % (m.group(1), m.group(2))
        except OSError:
            pass
        self.emit(Event(when, "crash", text, p, key=None))

    def session_line(self, day, line):
        try:
            j = json.loads(line)
        except ValueError:
            return
        e, d = j.get("e"), str(j.get("d", ""))
        when = hhmmss_on(day, j.get("t", "")) if j.get("t") else None
        if not when:
            return
        if j.get("lvl"):
            self.level = j["lvl"]
        if e == "level":
            self.level = d or self.level
            self.emit(Event(when, "level", "Level %s loaded" % d))
        elif e == "death":
            m = re.search(r"health (-?\d+) \(was (-?\d+)\)", d)
            extra = " (health %s, was %s)" % (m.group(1), m.group(2)) if m else ""
            self.emit(Event(when, "death", "Player died" + extra))
        elif e == "snapshot":
            png = self.feedback / (d + ".png")
            self.emit(Event(when, "snapshot", "Screenshot %s taken (%s)" % (d[:3], j.get("lvl", "")),
                            png if png.exists() else None, key="snap:" + d))
        elif e == "exit":
            self.emit(Event(when, "quit", "Game closed (normal quit, game uptime %s)" % j.get("up", "?"), key="quit:" + j["t"]))
        elif e == "crash":
            self.emit(Event(when, "crash", "Game crashed (game uptime was %s) - %s" % (j.get("up", "?"), d)))

    def watch_processes(self):
        now = hitman_processes(self.playtest)
        for pid, start in now.items():
            if pid not in self.procs and not self.first:
                self.emit(Event(dt.datetime.now(), "launch", "Game launched (hitman.exe pid %d)" % pid,
                                key="proc:%d" % pid))
        gone = {pid: start for pid, start in self.procs.items() if pid not in now}
        self.procs = now
        for pid, start in gone.items():
            threading.Thread(target=self._judge_exit, args=(pid, dt.datetime.now(), start), daemon=True).start()

    def _judge_exit(self, pid, gone_at, started):
        time.sleep(5)  # let crash_*.txt / focus_log.txt land first
        up = " (game uptime was %s)" % fmt_dur((gone_at - started).total_seconds()) if started else ""
        if self.last_close and abs((gone_at - self.last_close).total_seconds()) < 30:
            return  # normal quit, already in the log from focus_log.txt
        kind = exit_kind(self.feedback, gone_at)
        if kind == "clean":
            return  # the plugin's exit marker (session_line shows it as a quit row)
        if kind == "crash":
            return  # the crash file / crash event covers it
        self.emit(Event(gone_at, "crash", "Game crashed - hitman.exe vanished without a normal quit" + up))


# ---------------------------------------------------------------- speech
FILLERS = re.compile(r"(?i),?\s*(?<![\w'])(?:u+m+|u+h+m*|e+r+m+|e+r+|h+m+|a+h+|mm+)(?![\w'])[,.]?")
NEW_ISSUE = re.compile(r"(?i)\b(?:hey|hi|okay|ok|a)?[\s,.!]*new\s+issue\b[\s,.!:]*")
CLOSE_ISSUE = re.compile(r"(?i)\b(?:issue\s+(?:closed|close|done|over)|close\s+(?:the\s+)?issue|end\s+issue)\b[\s,.!]*")
HALLUCINATIONS = {"thank you.", "thanks for watching!", "thank you for watching.", "you", "bye.", ".", "thanks."}


def tidy(text):
    """Light Wispr-Flow style clean-up: drop um/uh fillers and stutters, keep everything else."""
    t = FILLERS.sub("", text)
    t = re.sub(r"(?i)\b(\w+)(\s+\1\b)+", r"\1", t)  # "the the" -> "the"
    t = re.sub(r"\s+([,.!?])", r"\1", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,")
    if t and t[0].islower():
        t = t[0].upper() + t[1:]
    return t


def split_commands(text):
    """'blah hey new issue foo issue closed' -> [('text','blah'),('new',''),('text','foo'),('close','')]"""
    out, pos = [], 0
    pat = re.compile("(?P<new>%s)|(?P<close>%s)" % (NEW_ISSUE.pattern[4:], CLOSE_ISSUE.pattern[4:]), re.I)
    for m in pat.finditer(text):
        if m.start() > pos:
            out.append(("text", text[pos:m.start()]))
        out.append(("new" if m.group("new") else "close", ""))
        pos = m.end()
    if pos < len(text):
        out.append(("text", text[pos:]))
    return [(k, v) for k, v in out if k != "text" or v.strip(" ,.!?")]


class Listener:
    """Microphone (or WAV) -> energy-gated utterances -> faster-whisper -> ("speech", when, text) on `out`."""
    RATE = 16000

    def __init__(self, out, model_name, device, wav=None):
        self.out, self.model_name, self.device, self.wav = out, model_name, device, wav
        self.blocks = queue.Queue()
        self.segments = queue.Queue()
        self.listening = False
        self.model = None
        self.stream = None
        self.level = 0.0

    def start(self):
        threading.Thread(target=self._load_and_transcribe, daemon=True).start()
        threading.Thread(target=self._segmenter, daemon=True).start()

    def _status(self, s):
        self.out.put(("status", s))

    def _load_and_transcribe(self):
        self._status("Loading speech model %s..." % self.model_name)
        try:
            from faster_whisper import WhisperModel
            models = ENV_DIR / "models"
            kw = dict(download_root=str(models))
            if self.device == "cpu":
                self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8", cpu_threads=4, **kw)
            else:
                self.model = WhisperModel(self.model_name, device=self.device, compute_type="default", **kw)
        except Exception as e:
            self._status("Speech model failed to load: %s" % e)
            return
        self._status("Speech model ready.")
        self.out.put(("model_ready", None))
        if self.wav:
            threading.Thread(target=self._feed_wav, daemon=True).start()
        while True:
            when, audio = self.segments.get()
            try:
                segs, _ = self.model.transcribe(audio, language="en", beam_size=5, vad_filter=True,
                                                condition_on_previous_text=False)
                text = " ".join(s.text.strip() for s in segs if s.no_speech_prob < 0.7).strip()
            except Exception as e:
                self._status("Transcription error: %s" % e)
                continue
            if text and text.lower() not in HALLUCINATIONS:
                self.out.put(("speech", when, text))

    def _feed_wav(self):
        import wave
        import numpy as np
        with wave.open(str(self.wav)) as w:
            rate, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
            raw = w.readframes(w.getnframes())
        a = np.frombuffer(raw, dtype={1: np.uint8, 2: np.int16, 4: np.int32}[width]).astype(np.float32)
        a = (a - 128) / 128 if width == 1 else a / float(2 ** (8 * width - 1))
        a = a.reshape(-1, ch).mean(axis=1)
        if rate != self.RATE:
            idx = np.arange(0, len(a), rate / self.RATE)
            a = np.interp(idx, np.arange(len(a)), a).astype(np.float32)
        self.listening = True
        step = self.RATE // 10
        for i in range(0, len(a), step):
            self.blocks.put(a[i:i + step])
        self.blocks.put(np.zeros(self.RATE * 2, dtype=np.float32))  # trailing silence flushes the last utterance
        self.out.put(("wav_done", None))

    def toggle(self):
        if self.wav:
            return False
        if self.listening:
            self.listening = False
            if self.stream:
                self.stream.stop()
                self.stream.close()
                self.stream = None
            return False
        import sounddevice as sd

        def cb(indata, frames, t, status):
            self.blocks.put(indata[:, 0].copy())

        self.stream = sd.InputStream(samplerate=self.RATE, channels=1, dtype="float32", blocksize=1600,
                                     callback=cb)
        self.stream.start()
        self.listening = True
        return True

    def _segmenter(self):
        import numpy as np
        cur, silence, started, floor = [], 0.0, None, 0.004
        while True:
            b = self.blocks.get()
            if not self.listening and not self.wav:
                cur, started = [], None
                continue
            rms = float(np.sqrt(np.mean(b * b))) if len(b) else 0.0
            self.level = rms
            sec = len(b) / self.RATE
            loud = rms > max(0.012, floor * 3)
            if not loud and started is None:
                floor = floor * 0.95 + rms * 0.05  # follow the room's noise level
            if loud:
                if started is None:
                    started = dt.datetime.now()
                    cur = cur[-3:]  # keep 0.3 s of lead-in
                silence = 0.0
            elif started is not None:
                silence += sec
            cur.append(b)
            if started is None:
                cur = cur[-3:]
                continue
            length = sum(len(x) for x in cur) / self.RATE
            if silence > 0.9 or length > 25:
                self.segments.put((started, np.concatenate(cur)))
                cur, silence, started = [], 0.0, None


# ---------------------------------------------------------------- notes document
class Notes:
    """Turns recognised speech into markdown and keeps Feedback/voice_notes_<date>.md in step with the editor."""

    def __init__(self):
        self.issue_open = None  # issue number
        self.next_issue = 1

    def scan_issue_numbers(self, text):
        nums = [int(n) for n in re.findall(r"^## Issue (\d+)", text, re.M)]
        self.next_issue = max(nums, default=0) + 1
        opened = re.findall(r"^## Issue (\d+)|^_Issue (\d+) closed", text, re.M)
        last = opened[-1] if opened else None
        self.issue_open = int(last[0]) if last and last[0] else None

    def render(self, when, text, level):
        """Returns markdown to append for one utterance."""
        out = []
        stamp = when.strftime("%H:%M:%S")
        for kind, chunk in split_commands(text):
            if kind == "new":
                if self.issue_open:
                    out.append("_Issue %d closed %s_\n" % (self.issue_open, stamp))
                n = self.next_issue
                self.next_issue += 1
                self.issue_open = n
                out.append("\n## Issue %d - %s%s\n" % (n, stamp, (" (level %s)" % level) if level else ""))
            elif kind == "close":
                if self.issue_open:
                    out.append("_Issue %d closed %s_\n\n" % (self.issue_open, stamp))
                    self.issue_open = None
            else:
                t = tidy(chunk)
                if t:
                    out.append("- %s %s\n" % (stamp, t))
        return "".join(out)


# ---------------------------------------------------------------- window
KIND_ICON = {"launch": "\u25b6", "level": "\u2691", "snapshot": "\U0001f4f7", "death": "\u2620",
             "load": "\u21bb", "crash": "\u26a0", "quit": "\u25a0"}


def run_gui(args):
    import tkinter as tk
    from tkinter import ttk

    q = queue.Queue()
    root_dir = find_playtests_root(args.playtests)
    fixed = Path(args.playtest) if args.playtest else None
    watcher = FeedbackWatcher(root_dir, q, fixed)
    listener = Listener(q, args.model, args.device, Path(args.wav) if args.wav else None)
    notes = Notes()
    state = {"notes_path": None, "saved_text": None, "dirty_at": None, "events": [], "thumbs": []}

    win = tk.Tk()
    win.title("C47 Playtest Companion")
    win.geometry("1280x760")
    try:
        win.tk.call("tk", "scaling", win.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    style = ttk.Style(win)
    style.configure("Treeview", rowheight=24)

    paned = ttk.PanedWindow(win, orient="horizontal")
    paned.pack(fill="both", expand=True)

    # ---- left: notes
    left = ttk.Frame(paned, padding=6)
    paned.add(left, weight=3)
    top = ttk.Frame(left)
    top.pack(fill="x")
    mic_btn = ttk.Button(top, text="\U0001f3a4 Start listening", state="disabled")
    mic_btn.pack(side="left")
    ttk.Button(top, text="New issue", command=lambda: speech_in(dt.datetime.now(), "new issue")).pack(side="left", padx=4)
    ttk.Button(top, text="Close issue", command=lambda: speech_in(dt.datetime.now(), "issue closed")).pack(side="left")
    send_btn = ttk.Button(top, text="Send to Claude")
    send_btn.pack(side="left", padx=4)
    mark_var = tk.BooleanVar(value=True)
    ttk.Checkbutton(top, text="Mark crashes/screenshots in notes", variable=mark_var).pack(side="left", padx=8)
    level_bar = ttk.Progressbar(top, length=90, maximum=0.1)
    level_bar.pack(side="right")
    issue_lbl = ttk.Label(left, text="No issue open - say \"hey, new issue\" or press Ctrl+N", foreground="#555")
    issue_lbl.pack(fill="x", pady=(6, 2))
    txt = tk.Text(left, wrap="word", undo=True, font=("Segoe UI", 11), padx=8, pady=6)
    sb = ttk.Scrollbar(left, command=txt.yview)
    txt.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    txt.pack(fill="both", expand=True)

    # ---- right: events + thumbnails
    right = ttk.Frame(paned, padding=6)
    paned.add(right, weight=2)
    hdr = ttk.Frame(right)
    hdr.pack(fill="x")
    pt_lbl = ttk.Label(hdr, text="Looking for the newest playtest...", font=("Segoe UI", 10, "bold"))
    pt_lbl.pack(side="left")
    ttk.Button(hdr, text="Open Feedback folder",
               command=lambda: watcher.feedback and os.startfile(watcher.feedback)).pack(side="right")
    tree = ttk.Treeview(right, columns=("time", "event"), show="headings", height=18)
    tree.heading("time", text="Time")
    tree.heading("event", text="Event")
    tree.column("time", width=80, stretch=False, anchor="center")
    tree.column("event", width=420)
    for kind, colour in (("crash", "#ffd6d6"), ("death", "#f3e3ff"), ("snapshot", "#e4f1ff"),
                         ("level", "#eaffea"), ("launch", "#fff6d6"), ("load", "#f0f0f0")):
        tree.tag_configure(kind, background=colour)
    tsb = ttk.Scrollbar(right, command=tree.yview)
    tree.configure(yscrollcommand=tsb.set)
    thumbs = ttk.Frame(right)
    thumbs.pack(side="bottom", fill="x", pady=(6, 0))
    tsb.pack(side="right", fill="y")
    tree.pack(fill="both", expand=True)
    status = ttk.Label(win, text="", anchor="w", relief="sunken")
    status.pack(fill="x", side="bottom")

    def open_row(_e=None):
        sel = tree.selection()
        if sel:
            ev = state["events"][int(sel[0])] if sel[0].isdigit() else None
            if ev and ev.path and Path(ev.path).exists():
                os.startfile(ev.path)
    tree.bind("<Double-1>", open_row)

    # ---- notes file
    def set_notes_path(feedback):
        path = feedback / ("voice_notes_%s.md" % dt.date.today().isoformat())
        state["notes_path"] = path
        txt.delete("1.0", "end")
        if path.exists():
            txt.insert("1.0", path.read_text("utf-8"))
        else:
            txt.insert("1.0", "# Voice notes - %s - %s\n\n" % (feedback.parent.name, dt.date.today().isoformat()))
        state["saved_text"] = txt.get("1.0", "end-1c")
        notes.scan_issue_numbers(state["saved_text"])
        txt.edit_reset()
        update_issue_label()

    def save_now():
        p, cur = state["notes_path"], txt.get("1.0", "end-1c")
        if p and cur != state["saved_text"]:
            p.parent.mkdir(parents=True, exist_ok=True)   # Feedback/ appears with the first game start (Antigravity 12-25)
            tmp = p.with_name(p.name + ".tmp")
            tmp.write_text(cur, "utf-8")
            os.replace(tmp, p)
            state["saved_text"] = cur
            status.configure(text="Notes saved %s -> %s" % (time.strftime("%H:%M:%S"), p.name))

    def on_modified(_e=None):
        if txt.edit_modified():
            state["dirty_at"] = time.time()
            txt.edit_modified(False)
    txt.bind("<<Modified>>", on_modified)

    def append_notes(md):
        if not md:
            return
        at_bottom = txt.yview()[1] > 0.98
        if not txt.get("end-2c", "end-1c") in ("\n", ""):
            md = "\n" + md
        txt.insert("end-1c", md)  # appends without moving the user's cursor or selection
        if at_bottom:
            txt.see("end")
        state["dirty_at"] = time.time()

    def update_issue_label():
        if notes.issue_open:
            issue_lbl.configure(text="Issue %d open - say \"issue closed\" or press Ctrl+N to end it"
                                % notes.issue_open, foreground="#b00")
        else:
            issue_lbl.configure(text="No issue open - say \"hey, new issue\" or press Ctrl+N", foreground="#555")

    def toggle_issue(_e=None):
        notes.scan_issue_numbers(txt.get("1.0", "end-1c"))
        speech_in(dt.datetime.now(), "issue closed" if notes.issue_open else "new issue")
        if notes.issue_open:  # type straight into the new issue
            txt.mark_set("insert", "end-1c")
            txt.see("end")
            txt.focus_set()
        return "break"  # stops the text box's own Ctrl+N (cursor down a line)
    for w in (txt, win):
        w.bind("<Control-n>", toggle_issue)
        w.bind("<Control-N>", toggle_issue)

    def send_to_claude():
        """Appends a note to <playtests>/companion_inbox.md, which the coordinator session watches."""
        if not watcher.feedback or not state["notes_path"]:
            status.configure(text="No playtest found yet - nothing to send.")
            return
        save_now()
        if notes.issue_open:
            speech_in(dt.datetime.now(), "issue closed")
            save_now()
        cur = txt.get("1.0", "end-1c")
        key = str(state["notes_path"])
        if state.get("sent_key") != key:
            # first send for this notes file in this run: carry on from the last send recorded in the inbox
            m = [(int(n), float(t)) for n, f, t in
                 re.findall(r"^notes sent up to char (\d+) of (.+) at ([\d.]+)$", inbox_text(), re.M) if f == key]
            state["sent_key"] = key
            state["sent_text"] = cur[:m[-1][0]] if m else None
            state["sent_since"] = m[-1][1] if m else dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
        last = state["sent_text"]
        new_part = cur[len(last):] if last is not None and cur.startswith(last) else cur
        since = state["sent_since"]
        files = sorted((f for f in watcher.feedback.iterdir()
                        if f.is_file() and f.stat().st_mtime > since and not f.name.startswith("voice_notes")),
                       key=lambda f: f.stat().st_mtime)
        now = dt.datetime.now()
        lines = ["", "### %s sent from the companion" % now.strftime("%Y-%m-%d %H:%M:%S"),
                 "playtest: %s" % watcher.feedback.parent.name,
                 "notes: %s" % state["notes_path"],
                 "notes sent up to char %d of %s at %.0f" % (len(cur), key, now.timestamp()),
                 "new feedback files: %s" % (", ".join(f.name for f in files[-40:]) or "(none)"),
                 "", "```", new_part.strip() or "(no new notes)", "```", ""]
        try:
            with open(inbox_path(), "a", encoding="utf-8") as fh:
                fh.write("\n".join(lines))
        except OSError as e:
            status.configure(text="Could not send: %s" % e)
            return
        state["sent_text"], state["sent_since"] = cur, now.timestamp()
        msg = "Please read my playtest notes: %s (new part is in %s)" % (state["notes_path"], inbox_path())
        win.clipboard_clear()
        win.clipboard_append(msg)
        status.configure(text="Sent to Claude %s (%d new feedback files). A short message is also on the clipboard "
                              "if you want to paste it into the chat." % (now.strftime("%H:%M:%S"), len(files)))
    send_btn.configure(command=send_to_claude)

    def inbox_path():
        return Path(root_dir) / "companion_inbox.md"

    def inbox_text():
        try:
            return inbox_path().read_text("utf-8")
        except OSError:
            return ""

    def speech_in(when, text):
        # keep issue numbering in step with manual edits of the headings
        notes.scan_issue_numbers(txt.get("1.0", "end-1c"))
        append_notes(notes.render(when, text, watcher.level))
        update_issue_label()

    # ---- event rows
    def add_event(ev):
        evs = state["events"]
        idx, new = merge_event(evs, ev)
        if not new:
            old = evs[idx]
            tree.item(str(idx), values=(old.when.strftime("%H:%M:%S"), row_text(old)))
            return
        pos = sum(1 for e in evs[:-1] if e.when <= ev.when)
        tree.insert("", pos, iid=str(idx), values=(ev.when.strftime("%H:%M:%S"), row_text(ev)), tags=(ev.kind,))
        if ev.live:
            tree.see(str(idx))
            if mark_var.get() and ev.kind in ("crash", "snapshot", "death"):
                append_notes("> %s %s\n" % (ev.when.strftime("%H:%M:%S"), ev.text))
            if ev.kind == "crash":
                win.bell()
        if ev.kind == "snapshot":
            refresh_thumbs()

    def row_text(ev):
        return "%s  %s" % (KIND_ICON.get(ev.kind, ""), ev.text)

    def refresh_thumbs():
        if not state.get("history_done"):
            return
        try:
            from PIL import Image, ImageTk
        except ImportError:
            return
        for w in thumbs.winfo_children():
            w.destroy()
        snaps = sorted((e for e in state["events"] if e.kind == "snapshot" and e.path and Path(e.path).exists()),
                       key=lambda e: e.when)[-4:]
        state["thumbs"] = []
        for ev in reversed(snaps):
            try:
                im = Image.open(ev.path)
                im.thumbnail((180, 110))
                ph = ImageTk.PhotoImage(im)
            except Exception:
                continue
            state["thumbs"].append(ph)
            f = ttk.Frame(thumbs)
            f.pack(side="left", padx=3)
            b = tk.Button(f, image=ph, relief="flat", cursor="hand2", command=lambda p=ev.path: os.startfile(p))
            b.pack()
            ttk.Label(f, text=Path(ev.path).stem, font=("Segoe UI", 8)).pack()

    # ---- mic
    def toggle_mic():
        try:
            on = listener.toggle()
        except Exception as e:
            status.configure(text="Microphone error: %s" % e)
            return
        mic_btn.configure(text="\u23f8 Pause listening" if on else "\U0001f3a4 Start listening")
        status.configure(text="Listening..." if on else "Paused.")
    mic_btn.configure(command=toggle_mic)

    # ---- pump
    def pump():
        try:
            while True:
                msg = q.get_nowait()
                kind = msg[0]
                if kind == "event":
                    add_event(msg[1])
                elif kind == "playtest":
                    tree.delete(*tree.get_children())
                    state["events"].clear()
                    state["history_done"] = False
                    save_now()
                    pt_lbl.configure(text=msg[1].name)
                    set_notes_path(msg[1] / "Feedback")
                elif kind == "history_done":
                    state["history_done"] = True
                    refresh_thumbs()
                    kids = tree.get_children()
                    if kids:
                        win.after(300, lambda: tree.yview_moveto(1.0))
                elif kind == "status":
                    status.configure(text=msg[1])
                elif kind == "model_ready":
                    mic_btn.configure(state="normal" if not args.wav else "disabled")
                    if args.listen and not args.wav:
                        toggle_mic()
                elif kind == "speech":
                    speech_in(msg[1], msg[2])
                elif kind == "wav_done":
                    status.configure(text="WAV fed; finishing transcription...")
        except queue.Empty:
            pass
        level_bar["value"] = min(0.1, listener.level) if listener.listening else 0
        if state["dirty_at"] and time.time() - state["dirty_at"] > 1.0:
            state["dirty_at"] = None
            try:
                save_now()
            except OSError as e:
                status.configure(text="Could not save notes: %s" % e)
        win.after(100, pump)

    def on_close():
        try:
            save_now()
        finally:
            win.destroy()
    win.protocol("WM_DELETE_WINDOW", on_close)

    watcher.start()
    listener.start()
    win.after(100, pump)
    win.mainloop()


# ---------------------------------------------------------------- headless checks
def run_check(args):
    """Prints the event log of the newest (or given) playtest, then optionally transcribes a WAV. Writes nothing."""
    q = queue.Queue()
    w = FeedbackWatcher(find_playtests_root(args.playtests), q, Path(args.playtest) if args.playtest else None)
    w.start()
    evs = []
    while True:
        kind, val = q.get()[:2]
        if kind == "playtest":
            print("playtest:", val.name)
        elif kind == "event":
            merge_event(evs, val)
        elif kind == "history_done":
            break
    for ev in sorted(evs, key=lambda e: e.when):
        print(ev.when.strftime("%H:%M:%S"), ev.kind.ljust(8), ev.text, ("[" + Path(ev.path).name + "]") if ev.path else "")
    if args.wav:
        lst = Listener(q, args.model, args.device, Path(args.wav))
        lst.start()
        n = Notes()
        t0 = time.time()
        got_done = False
        while True:
            try:
                msg = q.get(timeout=1)
            except queue.Empty:
                if got_done and lst.segments.empty() and time.time() - last > 8:
                    break
                continue
            if msg[0] == "status":
                print("status:", msg[1])
            elif msg[0] == "speech":
                last = time.time()
                print("raw  :", msg[2])
                print(n.render(msg[1], msg[2], "C1_4"), end="")
            elif msg[0] == "wav_done":
                got_done, last = True, time.time()
        print("transcribed in %.1f s" % (time.time() - t0))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--playtests", help="playtests folder (default: the repo's playtests/)")
    ap.add_argument("--playtest", help="watch this playtest folder instead of the newest one")
    ap.add_argument("--model", default="small.en", help="faster-whisper model (default small.en)")
    ap.add_argument("--device", default="cpu", help="cpu (default) or cuda")
    ap.add_argument("--wav", help="transcribe this WAV instead of the microphone (testing)")
    ap.add_argument("--listen", action="store_true", help="start listening as soon as the model is loaded")
    ap.add_argument("--check", action="store_true", help="print the event log (and --wav transcript) and exit")
    args = ap.parse_args()
    if args.check:
        run_check(args)
    else:
        run_gui(args)


if __name__ == "__main__":
    main()
