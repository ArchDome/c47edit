"""Live view of the AI helpers on this PC. Read-only: it follows the transcripts Claude Code writes under
~/.claude/projects and serves one local page (127.0.0.1 only, nothing leaves the PC).

  python tools/agent_monitor/server.py [--open] [--port 4747]

Light on purpose: it only works when a page asks (every 5 s), reads only what was added to a file since the last
time, and runs at low priority. labels.json (optional) gives sessions a readable name: {"<session id>": "name"}.
"""
import collections, ctypes, glob, json, os, re, sys, threading, time, webbrowser
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude"))
KEEP_ENDED = 6 * 3600        # a session that ended stays on the page this long
BUCKET = 60                  # timeline resolution, seconds
QUIET = 600                  # nothing written for this long while the model should be answering = a pause, not thinking

# ---- what a tool call is doing -------------------------------------------------------------------------------------
RE_TESTNAME = re.compile(r"\btest_\w+")
RE_TEST = re.compile(r"run_all\.py|mutate\.py|tests[\\/]+test_|\bpython\S*\s+\S*test_\w+\.py|probe\w*\.py")
RE_BUILD = re.compile(r"build_(?:mod|plugins|launcher)|cargo\s|worktree_setup|package_nexus|make_playtest|ship\.py")
RE_LOOP = re.compile(r"\b(?:while|until|for)\b.*\bsleep\s+\d|^\s*sleep\s+\d+|Start-Sleep|Wait-Process", re.S)
RE_PRE = re.compile(r"^\s*(?:cd\s+\S+|\w+=\S+|export\s+\S+)\s*(?:;|&&|\n)\s*")
PEEK = re.compile(r"^\s*(?:grep|cat|tail|head|sed -n|ls|wc|rg|find|git (?:log|show|diff|status|grep))\b")

def strip_cmd(c):
    while True:
        n = RE_PRE.sub("", c, count=1)
        if n == c: return c.strip()
        c = n

def describe(name, inp):
    """(category, words) for a tool call. Categories: work, test, wait, done."""
    if name in ("SubagentHandback", "StructuredOutput"): return "done", "Handing in its report"
    if name in ("Bash", "PowerShell"):
        c = str(inp.get("command", "")); s = strip_cmd(c); d = inp.get("description")
        short = d or " ".join(s.split())[:160]
        if RE_LOOP.search(c): return "wait", "Waiting for a running job: " + short
        if PEEK.match(s): return "work", "Looking things up: " + short
        if RE_TEST.search(c):
            t = list(dict.fromkeys(RE_TESTNAME.findall(c)))[:4]
            return "test", "Testing in the game: " + (", ".join(t) if t else short)
        if RE_BUILD.search(c): return "test", "Building: " + short
        if re.match(r"git (?:commit|add|merge)", s): return "work", "Saving its work: " + short
        return "work", "Running: " + short
    base = lambda k: os.path.basename(str(inp.get(k, "")).replace("\\", "/"))
    if name in ("Edit", "Write", "NotebookEdit"): return "work", "Editing " + base("file_path")
    if name == "Read": return "work", "Reading " + base("file_path")
    if name in ("Grep", "Glob"): return "work", "Searching for " + str(inp.get("pattern", ""))[:120]
    if name in ("Monitor", "TaskOutput", "ScheduleWakeup"): return "wait", "Waiting for a running job"
    if name in ("Agent", "Task"): return "work", "Starting a helper: " + str(inp.get("description", ""))[:120]
    if name == "SendMessage": return "work", "Sending a message to a colleague"
    if name.startswith("mcp__reva"): return "work", "Reading the game's code: " + name.split("__")[-1]
    if name in ("WebSearch", "WebFetch"): return "work", "Looking on the web"
    return "work", "Using " + name.split("__")[-1].replace("_", " ")

def ts(e):
    try: return datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).timestamp()
    except (KeyError, ValueError, AttributeError): return None

def blocks_text(c):
    if isinstance(c, str): return c
    if isinstance(c, list): return "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return ""

