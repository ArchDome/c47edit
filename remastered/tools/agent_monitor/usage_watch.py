"""Usage of our Claude accounts per 5-hour period.  python usage_watch.py show | watch [hours]
watch reads every 5 min and ENDS (so that the coordinator wakes) with a line when: a period closed (REPORT), an account is much too slow (SLOW, 1.5 h
and 3 h into a period), is close to its line (NEAR), or gives no numbers for 40 min (SILENT). Start it again after each. Every message once per period.
Log: tasks/usage/periods.csv (account, period end, percent used, target). Targets: A2 98 day and night (owner 2026-12-27 19:40: the full limit), A3 95, A1 95 (A1 also has a week)."""
import csv, datetime, json, os, subprocess, sys, time
HOME = os.path.join(os.path.expanduser("~"), ".claude", "state"); ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STATE = os.path.join(HOME, "usage-watch.json"); LOG = os.path.join(ROOT, "tasks", "usage", "periods.csv"); FIVE = 18000
TARGET = {"A1": 95, "A2": 98, "A3": 95}
def tgt(a, t):                                                     # the line at time t (a period: the time it ends)
    return TARGET[a]
hm = lambda t: datetime.datetime.fromtimestamp(t).strftime("%a %H:%M")
def local(f):
    d = json.load(open(os.path.join(HOME, f), encoding="utf-8")); w = d["limits"]["five_hour"]; s = d["limits"].get("seven_day") or {}
    return dict(at=d["at"], pct=float(w["used_percentage"]), end=int(w["resets_at"]), week=s.get("used_percentage"))
def laptop():
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-q", "c47laptop", r"type C:\GameDev\C47-comms\usage.json"], capture_output=True, text=True, timeout=40)
    d = json.loads(r.stdout); t = lambda s, f: datetime.datetime.strptime(s, f).timestamp()
    return dict(at=t(d["time"], "%Y-%m-%d %H:%M:%S"), pct=float(d["5h_percent"]), end=int(t(d["5h_reset"], "%Y-%m-%d %H:%M")), week=d.get("7d_percent"))
def read():
    out = {}
    for a, f in (("A1", lambda: local("usage-desktop.json")), ("A2", laptop), ("A3", lambda: local("usage-cli.json"))):
        try: out[a] = f()
        except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired): out[a] = None
    return out
def forecast(r, now):
    gone = FIVE - (r["end"] - now); return r["pct"] * FIVE / gone if gone > 600 else None
def line(a, r, now):
    if not r: return "%s: no numbers" % a
    if r["end"] <= now: return "%s: no period running (last one ended %s with %.0f %%)" % (a, hm(r["end"]), r["pct"])
    f = forecast(r, now); return "%s: %.0f %% used, reset %s, heading for %s of %d %%%s; read %d min ago" % (a, r["pct"], hm(r["end"]), "?" if f is None else "%.0f %%" % f,
        tgt(a, r["end"]), "" if r["week"] is None else ", week %.0f %%" % r["week"], (now - r["at"]) / 60)
def step(st, now, R):
    ev = []
    for a, r in R.items():
        s = st.setdefault(a, {}); once = lambda k, t: (s["said"].append(k), ev.append(t)) if k not in s["said"] else None; s.setdefault("said", [])
        old = s.get("end")
        if old and now >= old and (not r or r["end"] <= now or r["end"] != old) and "closed" not in s["said"]:
            s["said"].append("closed"); used = r["pct"] if r and r["end"] == old else s["pct"]
            ev.append("REPORT %s: period to %s used %.0f %% of %d %%, %.0f left unused" % (a, hm(old), used, tgt(a, old), max(0, tgt(a, old) - used)))
            new = not os.path.exists(LOG)
            with open(LOG, "a", newline="", encoding="utf-8") as f:
                w = csv.writer(f); new and w.writerow(["account", "period_end", "used_percent", "target"]); w.writerow([a, datetime.datetime.fromtimestamp(old).strftime("%Y-%m-%d %H:%M"), "%.0f" % used, tgt(a, old)])
        if r and r["end"] > now:
            if abs(r["end"] - (old or 0)) > 900: s.update(end=r["end"], said=[])       # a new period (the reset time may move by seconds)
            s["pct"] = r["pct"]; gone = FIVE - (r["end"] - now); f = forecast(r, now)
            if now - r["at"] > 5400 if a == "A1" else now - r["at"] > 2400: once("silent", "SILENT " + line(a, r, now)); continue
            for w in (80, 95):                                     # 12-28: account 2 stopped for two days at its weekly limit and nobody had been told
                if (r["week"] or 0) >= w and s.get("week_said", 0) < w: s["week_said"] = w; ev.append("WEEK " + line(a, r, now))
            if (r["week"] or 0) < 50: s["week_said"] = 0
            if r["pct"] >= tgt(a, now) - 5: once("near%d" % tgt(a, now), "NEAR " + line(a, r, now))
            for h in (1.5, 3):
                if gone >= h * 3600 and f < tgt(a, r["end"]) * 0.7 and a != "A1": once("slow%s" % h, "SLOW " + line(a, r, now))
        elif "idle" not in s["said"] and (not r or now - r["end"] > 1200): s["said"].append("idle"); ev.append("SILENT " + line(a, r, now))
    return ev
def main():
    if sys.argv[1] == "show":
        for a, r in read().items(): print(line(a, r, time.time()))
        return
    end = time.time() + float(sys.argv[2] if len(sys.argv) > 2 else 24) * 3600
    try: st = json.load(open(STATE, encoding="utf-8"))
    except (OSError, ValueError): st = {}
    while time.time() < end:
        R = read(); now = time.time(); ev = step(st, now, R); json.dump(st, open(STATE, "w", encoding="utf-8"))
        if ev: print("\n".join(ev)); print("-- all:"); [print(line(a, r, now)) for a, r in R.items()]; return
        time.sleep(300)
    print("watch time is over, start it again")
if __name__ == "__main__": main()
