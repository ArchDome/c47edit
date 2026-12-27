"""Save this account's plan limits for the monitor page (server.py). Run by the scheduled task "monitor-usage".

  python tools/agent_monitor/save_usage.py --five 7 2026-12-24T20:40:00Z --week 19 2026-12-28T06:00:00Z --fable 0 2026-12-28T06:00:00Z

Each option takes the percent used and the reset time exactly as get_usage gives them. Leave out a limit it doesn't list.
"""
import argparse, json, os, time
from datetime import datetime

F = os.path.join(os.path.expanduser("~"), ".claude", "state", "usage-desktop.json")
a = argparse.ArgumentParser()
for n in ("five", "week", "fable"): a.add_argument("--" + n, nargs=2, metavar=("PERCENT", "RESETS_AT"))
v = a.parse_args(); lim = {}
for n, k in (("five", "five_hour"), ("week", "seven_day"), ("fable", "fable")):
    w = getattr(v, n)
    if w: lim[k] = dict(used_percentage=float(w[0]), resets_at=int(datetime.fromisoformat(w[1].replace("Z", "+00:00")).timestamp()))
try: periods = json.load(open(F, encoding="utf-8")).get("periods", {})
except (OSError, ValueError): periods = {}
if "five_hour" in lim:
    k = str(round(lim["five_hour"]["resets_at"] / 600) * 600)
    periods[k] = max(periods.get(k, 0), lim["five_hour"]["used_percentage"])
periods = dict(sorted(periods.items(), key=lambda x: int(x[0]))[-20:])
with open(F + ".tmp", "w", encoding="utf-8") as f: json.dump(dict(at=time.time(), limits=lim, periods=periods), f)
os.replace(F + ".tmp", F); print("saved", lim)