# ---- one transcript ------------------------------------------------------------------------------------------------
class Agent:
    def __init__(self, path, kind, sid):
        self.path, self.kind, self.sid = path, kind, sid
        self.id = os.path.basename(path)[:-6]
        self.pos = 0; self.mtime = 0; self.meta = {}; self.meta_m = 0
        self.first = self.last = None
        self.state = None                    # category the agent is in since self.last
        self.pending = {}                    # tool id -> (time, category, words)
        self.feed = collections.deque(maxlen=120)
        self.calls = collections.deque(maxlen=25)      # recent commands, to spot repeats
        self.results = collections.deque(maxlen=12)    # recent results, True = error
        self.buckets = {}                    # minute -> {category: seconds}
        self.rounds = []                     # tasks: {title, start, end, cats, errors, calls, compactions, result}
        self.thought = None                  # (time, words) newest visible thought or remark
        self.turn_over = False               # last thing it did was end its turn (it waits to be woken)

    def read_meta(self):
        p = self.path[:-6] + ".meta.json"
        try:
            m = os.path.getmtime(p)
            if m != self.meta_m: self.meta = json.load(open(p, encoding="utf-8")); self.meta_m = m
        except (OSError, ValueError): pass

    def update(self):
        self.read_meta() if self.kind == "helper" else None
        try: st = os.stat(self.path)
        except OSError: return
        if st.st_size < self.pos: self.__init__(self.path, self.kind, self.sid); self.read_meta()
        if st.st_size == self.pos: return
        with open(self.path, "rb") as f:
            f.seek(self.pos)
            for line in f:
                if not line.endswith(b"\n"): break            # half-written: next time
                self.pos += len(line)
                if b'"type":"assistant"' not in line and b'"type":"user"' not in line: continue
                try: e = json.loads(line)
                except ValueError: continue
                if e.get("type") in ("assistant", "user") and not (self.kind == "main" and e.get("isSidechain")):
                    self.entry(e)

    def round(self): return self.rounds[-1] if self.rounds else None

    def advance(self, t):
        """Book the time since the last entry under what the agent was doing then."""
        if self.last is None: self.first = self.last = t; return
        a, b = self.last, t
        if b <= a: return
        cat = self.state
        if cat == "think" and b - a > QUIET: cat = "wait"
        r = self.round()
        if cat and cat != "off":
            if r and r["end"] is None: r["cats"][cat] = r["cats"].get(cat, 0) + b - a
            while a < b:
                k = int(a // BUCKET); n = min(b, (k + 1) * BUCKET)
                d = self.buckets.setdefault(k, {}); d[cat] = d.get(cat, 0) + n - a; a = n
        self.last = b

    def restate(self):
        cats = [c for _, c, _ in self.pending.values()]
        self.state = next((c for c in ("test", "work", "wait") if c in cats), "think")

    def start_round(self, t, title):
        self.rounds.append(dict(title=title, start=t, end=None, cats={}, errors=0, calls=0, compactions=0, result=None))

    def entry(self, e):
        t = ts(e)
        if t is None: return
        self.advance(t); m = e.get("message") or {}; c = m.get("content")
        if e["type"] == "user":
            res = [x for x in c if isinstance(x, dict) and x.get("type") == "tool_result"] if isinstance(c, list) else []
            for x in res:
                p = self.pending.pop(x.get("tool_use_id"), None); err = bool(x.get("is_error"))
                self.results.append(err)
                if err:
                    if self.round(): self.round()["errors"] += 1
                    self.feed.append((t, "error", blocks_text(x.get("content"))[:300] or "The step failed"))
                if p and p[1] == "done" and not err and self.round():
                    self.round()["end"] = t; self.state = "off"; self.turn_over = True; return
            if not res: self.user_text(t, e, blocks_text(c))
            self.turn_over = False; self.restate(); return
        said = False
        for x in c if isinstance(c, list) else []:
            k = x.get("type")
            if k in ("thinking", "text"):
                w = (x.get("thinking") if k == "thinking" else x.get("text") or "").strip()
                if w: self.thought = (t, w[:1200]); self.feed.append((t, "thought" if k == "thinking" else "says", w[:1200]))
                said = said or k == "text"
            elif k == "tool_use":
                inp = x.get("input") if isinstance(x.get("input"), dict) else {}
                cat, words = describe(x.get("name", ""), inp)
                self.pending[x.get("id")] = (t, cat, words); self.feed.append((t, cat, words)); said = False
                r = self.round()
                if r: r["calls"] += 1
                if cat not in ("wait", "done") and not x.get("name", "").startswith("mcp__hearthbot"): self.calls.append((hash(json.dumps(inp, sort_keys=True)), words))
                if cat == "done" and r: r["result"] = str(inp.get("message", "")).strip()[:1500]
        self.turn_over = said and not self.pending
        if self.turn_over: self.state = "wait"
        else: self.restate()

    def user_text(self, t, e, s):
        if e.get("isCompactSummary"):
            if self.round(): self.round()["compactions"] += 1
            self.feed.append((t, "note", "Its memory was full, so it summed up its own work and carried on")); return
        coord = (e.get("origin") or {}).get("kind") == "coordinator"
        if self.kind == "helper":
            if not self.rounds: self.start_round(t, None)
            elif coord:
                s = re.sub(r"^The coordinator sent a message[^\n]*\n", "", s).strip()
                self.feed.append((t, "note", "New instructions: " + s[:400]))
                if self.round()["end"] is not None:
                    self.start_round(t, s[:400]); self.calls.clear(); self.results.clear()

    # -- for the page --
    def snapshot(self, now, live, status):
        r = self.round()
        done = self.kind == "helper" and (bool(self.meta.get("finished")) or (r and r["end"] is not None))
        state = "done" if done else "ended" if not live else "active"
        if self.kind == "main" and live and status not in ("busy", "shell"): state = "idle"
        pend = max(self.pending.values(), key=lambda p: p[0], default=None)
        idle = now - (self.last or now)
        cat = "off" if state != "active" else self.state
        if cat == "think" and idle > QUIET: cat = "wait"
        doing = None
        if state == "active":
            doing = (dict(words=pend[2], since=pend[0]) if pend else
                     dict(words="Waiting for a job it started" if self.turn_over else
                          "Quiet, probably waiting for its helpers" if self.kind == "main" and idle > QUIET else
                          "Quiet" if idle > QUIET else "Thinking", since=self.last))
        runs, keys = [], sorted(self.buckets)
        for k in keys:
            c = max(self.buckets[k], key=self.buckets[k].get)
            if runs and runs[-1][2] == c and runs[-1][1] == k * BUCKET: runs[-1][1] += BUCKET
            else: runs.append([k * BUCKET, (k + 1) * BUCKET, c])
        if state == "active" and cat not in ("off", None) and self.last and idle > 5: runs.append([self.last, now, cat])
        rounds = []
        for i, x in enumerate(self.rounds):
            y = dict(x); y["n"] = i + 1; y["title"] = x["title"] or self.meta.get("description") or "First task"
            y["cats"] = dict(x["cats"])
            if x["end"] is None:
                y["stopped"] = state != "active"; y["now"] = self.last if y["stopped"] else now
                if not y["stopped"] and cat not in ("off", None): y["cats"][cat] = y["cats"].get(cat, 0) + idle
            rounds.append(y)
        return dict(id=self.id, kind=self.kind, session=self.sid, state=state, cat=cat, doing=doing, last=self.last,
                    first=self.first, runs=runs, rounds=rounds, model=self.meta.get("model"),
                    thought=self.thought, signs=self.signs(now, idle, pend) if state == "active" else [])

    def signs(self, now, idle, pend):
        """Reasons to look at this agent: [level, words]; level 2 = looks stuck, 1 = keep an eye on it."""
        out = []; mins = lambda s: "%d min" % (s // 60)
        if pend and pend[1] != "wait" and now - pend[0] > 1200:
            out.append([2 if now - pend[0] > 2700 else 1, "One step has been running for " + mins(now - pend[0])])
        elif self.kind == "main":              # a lead is often quiet while its helpers work
            if not pend and idle > 3600: out.append([1, "Nothing heard from it for %s, it may just be waiting" % mins(idle)])
        elif not pend and not self.turn_over and idle > QUIET:
            out.append([2 if idle > 1800 else 1, "Nothing heard from it for " + mins(idle)])
        elif self.turn_over and idle > 3600: out.append([1, "Has waited %s for a job it started" % mins(idle)])
        n, words = max(((v, k) for k, v in collections.Counter(self.calls).items()), default=(0, None), key=lambda x: x[0])
        if n >= 4: out.append([2 if n >= 6 else 1, "Did exactly the same step %d times in its last %d: %s" % (n, len(self.calls), words[1][:90])])
        bad = sum(self.results)
        if bad >= 4: out.append([2 if bad >= 7 else 1, "%d of its last %d steps failed" % (bad, len(self.results))])
        return out

# ---- workflow helpers -----------------------------------------------------------------------------------------------
_wf = {}                     # journal path -> (time changed, {agent id: "done" or "replaced"})
def journal(run):
    """How each helper of a workflow run ended, from the run's journal; one still working isn't in the result."""
    p = os.path.join(run, "journal.jsonl")
    try: m = os.path.getmtime(p)
    except OSError: return {}
    if p in _wf and _wf[p][0] == m: return _wf[p][1]
    newest, out = {}, {}
    for l in open(p, encoding="utf-8", errors="replace"):
        try: e = json.loads(l)
        except ValueError: continue
        i, k = e.get("agentId"), e.get("key")
        if e.get("type") == "started":
            if newest.get(k) not in (None, i): out.setdefault(newest[k], "replaced")     # the run was resumed
            newest[k] = i; out.pop(i, None)
        elif e.get("type") == "result": out[i] = "done"
    _wf[p] = (m, out); return out

def job(words):
    """'check:hud-legs' -> 'Checking hud legs'"""
    a, _, b = (words or "").partition(":")
    verb = dict(dig="Looking into", check="Checking", work="Working on", find="Looking for bugs in", judge="Judging").get(a)
    return verb + " " + b.replace("-", " ") if verb and b else words

# ---- all of them ---------------------------------------------------------------------------------------------------
class Watch:
    def __init__(self): self.agents = {}; self.lock = threading.Lock(); self.cost = 0

    def live(self):
        out = {}
        for p in glob.glob(os.path.join(ROOT, "sessions", "*.json")):
            try: s = json.load(open(p, encoding="utf-8"))
            except (OSError, ValueError): continue
            if s.get("sessionId") and alive(s.get("pid")): out[s["sessionId"]] = s
        return out

    def scan(self):
        t0 = time.perf_counter(); now = time.time(); live = self.live()
        try: labels = json.load(open(os.path.join(HERE, "labels.json"), encoding="utf-8"))
        except (OSError, ValueError): labels = {}
        rows = []; numbers = {}
        for p in glob.glob(os.path.join(ROOT, "projects", "*", "*.jsonl")):
            sid = os.path.basename(p)[:-6]; subs = glob.glob(os.path.join(p[:-6], "subagents", "agent-*.jsonl"))
            subs += glob.glob(os.path.join(p[:-6], "subagents", "workflows", "*", "agent-*.jsonl"))
            try: newest = max(os.path.getmtime(x) for x in [p] + subs)
            except OSError: continue
            # an ended session only matters here if it had helpers
            if sid not in live and (now - newest > KEEP_ENDED or not subs): continue
            s = live.get(sid, {}); mine = []
            for path, kind in [(p, "main")] + [(x, "helper") for x in subs]:
                a = self.agents.get(path) or self.agents.setdefault(path, Agent(path, kind, sid))
                a.update(); mine.append(a)
            n = 0; own = labels.get(sid) or ('Terminal session' if s.get('entrypoint') == 'cli' else s.get('name') or 'Session'); own = own if own.startswith('Lead') else own.split(' (')[0]
            for a in sorted(mine, key=lambda a: (a.kind != "main", a.first or 0)):
                if a.first is None: continue
                d = a.snapshot(now, sid in live, s.get("status"))
                if a.kind == "main":
                    d["name"] = labels.get(sid) or ("Terminal session" if s.get("entrypoint") == "cli" else s.get("name") or "Session")
                elif a.meta.get("agentType") in ("web-fetch", "claude-code-guide", "Explore"): continue   # seconds-long lookups
                else: n += 1; d["name"] = ("Helper %d" if own.startswith("Lead") else own + ", helper %d") % n; d["about"] = a.meta.get("description")
                if a.meta.get("inWorkflowRun"):
                    d["about"] = job(d["about"]); how = journal(os.path.dirname(a.path)).get(os.path.basename(a.path)[6:-6])
                    for x in d["rounds"]:
                        if x["title"] == a.meta.get("description"): x["title"] = d["about"]
                    if how and d["state"] == "active":
                        d.update(state="done" if how == "done" else "ended", cat="off", doing=None, signs=[])
                        for x in d["rounds"]:
                            if x["end"] is None: x["stopped"] = True; x["now"] = a.last
                rows.append(d)
        ends = sorted(r["end"] - r["start"] for a in rows for r in a["rounds"] if r["end"])
        med = ends[len(ends) // 2] if len(ends) >= 3 else None
        for a in rows:
            r = a["rounds"][-1] if a["rounds"] else None
            if a["state"] == "active" and r and r["end"] is None and med and now - r["start"] > max(2 * med, 2700):
                a["signs"].append([1, "This task takes over twice as long as usual (usual: %d min)" % (med // 60)])
            a["level"] = max((s[0] for s in a["signs"]), default=0)
        self.cost = time.perf_counter() - t0
        return dict(now=now, usage=usage(now), agents=rows, median=med, scan_ms=round(self.cost * 1000))

def alive(pid):
    if os.name != "nt" or not pid: return bool(pid)
    k = ctypes.WinDLL("kernel32"); k.OpenProcess.restype = ctypes.c_void_p
    h = k.OpenProcess(0x1000, False, int(pid))
    if not h: return False
    code = ctypes.c_ulong(); k.GetExitCodeProcess(ctypes.c_void_p(h), ctypes.byref(code)); k.CloseHandle(ctypes.c_void_p(h))
    return code.value == 259

# ---- plan limits ---------------------------------------------------------------------------------------------------
# account 3: ~/.claude/statusline-usage.mjs saves what Claude Code hands its status line (every 10 s while the CLI is open)
# this account: a scheduled task writes state/usage-desktop.json in the same shape
# Antigravity: has no supported way to read its quota, so only its activity is shown, from its own log
AG_LOG = os.path.join(os.environ.get("APPDATA", ""), "Antigravity", "logs", "language_server.log")
RE_AG = re.compile(r"\bI(\d\d)(\d\d) (\d\d):(\d\d):(\d\d)")
FIVE = 5 * 3600

def pace(pct, resets, now):
    """A warning when a 5-hour period is on its way to being wasted, else None."""
    left = resets - now; gone = FIVE - left
    if left <= 0 or gone < 3600: return None
    end = min(100, pct * FIVE / gone)
    if end >= 80: return None
    return [2 if end < 50 else 1, "%d%% used and %s left. At this pace about %d%% of this period goes unused." % (round(pct), hm(left), round(100 - end))]

def hm(s): return "%d h %02d min" % (s // 3600, s % 3600 // 60) if s >= 3600 else "%d min" % (s // 60)

def plan(name, file, stale, now):
    out = dict(name=name, windows=[], periods=[], signs=[], at=None, note=None)
    try: d = json.load(open(os.path.join(ROOT, "state", file), encoding="utf-8"))
    except (OSError, ValueError): out["note"] = "No reading yet."; return out
    out["at"] = d.get("at"); old = now - (d.get("at") or 0) > stale; lim = d.get("limits") or {}
    for k, label in (("five_hour", "5-hour period"), ("seven_day", "Week, all models"), ("fable", "Week, Fable")):
        w = lim.get(k)
        if not w or w.get("used_percentage") is None: continue
        if (w.get("resets_at") or 0) > now: out["windows"].append(dict(label=label, pct=w["used_percentage"], resets=w["resets_at"]))
    five = lim.get("five_hour") or {}
    if (five.get("resets_at") or 0) > now:
        w = pace(five["used_percentage"], five["resets_at"], now)
        if w: out["signs"].append(w)
    elif not old: out["signs"].append([2, "No 5-hour period is running, so nothing is being used."])
    out["periods"] = [[int(k), v] for k, v in sorted((d.get("periods") or {}).items()) if int(k) <= now][-12:]
    if old: out["note"] = "This reading is old, so the real number may be higher."
    return out

_ag = dict(m=0, calls=[], refused=[])
def antigravity(now):
    out = dict(name="Gemini (Antigravity)", windows=[], periods=[], signs=[], at=None,
               note="Google offers no supported way to read this limit from outside. Antigravity's own Settings page shows it.")
    try: m = os.path.getmtime(AG_LOG)
    except OSError: out["signs"].append([1, "No Antigravity log found, so its activity can't be shown."]); return out
    if m != _ag["m"]:
        calls, refused = [], []; y = datetime.now().year
        for l in open(AG_LOG, encoding="utf-8", errors="replace"):
            hit = "streamGenerateContent" in l; no = "RESOURCE_EXHAUSTED" in l or "QUOTA_EXHAUSTED" in l
            g = RE_AG.search(l) if hit or no else None
            if g:
                try: t = datetime(y, *map(int, g.groups())).timestamp()
                except ValueError: continue
                if hit: calls.append(t)
                if no: refused.append(t)
        _ag.update(m=m, calls=calls, refused=refused)
    calls = [t for t in _ag["calls"] if t <= now + 60]; h0 = int(now // 3600) - 11
    out["at"] = calls[-1] if calls else None
    out["hours"] = [[(h0 + i) * 3600, sum(1 for t in calls if int(t // 3600) == h0 + i)] for i in range(12)]
    if _ag["refused"] and now - _ag["refused"][-1] < FIVE: out["signs"].append([2, "Google refused a request because the limit was reached."])
    elif not calls or now - calls[-1] > 1800: out["signs"].append([1, "Idle for " + (hm(now - calls[-1]) if calls else "a long time") + ", so its limit is going unused."])
    return out

def usage(now):
    return [plan("This account", "usage-desktop.json", 3 * 3600, now), plan("Account 3", "usage-cli.json", 300, now), antigravity(now)]

W = Watch()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, kind, code=200):
        self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        # only pages opened from this PC by this address: another website must not be able to read it
        if self.headers.get("Host", "").rsplit(":", 1)[0] not in ("127.0.0.1", "localhost"): return self.send(b"no", "text/plain", 403)
        u = urlparse(self.path)
        if u.path == "/": return self.send(open(os.path.join(HERE, "index.html"), "rb").read(), "text/html; charset=utf-8")
        with W.lock:
            if u.path == "/api/state": out = W.scan()
            elif u.path == "/api/feed":
                i = parse_qs(u.query).get("id", [""])[0]
                out = next((list(a.feed) for a in W.agents.values() if a.id == i), [])
            else: return self.send(b"not found", "text/plain", 404)
        self.send(json.dumps(out).encode(), "application/json")

def main():
    port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 4747
    url = "http://127.0.0.1:%d/" % port
    if os.name == "nt": ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)      # below normal
    class S(ThreadingHTTPServer): allow_reuse_address = False; daemon_threads = True
    try: srv = S(("127.0.0.1", port), H)
    except OSError: srv = None                                 # already running: just open the page
    if "--open" in sys.argv: webbrowser.open(url)
    if srv: srv.serve_forever()

if __name__ == "__main__": main()
