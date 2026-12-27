"""Why did hitman.exe end: a clean exit or a crash?  Pure functions, read-only; used by companion.py and tools/tests/test_exit_vs_crash.py.

The c47menu plugin writes {"e":"exit"} to Feedback/session_<date>.jsonl from DLL_PROCESS_DETACH, which the loader only runs
on a real ExitProcess (the menu's Quit, Alt+F4, WM_CLOSE). A crash (crash_<hhmmss>.txt + {"e":"crash"}) or a killed process
never writes it. Playtest 038 ended with the menu's Quit (no WM_CLOSE, so no focus_log line) and was misread as a crash.
"""
import datetime as dt
import json
import os
import re

TAIL = 65536


def _tail_events(path):
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            n = f.tell()
            f.seek(max(0, n - TAIL))
            data = f.read()
    except OSError:
        return []
    out = []
    for line in data.decode("utf-8", "replace").splitlines()[1:] if n > TAIL else data.decode("utf-8", "replace").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            pass
    return out


def exit_kind(feedback, gone_at):
    """'clean' (exit marker in the session log within 15 s of gone_at), 'crash' (crash_*.txt or a crash event within 15 s),
    or 'vanished' (neither: killed from outside, or a hard death with no filter)."""
    def near(hhmmss, within=60):
        try:
            t = dt.datetime.combine(gone_at.date(), dt.datetime.strptime(hhmmss, "%H:%M:%S").time())
        except ValueError:
            return False
        # the marker may be from just before midnight and gone_at just after (or the other way round)
        return min(abs((gone_at - t + dt.timedelta(days=k)).total_seconds()) for k in (-1, 0, 1)) < within
    try:
        names = os.listdir(feedback)
    except OSError:
        return "vanished"
    for name in names:
        m = re.match(r"crash_(\d\d)(\d\d)(\d\d)\.txt$", name)
        if m and near("%s:%s:%s" % m.groups()):
            return "crash"
    for name in names:
        if name.startswith("session_") and name.endswith(".jsonl"):
            for j in reversed(_tail_events(os.path.join(feedback, name))):
                if j.get("e") in ("exit", "crash") and near(j.get("t", ""), 15):
                    return "clean" if j["e"] == "exit" else "crash"
    return "vanished"
